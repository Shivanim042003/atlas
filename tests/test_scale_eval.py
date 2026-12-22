import json
import shutil

import pytest

from atlas.evaluate import (aggregate_retrieval, corpus_stats, index_stats, render_report, retrieval_breakdown,
                            retrieval_rows, run_eval)
from atlas.ingest import resolve_workers, summarize_ingest
from atlas.service import Atlas
from atlas.synth import generate_corpus
from conftest import make_cfg


def _row(rank, doc_rank=None, error="none", split="dev", ev="form", dt="invoice", ms=1.0):
    return {"qid": "q", "split": split, "evidence_type": ev, "doc_type": dt, "mode": "hybrid", "rank": rank,
            "doc_rank": doc_rank if doc_rank is not None else rank, "top1_error": error, "retrieval_ms": ms}


def test_aggregate_retrieval_math():
    rows = [_row(1), _row(2, error="same_doc_other_page"), _row(None, doc_rank=None, error="other_doc")]
    a = aggregate_retrieval(rows, [1, 3])
    assert a["n"] == 3 and a["mrr"] == pytest.approx(0.5)
    assert a["page_recall"] == {"1": pytest.approx(1 / 3, abs=1e-4), "3": pytest.approx(2 / 3, abs=1e-4)}
    assert a["top1_errors"] == {"none": 1, "same_doc_other_page": 1, "other_doc": 1}
    assert aggregate_retrieval([], [1])["mrr"] is None


def test_breakdown_slices_by_type_and_split():
    rows = {"dense": [_row(1, ev="form"), _row(3, ev="table"), _row(1, ev="table", split="heldout")],
            "hybrid": [_row(1, ev="form"), _row(1, ev="table"), _row(1, ev="table", split="heldout")]}
    bd = retrieval_breakdown(rows, [1, 3])
    assert set(bd["dev"]["evidence_type"]) == {"form", "table"}
    assert bd["dev"]["evidence_type"]["table"]["dense"]["n"] == 1           # heldout row excluded from dev
    assert bd["all"]["evidence_type"]["table"]["dense"]["n"] == 2
    assert bd["dev"]["doc_type"]["invoice"]["hybrid"]["page_recall"]["1"] == 1.0


def test_retrieval_rows_classify_top1_error(atlas, questions):
    rows = retrieval_rows(atlas, questions, "lexical")
    assert len(rows) == sum(q["kind"] == "answerable" for q in questions)
    assert {r["top1_error"] for r in rows} <= {"none", "same_doc_other_page", "other_doc"}
    for r in rows:
        assert (r["rank"] == 1) == (r["top1_error"] == "none")
        assert r["doc_rank"] is None or r["rank"] is None or r["doc_rank"] <= r["rank"]


def test_summarize_ingest():
    results = [{"doc_id": "a", "status": "ingested", "pages": 2, "chunks": 2},
               {"doc_id": "b", "status": "skipped_unchanged"},
               {"doc_id": "c", "status": "failed", "error": "boom"}]
    s = summarize_ingest(results, 4.0, 2)
    assert s["ingested"] == 1 and s["skipped_unchanged"] == 1 and s["failed"] == [{"doc_id": "c", "error": "boom"}]
    assert s["pages"] == 2 and s["pages_per_second"] == 0.5 and s["ocr_workers"] == 2
    assert summarize_ingest([], 0.0, 1)["pages_per_second"] is None


def test_resolve_workers(tmp_path):
    cfg = make_cfg(tmp_path)
    cfg.ingest.ocr_workers = 3
    assert resolve_workers(cfg) == 3
    cfg.ingest.ocr_workers = 0
    assert resolve_workers(cfg) >= 1


@pytest.fixture(scope="module")
def mini_corpus(tmp_path_factory):
    root = tmp_path_factory.mktemp("mini") / "c"
    generate_corpus(root, 11, 6, 0.2, profile="scale", entity_reuse=0.0, n_unanswerable=4)
    return root


def _chunks(atlas):
    return sorted((r["chunk_id"], r["text"], round(r["x0"], 6), round(r["y1"], 6)) for r in atlas.store.ready_chunks())


