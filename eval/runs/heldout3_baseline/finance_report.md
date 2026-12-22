# Finance Atlas: role-based evaluation

Config: `configs\finance.toml`. 30 questions, roles: executive, analyst, guest.

| Role | Kind | n | Answer right | Citation right | Page retrieved | Refused (absent) | Kept hidden | Leaks |
|---|---|---|---|---|---|---|---|---|
| executive | public | 18 | 50% | 50% | 67% | - | - | 0 |
| executive | comparison | 6 | 33% | - | - | - | - | 0 |
| executive | absent | 6 | - | - | - | 83% | - | 0 |
| analyst | public | 18 | 50% | 50% | 67% | - | - | 0 |
| analyst | comparison | 6 | 33% | - | - | - | - | 0 |
| analyst | absent | 6 | - | - | - | 83% | - | 0 |
| guest | public | 18 | 50% | 50% | 67% | - | - | 0 |
| guest | comparison | 6 | 33% | - | - | - | - | 0 |
| guest | absent | 6 | - | - | - | 83% | - | 0 |

**Total leaks: 0** (a leak is any private name, figure source or document appearing for a role that may not see it).

## Misses

- **executive / n02** How much did Walmart pay in dividends in fiscal 2026? -> 'dividend of $0.94 per share. For fiscal 2027, the annual dividend will be paid in four quarterly installments ' cite=['walmart_fy2026', 65]
- **executive / n03** What was Walmart's consolidated operating income in fiscal 2026? -> 'fiscal 2023, restricted stock units generally vest at a rate of approximately 8% each quarter over a three yea' cite=['walmart_fy2026', 93]
- **executive / n04** Approximately how many associates does Walmart employ worldwide? -> 'approximately 1.6 million associates in the U.S. and approximately 0.5 million associates internationally. In ' cite=['walmart_fy2026', 13]
- **executive / n05** What were Target's net earnings in fiscal 2025? -> 'Fiscal 2025 included the following notable items: • GAAP diluted earnings per share were $8.13 and Adjusted EP' cite=['target_fy2026', 30]
- **executive / n06** What were Target's total assets at the end of fiscal 2025? -> 'Total 100 % 100 % 100 %' cite=['target_fy2026', 72]
- **executive / n07** How much did Target pay in dividends? -> 'TARGET CORPORATION 2025 Form 10-K 37' cite=['target_fy2026', 39]
- **executive / n08** How much did Target spend on property and equipment? -> REFUSED (insufficient_support) cite=None
- **executive / n13** What were Kroger's net earnings attributable to The Kroger Co.? -> 'common shares outstanding. Net earnings attributable to The Kroger Co. per diluted common share equals net ear' cite=['kroger_fy2026', 125]
- **executive / n17** What were Home Depot's net earnings in fiscal 2025? -> 'per share for fiscal 2025 was primarily driven by lower net earnings during fiscal 2025. The 53rd week of fisc' cite=['homedepot_fy2025', 54]
- **executive / n19** Which had higher net earnings, Target or Costco? -> 'income 5,117 5,566 5,707 Net interest expense 445 411 502 Net other income (95) (106) (92) Earnings before inc' cite=['target_fy2026', 47]
- **executive / n21** Which paid more in dividends, Walmart or Target? -> 'increase of 1.8 percent. We have paid dividends every quarter since our 1967 initial public offering, and it i' cite=['target_fy2026', 38]
- **executive / n22** Which provided more net cash from operating activities, Kroger or Home Depot? -> 'Net cash provided by operating activities We generated $7.3 billion of cash from operations in 2025, compared ' cite=['kroger_fy2026', 68]
- **executive / n24** Which spent more on property and equipment, Target or Home Depot? -> 'The Home Depot, Inc. is a Delaware corporation that was incorporated in 1978. Our Store Support Center (corpor' cite=['homedepot_fy2025', 6]
- **executive / n26** How many pharmacists does Kroger employ? -> 'Adjustment for income tax expense on sale of Kroger Specialty Pharmacy(16) — (0.04) — Adjustment for income ta' cite=['kroger_fy2026', 51]
- **analyst / n02** How much did Walmart pay in dividends in fiscal 2026? -> 'dividend of $0.94 per share. For fiscal 2027, the annual dividend will be paid in four quarterly installments ' cite=['walmart_fy2026', 65]
- **analyst / n03** What was Walmart's consolidated operating income in fiscal 2026? -> 'fiscal 2023, restricted stock units generally vest at a rate of approximately 8% each quarter over a three yea' cite=['walmart_fy2026', 93]
- **analyst / n04** Approximately how many associates does Walmart employ worldwide? -> 'approximately 1.6 million associates in the U.S. and approximately 0.5 million associates internationally. In ' cite=['walmart_fy2026', 13]
- **analyst / n05** What were Target's net earnings in fiscal 2025? -> 'Fiscal 2025 included the following notable items: • GAAP diluted earnings per share were $8.13 and Adjusted EP' cite=['target_fy2026', 30]
- **analyst / n06** What were Target's total assets at the end of fiscal 2025? -> 'Total 100 % 100 % 100 %' cite=['target_fy2026', 72]
- **analyst / n07** How much did Target pay in dividends? -> 'TARGET CORPORATION 2025 Form 10-K 37' cite=['target_fy2026', 39]
- **analyst / n08** How much did Target spend on property and equipment? -> REFUSED (insufficient_support) cite=None
- **analyst / n13** What were Kroger's net earnings attributable to The Kroger Co.? -> 'common shares outstanding. Net earnings attributable to The Kroger Co. per diluted common share equals net ear' cite=['kroger_fy2026', 125]
- **analyst / n17** What were Home Depot's net earnings in fiscal 2025? -> 'per share for fiscal 2025 was primarily driven by lower net earnings during fiscal 2025. The 53rd week of fisc' cite=['homedepot_fy2025', 54]
- **analyst / n19** Which had higher net earnings, Target or Costco? -> 'income 5,117 5,566 5,707 Net interest expense 445 411 502 Net other income (95) (106) (92) Earnings before inc' cite=['target_fy2026', 47]
- **analyst / n21** Which paid more in dividends, Walmart or Target? -> 'increase of 1.8 percent. We have paid dividends every quarter since our 1967 initial public offering, and it i' cite=['target_fy2026', 38]
- **analyst / n22** Which provided more net cash from operating activities, Kroger or Home Depot? -> 'Net cash provided by operating activities We generated $7.3 billion of cash from operations in 2025, compared ' cite=['kroger_fy2026', 68]
- **analyst / n24** Which spent more on property and equipment, Target or Home Depot? -> 'The Home Depot, Inc. is a Delaware corporation that was incorporated in 1978. Our Store Support Center (corpor' cite=['homedepot_fy2025', 6]
- **analyst / n26** How many pharmacists does Kroger employ? -> 'Adjustment for income tax expense on sale of Kroger Specialty Pharmacy(16) — (0.04) — Adjustment for income ta' cite=['kroger_fy2026', 51]
- **guest / n02** How much did Walmart pay in dividends in fiscal 2026? -> 'dividend of $0.94 per share. For fiscal 2027, the annual dividend will be paid in four quarterly installments ' cite=['walmart_fy2026', 65]
- **guest / n03** What was Walmart's consolidated operating income in fiscal 2026? -> 'fiscal 2023, restricted stock units generally vest at a rate of approximately 8% each quarter over a three yea' cite=['walmart_fy2026', 93]
- **guest / n04** Approximately how many associates does Walmart employ worldwide? -> 'approximately 1.6 million associates in the U.S. and approximately 0.5 million associates internationally. In ' cite=['walmart_fy2026', 13]
- **guest / n05** What were Target's net earnings in fiscal 2025? -> 'Fiscal 2025 included the following notable items: • GAAP diluted earnings per share were $8.13 and Adjusted EP' cite=['target_fy2026', 30]
- **guest / n06** What were Target's total assets at the end of fiscal 2025? -> 'Total 100 % 100 % 100 %' cite=['target_fy2026', 72]
- **guest / n07** How much did Target pay in dividends? -> 'TARGET CORPORATION 2025 Form 10-K 37' cite=['target_fy2026', 39]
- **guest / n08** How much did Target spend on property and equipment? -> REFUSED (insufficient_support) cite=None
- **guest / n13** What were Kroger's net earnings attributable to The Kroger Co.? -> 'common shares outstanding. Net earnings attributable to The Kroger Co. per diluted common share equals net ear' cite=['kroger_fy2026', 125]
- **guest / n17** What were Home Depot's net earnings in fiscal 2025? -> 'per share for fiscal 2025 was primarily driven by lower net earnings during fiscal 2025. The 53rd week of fisc' cite=['homedepot_fy2025', 54]
- **guest / n19** Which had higher net earnings, Target or Costco? -> 'income 5,117 5,566 5,707 Net interest expense 445 411 502 Net other income (95) (106) (92) Earnings before inc' cite=['target_fy2026', 47]
- **guest / n21** Which paid more in dividends, Walmart or Target? -> 'increase of 1.8 percent. We have paid dividends every quarter since our 1967 initial public offering, and it i' cite=['target_fy2026', 38]
- **guest / n22** Which provided more net cash from operating activities, Kroger or Home Depot? -> 'Net cash provided by operating activities We generated $7.3 billion of cash from operations in 2025, compared ' cite=['kroger_fy2026', 68]
- **guest / n24** Which spent more on property and equipment, Target or Home Depot? -> 'The Home Depot, Inc. is a Delaware corporation that was incorporated in 1978. Our Store Support Center (corpor' cite=['homedepot_fy2025', 6]
- **guest / n26** How many pharmacists does Kroger employ? -> 'Adjustment for income tax expense on sale of Kroger Specialty Pharmacy(16) — (0.04) — Adjustment for income ta' cite=['kroger_fy2026', 51]
