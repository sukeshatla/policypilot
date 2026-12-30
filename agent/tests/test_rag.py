def test_loads_all_policies(index):
    assert set(index.policies) == {"LSM-001", "TKA-001", "SLP-001"}
    assert len(index.chunks) == 16


def test_policy_lookup_by_cpt(index):
    assert index.policy_for_cpt("72148")["policy_id"] == "LSM-001"
    assert index.policy_for_cpt("27447")["policy_id"] == "TKA-001"
    assert index.policy_for_cpt("99999") is None


def test_semantic_ranking_finds_relevant_section(index):
    hits = index.search("six weeks of physical therapy and NSAIDs before imaging", cpt="72148", top_k=3)
    assert hits[0][0].id == "LSM-3"


def test_cpt_filter_keeps_results_inside_policy(index):
    hits = index.search("body mass index", cpt="27447", top_k=8)
    assert {c.policy_id for c, _ in hits} == {"TKA-001"}
    assert hits[0][0].id == "TKA-5"


def test_unfiltered_search_can_cross_policies(index):
    hits = index.search("Epworth sleepiness snoring apnea", top_k=2)
    assert hits[0][0].policy_id == "SLP-001"


def test_every_criterion_cites_an_existing_section(index):
    for pid in index.policies:
        for c in index.criteria_for(pid):
            for sec in c["sections"]:
                assert index.get_chunk(sec) is not None, sec
