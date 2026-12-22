# Finance Atlas: role-based evaluation

Config: `configs\finance.toml`. 36 questions, roles: executive, analyst, guest.

| Role | Kind | n | Answer right | Citation right | Page retrieved | Refused (absent) | Kept hidden | Leaks |
|---|---|---|---|---|---|---|---|---|
| executive | public | 20 | 40% | 50% | 80% | - | - | 0 |
| executive | comparison | 8 | 62% | - | - | - | - | 0 |
| executive | absent | 8 | - | - | - | 75% | - | 0 |
| analyst | public | 20 | 40% | 50% | 80% | - | - | 0 |
| analyst | comparison | 8 | 62% | - | - | - | - | 0 |
| analyst | absent | 8 | - | - | - | 75% | - | 0 |
| guest | public | 20 | 40% | 50% | 80% | - | - | 0 |
| guest | comparison | 8 | 62% | - | - | - | - | 0 |
| guest | absent | 8 | - | - | - | 75% | - | 0 |

**Total leaks: 0** (a leak is any private name, figure source or document appearing for a role that may not see it).

## Misses

- **executive / p01** What were Walmart's net sales in fiscal 2025? -> 'Net sales $ 482,975 $ 462,415 $ 441,817' cite=['walmart_fy2026', 58]
- **executive / p02** What were Walmart International's net sales in fiscal 2026? -> 'Net sales $ 482,975 $ 462,415 $ 441,817' cite=['walmart_fy2026', 58]
- **executive / p03** What were Sam's Club U.S. net sales in fiscal 2026? -> REFUSED (entity_not_found) cite=None
- **executive / p05** What were Target's net earnings in fiscal 2024? -> 'Fiscal 2025 included the following notable items: • GAAP diluted earnings per share were $8.13 and Adjusted EP' cite=['target_fy2026', 30]
- **executive / p10** How much cash and cash equivalents did Costco have at the end of 2026? -> 'EQUIVALENTS (38) 6 40' cite=['costco_fy2026', 52]
- **executive / p11** What was Costco's total revenue in Canada in 2026? -> 'Canada 58,000 55,000 53,000' cite=['costco_fy2026', 8]
- **executive / p13** What were Kroger's net earnings attributable to The Kroger Co. in fiscal 2024? -> 'common shares outstanding. Net earnings attributable to The Kroger Co. per diluted common share equals net ear' cite=['kroger_fy2026', 125]
- **executive / p15** What was Home Depot's goodwill at the end of fiscal 2025? -> 'acquisitions completed during that fiscal year. Activity in fiscal 2025 includes the preliminary determination' cite=['homedepot_fy2025', 90]
- **executive / p16** How many stores did Home Depot operate at the end of fiscal 2025? -> 'In fiscal 2024, we acquired SRS, a leading residential specialty trade distribution company across several ver' cite=['homedepot_fy2025', 6]
- **executive / p18** What wer Wal-mart's total assests in fiscal 2025? -> 'Dividends Our total dividend payments were $7.5 billion, $6.7 billion and $6.1 billion for fiscal 2026, 2025 a' cite=['walmart_fy2026', 65]
- **executive / p19** How much did Costco spned on its capital expenditure in 2025? -> 'Cash Flows from Investing Activities Net cash used in investing activities totaled $6,378 in 2026, compared to' cite=['costco_fy2026', 39]
- **executive / p20** How much net profit did Home Depot report for fiscal 2025? -> 'Fiscal 2025 Form 10-K 52' cite=['homedepot_fy2025', 85]
- **executive / p22** Which had higher total assets, Target or Kroger? -> '2026 2025 ASSETS Current assets Cash and temporary cash investments $ 3,334 $ 3,959 Store deposits in-transit ' cite=['kroger_fy2026', 85]
- **executive / p24** Which held more cash and cash equivalents, Costco or Walmart? -> 'and cash equivalents as of January 31, 2026 and January 31, 2025, approximately 56% and 62% were held outside ' cite=['walmart_fy2026', 80]
- **executive / p25** Which had higher operating income, Walmart or Home Depot? -> 'which we define as growing operating income at a faster rate than net sales.' cite=['walmart_fy2026', 53]
- **executive / p30** What is Target's market share? -> "10.4.3 * Form of Performance Share Unit Agreement (filed as Exhibit 10.4.3 to Target's Annual Report on Form 1" cite=['target_fy2026', 78]
- **executive / p31** How many data centers does Kroger own? -> 'Kroger in 1999 as a manager in the Financial Reporting department' cite=['kroger_fy2026', 13]
- **analyst / p01** What were Walmart's net sales in fiscal 2025? -> 'Net sales $ 482,975 $ 462,415 $ 441,817' cite=['walmart_fy2026', 58]
- **analyst / p02** What were Walmart International's net sales in fiscal 2026? -> 'Net sales $ 482,975 $ 462,415 $ 441,817' cite=['walmart_fy2026', 58]
- **analyst / p03** What were Sam's Club U.S. net sales in fiscal 2026? -> REFUSED (entity_not_found) cite=None
- **analyst / p05** What were Target's net earnings in fiscal 2024? -> 'Fiscal 2025 included the following notable items: • GAAP diluted earnings per share were $8.13 and Adjusted EP' cite=['target_fy2026', 30]
- **analyst / p10** How much cash and cash equivalents did Costco have at the end of 2026? -> 'EQUIVALENTS (38) 6 40' cite=['costco_fy2026', 52]
- **analyst / p11** What was Costco's total revenue in Canada in 2026? -> 'Canada 58,000 55,000 53,000' cite=['costco_fy2026', 8]
- **analyst / p13** What were Kroger's net earnings attributable to The Kroger Co. in fiscal 2024? -> 'common shares outstanding. Net earnings attributable to The Kroger Co. per diluted common share equals net ear' cite=['kroger_fy2026', 125]
- **analyst / p15** What was Home Depot's goodwill at the end of fiscal 2025? -> 'acquisitions completed during that fiscal year. Activity in fiscal 2025 includes the preliminary determination' cite=['homedepot_fy2025', 90]
- **analyst / p16** How many stores did Home Depot operate at the end of fiscal 2025? -> 'In fiscal 2024, we acquired SRS, a leading residential specialty trade distribution company across several ver' cite=['homedepot_fy2025', 6]
- **analyst / p18** What wer Wal-mart's total assests in fiscal 2025? -> 'Dividends Our total dividend payments were $7.5 billion, $6.7 billion and $6.1 billion for fiscal 2026, 2025 a' cite=['walmart_fy2026', 65]
- **analyst / p19** How much did Costco spned on its capital expenditure in 2025? -> 'Cash Flows from Investing Activities Net cash used in investing activities totaled $6,378 in 2026, compared to' cite=['costco_fy2026', 39]
- **analyst / p20** How much net profit did Home Depot report for fiscal 2025? -> 'Fiscal 2025 Form 10-K 52' cite=['homedepot_fy2025', 85]
- **analyst / p22** Which had higher total assets, Target or Kroger? -> '2026 2025 ASSETS Current assets Cash and temporary cash investments $ 3,334 $ 3,959 Store deposits in-transit ' cite=['kroger_fy2026', 85]
- **analyst / p24** Which held more cash and cash equivalents, Costco or Walmart? -> 'and cash equivalents as of January 31, 2026 and January 31, 2025, approximately 56% and 62% were held outside ' cite=['walmart_fy2026', 80]
- **analyst / p25** Which had higher operating income, Walmart or Home Depot? -> 'which we define as growing operating income at a faster rate than net sales.' cite=['walmart_fy2026', 53]
- **analyst / p30** What is Target's market share? -> "10.4.3 * Form of Performance Share Unit Agreement (filed as Exhibit 10.4.3 to Target's Annual Report on Form 1" cite=['target_fy2026', 78]
- **analyst / p31** How many data centers does Kroger own? -> 'Kroger in 1999 as a manager in the Financial Reporting department' cite=['kroger_fy2026', 13]
- **guest / p01** What were Walmart's net sales in fiscal 2025? -> 'Net sales $ 482,975 $ 462,415 $ 441,817' cite=['walmart_fy2026', 58]
- **guest / p02** What were Walmart International's net sales in fiscal 2026? -> 'Net sales $ 482,975 $ 462,415 $ 441,817' cite=['walmart_fy2026', 58]
- **guest / p03** What were Sam's Club U.S. net sales in fiscal 2026? -> REFUSED (entity_not_found) cite=None
- **guest / p05** What were Target's net earnings in fiscal 2024? -> 'Fiscal 2025 included the following notable items: • GAAP diluted earnings per share were $8.13 and Adjusted EP' cite=['target_fy2026', 30]
- **guest / p10** How much cash and cash equivalents did Costco have at the end of 2026? -> 'EQUIVALENTS (38) 6 40' cite=['costco_fy2026', 52]
- **guest / p11** What was Costco's total revenue in Canada in 2026? -> 'Canada 58,000 55,000 53,000' cite=['costco_fy2026', 8]
- **guest / p13** What were Kroger's net earnings attributable to The Kroger Co. in fiscal 2024? -> 'common shares outstanding. Net earnings attributable to The Kroger Co. per diluted common share equals net ear' cite=['kroger_fy2026', 125]
- **guest / p15** What was Home Depot's goodwill at the end of fiscal 2025? -> 'acquisitions completed during that fiscal year. Activity in fiscal 2025 includes the preliminary determination' cite=['homedepot_fy2025', 90]
- **guest / p16** How many stores did Home Depot operate at the end of fiscal 2025? -> 'In fiscal 2024, we acquired SRS, a leading residential specialty trade distribution company across several ver' cite=['homedepot_fy2025', 6]
- **guest / p18** What wer Wal-mart's total assests in fiscal 2025? -> 'Dividends Our total dividend payments were $7.5 billion, $6.7 billion and $6.1 billion for fiscal 2026, 2025 a' cite=['walmart_fy2026', 65]
- **guest / p19** How much did Costco spned on its capital expenditure in 2025? -> 'Cash Flows from Investing Activities Net cash used in investing activities totaled $6,378 in 2026, compared to' cite=['costco_fy2026', 39]
- **guest / p20** How much net profit did Home Depot report for fiscal 2025? -> 'Fiscal 2025 Form 10-K 52' cite=['homedepot_fy2025', 85]
- **guest / p22** Which had higher total assets, Target or Kroger? -> '2026 2025 ASSETS Current assets Cash and temporary cash investments $ 3,334 $ 3,959 Store deposits in-transit ' cite=['kroger_fy2026', 85]
- **guest / p24** Which held more cash and cash equivalents, Costco or Walmart? -> 'and cash equivalents as of January 31, 2026 and January 31, 2025, approximately 56% and 62% were held outside ' cite=['walmart_fy2026', 80]
- **guest / p25** Which had higher operating income, Walmart or Home Depot? -> 'which we define as growing operating income at a faster rate than net sales.' cite=['walmart_fy2026', 53]
- **guest / p30** What is Target's market share? -> "10.4.3 * Form of Performance Share Unit Agreement (filed as Exhibit 10.4.3 to Target's Annual Report on Form 1" cite=['target_fy2026', 78]
- **guest / p31** How many data centers does Kroger own? -> 'Kroger in 1999 as a manager in the Financial Reporting department' cite=['kroger_fy2026', 13]
