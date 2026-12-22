# Phase 3: layout-aware chunking, parent context, reranking, RRF tuning

Run: `python -m atlas --config configs/scale.toml ablate` (or `.\run.ps1 ablate`). It builds three indexes (fixed windows,
layout elements, layout elements with a title prefix), tunes on the **dev** split only, and reports dev and heldout for
seven variants. Corpus: 400 synthetic documents (700 pages), Tesseract OCR, hashing encoder, extractive reader.
Output: `artifacts/scale/ablations/ablations.md` and `ablations.json`, plus one full run directory per variant.

## Results (heldout = 451 answerable questions; dev is what was tuned on)

| variant | held MRR | held page R@1 | held e2e ANLS | top-1 fixed / broken vs baseline |
|---|---|---|---|---|
| baseline (fixed 60-word windows) | 0.929 | 0.874 | 0.925 | – |
| layout elements | 0.637 | 0.490 | 0.475 | 18 / 191 |
| layout + title prefix | 0.729 | 0.623 | 0.653 | 19 / 132 |
| parent expansion (fixed) | 0.929 | 0.874 | 0.925 | 0 / 0 |
| tuned RRF (dense 1.0, k=30) | 0.930 | 0.874 | 0.925 | 0 / 0 |
| feature reranker (dev-trained) | 0.942 | 0.898 | 0.945 | 11 / 0 |
| combined (fixed + parent + tuned RRF + reranker) | 0.942 | 0.898 | 0.945 | 11 / 0 |

Access leakage is 0 in every variant.

## What the numbers say

- **Reranker: a small, real gain.** 11 heldout questions fixed, none broken; dev-trained, so heldout is a fair read.
  It uses whole-page query coverage, entity coverage and bigram overlap, which is what separates look-alike documents.
  Limits: synthetic corpus, 11 questions out of 451.
- **Layout chunking as built hurts a lot.** Element chunks are tiny (one field, one table row), so a question that
  names the invoice number and an item matches no single chunk, and page rank comes from the best single chunk. A
  title prefix recovers some (0.49 to 0.62 R@1) but not enough. This is a finding about this aggregation rule, not
  about layout parsing in general. Untested follow-ups: sum or top-2 chunk scores per page, or indexing page-level
  and element-level units together.
- **Parent expansion: no measurable effect here.** Identical to baseline, because synthetic pages are already one
  chunk. It only changes the answer when pages have several chunks (it helped layout answers: ANLS 0.475 to 0.696,
  and bounded, same-page, authorization-preserving behaviour is covered by tests). It needs real long documents.
- **RRF tuning: nothing to gain.** The dev optimum is within noise of the default.
- The "combined" row equals "reranker" because tuned RRF and parent expansion add nothing on this corpus.

## Not verified

Cross-encoder reranking is implemented and tested with a stub only; it needs a model download. No real encoder, no
Docling, no real documents. Everything above is the synthetic corpus.