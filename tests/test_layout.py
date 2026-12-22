import json

from atlas.layout import classify, segment_elements
from atlas.service import Atlas

from conftest import make_cfg


def L(text, y, h=0.02, first=0):
    n = len(text.split())
    return {"text": text, "x0": 0.1, "x1": 0.9, "y0": y, "y1": y + h, "first_word": first, "last_word": first + n - 1}


def lines_of(*rows):
    out, w = [], 0
    for text, y, h in rows:
        out.append(L(text, y, h, w)); w += len(text.split())
    return out


def test_classify():
    assert classify(L("Employee: Maria Lopez", 0.1)) == "field"
    assert classify(L("Page 2 of 3", 0.9)) == "footer"
    assert classify(L("Laptop stand 45.00", 0.3)) == "table_row"
    assert classify(L("Quarterly planning notes", 0.2)) == "other"


def test_segmentation_types_and_ranges():
    ls = lines_of(("Invoice Summary", 0.05, 0.04), ("Customer: Acme Corp", 0.12, 0.02),
                  ("Item Amount", 0.2, 0.02), ("Laptop stand 45.00", 0.24, 0.02), ("Cable 9.50", 0.28, 0.02),
                  ("Page 1 of 1", 0.95, 0.02))
    specs = segment_elements(ls)
    kinds = [s["element_type"] for s in specs]
    assert kinds == ["heading", "field", "table_row", "table_row"]
    assert specs[2]["text"] == "Item Amount Laptop stand 45.00"      # header carried into the row chunk
    assert all(s["first_word"] <= s["last_word"] for s in specs)
    assert not any("Page 1" in (s["text"] or "") for s in specs)       # footer dropped
    assert specs == sorted(specs, key=lambda s: s["first_word"])
    for s in specs:
        x0, y0, x1, y1 = s["bbox"]
        assert 0 <= x0 < x1 <= 1 and 0 <= y0 < y1 <= 1


def test_paragraph_breaks_on_height_and_windows_long():
    body = " ".join(f"word{i}" for i in range(10))
    ls = lines_of((body, 0.2, 0.02), (body, 0.23, 0.02), ("A much larger heading style line here today", 0.4, 0.05))
    kinds = [s["element_type"] for s in segment_elements(ls)]
    assert kinds == ["paragraph", "heading"]
    long = lines_of(*[(" ".join(f"w{i}x{j}" for j in range(10)), 0.1 + i * 0.03, 0.02) for i in range(12)])
    specs = segment_elements(long, max_words=40)
    assert len(specs) >= 3 and all(s["last_word"] - s["first_word"] < 40 for s in specs)


def layout_atlas(tmp_path, corpus_dir, **retrieval):
    cfg = make_cfg(tmp_path)
    cfg.paths.corpus_dir = str(corpus_dir)
    cfg.ingest.chunking = "layout"
    for k, v in retrieval.items():
        setattr(cfg.retrieval, k, v)
    a = Atlas(cfg)
    a.ingest_corpus()
    return a


def test_layout_ingest_element_types_and_job_key(tmp_path, corpus_dir):
    a = layout_atlas(tmp_path, corpus_dir)
    rows = a.store.ready_chunks()
    types = {r["element_type"] for r in rows}
    assert "text_window" not in types and types & {"field", "table_row", "paragraph", "heading"}
    assert all(0 <= r["x0"] < r["x1"] <= 1 and 0 <= r["y0"] < r["y1"] <= 1 for r in rows)
    # switching chunking changes the job key, so documents re-ingest
    a.cfg.ingest.chunking = "fixed"
    again = a.ingest_corpus()
    assert all(r["status"] == "ingested" for r in again)


def test_parent_expansion_bounded_same_page_authorized(tmp_path, corpus_dir, questions):
    a = layout_atlas(tmp_path, corpus_dir, parent_expansion="page", parent_budget_words=50)
    q = next(x for x in questions if x.get("split") != "restricted" and not x.get("unanswerable"))
    r = a.query(q["question"], ["demo"], use_cache=False)
    ev = r["evidence"]
    children = [e for e in ev if e["role"] == "child"]
    parents = [e for e in ev if e["role"] == "parent"]
    child_pages = {(e["doc_id"], e["page"]) for e in children}
    assert all((e["doc_id"], e["page"]) in child_pages for e in parents)
    for key in child_pages:
        assert sum(len(e["text"].split()) for e in parents if (e["doc_id"], e["page"]) == key) <= 50
    assert not {e["chunk_id"] for e in children} & {e["chunk_id"] for e in parents}
    restricted = {d["doc_id"] for d in a.store.list_documents(["restricted"]) if d["access_group"] == "restricted"}
    assert not any(e["doc_id"] in restricted for e in ev)


def test_parent_expansion_none_adds_nothing(tmp_path, corpus_dir, questions):
    a = layout_atlas(tmp_path, corpus_dir)
    r = a.query(questions[0]["question"], ["demo"], use_cache=False)
    assert all(e["role"] == "child" for e in r["evidence"])