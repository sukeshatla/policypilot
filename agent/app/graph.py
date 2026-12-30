"""LangGraph workflow:

extract_facts -> retrieve_policy -> evaluate_criteria -> draft -> guardrails
                                                          ^           |
                                                          |   fail    +--> (retries left) --> draft
                                                          +-----------+--> (no retries)  --> fallback --> END
                                                                      +--> pass --> END
"""
from __future__ import annotations

import time
from typing import Any, TypedDict

from langgraph.graph import END, StateGraph

from .config import Settings
from .draft import SYSTEM_PROMPT, build_user_prompt, parse_draft_json, template_draft
from .evaluate import evaluate
from .extract import extract_facts
from .guardrails import check_draft
from .llm import LLMGateway
from .models import (AnalyzeRequest, AnalyzeResponse, Citation, CriterionResult, GuardrailReport,
                     ModelInfo, TraceStep)
from .rag import PolicyIndex


class State(TypedDict, total=False):
    request: dict
    facts: Any
    evidence: dict
    policy: dict | None
    chunks: list
    criteria: list
    missing: list
    recommendation: str
    evidence_score: float
    draft: dict
    attempts: int
    flags: list
    warnings: list
    fallback_used: bool
    trace: list


def build_graph(index: PolicyIndex, gateway: LLMGateway, settings: Settings):
    def timed(name, fn):
        def run(state: State) -> dict:
            t0 = time.perf_counter()
            out = fn(state)
            out["trace"] = list(state.get("trace", [])) + [{"node": name, "ms": round((time.perf_counter() - t0) * 1000, 1)}]
            return out
        return run

    def n_extract(state: State) -> dict:
        facts, evidence, warnings = extract_facts(gateway, settings.extraction_mode, state["request"]["clinicalNotes"])
        return {"facts": facts, "evidence": evidence, "warnings": warnings}

    def n_retrieve(state: State) -> dict:
        req = state["request"]
        policy = index.policy_for_cpt(req["cpt"])
        query = f"{req['serviceDescription']} {' '.join(req['icd10'])} {req['clinicalNotes'][:600]}"
        hits = index.search(query, cpt=req["cpt"] if policy else None, top_k=8)
        return {"policy": policy, "chunks": [(c.id, round(s, 3)) for c, s in hits]}

    def n_evaluate(state: State) -> dict:
        policy = state["policy"]
        if not policy:
            return {"criteria": [], "missing": [], "recommendation": "NEEDS_CLINICAL_REVIEW", "evidence_score": 0.0}
        defs = index.criteria_for(policy["policy_id"])
        results, missing, rec, score = evaluate(defs, state["facts"], state["evidence"], state["request"]["icd10"])
        return {"criteria": results, "missing": missing, "recommendation": rec, "evidence_score": score}

    def _template(state: State):
        req = state["request"]
        return template_draft(state["recommendation"], req["serviceDescription"], req["cpt"],
                              state["criteria"], state["missing"], (state["policy"] or {}).get("title"))

    def n_draft(state: State) -> dict:
        attempts = state.get("attempts", 0) + 1
        if gateway.is_mock or not state["criteria"]:
            return {"draft": _template(state).model_dump(), "attempts": attempts}
        req = state["request"]
        prompt = build_user_prompt(state["recommendation"], req["serviceDescription"], req["cpt"],
                                   state["criteria"], state["missing"], state.get("flags") or None)
        try:
            draft = parse_draft_json(gateway.chat(SYSTEM_PROMPT, prompt))
        except Exception:
            draft = {}  # fails the schema check, which triggers a retry or the fallback
        return {"draft": draft, "attempts": attempts}

    def n_guardrails(state: State) -> dict:
        policy = state["policy"]
        allowed = {c.id for c in state["criteria"]}
        if policy:
            allowed |= {c.id for c in index.chunks if c.policy_id == policy["policy_id"]} | {policy["policy_id"]}
        validated, flags = check_draft(state["draft"], state["recommendation"], allowed)
        return {"flags": flags, "draft": validated.model_dump() if validated and not flags else state["draft"]}

    def n_fallback(state: State) -> dict:
        return {"draft": _template(state).model_dump(), "fallback_used": True}

    def route(state: State) -> str:
        if not state["flags"]:
            return "done"
        return "retry" if state["attempts"] <= settings.max_draft_retries else "fallback"

    g = StateGraph(State)
    g.add_node("extract_facts", timed("extract_facts", n_extract))
    g.add_node("retrieve_policy", timed("retrieve_policy", n_retrieve))
    g.add_node("evaluate_criteria", timed("evaluate_criteria", n_evaluate))
    g.add_node("draft", timed("draft", n_draft))
    g.add_node("guardrails", timed("guardrails", n_guardrails))
    g.add_node("fallback", timed("fallback", n_fallback))
    g.set_entry_point("extract_facts")
    g.add_edge("extract_facts", "retrieve_policy")
    g.add_edge("retrieve_policy", "evaluate_criteria")
    g.add_edge("evaluate_criteria", "draft")
    g.add_edge("draft", "guardrails")
    g.add_conditional_edges("guardrails", route, {"done": END, "retry": "draft", "fallback": "fallback"})
    g.add_edge("fallback", END)
    return g.compile()


def analyze(req: AnalyzeRequest, index: PolicyIndex, gateway: LLMGateway, graph) -> AnalyzeResponse:
    final: State = graph.invoke({"request": req.model_dump(), "trace": [], "attempts": 0, "flags": [], "warnings": []})
    criteria: list[CriterionResult] = final["criteria"]
    facts = final["facts"]
    flags = list(final.get("flags", []))
    fallback = bool(final.get("fallback_used"))
    if fallback:
        flags.append("FALLBACK_USED")
    flags += final.get("warnings", [])

    seen: dict[str, Citation] = {}
    for c in criteria:
        for sec in c.citations:
            chunk = index.get_chunk(sec)
            if chunk and sec not in seen:
                seen[sec] = Citation(id=chunk.id, policyId=chunk.policy_id, policyTitle=chunk.policy_title,
                                     section=chunk.section, excerpt=chunk.text[:320])
    draft = final["draft"]
    return AnalyzeResponse(
        requestId=req.requestId,
        recommendation=final["recommendation"],
        expedite=req.urgency == "URGENT" or bool(facts.red_flags),
        summary=draft["summary"], rationale=draft["rationale"],
        evidenceScore=final["evidence_score"],
        criteria=criteria, missingInformation=final["missing"], citations=list(seen.values()),
        guardrails=GuardrailReport(passed=not fallback and not final.get("flags"), flags=flags,
                                   attempts=final["attempts"], fallbackUsed=fallback),
        model=ModelInfo(**gateway.info),
        trace=[TraceStep(**t) for t in final["trace"]],
    )
