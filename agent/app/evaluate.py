"""Deterministic policy rules. The rules decide the recommendation; the LLM only writes the explanation."""
from __future__ import annotations

from dataclasses import dataclass

from .models import CriterionResult, Facts, Recommendation
from .pii import scrub


@dataclass
class Outcome:
    status: str  # MET | NOT_MET | UNKNOWN
    reason: str
    evidence_key: str | None = None
    missing: str | None = None


def _lsm_c1(f: Facts, icd10: list[str]) -> Outcome:
    if any(c.upper().startswith(("M54", "M51", "M48.0")) for c in icd10) or f.low_back_pain:
        return Outcome("MET", "Qualifying diagnosis code or documented back pain symptoms.", "low_back_pain")
    return Outcome("UNKNOWN", "No qualifying diagnosis or symptom found.", None,
                   "A qualifying diagnosis (low back pain, radiculopathy or stenosis)")


def _lsm_c2(f: Facts, icd10: list[str]) -> Outcome:
    if f.red_flags:
        return Outcome("MET", "Red flag documented (" + ", ".join(f.red_flags) + "), so the therapy requirement is waived.", "red_flags")
    if f.therapy_weeks is not None and f.therapies:
        if f.therapy_weeks >= 6:
            return Outcome("MET", f"About {f.therapy_weeks:g} weeks of conservative therapy ({', '.join(f.therapies)}).", "therapy_weeks")
        return Outcome("NOT_MET", f"Only about {f.therapy_weeks:g} weeks of conservative therapy documented; 6 weeks required.", "therapy_weeks")
    if f.therapies:
        return Outcome("UNKNOWN", f"Therapy is mentioned ({', '.join(f.therapies)}) but the duration is not documented.", "therapies",
                       "Duration of conservative therapy (at least 6 weeks) or a documented red flag")
    return Outcome("UNKNOWN", "No conservative therapy documented.", None,
                   "Type and duration of conservative therapy (at least 6 weeks) or a documented red flag")


def _lsm_c3(f: Facts, icd10: list[str]) -> Outcome:
    if f.prior_mri_12mo is False:
        return Outcome("MET", "No lumbar MRI in the last 12 months.", "prior_mri_12mo")
    if f.prior_mri_12mo is True and f.new_or_worsening_neuro:
        return Outcome("MET", "Prior MRI within 12 months, but new or worsening neurologic symptoms are documented.", "new_or_worsening_neuro")
    if f.prior_mri_12mo is True:
        return Outcome("NOT_MET", "A lumbar MRI was done within the last 12 months with no new neurologic symptoms.", "prior_mri_12mo")
    return Outcome("UNKNOWN", "Prior imaging history is not documented.", "prior_mri_12mo",
                   "Whether the member had a lumbar MRI in the last 12 months (and its date)")


def _tka_c1(f: Facts, icd10: list[str]) -> Outcome:
    if f.kl_grade is None:
        return Outcome("UNKNOWN", "No Kellgren-Lawrence grade documented.", None, "Imaging report with Kellgren-Lawrence grade")
    if f.kl_grade >= 3:
        return Outcome("MET", f"Kellgren-Lawrence grade {f.kl_grade} documented.", "kl_grade")
    return Outcome("NOT_MET", f"Kellgren-Lawrence grade {f.kl_grade}; grade 3 or 4 required.", "kl_grade")


def _tka_c2(f: Facts, icd10: list[str]) -> Outcome:
    has_pt = "physical therapy" in f.therapies
    has_med = "nsaids" in f.therapies or "steroid injection" in f.therapies
    if f.therapy_weeks is None:
        return Outcome("UNKNOWN", "Duration of conservative treatment is not documented.", "therapies",
                       "Duration (at least 12 weeks) of physical therapy plus NSAIDs or an injection")
    if f.therapy_weeks < 12:
        return Outcome("NOT_MET", f"Only about {f.therapy_weeks:g} weeks of conservative treatment documented; 12 weeks required.", "therapy_weeks")
    if has_pt and has_med:
        return Outcome("MET", f"About {f.therapy_weeks:g} weeks including physical therapy and medication or injection.", "therapy_weeks")
    return Outcome("UNKNOWN", "Duration is sufficient, but physical therapy plus NSAIDs or an injection is not fully documented.", "therapy_weeks",
                   "Documentation of physical therapy and of NSAIDs or an injection")


