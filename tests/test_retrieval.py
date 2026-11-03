def test_hybrid_finds_gold_page_in_top3(atlas, questions):
    ok = 0
    answerable = [q for q in questions if q["kind"] == "answerable"]
    for q in answerable:
        r = atlas.retriever.search(q["question"], ["demo", "restricted"], None, "hybrid")
        top3 = [(p["doc_id"], p["page"]) for p in r.pages[:3]]
        ok += (q["doc_id"], q["answer_page"]) in top3
    assert ok / len(answerable) >= 0.95


def test_modes_all_work_and_are_deterministic(atlas):
    for mode in ("dense", "lexical", "hybrid"):
        a = atlas.retriever.search("total amount due", ["demo"], None, mode)
        b = atlas.retriever.search("total amount due", ["demo"], None, mode)
        assert [p["fused_score"] for p in a.pages] == [p["fused_score"] for p in b.pages]
        assert a.pages


def test_pages_are_unique_and_bounded(atlas):
    r = atlas.retriever.search("invoice total", ["demo", "restricted"])
    keys = [(p["doc_id"], p["page"]) for p in r.pages]
    assert len(keys) == len(set(keys))
    assert len(r.evidence) <= atlas.cfg.retrieval.max_evidence


def test_fusion_records_contributions(atlas):
    r = atlas.retriever.search("who signed the letter", ["demo"], None, "hybrid")
    top = r.pages[0]
    expected = sum(b["rrf"] for b in top["branches"].values())
    assert abs(expected - top["fused_score"]) < 1e-5


def test_doc_filter(atlas):
    doc = atlas.store.list_documents(["demo"])[0]["doc_id"]
    r = atlas.retriever.search("total", ["demo"], doc, "hybrid")
    assert {p["doc_id"] for p in r.pages} == {doc}


def test_unknown_mode_rejected(atlas):
    import pytest
    with pytest.raises(ValueError):
        atlas.retriever.search("x", ["demo"], None, "visual")
