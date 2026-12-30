"""Rule-based fact extraction from clinical notes (the deterministic default).

Each fact keeps the sentence it came from, so a reviewer can see the evidence. Negation is handled
with a short look-behind window ("denies", "no", "without" ...).
"""
from __future__ import annotations

import re

from .models import Facts

WORD_NUM = {w: str(i) for i, w in enumerate(
    "zero one two three four five six seven eight nine ten eleven twelve".split())}
SENT_SPLIT = re.compile(r"(?<=[.!?])\s+|\n+")
NEG = re.compile(r"\b(no|denies|denied|without|negative for|absence of|ruled out|not)\b", re.I)

THERAPIES = {
    "physical therapy": r"\b(physical therapy|physiotherapy)\b",
    "nsaids": r"\b(nsaids?|ibuprofen|naproxen|meloxicam|diclofenac|celecoxib)\b",
    "steroid injection": r"\b(steroid|corticosteroid|cortisone|epidural)\s+injections?\b",
    "home exercise": r"\bhome exercise( program)?\b|\bstretching\b",
    "activity modification": r"\bactivity modification\b|\bmodified activity\b",
    "acetaminophen": r"\b(acetaminophen|tylenol)\b",
    "chiropractic": r"\bchiropractic\b",
}
RED_FLAGS = {
    "cauda equina signs": r"cauda equina|saddle (anesthesia|numbness)",
    "bowel or bladder dysfunction": r"(bowel|bladder) (dysfunction|incontinence|retention)|urinary (retention|incontinence)",
    "progressive neurologic deficit": r"progressive (\w+ )?(weakness|neurologic|neurological|deficit)|foot drop|worsening (\w+ )?(weakness|numbness)",
    "suspected infection, malignancy or fracture": r"suspected (spinal )?(infection|malignancy|cancer|fracture|epidural abscess)",
}
DURATION = re.compile(r"(\d+(?:\.\d+)?)\s*(weeks?|wks?|months?|mos?)\b", re.I)


def normalize(text: str) -> str:
    return re.sub(r"\b(" + "|".join(WORD_NUM) + r")\b", lambda m: WORD_NUM[m.group(1).lower()], text, flags=re.I)


def sentences(text: str) -> list[str]:
    return [s.strip() for s in SENT_SPLIT.split(text) if s.strip()]


def _find(sents: list[str], pattern: str, allow_negated: bool = False):
    """Return (sentence, match) for the first non-negated hit."""
    rx = re.compile(pattern, re.I)
    for s in sents:
        for m in rx.finditer(s):
            window = s[max(0, m.start() - 35):m.start()]
            if not allow_negated and NEG.search(window):
                continue
            return s, m
    return None


def _to_weeks(n: float, unit: str) -> float:
    return n * 4.345 if unit.lower().startswith("mo") or unit.lower() in ("mos", "mo") else n


