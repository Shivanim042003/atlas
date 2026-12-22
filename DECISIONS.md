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

## Layout chunking did not help (Phase 3, measured)
One chunk per field or table row broke page retrieval (held-out page R@1 0.874 to 0.490; 0.623 with a title prefix)
because page rank comes from the single best chunk and questions name an identifier and a field that sit in different
chunks. Default stays fixed windows. Untested fix: aggregate several chunks per page, or index page and element units together.

## Feature reranker kept as optional (Phase 3, measured)
Dev-trained logistic reranker over page-level coverage features: 11 held-out top-1 fixes, 0 breaks, on 451 questions.
Off by default; needs a weights file from the ablation run. Cross-encoder wrapper exists but was only tested with a stub.

## Visual pathway is stand-in plus plumbing (Phase 4)
The pixel reader answers only colour-of-badge questions; it proves retrieval, citation, validation and evaluation work for
image-derived answers, not that a vision model would. Image-capable answerers skip words only an image can supply when
checking support; identifying words must still appear in OCR text.

## Visual retrieval stays off by default (Phase 4, measured)
SigLIP-base at RRF weight 1.0 lowered page R@1 from 0.867 to 0.635 and found 0% of target pages on its own. `weight_visual`
defaults to 0. A sweep over 0.05-1.0 found no weight that helps on held-out (0.05 is within noise; 0.1 and up are worse), so it stays off.

## External calls are opt-in by environment (Phase 5)
Hosted LLM and embedding calls require ATLAS_ALLOW_EXTERNAL=1 because they ship document text off the machine. A config
file cannot enable them. Outages become an uncached abstention, never a cached wrong answer.

## Hashing encoder stays the default (Phase 5, measured)
bge-small-en-v1.5 (quantized) lowered held-out hybrid page R@1 from 0.876 to 0.840 and end-to-end ANLS from 0.926 to 0.889,
with unsupported answers appearing on 1 of 20 held-out unanswerable questions. It helps forms and hurts invoices, letters
and tables. Identifier-heavy questions favour lexical-style signals. `scale_bge.toml` and `run.ps1 bge` remain for
re-testing other models.

## Token auth, not accounts (Phase 5)
Static bearer tokens mapped to groups on the server. This is enough to stop header spoofing in a demo; it is not user
management, rotation or audit.