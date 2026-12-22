import json
import shutil

from conftest import fresh_atlas, make_cfg
from atlas.ingest import ingest_document, window_ranges
from atlas.service import Atlas


def test_window_ranges():
    assert window_ranges(0, 60, 0) == []
    assert window_ranges(10, 60, 0) == [(0, 9)]
    assert window_ranges(130, 60, 0) == [(0, 59), (60, 119), (120, 129)]


def test_every_chunk_has_provenance(atlas):
    rows = atlas.store.ready_chunks()
    assert rows
    required = ["chunk_id", "doc_id", "page_number", "element_type", "x0", "y0", "x1", "y1", "source_object_key",
                "extraction_method", "content_hash", "parser_version", "index_version", "access_group"]
    for row in rows:
        for key in required:
            assert row[key] not in (None, ""), (row["chunk_id"], key)
        assert 0 <= row["x0"] < row["x1"] <= 1 and 0 <= row["y0"] < row["y1"] <= 1


def test_ingest_is_idempotent(tmp_path, corpus_dir):
    a = fresh_atlas(tmp_path, corpus_dir)
    before = len(a.store.ready_chunks())
    statuses = {r["status"] for r in a.ingest_corpus()}
    assert statuses == {"skipped_unchanged"}
    assert len(a.store.ready_chunks()) == before


def test_changed_processing_version_reingests(tmp_path, corpus_dir):
    a = fresh_atlas(tmp_path, corpus_dir)
    a.cfg.ingest.processing_version = "slice-v2"
    statuses = {r["status"] for r in a.ingest_corpus()}
    assert statuses == {"ingested"}


def test_failure_is_recorded_not_raised(tmp_path, corpus_dir):
    bad = tmp_path / "bad_doc"
    (bad / "pages").mkdir(parents=True)
    (bad / "meta.json").write_text(json.dumps({"doc_id": "doc_bad", "access_group": "demo"}), encoding="utf-8")
    cfg = make_cfg(tmp_path)
    a = Atlas(cfg)
    out = ingest_document(cfg, a.store, bad)
    assert out["status"] == "failed"
    assert a.store.get_document("doc_bad")["state"] == "failed"
    assert "doc_bad" not in {r["doc_id"] for r in a.store.ready_chunks()}


def test_tesseract_ingest_one_document(tmp_path, corpus_dir):
    a = fresh_atlas(tmp_path, corpus_dir, ocr_source="tesseract", only_group="restricted")
    rows = a.store.ready_chunks()
    assert rows and all(r["extraction_method"] == "tesseract" for r in rows)
    assert all("tesseract" in r["parser_version"].lower() for r in rows)