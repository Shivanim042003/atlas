# Decisions

## Synthetic corpus instead of MP-DocVQA
MP-DocVQA requires a portal login, so the slice generates 20 documents (seeded, deterministic) with page images, OCR
sidecars, and labelled questions (answer, answer page, bbox, evidence type, visual dependency). Consequence: labels come
from the generator and no question needs vision. Swap in real data by providing the same directory layout.

## OCR source: Tesseract vs provided sidecar (measured)
Both modes are implemented (`ingest.ocr_source`). On this corpus, measured on the full 58-question set:

| Source | Hybrid MRR | Page R@1 | ANLS | Region hit |
|---|---|---|---|---|
| tesseract (default) | 0.980 | 0.960 | 1.000 | 1.000 |
| provided (generator truth) | 0.990 | 0.980 | 1.000 | 1.000 |

5 of 1,245 ground-truth words are absent from Tesseract output. Pages are rendered cleanly, so this under-tests OCR
noise; the gap is small *here* and should not be extrapolated to scans. Default is Tesseract because it exercises the real
path. Reproduce with `configs/slice_provided_ocr.toml`.

## Hashing encoder for dense retrieval
No model downloads are possible in this environment and the slice must run offline. A signed, hashed word + char
3–5-gram encoder (1024-d, L2-normalised) stands in. It is deterministic and fast but lexical-ish; replace via the
`encode()` interface. Dense-vs-lexical ablation numbers are therefore weak evidence about real hybrid gains.

## Abstention rules
Entity-like question tokens (digits or non-initial capitalised words) must appear (≤1 edit for length ≥5) in the authorised
retrieved pages, plus IDF-weighted coverage ≥ 0.5. Chosen to avoid refusing natural phrasing. Tuned on dev only.
Access denial and knowledge abstention share the response shape but are tested separately.

## Extractive reader
Candidates are key/value lines, table rows with numeric tails, or prose remainders, restricted to retrieved chunk word
ranges, ranked by type then label match then page rank. It is a transparent baseline, deliberately not presented as a VLM.

## Storage
SQLite + a local object directory behind `Store`/`LocalObjectStore`. Chosen for zero-setup reproducibility; the
free-tier hosted stack in the plan is not part of this slice.
