# Atlas on real filings: results, failures and reproduction

## Setup

Five real 10-Ks (Walmart FY2026, Target FY2026, Costco FY2026, Kroger FY2026, Home Depot FY2025) in group `public`, plus
five invented Northbridge Retail documents in groups `strategy` and `executive`. Roles: executive (all three groups),
analyst (public, strategy), guest (public). The model reader is `qwen/qwen-2.5-72b-instruct` through OpenRouter; only
`public` text is sent to it by default.

## Clean test (code frozen at v14)

30 fresh questions (`eval/finance_heldout2.json`), written after the code was frozen and run once, as all three roles.
Kinds: 12 public, 5 comparisons, 5 private, 3 mixed (internal vs public), 5 with no answer.

| Role | Extractive | Model | Leaks |
|---|---|---|---|
| Executive | 14/30 | 26/30 (87%) | 0 |
| Analyst | 17/30 | 24/30 (80%) | 0 |
| Guest | 20/30 | 25/30 (83%) | 0 |

Scoring: an answer must contain the gold figure; a question with no answer must be refused; a private question must be
hidden from a role that may not see it. Not independent: the three roles share the same 30 questions. The hosted model is
not perfectly repeatable (f07 and fc3 flipped between roles in one run).

Misses: Kroger shareholders of record (page not retrieved); comparisons where the model cited the wrong line, so the check
refused (fc1, fc3, fm1, fm2); a correct 3.485B difference refused against the filing's 3.5B (f07); fc4 and fm2 gave both
figures without saying which is larger. Every other miss is a refusal. No confident wrong figure appeared.

## Development history (tuned sets, executive role)

| Version | Dev (60 q) | What changed |
|---|---|---|
| Old extractive reader | 33 | baseline |
| v5 to v8 | 49 to 52 | per-company search, rounding checks, focused queries |
| v9 | 55 | synonyms (employees, team members) |
| v14 | 55 | segment guard, year check, four evidence pages; two confident wrong answers removed, score unchanged |

First held-out set (31 q), first run before any fix: executive 24, analyst 26, guest 27. After fixes: 26, 26, 26. That set
is now development data. Dev and first held-out sets were used for tuning; only the 30-question test above is clean.

## Failures that shaped the design

- A segment's operating income given as the company's: segment pages are detected and refused for company-wide questions.
- A valid figure from the wrong fiscal year: figures for a year named in the question must appear on a cited page.
- Correct page retrieved, wrong line cited: the citation check refuses it (safe, costs an answer).
- Correct rounded or rescaled figures rejected: faithful rounding and exact x1000 / x1e6 rescaling are accepted.
- Hiding segment pages once pushed the model to a heading-less segment note and a confident wrong answer; fixed with a rule
  for continuation pages.

## Not shown

- Deployment. Hugging Face Docker Spaces need a paid plan; the Space was never created. `scripts/deploy_hf_finance.py` and
  `docker/Dockerfile.finance` were rehearsed locally (index builds in about 5 s, login works, a guest got no Northbridge
  content, an unauthenticated request got 401) but never run on a host.
- Better retrieval. Two options were tested against the current setup on the tuned sets (page retrieval only, no model
  calls, `scripts/retrieval_ab.py`) and both were rejected:

  | Variant | Dev (41) | First held-out (17) | Fixed / broke |
  |---|---|---|---|
  | Baseline (hashing + BM25) | 37 | 15 | |
  | bge-small embeddings | 38 | 13 | dev +2 / -1, held-out +0 / -2; indexing 6x slower |
  | Cross-encoder reranker (MiniLM) | 33 | 11 | dev +0 / -4, held-out +1 / -5 |

  The Home Depot and Walmart pages that are not retrieved were not fixed by either (the reranker fixed h06 only).
  A plausible cause is that these questions hinge on exact figures and names, which exact-match search keeps and
  semantic scoring blurs. One model of each kind and one run; a larger model, a tuned weight or a reranker trained on
  these filings are untested.
- Robust OCR, other filing types, other languages, real confidential documents.

## Reproduce

See the README run section. Evaluation scripts: `scripts/eval_finance.py`, `scripts/compare_eval.py`,
`scripts/retrieval_ab.py`. Reports record their config.