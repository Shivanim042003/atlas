# Phase 2: text baseline at scale

Everything below is from `docs/phase2_baseline_clean.md` and `docs/phase2_baseline_noisy.md`, produced by
`python -m atlas --config configs/scale.toml eval` (and `scale_noisy.toml`). Synthetic, generator-labelled corpus of
400 documents / 700 pages; hashing encoder; extractive reader. Not MP-DocVQA.

## Retrieval baseline, development split (414 answerable questions)

Clean scans:

| Mode | MRR | Page R@1 | Page R@3 | Doc R@1 |
|---|---|---|---|---|
| dense | 0.848 | 0.761 | 0.923 | 0.787 |
| lexical | 0.874 | 0.754 | 0.993 | 0.964 |
| hybrid | 0.942 | 0.891 | 0.988 | 0.927 |

Noisy scans (noise level 0.8):

| Mode | MRR | Page R@1 | Page R@3 | Doc R@1 |
|---|---|---|---|---|
| dense | 0.817 | 0.725 | 0.894 | 0.763 |
| lexical | 0.868 | 0.763 | 0.971 | 0.959 |
| hybrid | 0.915 | 0.862 | 0.959 | 0.918 |

## End to end (all splits)

| | Clean | Noisy |
|---|---|---|
| ANLS (answerable, n=865) | 0.929 | 0.824 |
| Citation page accuracy | 0.918 | 0.841 |
| Unnecessary refusal rate | 0.007 | 0.034 |
| Correct abstention (unanswerable, n=40) | 1.000 | 1.000 |
| Response leakage count | 0 | 0 |

## Findings

- Hybrid RRF is clearly the best page-level retriever; lexical alone is best at document-level R@1 and perfect on tables,
  where the weak dense branch pulls hybrid down. The hashing encoder is the limiting factor, so the real comparison
  needs a learned encoder (see below).
- Scan noise hurts answering far more than retrieval: ANLS 0.929 to 0.824, unnecessary refusals
  0.007 to 0.034, while hybrid MRR moves 0.942 to 0.915.
- Dominant failure (clean): the right page is retrieved but the answer comes from another document, usually because
  the same person appears there in a different role, and many of those cases are exact fused-score ties between two
  pages. Layout-aware fields, a reranker and tie handling are Phase 3 work; nothing here was tuned to hide them.
- Restricted-document questions: with entity reuse an authorized document can answer (wrongly) a question about a
  restricted one. That is a correctness error, not a leak; the harness separates refused / answered from an
  authorized document / answer equal to restricted gold. On noisy scans one answer equalled the restricted gold by
  coincidence of an 8-value field (`Department`); the cited document was authorized and no restricted id appeared.

## Throughput (2 CPU cores, Tesseract 1 thread per process)

| OCR workers | Wall time, 400 docs / 700 pages | Pages/s |
|---|---|---|
| 1 | 167.8 s | 4.17 |
| 2 | 86.5 s | 8.09 |

## Not done in Phase 2

- No learned embedding model was run: Hugging Face is unreachable from the build sandbox. The encoder layer is built
  and tested with stand-in modules; run the comparison on a machine with internet (commands in the README).
- No real MP-DocVQA data (portal login required).
- Heldout split is reported but the reader fix in Phase 1 was made after seeing a heldout failure, so heldout is not a
  clean blind test; use a new `corpus.seed` for that.