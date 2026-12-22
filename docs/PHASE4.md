# Phase 4: visual pathway

Run: `.\run.ps1 matrix` (or `make matrix`). It builds `configs/scale_visual.toml` (400 documents, half the invoices carry a
payment-status badge), indexes it, and writes `artifacts/scale_visual/matrix/matrix.md`.

## What was built

- **Pixel-only questions.** Invoices page 2 can carry a filled status badge with no text. The question "What color is the
  payment status badge on invoice INV-5410?" cannot be answered from OCR text. Labelled `evidence_type: visual`,
  `visual_dependency: visual_required`, with the badge box as the gold region. Off by default (`visual_fraction = 0`), so
  earlier corpora are unchanged.
- **Visual retrieval branch.** `ingest.visual_encoder = "siglip"` embeds each page image (page vectors stored per
  document, deleted with it, access group carried, encoder name checked for mismatches). `retrieval.weight_visual > 0`
  adds a visual branch to the RRF fusion; mode `visual` is image-only retrieval. Authorization is applied before scoring,
  as for text.
- **Pixel reader (`extractive+pixel` answerer).** A narrow stand-in for a vision-language model: it finds the
  saturated blob on the retrieved page and names its colour. It returns an image-region citation, and validation records
  that the region came from a retrieved, authorized page (OCR text cannot confirm it).
- **Support check.** Words that only the image can supply (colour, badge, stamp, logo...) are not required to appear in
  OCR text when the answerer can read images; identifying words (invoice number, field label) still are. Before this fix
  every pixel-only question was refused as `insufficient_support`.
- **A/B/C runner** (`atlas matrix`), reporting pixel-only and text questions separately.

## Results (400 documents, 53 pixel-only questions, Tesseract OCR, hashing text encoder)

| variant | pixel-only ANLS | pixel-only region hit | text ANLS | leaks |
|---|---|---|---|---|
| A: text retrieval + text reader | 0.000 | 0.000 | 0.904 | 0 |
| B: A + pixel reader | 1.000 | 1.000 | 0.904 | 0 |
| C: B + SigLIP visual branch (RRF weight 1.0) | 1.000 | 1.000 | 0.734 | 0 |

Row C measured on your PC with `google/siglip-base-patch16-224` (700 page images, CPU). Other C numbers: hybrid page R@1
0.867 (A/B) falls to 0.635; unsupported-answer rate 0.000 rises to 0.025; **visual-only page R@1 on the pixel-only
questions is 0.000**.

## How to read this

- A scoring 0 shows the pixel questions really are not answerable from text; the extractive reader never reads the colour.
- B scoring 1.0 shows the plumbing (retrieve the page, read the image, cite the region, validate, evaluate) works. It is
  **not** evidence about vision-language models: the badge is a solid saturated circle and the reader is tuned to
  exactly that. Page retrieval for these questions was already good because the question names the invoice number.
- **C is the first real-model result, and it is negative.** Fusing SigLIP-base into RRF at an untuned weight of 1.0 cost
  23 points of page R@1 and 17 points of text ANLS, and introduced unsupported answers. Alone, it never retrieved the
  right page for a text query (0.000). A 224-pixel image-text model cannot read small text on a page, and these pages
  all look alike, so its ranking is close to noise; equal-weight RRF then lets a noisy branch displace good text results.
  The 1.000 fused page R@1 on pixel-only questions is the text branches finding the invoice number, not credit to SigLIP.
- **No weight helps (sweep, measured).** Hybrid page R@1 as the SigLIP weight rises (text weights 1.0):

  | visual weight | dev R@1 | held-out R@1 | held-out MRR |
  |---|---|---|---|
  | 0.0 (text only) | 0.858 | 0.875 | 0.931 |
  | 0.05 | 0.870 | 0.867 | 0.926 |
  | 0.1 | 0.852 | 0.835 | 0.908 |
  | 0.25 | 0.775 | 0.765 | 0.857 |
  | 0.5 | 0.690 | 0.689 | 0.787 |
  | 1.0 | 0.649 | 0.622 | 0.733 |

  The dev-best weight (0.05) gains 0.012 on dev and loses 0.008 on held-out: noise. From 0.1 upward every step is worse.
  On this corpus SigLIP-base adds nothing at any weight. That is a statement about this model on text-heavy synthetic
  pages with questions that name an identifier, not about visual retrieval in general. A document-specific model
  (ColPali-style late interaction) or questions text cannot locate would be the fair next test; neither was tried.