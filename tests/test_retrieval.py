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


def test_document_filter_does_not_change_scores(atlas, questions):
    """A filter narrows candidates only. BM25 statistics stay those of the authorized set."""
    for q in [q for q in questions if q["kind"] == "answerable"][:25]:
        free = atlas.retriever.search(q["question"], ["demo", "restricted"], None, "lexical")
        scoped = atlas.retriever.search(q["question"], ["demo", "restricted"], q["doc_id"], "lexical")
        free_scores = {(p["doc_id"], p["page"]): p["branches"]["lexical"]["score"] for p in free.pages
                       if "lexical" in p["branches"]}
        for p in scoped.pages:
            key = (p["doc_id"], p["page"])
            if key in free_scores:
                assert p["branches"]["lexical"]["score"] == free_scores[key], q["qid"]


def test_merge_results_interleaves_pages_and_keeps_both_companies():
    from atlas.retrieve import RetrievalResult, merge_results

    def part(doc, n):
        pages = [{"doc_id": doc, "page": i, "rank": i, "fused_score": 1.0 / i} for i in range(1, n + 1)]
        ev = [{"chunk_id": f"{doc}-{i}", "doc_id": doc, "page": i, "page_rank": i, "role": "child"} for i in range(1, n + 1)]
        ev.append({"chunk_id": f"{doc}-p", "doc_id": doc, "page": 1, "page_rank": 1, "role": "parent"})
        return RetrievalResult(pages=pages, evidence=ev, timings_ms={"dense": 1.0}, mode="hybrid")
    merged = merge_results([part("a", 3), part("b", 2)])
    assert [(p["doc_id"], p["page"]) for p in merged.pages] == [("a", 1), ("b", 1), ("a", 2), ("b", 2), ("a", 3)]
    assert [p["rank"] for p in merged.pages] == [1, 2, 3, 4, 5]
    order = [(e["doc_id"], e["page"], e["role"]) for e in merged.evidence]
    assert order[:4] == [("a", 1, "child"), ("a", 1, "parent"), ("b", 1, "child"), ("b", 1, "parent")]
    assert {e["doc_id"] for e in merged.evidence[:4]} == {"a", "b"}
    assert merged.timings_ms == {"dense": 2.0}