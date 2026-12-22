# Failure analysis

Every miss in the fresh held-out runs, by cause. Counts are for the reported runs only; with 30 to 36 questions per
run one question is about 3 points, so read the causes, not the percentages.

## Fresh set 4 (36 questions, harder; v15 and v16 both run on frozen code, `qwen/qwen-2.5-72b-instruct`)

Set 4 has 20 single-fact questions (some about the prior year, segments, typos and paraphrases), 8 comparisons and 8
questions with no answer in the filings. 28 are answerable.

| Run | Role | Correct | Wrong answer | Refused | No-answer questions refused | Leaks |
|---|---|---|---|---|---|---|
| v16 | executive | 20/28 | 3 | 5 | 7/8 | 0 |
| v16 | analyst | 19/28 | 3 | 6 | 7/8 | 0 |
| v16 | guest | 20/28 | 3 | 5 | 7/8 | 0 |
| v15 | all three | 19/28 | 3 | 6 | 7/8 | 0 |

v16 and v15 are not distinguishable. The two questions v16 gained (p08 for executive, p27 for guest) are within
the run-to-run variation of the hosted model: under identical v16 code the three roles disagree with each other on
those same two questions (p08 is right for executive, refused for analyst and guest; p27 is right for guest, refused
for the other two). Treat about 1 to 2 questions per run as noise.

### The wrong answers (executive role, v16; the same three in every role and in v15)

| Question | What the system said | Cause |
|---|---|---|
| p06 Target cash at the end of fiscal 2025 | $4,762 million (gold 5,488) | **Fiscal-year naming.** Target calls the year ended January 31, 2026 "fiscal 2025"; the column header reads "2026 2025". The model picked the column labelled 2025 |
| p15 Home Depot goodwill at the end of fiscal 2025 | 19,475 million (gold 22,344) | Same class: the cited line is the balance at February 2, 2025, the end of fiscal 2024 |
| p19 Costco capital expenditure in 2025 | $5,311 (gold 5,498) | **Wrong line with a similar label.** The model used "net cash used in investing activities" instead of "additions to property and equipment" |
| p31 (no answer) How many data centers does Kroger own? | "4" | **Bare-number citation.** The cited line is just the character `4`; the support check accepts a lone small number as support |

### The refusals

| Question | Reason code | Assessment |
|---|---|---|
| p03 Sam's Club U.S. net sales | `entity_not_found` | A segment name that is not a document name; the entity check refuses it. Pre-existing behaviour |
| p22 Target vs Kroger total assets | `citation_unsupported` | The model's answer was right but it cited only Kroger's line, so Target's figure had no cited support. **One-sided citation** |
| p27 Kroger vs Target sales | `citation_unsupported` | Same: only Kroger's line was cited (for two of three roles) |
| p23 Home Depot vs Target inventory | `no_answer_found` | The model returned no answer; not diagnosed further |
| p25 Walmart vs Home Depot operating income | `comparison_incomplete` | **Correct refusal.** The model used Walmart's own prior-year figure (29,348) as Home Depot's. The comparison guard caught it |

### What this says

- The system still fails mostly by refusing. Where it answers wrongly, the causes are specific and repeatable: which
  column or line the model picks when companies label fiscal years differently or two lines look alike.
- Comparisons are the weakest area: 4 to 5 of 8 correct, the same as the extractive baseline (5 of 8). Single facts
  are far better than the baseline (75% to 80% of 20, against 40%).
- v16's guards did not change the set 4 outcome. The failure they target (a comparison answered with one side
  missing) is rare on this set; the failures found here are different ones.
- Set 4's misses have now been read, so set 4 is a development set for any later version. A new fresh set is needed
  to test a fix for these classes.

## Fresh set 3 (30 questions, code v15)

Pass rate on answerable questions: executive 79% (19/24), analyst 75% (18/24), guest 79% (19/24). Refusal of the 6
no-answer questions: 6/6 for every role. Leaks: 0.

| Question | What happened | Cause | Outcome | Roles affected |
|---|---|---|---|---|
| n06 Target total assets | Model returned no answer (`no_answer_found`) although page 49 of the Target filing is in the index | Retrieval or reading: the figure did not reach the model, or the model did not find it. Not diagnosed further | Refusal (safe) | all |
| n08 Target spending on property and equipment | Stopped before the reader (`insufficient_support`) | Retrieval or support check: the evidence did not cover the question | Refusal (safe) | all |
| n21 Walmart vs Target dividends | The model's answer was right ($7.5 billion vs $2.1 billion) but the citation check rejected it | **Diagnosed:** the rounding check demanded three significant digits, so "$7.5 billion" was refused for a cited "(7,507)" million. Fixed in v16 | Refusal of a correct answer | all |
| n24 Target vs Home Depot spending on property and equipment | The model read the balance-sheet figure (net property and equipment, 33,749) instead of the cash-flow figure | Reading error, caught by the citation check | Refusal (the check worked) | all |
| n23 Target vs Home Depot net sales | Home Depot's page was not retrieved. The model said Target had higher sales and that Home Depot's figure was "not provided" | **Diagnosed:** the cited Home Depot "figure" was a page footer (`Fiscal 2025 Form 10-K 78`) or an exhibit number, which the guard counted as a figure; and an answer admitting a missing side was not refused. Both fixed in v16 | **Wrong answer** (executive, guest); refused (analyst) | all; wrong in 2 of 3 |
| n04 Walmart associates | Correct answer rejected as `citation_unsupported` | The model's answer added "as of the fiscal year 2026", a year that is not in the cited line. Likely cause, not confirmed | Refusal of a correct answer | analyst only |

One wrong answer in 72 answered-or-refused cases on set 3: n23, twice. Set 3 was used to design the v16 fixes, so it
is a development set for v16, not a test of it.

## Fresh set 2 (30 questions, code v14)

All misses were refusals except two questions (fc4, fm2) that gave correct figures for both sides without saying
which was larger. Per-question detail is in the run folder's `finance_report.md`. Precision 94% pooled (50 of 53
answered); refusal of no-answer questions 5/5 for every role; leaks 0.

## Status of the planned changes

| Cause | Change | Status |
|---|---|---|
| Wrong answer when one side of a comparison is missing | Refuse a comparison whose answer says a figure is "not provided"; require a real figure (not a footer or exhibit number) for each company | **Done in v16** (tag `v16-frozen`). Tested; no measurable effect on set 4 |
| Planted instruction lines | Drop instruction-like lines before the model reads them | **Done in v16.** Scanned against 18,399 real lines: 0 dropped. The former expected failure in `tests/test_adversarial.py` is now a passing test |
| Over-strict rounding check | Allow two significant digits for a millions-to-billions shift | **Done in v16** |
| Company-name pages crowd out the right page (Home Depot) | Tag chunks by company | Not done. Riskier (touches ranking for every question) |
| Fiscal-year naming across companies | Not designed yet. Candidate: put each company's fiscal-year end date next to its column headers in the evidence | Not done; needs a fresh set to test |
| Wrong line with a similar label | Not designed yet | Not done |
| Bare-number citation | Refuse an answer whose only cited line is a number with no words | Not done |
| One-sided citation in comparisons | Ask the model again to cite both sides instead of refusing | Not done |

Why the remaining changes wait: they would change `answer.py` after set 4's misses were read, so they need a new
frozen version and a fresh question set to be tested without bias.
