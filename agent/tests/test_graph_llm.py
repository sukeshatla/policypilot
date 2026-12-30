import json

from app.extract import llm_extract
from app.llm import LLMGateway

from .conftest import Scripted

GOOD = json.dumps({
    "recommendation": "APPROVE_RECOMMENDED",
    "summary": "All three policy criteria are met by the documentation provided.",
    "rationale": "LSM-C1 met (LSM-2). LSM-C2 met with about 8 weeks of therapy (LSM-3). LSM-C3 met (LSM-5).",
})
DENIED = json.dumps({"recommendation": "APPROVE_RECOMMENDED", "summary": "This request is denied outright.",
                     "rationale": "Therapy was too short according to LSM-3, so it is denied."})


def test_real_model_draft_is_used_when_valid(run):
    result, provider = run("lsm-approve", replies=[GOOD])
    assert result.summary.startswith("All three policy criteria") and result.guardrails.attempts == 1
    assert result.model.provider == "fake" and len(provider.calls) == 1


def test_code_fenced_json_is_accepted(run):
    result, _ = run("lsm-approve", replies=["Here you go:\n```json\n" + GOOD + "\n```"])
    assert result.guardrails.passed and result.guardrails.attempts == 1


def test_bad_draft_is_retried_with_feedback(run):
    result, provider = run("lsm-approve", replies=[DENIED, GOOD])
    assert result.guardrails.attempts == 2 and result.guardrails.passed and not result.guardrails.fallbackUsed
    assert "DENIAL_LANGUAGE" in provider.calls[1]


def test_persistently_bad_draft_falls_back_to_template(run):
    result, _ = run("lsm-approve", replies=[DENIED])
    assert result.guardrails.fallbackUsed and not result.guardrails.passed
    assert "FALLBACK_USED" in result.guardrails.flags and "DENIAL_LANGUAGE" in result.guardrails.flags
    assert "denied" not in result.summary.lower() and result.recommendation == "APPROVE_RECOMMENDED"


def test_model_cannot_change_the_recommendation(run):
    wrong = json.dumps({"recommendation": "NEEDS_CLINICAL_REVIEW", "summary": "Needs more review by a clinician.",
                        "rationale": "Reviewer should look at LSM-C2 (LSM-3) again."})
    result, _ = run("lsm-approve", replies=[wrong])
    assert result.guardrails.fallbackUsed and "RECOMMENDATION_MISMATCH" in result.guardrails.flags
    assert result.recommendation == "APPROVE_RECOMMENDED"


def test_provider_outage_falls_back(run):
    result, _ = run("lsm-approve", replies=[RuntimeError("503")])
    assert result.guardrails.fallbackUsed and result.recommendation == "APPROVE_RECOMMENDED"


def test_zero_retries_goes_straight_to_fallback(run):
    result, provider = run("lsm-approve", replies=[DENIED], retries=0)
    assert result.guardrails.attempts == 1 and result.guardrails.fallbackUsed and len(provider.calls) == 1


def test_llm_extraction_drops_invented_evidence():
    notes = "Low back pain. Physical therapy for 8 weeks."
    reply = json.dumps({"low_back_pain": True, "therapy_weeks": 8, "therapies": ["physical therapy"],
                        "evidence": {"therapy_weeks": "Physical therapy for 8 weeks.",
                                     "low_back_pain": "Patient reports severe pain for years."}})
    facts, evidence = llm_extract(LLMGateway(Scripted([reply]), max_attempts=1, backoff_s=0), notes)
    assert facts.therapy_weeks == 8 and list(evidence) == ["therapy_weeks"]


def test_llm_extraction_failure_falls_back_to_rules(run):
    result, _ = run("lsm-approve", replies=["not json at all"], extraction="llm")
    assert "EXTRACTION_FELL_BACK_TO_RULES" in result.guardrails.flags
    assert result.criteria[1].status == "MET"  # rules still extracted 8 weeks of therapy
