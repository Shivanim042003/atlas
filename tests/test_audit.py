import json

from atlas.answer import ExtractiveAnswerer
from atlas.evaluate import _leaks, render_report, run_eval

GOLD_KEYS = {"answers", "answer_page", "gold_bbox", "gold_answers", "gold_doc", "gold_page"}


def test_leak_detector_fires_on_injected_leak(atlas):
    """Negative control: the check must be able to fail."""
    restricted_docs = {d["doc_id"] for d in atlas.store.list_documents(["restricted"])}
    chunks = {r["chunk_id"] for r in atlas.store.ready_chunks() if r["access_group"] == "restricted"}
    clean = {"question": "q", "evidence": [], "pages": [], "citations": []}
    assert not _leaks(clean, restricted_docs, chunks)
    leaked = {**clean, "evidence": [{"text": f"see {next(iter(chunks))}"}]}
    assert _leaks(leaked, restricted_docs, chunks)
    assert _leaks({**clean, "pages": [{"doc_id": next(iter(restricted_docs))}]}, restricted_docs, chunks)


def test_reader_never_sees_gold_labels(atlas, questions):
    seen = []

    class Spy(ExtractiveAnswerer):
        def answer(self, question, evidence, store):
            seen.append((question, evidence))
            return super().answer(question, evidence, store)

    atlas.answerer, original = Spy(), atlas.answerer
    try:
        for q in questions[:20]:
            atlas.query(q["question"], ["demo"], use_cache=False)
    finally:
        atlas.answerer = original
    assert seen
    authorized = {d["doc_id"] for d in atlas.store.list_documents(["demo"])}
    for question, evidence in seen:
        assert isinstance(question, str)
        for e in evidence:
            assert not GOLD_KEYS & set(e)
            assert e["doc_id"] in authorized


def test_report_has_separate_denominators_and_miss_diagnostics(atlas, tmp_path):
    out = tmp_path / "run"
    m = run_eval(atlas.cfg, out)
    overall = m["answers"]["overall"]
    assert overall["n"] == overall["n_answerable"] + overall["n_unanswerable"]
    assert overall["correct_abstention_rate"] == 1 - overall["unsupported_answer_rate"]
    report = render_report(out)
    assert "### Answerable questions" in report and "### Unanswerable questions" in report
    assert "### Top-1 page misses" in report
    rows = [json.loads(l) for l in (out / "per_question.jsonl").read_text(encoding="utf-8").splitlines()]
    for r in rows:
        assert {"ranked_pages", "reader_pages", "selected_line", "cited_page"} <= set(r)
    assert m["access"]["trace_leakage_count"] == 0