"""Fact extraction: rules by default, optional LLM extraction with strict validation."""
from __future__ import annotations

from . import facts as rules
from .draft import parse_draft_json
from .llm import LLMGateway
from .models import Facts

EXTRACT_SYSTEM = (
    "You extract structured facts from clinical notes for a prior authorization pre-screen. "
    "Reply with JSON only. Use null (or an empty list, or false) when the notes do not state a fact. "
    "Never guess or infer. Keys: low_back_pain (bool), therapy_weeks (number of weeks of conservative "
    "treatment), therapies (list from: physical therapy, nsaids, steroid injection, home exercise, "
    "activity modification, acetaminophen, chiropractic), red_flags (list), prior_mri_12mo (bool or null), "
    "new_or_worsening_neuro (bool), kl_grade (0-4 or null), bmi (number or null), functional_limitation (bool), "
    "active_infection (bool or null), epworth (0-24 or null), sleep_symptoms (list), comorbidities (list), "
    "cardiopulm_neuromuscular (list), hsat_inconclusive (bool), and evidence: an object mapping a fact name to "
    "the EXACT sentence copied from the notes that supports it."
)


def _squash(s: str) -> str:
    return " ".join(s.split())


def llm_extract(gateway: LLMGateway, notes: str) -> tuple[Facts, dict[str, str]]:
    data = parse_draft_json(gateway.chat(EXTRACT_SYSTEM, notes))
    evidence_raw = data.pop("evidence", {}) or {}
    facts = Facts.model_validate(data)  # raises on wrong types or out-of-range values
    squashed = _squash(notes)
    # keep only evidence that really appears in the notes (drops invented quotes)
    evidence = {k: v for k, v in evidence_raw.items() if isinstance(v, str) and _squash(v) and _squash(v) in squashed}
    return facts, evidence


def extract_facts(gateway: LLMGateway, mode: str, notes: str) -> tuple[Facts, dict[str, str], list[str]]:
    warnings: list[str] = []
    if mode == "llm" and not gateway.is_mock:
        try:
            facts, evidence = llm_extract(gateway, notes)
            return facts, evidence, warnings
        except Exception:
            warnings.append("EXTRACTION_FELL_BACK_TO_RULES")
    facts, evidence = rules.extract(notes)
    return facts, evidence, warnings
