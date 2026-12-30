from app.facts import extract


def test_therapy_duration_and_types():
    f, ev = extract("Treated with physical therapy for 8 weeks and naproxen with partial relief only.")
    assert f.therapy_weeks == 8 and set(f.therapies) == {"physical therapy", "nsaids"}


def test_months_convert_to_weeks_and_words_to_numbers():
    f, _ = extract("Completed four months of physical therapy and NSAIDs.")
    assert 17 <= f.therapy_weeks <= 18


def test_pain_duration_is_not_therapy_duration():
    f, _ = extract("Back pain for 10 weeks. Tried ibuprofen.")
    assert f.therapy_weeks is None and f.therapies == ["nsaids"]


def test_negated_red_flag_is_ignored():
    f, _ = extract("Denies bowel or bladder dysfunction. No saddle anesthesia.")
    assert f.red_flags == []


def test_red_flags_found():
    f, _ = extract("Saddle anesthesia and urinary retention. Progressive left foot drop.")
    assert "cauda equina signs" in f.red_flags and "progressive neurologic deficit" in f.red_flags


def test_prior_mri_variants():
    assert extract("No prior lumbar MRI.")[0].prior_mri_12mo is False
    assert extract("Had a lumbar MRI 3 months ago.")[0].prior_mri_12mo is True
    assert extract("Prior MRI 3 years ago showed mild disc bulge.")[0].prior_mri_12mo is False
    assert extract("Prior MRI showed mild disc bulge.")[0].prior_mri_12mo is None


def test_knee_and_sleep_facts():
    f, _ = extract("Kellgren-Lawrence grade 4 changes. BMI 31. No active infection. Epworth Sleepiness Scale score 13.")
    assert (f.kl_grade, f.bmi, f.active_infection, f.epworth) == (4, 31.0, False, 13)


def test_negated_comorbidity_not_counted():
    f, _ = extract("No lung or neuromuscular disease.")
    assert f.cardiopulm_neuromuscular == []
