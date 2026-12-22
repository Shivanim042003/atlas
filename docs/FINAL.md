# Atlas: results, limits and reproduction

## What exists

A document question-answering pipeline: OCR and chunk page images, retrieve with hybrid search (BM25 + dense, page-level
RRF), answer with a cited line or image region, abstain when unsupported, enforce access groups before scoring, and
evaluate all of it with fixed splits and saved artifacts. About 3.8k lines of source and 106 tests.

## Results (synthetic corpus, hashing encoder, extractive reader, Tesseract OCR)

| Phase | Finding | Evidence |
|---|---|---|
| 1 | End-to-end slice works; near-ceiling scores on 20 templated documents | not a quality claim; proves the harness |
| 2 | 400 docs / 700 pages: hybrid held-out page MRR 0.930, page R@1 0.876; lexical best at document-level R@1 and on tables | `docs/PHASE2.md` |
| 2 | Given the right document, answering is nearly perfect (ANLS 0.999 dev); the loss to 0.93 end to end comes from picking among look-alike documents | document-conditioned track |
| 2 | Scan noise hurts answering more than retrieval | `docs/phase2_baseline_noisy.md` |
| 2 | OCR throughput 11-12 pages/s on 8 cores | your PC, `ingest_report.json` |
| 3 | Dev-trained feature reranker: held-out page R@1 0.876 to 0.900, 11 fixed / 0 broken | `docs/PHASE3.md` |
| 3 | Layout chunking *hurt* (0.876 to 0.481 R@1); parent expansion and RRF tuning changed nothing measurable | same |
| 4 | Pixel-only questions: text-only pipeline scores 0.000, pipeline with a pixel reader 1.000 (53 questions); text questions unchanged | `docs/PHASE4.md` |
| 4 | **Real SigLIP-base fused into retrieval hurt at every weight above 0.05 (0.05 is noise):** page R@1 0.867 to 0.635, text ANLS 0.902 to 0.734; visual-only page R@1 on text queries 0.000 | measured on your PC, `docs/PHASE4.md` |
| 5 | **Learned text encoder (bge-small, quantized) was worse than the hashing encoder here:** held-out hybrid page R@1 0.876 to 0.840, MRR 0.930 to 0.897, end-to-end ANLS 0.926 to 0.889, unsupported answers on 1 of 20 unanswerable held-out questions (was 0) | measured on your PC, `.\run.ps1 bge` |
| 5 | Corrupt page images were silently ingested; now rejected. Hosted-call, auth, limit and concurrency behaviour tested | `tests/test_hardening.py`, `tests/test_external.py` |

Access control: 0 leaks across every run, in responses and traces. Reproduced on Windows for Phases 1-4 (small differences
from Tesseract builds: hybrid MRR 0.939 there vs 0.942 in the Linux build, same ordering of variants).

## What is NOT shown

- **No real documents.** Every number is on generator-made invoices, letters, forms and memos. MP-DocVQA was never run
  (portal login; no network from the build environment). Scores say nothing about real-world accuracy.
- **One learned text encoder was evaluated (bge-small-en-v1.5, quantized ONNX via fastembed) and did not beat the hashing
  encoder.** Dense-only held-out page R@1 fell 0.763 to 0.703; hybrid 0.876 to 0.840. By document type it is mixed: forms
  improve (hybrid dev page R@1 0.833 to 0.960), invoices (0.902 to 0.778) and letters (0.855 to 0.750) get worse, tables
  are much worse for dense (0.706 to 0.333). Plausible cause: these questions hinge on exact identifiers (invoice numbers,
  names, amounts), which character n-grams keep and semantic embeddings blur. Untested: a larger or unquantized model,
  a tuned dense weight, other chunk sizes. One model, one run; the earlier claim that hashing understates hybrid gains is
  not supported by this result.
- **Visual retrieval has no measured benefit; the one real-model run was negative** (SigLIP-base: weight 1.0 cost 23 points of page R@1, and a
  sweep from 0.05 to 1.0 found no weight that helps on held-out). The branch's fusion, authorization and deletion are
  tested with a stub. The pixel reader's 1.000 reflects a solid-colour badge and a reader built for it, not a vision model. Questions
  here name the invoice number, so text already finds the page; a fair visual-retrieval test needs questions text cannot locate.
- **Cross-encoder reranking** is tested with a stub only.
- **Docling / learned layout parsing and the region-labelling pilot** were not attempted.
- **The container image was never built** (`docs/DEPLOY.md`). Free-tier hosting was not tried.
- **Splits were seen during diagnosis** in Phase 1 (one reader fix looked at a heldout failure); later tuning used dev only.
- ANLS is computed locally and is not the official metric.

## Reproduce

```powershell
.\run.ps1 setup; .\run.ps1 test        # 106 tests
.\run.ps1 scale                        # Phase 2 baseline
.\run.ps1 ablate                       # Phase 3
.\run.ps1 matrix                       # Phase 4 (row C needs: py -m pip install torch transformers sentencepiece protobuf)
```

Each run directory holds `metrics.json`, per-question JSONL, `config_snapshot.json` and `env.json`.

## Sensible next steps

1. Evaluate a learned encoder (`fastembed:BAAI/bge-small-en-v1.5`) with the same runner.
2. Try several chunks per page in page scoring, then re-test layout chunking.
3. Get MP-DocVQA (or any real labelled set) into the same directory layout and rerun everything; expect lower numbers.
4. Add questions text cannot locate, then re-test the visual branch.
5. Build and run the container; replace SQLite and the local object directory if more than a demo is needed.