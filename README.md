# Atlas: competitor analysis over real filings, with access control

Ask questions of five retailers' real 10-K filings (Walmart, Target, Costco, Kroger, Home Depot) and of invented internal
documents for a fictional retailer, Northbridge Retail. Every answer cites a page; a figure that is not in the cited
text is refused. What a user may see depends on their login (guest: public filings; analyst: plus strategy; executive:
plus board material). A language model writes answers from numbered evidence lines, and the server checks the answer
against those lines before showing it.

## Result on a clean test

30 questions written after the code was frozen (v14, checked by file hash before the run), each asked as three roles.
A refusal of a question with no answer counts as a pass; a refusal of an answerable question counts as a miss.

| Role | Old extractive reader | Model reader |
|---|---|---|
| Executive | 14/30 | **26/30 (87%)** |
| Analyst | 17/30 | **24/30 (80%)** |
| Guest | 20/30 | **25/30 (83%)** |

Leaks: 0. Absent-information questions refused: 5 of 5 in every role. Confident wrong figures: none seen. These are the
same 30 questions under three roles, not 90 independent questions; one question is 3.3 points and the hosted model varies
between runs. Details, tuned-set history and every known failure: [`docs/FINANCE.md`](docs/FINANCE.md).

## Verified, and built but not verified

| Verified (tests or measured runs) | Built, never tested end to end |
|---|---|
| Hybrid retrieval with per-company search and synonyms; model reader with citation, segment and year checks; role-based access and login; local fallback when the model is unreachable (seen in a rehearsal); 182 tests | Hosted deployment (Hugging Face Docker Spaces now need a paid plan, so the Space was never created); the arXiv fetcher; rendering web pages from URLs; SigLIP on the filings. Tested and rejected on the filings: bge-small embeddings and the cross-encoder reranker (see `docs/FINANCE.md`) |

## Run it (Windows PowerShell)

```powershell
py -m pip install -e .
py scripts\make_northbridge.py $HOME\Downloads\finance_docs                       # invented private documents
py scripts\import_docs.py <folder with the five 10-K PDFs> --text-layer --out data\finance\corpus --group public
py -m atlas --config configs\finance.toml ingest
py scripts\manage_users.py add dana --role executive --groups public,strategy,executive    # prompts for a password
py scripts\manage_users.py add sam  --role analyst   --groups public,strategy
py scripts\manage_users.py add gia  --role guest     --groups public
py -m atlas --config configs\finance_llm.toml serve                                  # http://127.0.0.1:8000
```

The model reader needs either Ollama running locally (`ollama pull qwen2.5:7b-instruct`, nothing leaves the PC) or an
OpenRouter key in `OPENROUTER_API_KEY` with `ATLAS_ALLOW_EXTERNAL=1`. Never put a key in a file. Only public filing text is
sent to a hosted model; strategy and executive text is read locally unless you opt in with `-AllowPrivateToModel` in the
evaluation scripts, which is safe only because the Northbridge documents are invented.

Evaluate: `py scripts\eval_finance.py --config configs\finance_llm.toml --questions eval\finance_heldout2.json`
Compare retrieval options without any model calls: `py scripts\retrieval_ab.py` (needs `pip install fastembed` for bge).

## Architecture

```
10-K PDFs + invented private docs
        |  import_docs.py (text layer, OCR fallback)  ->  pages, chunks, group tag (public / strategy / executive)
        v
   index: BM25 + dense vectors  --- weighted RRF --->  best chunk per page
        |   per-company search (focused query + synonyms), parent-page expansion
        |   segment pages skipped unless the question names a segment (v15)
        v
   access filter: only groups the signed-in role may see        <- enforced before the model sees anything
        v
   reader: numbered lines [L#] -> JSON answer with citations
        |   checks: figure is in a cited line, rounding is faithful, all years/companies covered, segment guard
        |   fails a check -> refuses (or falls back to the extractive answer) instead of guessing
        v
   answer + page citations   (only "public" text goes to a hosted model; private groups stay local)
```

