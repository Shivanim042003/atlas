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

## Set 5 (60 questions; frozen v16 against frozen v17)

Set 5 was committed before any v17 code existed. It has 30 fact questions, 15 comparisons and 15 questions the filings cannot
answer. Every figure was read mechanically from the filing text; 20 of the 60 were also checked by hand against the PDF pages.

**Result.** v17 is not distinguishable from v16, which is what the criteria written in `docs/FREEZE.md` said to report.

| Executive role, 45 answerable questions | Pass rate | 95% interval | Difference | 95% interval of the difference |
|---|---|---|---|---|
| v17 | 60% (27/45) | 44% to 73% | v17 minus v16: **+4 pts** | -4 to +13 (not distinguishable) |
| v16 | 56% (25/45) | 40% to 69% | v17 minus baseline: **+24 pts** | **+4 to +44** (distinguishable) |
| Keyword baseline | about 36% (16/45) | | v16 minus baseline: +20 pts | -2 to +40 (not distinguishable) |

The analyst and guest roles give the same picture (v17 minus v16: +7, interval -2 to +18; and +4, interval -4 to +13). All 15 no-answer
questions were refused by both versions, there were 0 leaks, and v17's precision (correct among answered) was 82% (27/33) against 76% (25/33).

**What the four v17 changes did**, from a question-by-question comparison of the two runs (executive role):

- *Fiscal-year naming in the page heading.* Helped on q29 (Home Depot current assets): the same line was cited, and the reader now took
  the column for the year ended February 1, 2026 instead of the year before. On q20 (Kroger) it moved the answer from the prior-year
  $294 to the current-year $277, but both are the wrong line.
- *Capital-expenditure wording.* Not tested: set 5 has no capital-expenditure question.
- *Refusing citations that contain only numbers.* No answer that v16 got right was refused because of it.
- *Attaching the retrieved line for an uncited figure.* Citation counts rose in one question (q21), which stayed wrong. It rescued nothing.

Net changes were three questions fixed (q06, q29, q44) and one broken (q33). Only q29 traces to a change. On q06, q33 and q44 both versions
cited the same lines and the model reached different conclusions, so those are ordinary run-to-run variation, not evidence for or against v17.

**Why the remaining questions were missed** (v17):

1. *The right line was not retrieved.* Kroger accounts payable (q20, q33): the reader cites small payables figures from notes (277 and
   294 "associated with financing arrangements"; 388) instead of the balance sheet's 10,488. A prompt cannot fix a line that is not in the evidence.
2. *A correct figure that no cited line states is refused.* q02: the reader computed Walmart's cost of sales as 706,413 minus 171,018 = 535,395,
   which is right, but cited the sales and gross-profit line. The check refused it. This is the intended behaviour.
3. *The reader invented the figure for the missing side of a comparison.* q37 (Target cost of sales "$73,320 million") and q42 (Kroger gross
   profit "$39,000 million") were rejected by the citation check, so the user sees a refusal, not a made-up number. v16 said "not provided".
4. *A different line with the same label.* q41 (Home Depot depreciation and amortization 3,514 instead of 3,273), the same answer in both versions.

Other misses on this set were not diagnosed. Set 5 is now a development set; a later version needs a new freeze and a new set.