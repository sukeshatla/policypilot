"""Checks every draft must pass before a reviewer sees it."""
from __future__ import annotations

import re

from pydantic import ValidationError

from .models import Draft
from .pii import find_pii

DENIAL = re.compile(r"\b(deny|denies|denied|denial|reject|rejected|rejection|decline[ds]?)\b", re.I)
REF = re.compile(r"\b[A-Z]{2,4}-(?:C)?\d+\b")


def check_draft(raw: dict | Draft, expected_rec: str, allowed_refs: set[str]) -> tuple[Draft | None, list[str]]:
    """Returns (validated draft or None, list of failed checks). An empty list means it passed."""
    flags: list[str] = []
    try:
        draft = raw if isinstance(raw, Draft) else Draft.model_validate(raw)
    except ValidationError:
        return None, ["SCHEMA_INVALID"]

    text = f"{draft.summary}\n{draft.rationale}"
    if draft.recommendation != expected_rec:
        flags.append("RECOMMENDATION_MISMATCH")
    if DENIAL.search(text):
        flags.append("DENIAL_LANGUAGE")
    if any(ref not in allowed_refs for ref in REF.findall(text)):
        flags.append("UNKNOWN_REFERENCE")
    if find_pii(text):
        flags.append("PII_DETECTED")
    return draft, flags