def _tka_c3(f: Facts, icd10: list[str]) -> Outcome:
    if f.functional_limitation:
        return Outcome("MET", "Functional limitation of daily activities documented.", "functional_limitation")
    return Outcome("UNKNOWN", "No functional limitation documented.", None, "How knee pain limits daily activities")


def _tka_c4(f: Facts, icd10: list[str]) -> Outcome:
    if f.bmi is None:
        return Outcome("UNKNOWN", "BMI not documented.", None, "Body mass index")
    if f.bmi < 40:
        return Outcome("MET", f"BMI {f.bmi:g} is below 40.", "bmi")
    return Outcome("NOT_MET", f"BMI {f.bmi:g} is 40 or higher; refer to a clinical reviewer.", "bmi")


def _tka_c5(f: Facts, icd10: list[str]) -> Outcome:
    if f.active_infection is False:
        return Outcome("MET", "No active infection documented.", "active_infection")
    if f.active_infection is True:
        return Outcome("NOT_MET", "Active infection documented.", "active_infection")
    return Outcome("UNKNOWN", "Infection status not documented.", None, "Statement that no active infection is present")


def _slp_c1(f: Facts, icd10: list[str]) -> Outcome:
    if f.sleep_symptoms:
        return Outcome("MET", "Symptoms documented: " + ", ".join(f.sleep_symptoms) + ".", "sleep_symptoms")
    return Outcome("UNKNOWN", "No sleep apnea symptoms documented.", None, "Snoring, witnessed apneas or daytime sleepiness")


def _slp_c2(f: Facts, icd10: list[str]) -> Outcome:
    if f.epworth is not None and f.epworth >= 10:
        return Outcome("MET", f"Epworth score {f.epworth} (10 or higher).", "epworth")
    if f.comorbidities:
        return Outcome("MET", "Related condition documented: " + ", ".join(f.comorbidities) + ".", "comorbidities")
    if f.epworth is not None:
        return Outcome("NOT_MET", f"Epworth score {f.epworth} is below 10 and no related condition is documented.", "epworth")
    return Outcome("UNKNOWN", "No Epworth score or related condition documented.", None, "Epworth Sleepiness Scale score or related conditions")


def _slp_c3(f: Facts, icd10: list[str]) -> Outcome:
    if f.cardiopulm_neuromuscular:
        return Outcome("MET", "Attended study justified by " + ", ".join(f.cardiopulm_neuromuscular) + ".", "cardiopulm_neuromuscular")
    if f.hsat_inconclusive:
        return Outcome("MET", "A previous home sleep apnea test was inconclusive.", "hsat_inconclusive")
    return Outcome("NOT_MET", "A home sleep apnea test is the preferred first test; no reason for an attended study is documented.", None)


RULES = {
    "LSM-C1": _lsm_c1, "LSM-C2": _lsm_c2, "LSM-C3": _lsm_c3,
    "TKA-C1": _tka_c1, "TKA-C2": _tka_c2, "TKA-C3": _tka_c3, "TKA-C4": _tka_c4, "TKA-C5": _tka_c5,
    "SLP-C1": _slp_c1, "SLP-C2": _slp_c2, "SLP-C3": _slp_c3,
}


def evaluate(criteria_defs: list[dict], facts: Facts, evidence: dict[str, str], icd10: list[str]):
    """Returns (criteria results, missing info list, recommendation, evidence score)."""
    results: list[CriterionResult] = []
    missing: list[str] = []
    for c in criteria_defs:
        out = RULES[c["id"]](facts, icd10)
        ev = evidence.get(out.evidence_key) if out.evidence_key else None
        results.append(CriterionResult(
            id=c["id"], text=c["text"], status=out.status,  # type: ignore[arg-type]
            evidence=scrub(ev)[:300] if ev else None, reason=out.reason, citations=list(c["sections"]),
        ))
        if out.status == "UNKNOWN" and out.missing:
            missing.append(out.missing)
    rec = recommend(results)
    met = sum(1 for r in results if r.status == "MET")
    score = round(met / len(results), 2) if results else 0.0
    return results, missing, rec, score


def recommend(results: list[CriterionResult]) -> Recommendation:
    if not results:
        return "NEEDS_CLINICAL_REVIEW"
    if any(r.status == "NOT_MET" for r in results):
        return "NEEDS_CLINICAL_REVIEW"
    if any(r.status == "UNKNOWN" for r in results):
        return "INFO_NEEDED"
    return "APPROVE_RECOMMENDED"
