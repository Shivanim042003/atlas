# Atlas: competitor analysis over real filings, with access control

[![ci](https://github.com/Shivanim042003/atlas/actions/workflows/ci.yml/badge.svg)](https://github.com/Shivanim042003/atlas/actions/workflows/ci.yml)

Docs: [Security and threat model](SECURITY.md) | [Failure analysis](docs/FAILURES.md) | [Finance details](docs/FINANCE.md) | [Reproduce](docs/REPRODUCE.md) | [Demo script](docs/DEMO.md)

Ask questions of five retailers' real 10-K filings (Walmart, Target, Costco, Kroger, Home Depot) and of invented internal
documents for a fictional retailer, Northbridge Retail. Every answer cites a page; a figure that is not in the cited
text is refused. What a user may see depends on their login (guest: public filings; analyst: plus strategy; executive:
plus board material). A language model writes answers from numbered evidence lines, and the server checks the answer
against those lines before showing it.

## Results

All runs use `qwen/qwen-2.5-72b-instruct` through OpenRouter, only public filing text sent to the hosted model. 30 to 60 questions per run, each asked as three roles (executive, analyst, guest), so there are 30 to 60 independent questions, not 90 to 180. The 95% intervals come from `scripts/bootstrap_ci.py` (10,000 resamples of the answerable questions).

| Run | Code | Role | Pass rate (answerable) | 95% interval | Precision (of answered) | Refusal of no-answer | Leaks |
|---|---|---|---|---|---|---|---|
| Fresh set 2 | v14, frozen | executive | 84% (21/25) | 68% to 96% | 91% (21/23) | 5/5 | 0 |
| Fresh set 2 | v14, frozen | analyst | 74% (17/23) | 57% to 91% | 94% (17/18) | 5/5 | 0 |
| Fresh set 2 | v14, frozen | guest | 71% (12/17) | 47% to 88% | 100% (12/12) | 5/5 | 0 |
| Fresh set 3 | v15 | executive | 79% (19/24) | 62% to 96% | 95% (19/20) | 6/6 | 0 |
| Fresh set 3 | v15 | analyst | 75% (18/24) | 58% to 92% | 100% (18/18) | 6/6 | 0 |
| Fresh set 3 | v15 | guest | 79% (19/24) | 62% to 96% | 95% (19/20) | 6/6 | 0 |
| Fresh set 4 (harder) | v15, frozen | all roles | 68% (19/28) | 50% to 86% | 86% (19/22) | 7/8 | 0 |
| Fresh set 4 (harder) | v16, frozen | executive | 71% (20/28) | 54% to 86% | 87% (20/23) | 7/8 | 0 |
| Fresh set 4 (harder) | v16, frozen | analyst | 68% (19/28) | 50% to 86% | 86% (19/22) | 7/8 | 0 |
| Fresh set 4 (harder) | v16, frozen | guest | 71% (20/28) | 54% to 86% | 87% (20/23) | 7/8 | 0 |
| Fresh set 4 (harder) | extractive baseline | all roles | 46% (13/28) | 29% to 64% | - | 6/8 | 0 |
| Fresh set 5 (60 questions) | v16, frozen | executive | 56% (25/45) | 40% to 69% | 76% (25/33) | 15/15 | 0 |
| Fresh set 5 (60 questions) | v16, frozen | analyst | 53% (24/45) | 40% to 69% | 75% (24/32) | 15/15 | 0 |
| Fresh set 5 (60 questions) | v16, frozen | guest | 56% (25/45) | 40% to 69% | 76% (25/33) | 15/15 | 0 |
| Fresh set 5 (60 questions) | v17, frozen | all roles | 60% (27/45) | 44% to 73% | 82% (27/33) | 15/15 | 0 |
| Fresh set 5 (60 questions) | extractive baseline | all roles | 36% (of 45) | 22% to 49% | - | 10/15 | 0 |

"Pass rate" counts only questions the role may see and that have an answer. Set 4 is deliberately harder than sets 2 and 3 (prior-year figures, segment figures, typos, paraphrases, comparisons), so its numbers are not comparable with theirs. v14 on set 2 remains the headline: 83% of all 30 questions handled correctly (right answer, correct refusal, or private question kept hidden), 94% precision pooled (50 of 53 answered), 0 leaks in 90 runs.

How to read this:

- **v14, v15, v16 and v17 are not distinguishable.** On set 5, v17 minus v16 is +4 points (interval -4 to +13) for executive and guest and +7 (-2 to +18) for analyst; of the four v17 changes only the fiscal-year naming visibly helped (one question). On set 4, v16 minus v15 is +4 points (interval 0 to +11) for executive and guest and 0 for analyst. The two questions v16 gained are within the hosted model's run-to-run variation: under identical code the three roles disagree on the same two questions.
- **On the fresh 60-question set 5, v17 beats the keyword baseline by 24 points (interval +4 to +44, all three roles).** v16 alone does not clear zero (+20, -2 to +40). All 15 no-answer questions were refused by both versions. The correct-figure refusals and the invented-figure rejections are explained in `docs/FAILURES.md`.
- **The model reader beats the old extractive reader on set 4** by 21 to 25 points (guest: +25, interval +4 to +46; the other roles' intervals touch zero). On single facts the gap is large (75% to 80% of 20 against 40%). On the 8 comparisons it is not: 4 to 5 right against 5 for the baseline.
- **Refusals:** 7 of 8 no-answer questions on set 4. The miss (Kroger data centers) was answered with "4", citing a line that is just the digit 4.
- **Misses are mostly refusals, not wrong answers**, but not entirely: set 4 has 3 wrong answers per role among answered questions, from fiscal-year naming (Target's "fiscal 2025" is the year ended January 2026) and a similar-looking line. See `docs/FAILURES.md`.
- **Access control:** 0 leaks in every run, and 32 adversarial tests (`tests/test_adversarial.py`, `SECURITY.md`).
- **Not independent evidence:** the dev and earlier held-out sets were used for tuning. Sets 2, 3 and 4 were fresh when run, but set 3 shaped the v16 changes and set 4's misses have now been read. Set 5 was committed before v17 existed and was fresh when v16 and v17 ran; its misses are now read too, so any later version needs a new set. Hand-checking of gold answers: 20 of 60 on set 5, 8 of 36 on set 4 (the rest checked by script against the filing text), none by hand on set 3.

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

![Atlas architecture](docs/architecture.svg)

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

## Speed and cost

Measured once with `scripts/latency_cost.py` on the 36 questions of set 4, asked as the guest role, with `qwen/qwen-2.5-72b-instruct` through OpenRouter, from a home network rather than a server. Raw results: `eval/runs/latency_heldout4.json`.

| Queries | n | p50 | p95 | mean |
|---|---|---|---|---|
| all | 36 | 1,277 ms | 2,487 ms | 1,276 ms |
| reached the model | 31 | 1,317 ms | 2,487 ms | 1,479 ms |
| answered or refused without the model | 5 | 13 ms | 33 ms | 18 ms |

Cost: 165,411 prompt tokens and 1,137 completion tokens over the 36 queries, at OpenRouter's listed $0.36 and $0.40 per million tokens. That is about $0.0017 per query ($0.0019 per model call, about $1.67 per 1,000 queries). Prompt tokens dominate: roughly 5,300 per model call.

Caveats: one run of 36 queries, so the 95th percentile rests on a handful of slow calls; latency depends on the hosted model's load and on the network; the price is the listed price at the time; indexing time is not included. Queries refused before the model is called are answered in tens of milliseconds.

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