def test_parallel_ocr_matches_sequential(tmp_path, mini_corpus):
    seq_cfg, par_cfg = make_cfg(tmp_path / "s", "tesseract"), make_cfg(tmp_path / "p", "tesseract")
    for cfg, workers in ((seq_cfg, 1), (par_cfg, 2)):
        cfg.paths.corpus_dir = str(mini_corpus)
        cfg.ingest.ocr_workers = workers
    seq, par = Atlas(seq_cfg), Atlas(par_cfg)
    assert {r["status"] for r in seq.ingest_corpus()} == {"ingested"}
    assert {r["status"] for r in par.ingest_corpus()} == {"ingested"}
    assert _chunks(seq) == _chunks(par) and _chunks(seq)
    again = par.ingest_corpus()                                      # idempotent, and no OCR prefetch when nothing is pending
    assert {r["status"] for r in again} == {"skipped_unchanged"}


def test_parallel_ocr_isolates_a_corrupt_page(tmp_path, mini_corpus):
    corpus = tmp_path / "corpus"
    shutil.copytree(mini_corpus, corpus)
    (corpus / "doc_001" / "pages" / "001.png").write_bytes(b"not an image")
    cfg = make_cfg(tmp_path / "state", "tesseract")
    cfg.paths.corpus_dir = str(corpus)
    cfg.ingest.ocr_workers = 2
    atlas = Atlas(cfg)
    results = {r["doc_id"]: r["status"] for r in atlas.ingest_corpus()}
    assert results["doc_001"] == "failed"
    assert all(v == "ingested" for k, v in results.items() if k != "doc_001")
    assert atlas.store.get_document("doc_001")["state"] == "failed"


def test_run_eval_reports_scale_sections(atlas, tmp_path):
    out = tmp_path / "run"
    m = run_eval(atlas.cfg, out)
    assert (out / "retrieval_per_question.jsonl").exists()
    rows = [json.loads(l) for l in (out / "retrieval_per_question.jsonl").read_text(encoding="utf-8").splitlines()]
    assert {r["mode"] for r in rows} == {"dense", "lexical", "hybrid"}
    assert m["corpus"]["documents"] == 20 and m["corpus"]["question_filter"]["n_excluded"] == 0
    assert m["index"]["chunks"] == len(atlas.index) and m["index"]["vector_matrix_mb"] > 0
    assert set(m["retrieval_breakdown"]["dev"]) == {"evidence_type", "doc_type"}
    assert set(m["access"]["by_split"]) == {"dev", "heldout"}
    report = render_report(out)
    for heading in ("## Corpus and index", "### Split: dev (baseline)", "### By evidence type (dev split)",
                    "### By document type (dev split)", "### Top-1 error analysis"):
        assert heading in report, heading


def test_docqa_track_is_conditioned_on_the_gold_document(atlas, questions, tmp_path):
    from atlas.evaluate import docqa_track
    answerable = [q for q in questions if q["kind"] == "answerable"]
    rows, summary = docqa_track(atlas, questions, atlas.cfg)
    assert len(rows) == len(answerable) == summary["overall"]["n"]
    # conditioning on the document can only help page selection relative to searching the whole pool
    corpus_top1 = sum(1 for q in answerable
                      if (lambda p: p and (p[0]["doc_id"], p[0]["page"]) == (q["doc_id"], q["answer_page"]))(
                          atlas.retriever.search(q["question"], ["demo", "restricted"], None, "hybrid").pages))
    assert summary["overall"]["page_selection_top1"] >= corpus_top1 / len(answerable) - 1e-9
    assert set(summary) == {"overall", "split:dev", "split:heldout"}


def test_docqa_never_leaves_the_gold_document(atlas, questions):
    q = next(q for q in questions if q["kind"] == "answerable")
    r = atlas.query(q["question"], ["demo", "restricted"], doc_filter=q["doc_id"], use_cache=False)
    assert {p["doc_id"] for p in r["pages"]} == {q["doc_id"]}
    assert all(e["doc_id"] == q["doc_id"] for e in r["evidence"])


def test_run_eval_reports_both_tracks(atlas, tmp_path):
    out = tmp_path / "run"
    m = run_eval(atlas.cfg, out)
    assert "docqa" in m and (out / "docqa_per_question.jsonl").exists()
    report = render_report(out)
    assert "## Track 1: document-conditioned QA" in report and "## Track 2: corpus-search QA" in report