Code map: `src/atlas/retrieve.py` (retrieval), `routing.py` (per-company queries), `answer.py` (reader and checks),
`segments.py` (segment detection), `service.py` (wiring and access control), `scripts/eval_finance.py` (evaluation).
Run `py scripts\bootstrap_ci.py RUN_FOLDER --questions eval\finance_heldout2.json` for confidence intervals on a saved run;
CI (`.github/workflows/ci.yml`) runs lint and the test suite on Python 3.11 and 3.12.

## Limits

- The Northbridge documents are invented; the filings are read from their PDF text layer. Nothing here shows robust OCR
  of difficult scans.
- Segment detection is a heuristic. It once refused a correct Home Depot figure and cannot be called complete.
- Page retrieval finds the right page for about 83-86% of public questions; the rest become refusals, not wrong answers.
- The question sets are small. The 60-question and first 31-question sets were used for tuning and are development sets.
- The login protects the running app, not the repository: anyone who can read the files can read the invented documents.

---

# Original build: multimodal document intelligence on a synthetic corpus (Phases 1-5)

Ingest scanned documents, retrieve pages with hybrid search, answer with region-linked citations, and measure it all
reproducibly. Everything runs locally; hosted services are optional and off by default.

**Status: Phases 1-5 built and tested (see `docs/FINAL.md` for what is and is not proven).** The evaluation corpus is
synthetic; nothing here has been run on MP-DocVQA or any real document collection.

## Run it (Windows PowerShell)

```powershell
winget install UB-Mannheim.TesseractOCR              # then reopen PowerShell
$env:PATH = "C:\Program Files\Tesseract-OCR;$env:PATH"; $env:PYTHONUTF8 = "1"; $env:PYTHONPATH = "$PWD\src"
.\run.ps1 setup        # install dependencies
.\run.ps1 test         # full test suite
.\run.ps1 demo         # 20-document slice + viewer at http://127.0.0.1:8000
.\run.ps1 scale        # 400 documents, parallel OCR, full evaluation   (artifacts\scale\baseline\report.md)
.\run.ps1 scale-noisy  # same with scan noise
.\run.ps1 ablate       # Phase 3 ablations                              (artifacts\scale\ablations\ablations.md)
.\run.ps1 matrix       # Phase 4 A/B/C visual matrix                    (artifacts\scale_visual\matrix\matrix.md)
```

Linux/macOS: the same targets exist in the `Makefile` (`make install test demo-local scale-eval ablate matrix`).

## What is built

| Area | Built |
|---|---|
| Ingestion | Tesseract OCR (parallel), fixed or layout-aware chunking, provenance per chunk, idempotent jobs keyed by content + config + encoder, bounded retries, image validation, deletion that clears everything |
| Retrieval | Dense (hashing or learned encoder) + BM25, page-level weighted RRF, authorization applied before scoring, optional parent context, optional feature or cross-encoder reranker, optional visual (page-image) branch |
| Answering | Extractive reader, pixel-colour reader (stand-in for a vision model), OpenAI-compatible adapter; abstention rules; two-level citation validation |
| Evaluation | Document-conditioned and corpus-search tracks, access-control track, dev/heldout splits, ablation runner, A/B/C matrix, per-question artifacts, reports |
| Service | FastAPI + viewer; token auth or dev-header mode, input limits, rate limit, generic 500s, one lock around shared state |
| Hosted calls | Off unless `ATLAS_ALLOW_EXTERNAL=1`; retries with backoff; outages degrade to an uncached abstention |

## Docs

- `docs/FINAL.md` - results across all phases, what is verified, what is not, how to reproduce
- `docs/PHASE2.md`, `PHASE3.md`, `PHASE4.md` - per-phase findings
- `docs/DEPLOY.md` - container and free-tier deployment (container build unverified)
- `DECISIONS.md` - design choices and measured comparisons
- `configs/*.toml` - every tunable; each report records the config it ran with

## Read the results with these caveats

- The corpora are synthetic and generator-labelled. Scores are not comparable to MP-DocVQA or any published number.
- The default text encoder is a hashing n-gram model. A learned encoder (bge-small) was tried and scored lower on this corpus; the default reader is extractive.
- ANLS is computed locally.
- Highlighted boxes are retrieved regions; only the cited line or region is claimed to support the answer.
- Latencies are in-process warm timings on one machine.