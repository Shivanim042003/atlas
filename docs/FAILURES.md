# Failure analysis

Every miss in the fresh held-out runs, by cause. Counts are for the reported runs only; with 30 questions per run
one question is about 3 points, so read the causes, not the percentages.

## Fresh set 3 (30 questions, code v15, `qwen/qwen-2.5-72b-instruct`)

Pass rate on answerable questions: executive 79% (19/24), analyst 75% (18/24), guest 79% (19/24). Refusal of the 6
no-answer questions: 6/6 for every role. Leaks: 0.

| Question | What happened | Cause | Outcome | Roles affected |
|---|---|---|---|---|
| n06 Target total assets | Model returned no answer (`no_answer_found`) although page 49 of the Target filing is in the index | Retrieval or reading: the figure did not reach the model, or the model did not find it. Not diagnosed further | Refusal (safe) | all |
| n08 Target spending on property and equipment | Stopped before the reader (`insufficient_support`) | Retrieval or support check: the evidence did not cover the question | Refusal (safe) | all |
| n21 Walmart vs Target dividends | The model's answer was right (Walmart, $7.5 billion vs $2.1 billion) but the citation check rejected it (`citation_unsupported`) | Over-strict check. Hypothesis, untested: scale or year handling when two companies' figures use different units and years | Refusal of a correct answer | all |
| n24 Target vs Home Depot spending on property and equipment | The model read the balance-sheet figure (net property and equipment, 33,749) instead of the cash-flow figure (3,727) | Reading error, caught by the citation check | Refusal (the check worked) | all |
| n23 Target vs Home Depot net sales | Home Depot's page was not retrieved. The model said Target had higher sales and that Home Depot's figure was "not provided" | Retrieval miss (the company name pulls boilerplate pages) plus a guard gap: an answer that admits one side is missing was not refused | **Wrong answer** (executive, guest); refused as `comparison_incomplete` (analyst) | all; wrong in 2 of 3 |
| n04 Walmart associates | Correct answer ("about 2.1 million") rejected as `citation_unsupported` | Over-strict check or run-to-run variation of the hosted model. Not diagnosed | Refusal of a correct answer | analyst only |

By cause: retrieval or support 3 questions (n06, n08, n23), over-strict validation 2 (n21, n04), model reading error
caught by the checks 1 (n24). One wrong answer in 72 answered-or-refused cases (24 answerable questions x 3 roles):
n23, twice.

What this says: the system fails mostly by refusing, not by inventing. The one confident error comes from retrieval
missing a company's page, which the comparison check did not catch when the model itself said the figure was missing.

## Fresh set 2 (30 questions, code v14)

All misses were refusals except two questions (fc4, fm2) that gave correct figures for both sides without saying
which was larger. Per-question detail is in the run folder's `finance_report.md`. Precision 94% pooled (50 of 53
answered); refusal of no-answer questions 5/5 for every role; leaks 0.

## What would fix each cause

| Cause | Planned change | How it will be checked |
|---|---|---|
| Wrong answer when one side of a comparison is missing | Refuse any comparison whose answer says a figure is "not provided" or "not in the evidence" | Re-run on a fresh set (set 4) with code frozen first |
| Company-name pages crowd out the right page (Home Depot) | Tag chunks by company so a per-company search cannot be filled by boilerplate | Same fresh set; keep v14 and v15 numbers as the "before" |
| Over-strict citation check on correct answers | Diagnose n21 and n04 first; relax only what the diagnosis supports | Count correct-but-refused before and after |
| Planted instruction lines | Drop instruction-like lines before the model reads them | The strict expected failure in `tests/test_adversarial.py` flips to a pass |

Not done and why: the fixes change `answer.py`, so they come after the numbers above are public and the code is
frozen; changing code first would remove the clean before/after comparison.