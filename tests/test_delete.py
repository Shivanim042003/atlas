def test_deletion_clears_everything(mutable_atlas, questions):
    q = next(q for q in questions if q["kind"] == "answerable" and q["access_group"] == "demo")
    doc = q["doc_id"]
    before = mutable_atlas.query(q["question"], ["demo", "restricted"])
    assert not before["abstained"]
    assert mutable_atlas.store.residuals(doc)["cache_entries"] >= 1
    counts = mutable_atlas.delete_document(doc)
    assert counts["chunks"] > 0 and counts["residuals"] == {k: 0 for k in counts["residuals"]}
    after = mutable_atlas.query(q["question"], ["demo", "restricted"])
    assert not after["cache_hit"]
    assert all(e["doc_id"] != doc for e in after["evidence"])
    assert after["answer"] != before["answer"] or after["abstained"] or after["citations"][0]["doc_id"] != doc


def test_cache_hit_then_corpus_version_changes(mutable_atlas, questions):
    q = questions[0]
    first = mutable_atlas.query(q["question"], ["demo", "restricted"])
    second = mutable_atlas.query(q["question"], ["demo", "restricted"])
    assert not first["cache_hit"] and second["cache_hit"]
    other = next(d["doc_id"] for d in mutable_atlas.store.list_documents(["demo"]) if d["doc_id"] != q["doc_id"])
    mutable_atlas.delete_document(other)
    third = mutable_atlas.query(q["question"], ["demo", "restricted"])
    assert not third["cache_hit"]
