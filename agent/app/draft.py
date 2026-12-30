"""Draft the explanation: a template for the mock provider, a JSON-constrained prompt for real models."""
from __future__ import annotations

import json
import re

from .models import CriterionResult, Draft, Recommendation

SYSTEM_PROMPT = (
    "You help a health plan's clinical reviewers. You draft a short explanation of a prior authorization "
    "pre-screen. Rules: (1) Use ONLY the facts and criteria results provided. (2) Do not change the "
    "recommendation you are given. (3) Never state that a request is denied or rejected; you only support "
    "a human reviewer. (4) Cite policy sections and criterion ids exactly as given, for example LSM-3 or LSM-C2. "
    "(5) Do not repeat any personal identifiers. Reply with JSON only: "
    '{"recommendation": "...", "summary": "...", "rationale": "..."}.'
)

LEAD = {
    "APPROVE_RECOMMENDED": "Documentation supports every policy criterion. Recommend approval after clinician sign-off.",
    "NEEDS_CLINICAL_REVIEW": "At least one criterion is not met on the documentation provided. Route to a clinical reviewer for individual consideration.",
    "INFO_NEEDED": "Some criteria cannot be assessed from the notes. Request the missing documentation before review.",
}


def template_draft(rec: Recommendation, service: str, cpt: str, criteria: list[CriterionResult],
                   missing: list[str], policy_title: str | None) -> Draft:
    if not criteria:
        summary = (f"No automated policy is configured for CPT {cpt}. "
                   "This request needs manual clinical review.")
        rationale = "No policy criteria were available to assess this service, so no automated pre-screen was performed."
        return Draft(recommendation=rec, summary=summary, rationale=rationale)
    met = sum(1 for c in criteria if c.status == "MET")
    summary = f"{service or 'Requested service'} (CPT {cpt}): {met} of {len(criteria)} policy criteria met. {LEAD[rec]}"
    lines = []
    for c in criteria:
        refs = ", ".join(c.citations)
        lines.append(f"- {c.id} {c.status.replace('_', ' ')}: {c.reason} (policy {refs})")
    if missing:
        lines.append("Missing information: " + "; ".join(missing) + ".")
    return Draft(recommendation=rec, summary=summary[:1200], rationale="\n".join(lines)[:4000])


def build_user_prompt(rec: Recommendation, service: str, cpt: str, criteria: list[CriterionResult],
                      missing: list[str], feedback: list[str] | None) -> str:
    payload = {
        "recommendation": rec, "service": service, "cpt": cpt, "missingInformation": missing,
        "criteria": [c.model_dump(include={"id", "text", "status", "reason", "evidence", "citations"}) for c in criteria],
    }
    text = "Draft the explanation for this pre-screen result.\n" + json.dumps(payload, indent=2)
    if feedback:
        text += "\n\nYour previous draft failed these checks, fix them: " + ", ".join(feedback)
    return text


def parse_draft_json(raw: str) -> dict:
    """Models often wrap JSON in code fences or add a sentence first; take the outermost object."""
    cleaned = re.sub(r"```(?:json)?", "", raw)
    start, end = cleaned.find("{"), cleaned.rfind("}")
    if start < 0 or end <= start:
        raise ValueError("no JSON object in model output")
    return json.loads(cleaned[start:end + 1])
