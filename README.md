# Atlas — Phase 1 vertical slice

A runnable 20-document slice of the Atlas plan: **ingest → retrieve → answer → highlight → evaluate**, entirely local
(no accounts, no network, no paid services).

## Run it

Requirements: Python 3.11+, the `tesseract` binary on PATH.

```bash
make install        # pip install -e ".[dev]"
make demo-local     # generate corpus, OCR + index it, serve the viewer at http://127.0.0.1:8000
make eval-answers   # same setup, then evaluate; writes artifacts/final/{metrics.json,per_question.jsonl,report.md,...}
make test           # 36 tests
```

Viewer: ask a question, see the answer or an abstention, citation validation badges, ranked evidence, per-stage timings,
and the page image with the retrieved regions (blue) and cited line (green) overlaid. The scope selector switches the
synthetic caller between `demo` and `demo + restricted` so access control is visible.

## What is built

| Plan item | Status in this slice |
|---|---|
| Layout-aware ingestion with provenance per chunk | Built. Tesseract OCR (line/word boxes) → fixed 60-word windows. Full provenance fields stored. |
| Idempotent ingestion, states, bounded OCR retries | Built and tested (skip unchanged, reingest on version change, failure recorded). |
| Hybrid retrieval (dense + BM25 → page-level weighted RRF) | Built. Page aggregation rule, k=60, per-branch contributions exposed. |
| Authorization before scoring; subset-only BM25 statistics | Built. Test proves rankings are identical with and without restricted documents. |
| Answering with abstention and two-level citation validation | Built with an **extractive baseline reader**; OpenAI-compatible adapter built and tested against a mock transport only. |
| Deletion that clears chunks, pages, cache, objects | Built and tested (residual counts all zero). |
| Evaluation: two tracks, splits, ablations, artifacts, report | Built. |
| Visual retrieval branch, reranker, learned embeddings, VLM answering | **Not built** (see below). |
| Hosted deployment (Qdrant/Neon/Render/R2) | **Not built.** Storage is SQLite + a local object directory behind small interfaces. |
| `make test-production` | Not applicable in this slice; `make test` runs the suite. |

## Read the results with these caveats

- **The corpus is synthetic and generator-labelled** (invoices, letters, forms, memos rendered with noise; 58 questions,
  8 unanswerable, 9 restricted). It is *not* MP-DocVQA (which needs a portal login). Every question is
  `text_sufficient`, so this slice **cannot show a visual-retrieval benefit**.
- Scores on it are near ceiling (ANLS 1.0, 0 leakage). That reflects an easy, templated corpus and a reader tuned to its
  line layout, not general document-QA ability. Treat it as proof the *pipeline and measurement harness work*, not as
  a quality claim.
- The reader was fixed once after inspecting two failures (one dev, one heldout): it now picks the best candidate across all
  retrieved evidence instead of the first. That means the heldout split was seen during diagnosis; it is not a clean blind
  test. A fresh seed (`corpus.seed`) gives a new corpus for a cleaner check.
- The encoder is a hashing n-gram encoder, not a learned embedding, so dense and lexical results are correlated.
- ANLS is computed locally and is not comparable to official MP-DocVQA numbers.
- Highlighted boxes are *retrieved* regions, not verified answer-supporting regions. Region labels come from the generator.
- Latencies are in-process warm numbers on one machine; they say nothing about hosted free-tier behaviour.

## Layout

`src/atlas/` — `synth` (corpus), `ingest`, `store`, `index`, `retrieve`, `answer`, `service`, `evaluate`, `api`, `cli`, `web/`.
`configs/slice.toml` — all tunables. `DECISIONS.md` — choices and measured comparisons.
