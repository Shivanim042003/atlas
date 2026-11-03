from conftest import fresh_atlas


def test_no_restricted_leakage_for_demo_scope(atlas, questions):
    restricted = {d["doc_id"] for d in atlas.store.list_documents(["restricted"])}
    assert restricted
    for q in questions:
        r = atlas.query(q["question"], ["demo"], use_cache=False)
        docs = {e["doc_id"] for e in r["evidence"]} | {p["doc_id"] for p in r["pages"]} | {c["doc_id"] for c in r["citations"]}
        assert not docs & restricted, q["qid"]


def test_restricted_questions_abstain_for_demo_scope(atlas, questions):
    for q in questions:
        if q["access_group"] == "restricted":
            r = atlas.query(q["question"], ["demo"], use_cache=False)
            assert r["abstained"], q["qid"]
            assert r["answer"] is None


def test_restricted_questions_answerable_with_privilege(atlas, questions):
    restricted_q = [q for q in questions if q["access_group"] == "restricted" and q["kind"] == "answerable"]
    assert restricted_q
    hits = sum(not atlas.query(q["question"], ["demo", "restricted"], use_cache=False)["abstained"] for q in restricted_q)
    assert hits == len(restricted_q)


def test_ranking_identical_with_and_without_restricted_documents(atlas, questions, tmp_path, corpus_dir):
    """Scores for an authorized caller must not depend on documents they cannot see."""
    demo_only = fresh_atlas(tmp_path, corpus_dir, only_group="demo")
    for q in questions:
        a = atlas.retriever.search(q["question"], ["demo"], None, "hybrid")
        b = demo_only.retriever.search(q["question"], ["demo"], None, "hybrid")
        assert [(p["doc_id"], p["page"], p["fused_score"]) for p in a.pages] == \
               [(p["doc_id"], p["page"], p["fused_score"]) for p in b.pages], q["qid"]
        assert [e["chunk_id"] for e in a.evidence] == [e["chunk_id"] for e in b.evidence]


def test_cache_is_scoped_by_caller(mutable_atlas, questions):
    q = next(q for q in questions if q["access_group"] == "restricted" and q["kind"] == "answerable")
    privileged = mutable_atlas.query(q["question"], ["demo", "restricted"])
    assert not privileged["abstained"]
    unprivileged = mutable_atlas.query(q["question"], ["demo"])
    assert unprivileged["abstained"] and not unprivileged["cache_hit"]