def extract(notes: str) -> tuple[Facts, dict[str, str]]:
    sents = sentences(normalize(notes))
    f = Facts()
    ev: dict[str, str] = {}

    hit = _find(sents, r"low back pain|lumbar radiculopathy|sciatica|lumbar (spinal )?stenosis|lumbago")
    if hit:
        f.low_back_pain, ev["low_back_pain"] = True, hit[0]

    # therapies and their duration (only sentences that mention a therapy)
    best_weeks = None
    for s in sents:
        found = [name for name, pat in THERAPIES.items() if _find([s], pat)]
        if not found:
            continue
        for name in found:
            if name not in f.therapies:
                f.therapies.append(name)
        ev.setdefault("therapies", s)
        for m in DURATION.finditer(s):
            w = _to_weeks(float(m.group(1)), m.group(2))
            if best_weeks is None or w > best_weeks:
                best_weeks, ev["therapy_weeks"] = w, s
    f.therapy_weeks = round(best_weeks, 1) if best_weeks is not None else None

    for label, pat in RED_FLAGS.items():
        hit = _find(sents, pat)
        if hit:
            f.red_flags.append(label)
            ev.setdefault("red_flags", hit[0])

    hit = _find(sents, r"(new|worsening|progressive) (\w+ )?(weakness|numbness|neurologic|neurological|deficit)|foot drop")
    if hit:
        f.new_or_worsening_neuro, ev["new_or_worsening_neuro"] = True, hit[0]

    # prior lumbar MRI
    neg = _find(sents, r"no (prior|previous) (lumbar )?(spine )?(mri|imaging)", allow_negated=True)
    timed = _find(sents, r"mri[^.]{0,40}?(\d+)\s*(months?|years?) ago|(\d+)\s*(months?|years?) ago[^.]{0,40}mri", allow_negated=True)
    mention = _find(sents, r"(prior|previous) (lumbar )?(spine )?mri", allow_negated=True)
    if neg:
        f.prior_mri_12mo, ev["prior_mri_12mo"] = False, neg[0]
    elif timed:
        m = timed[1]
        n = int(m.group(1) or m.group(3))
        unit = (m.group(2) or m.group(4)).lower()
        months = n * 12 if unit.startswith("year") else n
        f.prior_mri_12mo, ev["prior_mri_12mo"] = months <= 12, timed[0]
    elif mention:
        ev["prior_mri_12mo"] = mention[0]  # mentioned, but no date: stays unknown

    hit = _find(sents, r"kellgren[- ]lawrence\s*(?:grade\s*)?(\d)|\bKL\s*(?:grade\s*)?(\d)\b|grade\s*(\d)\s*(?:knee\s*)?(?:osteoarthritis|OA)\b")
    if hit:
        m = hit[1]
        f.kl_grade, ev["kl_grade"] = int(next(g for g in m.groups() if g and g.isdigit())), hit[0]

    hit = _find(sents, r"\bBMI\b\s*(?:of|is|:)?\s*(\d{2}(?:\.\d)?)")
    if hit:
        f.bmi, ev["bmi"] = float(hit[1].group(1)), hit[0]

    hit = _find(sents, r"difficulty (walking|climbing|with stairs|getting up|standing)|limits? (walking|daily|activities)|cannot walk|can't walk|unable to (walk|climb|stand)|interferes? with (daily|activities)|pain limits")
    if hit:
        f.functional_limitation, ev["functional_limitation"] = True, hit[0]

    neg = _find(sents, r"no (active )?(knee |systemic )?infection|infection (is )?ruled out|without (any )?infection|free of infection", allow_negated=True)
    pos = _find(sents, r"active (knee )?infection|septic arthritis|prosthetic joint infection")
    if neg:
        f.active_infection, ev["active_infection"] = False, neg[0]
    elif pos:
        f.active_infection, ev["active_infection"] = True, pos[0]

    hit = _find(sents, r"epworth[^0-9]{0,40}(\d{1,2})")
    if hit:
        f.epworth, ev["epworth"] = int(hit[1].group(1)), hit[0]

    for label, pat in {
        "loud snoring": r"\bsnoring\b",
        "witnessed apneas": r"(witnessed|observed) apneas?",
        "daytime sleepiness": r"daytime (sleepiness|somnolence)|hypersomnolence",
    }.items():
        hit = _find(sents, pat)
        if hit:
            f.sleep_symptoms.append(label)
            ev.setdefault("sleep_symptoms", hit[0])

    for label in ["hypertension", "atrial fibrillation", "heart failure", "stroke", "coronary artery disease"]:
        hit = _find(sents, rf"\b{label}\b")
        if hit:
            f.comorbidities.append(label)
            ev.setdefault("comorbidities", hit[0])

    for label, pat in {
        "COPD": r"\bCOPD\b",
        "heart failure": r"\bheart failure\b",
        "neuromuscular disease": r"\bneuromuscular\b|\bALS\b|muscular dystrophy",
        "respiratory failure": r"respiratory failure|home oxygen",
    }.items():
        hit = _find(sents, pat)
        if hit:
            f.cardiopulm_neuromuscular.append(label)
            ev.setdefault("cardiopulm_neuromuscular", hit[0])

    hit = _find(sents, r"(inconclusive|failed|technically inadequate)\s+(home sleep (apnea )?test|HSAT)|HSAT (was )?(inconclusive|failed)|home sleep (apnea )?test (was )?(inconclusive|failed)", allow_negated=True)
    if hit:
        f.hsat_inconclusive, ev["hsat_inconclusive"] = True, hit[0]

    return f, ev
