from app.guardrails import check_draft

ALLOWED = {"LSM-3", "LSM-C2", "LSM-001"}
OK = {"recommendation": "INFO_NEEDED", "summary": "Some criteria cannot be assessed from the notes.",
      "rationale": "LSM-C2 unknown: duration missing (policy LSM-3)."}


def flags(draft, rec="INFO_NEEDED"):
    return check_draft(draft, rec, ALLOWED)[1]


def test_good_draft_passes():
    assert flags(OK) == []


def test_schema_invalid():
    assert flags({"recommendation": "MAYBE", "summary": "x", "rationale": "y"}) == ["SCHEMA_INVALID"]


def test_mismatch():
    assert "RECOMMENDATION_MISMATCH" in flags(OK, rec="APPROVE_RECOMMENDED")


def test_denial_language():
    bad = {**OK, "summary": "This request is denied because therapy was too short."}
    assert "DENIAL_LANGUAGE" in flags(bad)


def test_unknown_reference():
    bad = {**OK, "rationale": "Per policy section LSM-9 this fails."}
    assert "UNKNOWN_REFERENCE" in flags(bad)


def test_pii_in_output():
    for leak in ("Call 919-555-0142 today.", "Member MBR-100234 qualifies.", "Born 03/14/1971 per chart."):
        bad = {**OK, "summary": f"Some criteria cannot be assessed. {leak}"}
        assert "PII_DETECTED" in flags(bad), leak
