import json
from pathlib import Path

import pytest

SAMPLES = json.loads((Path(__file__).resolve().parents[2] / "data" / "samples" / "sample_requests.json").read_text())


@pytest.mark.parametrize("sample", SAMPLES, ids=[s["key"] for s in SAMPLES])
def test_sample_outcome(run, sample):
    result, _ = run(sample["key"])
    assert result.recommendation == sample["expected"]
    assert result.guardrails.passed and not result.guardrails.fallbackUsed
    assert result.summary and result.rationale


def test_red_flag_request_is_expedited(run):
    result, _ = run("lsm-redflag")
    assert result.expedite is True


def test_info_needed_lists_missing_items(run):
    result, _ = run("lsm-info")
    assert result.recommendation == "INFO_NEEDED"
    assert any("conservative therapy" in m for m in result.missingInformation)


def test_unknown_cpt_has_no_criteria_and_goes_to_review(run):
    result, _ = run("unknown-cpt")
    assert result.criteria == [] and result.citations == []
    assert result.recommendation == "NEEDS_CLINICAL_REVIEW"


def test_every_citation_exists_and_trace_is_complete(run, index):
    result, _ = run("tka-approve")
    assert {c.id for c in result.citations} == {s for cr in result.criteria for s in cr.citations}
    assert [t.node for t in result.trace] == ["extract_facts", "retrieve_policy", "evaluate_criteria", "draft", "guardrails"]


def test_never_recommends_denial(run, samples):
    for key in samples:
        result, _ = run(key)
        assert result.recommendation in {"APPROVE_RECOMMENDED", "NEEDS_CLINICAL_REVIEW", "INFO_NEEDED"}
        assert "deni" not in (result.summary + result.rationale).lower()


def test_evidence_is_scrubbed_of_pii(run):
    result, _ = run("lsm-approve")
    text = " ".join(c.evidence or "" for c in result.criteria)
    assert "03/14/1971" not in text and "919-555-0142" not in text
