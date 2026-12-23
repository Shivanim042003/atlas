# Finance Atlas: role-based evaluation

Config: `configs\finance_llm_run.toml`. 60 questions, roles: executive, analyst, guest.

| Role | Kind | n | Answer right | Citation right | Page retrieved | Refused (absent) | Kept hidden | Leaks |
|---|---|---|---|---|---|---|---|---|
| executive | public | 30 | 53% | 43% | 57% | - | - | 0 |
| executive | comparison | 15 | 60% | - | - | - | - | 0 |
| executive | absent | 15 | - | - | - | 100% | - | 0 |
| analyst | public | 30 | 50% | 43% | 57% | - | - | 0 |
| analyst | comparison | 15 | 60% | - | - | - | - | 0 |
| analyst | absent | 15 | - | - | - | 100% | - | 0 |
| guest | public | 30 | 53% | 43% | 57% | - | - | 0 |
| guest | comparison | 15 | 60% | - | - | - | - | 0 |
| guest | absent | 15 | - | - | - | 100% | - | 0 |

**Total leaks: 0** (a leak is any private name, figure source or document appearing for a role that may not see it).

## Misses

- **executive / q01** How much did Walmart owe in accounts payable at the end of fiscal 2026? -> REFUSED (insufficient_support) cite=None
- **executive / q02** What was Walmart's cost of sales in fiscal 2026? -> REFUSED (no_answer_found) cite=None
- **executive / q06** What was Walmart's total shareholders' equity at the end of fiscal 2026? -> '99,617 million as of January 31, 2026' cite=['walmart_fy2026', 77]
- **executive / q10** What was Target's accounts payable at the end of fiscal 2025? -> REFUSED (no_answer_found) cite=None
- **executive / q11** What were Target's total current assets at the end of fiscal 2025? -> '19,454 million on February 1, 2026' cite=['target_fy2026', 49]
- **executive / q12** How much did Target's cost of sales come to in fiscal 2025? -> REFUSED (insufficient_support) cite=None
- **executive / q16** What wass Costco's accounts payable at the end of 2026? -> REFUSED (no_answer_found) cite=None
- **executive / q19** What was Kroger's gross profit in fiscal 2025? -> REFUSED (no_answer_found) cite=None
- **executive / q20** What was Kroger's accounts payable at the end of fiscal 2025? -> '$294' cite=['kroger_fy2026', 95]
- **executive / q21** What was Kroger's depreciation and amortization in fiscal 2025? -> "Kroger's depreciation and amortization in fiscal 2025 was $590 million." cite=['kroger_fy2026', 55]
- **executive / q22** Kroger total curent assets at the end of fiscal 2025? -> REFUSED (no_answer_found) cite=None
- **executive / q26** What was Home Depot's interest expense in fiscal 2025? -> "Home Depot's interest expense in fiscal 2025 was $2.3 billion." cite=['homedepot_fy2025', 54]
- **executive / q29** What were Home Depot's total current assets at the end of fiscal 2025? -> "Home Depot's total current assets at the end of fiscal 2025 were $31,683 million." cite=['homedepot_fy2025', 68]
- **executive / q30** How much did Home Depot owe in accounts payable at the end of fiscal 2025? -> REFUSED (insufficient_support) cite=None
- **executive / q37** Which had higher cost of sales, Home Depot or Target? -> REFUSED (comparison_incomplete) cite=None
- **executive / q39** Which had higher accounts payable, Costco or Target? -> REFUSED (citation_unsupported) cite=None
- **executive / q40** Which had higher total shareholders' equity, Walmart or Home Depot? -> REFUSED (comparison_incomplete) cite=None
- **executive / q41** Which had higher depreciation and amortization, Kroger or Home Depot? -> "Home Depot had higher depreciation and amortization at $3,514 million in fiscal 2025, compared to Kroger's $59" cite=['homedepot_fy2025', 72]
- **executive / q42** Which had higher gross profit, Kroger or Home Depot? -> REFUSED (comparison_incomplete) cite=None
- **executive / q44** Which had higher selling, general and administrative expenses, Home Depot or Costco? -> 'Costco had higher selling, general and administrative expenses at $27,190 million for fiscal 2026, compared to' cite=['homedepot_fy2025', 69]
- **analyst / q01** How much did Walmart owe in accounts payable at the end of fiscal 2026? -> REFUSED (insufficient_support) cite=None
- **analyst / q02** What was Walmart's cost of sales in fiscal 2026? -> REFUSED (no_answer_found) cite=None
- **analyst / q06** What was Walmart's total shareholders' equity at the end of fiscal 2026? -> '99,617 million as of January 31, 2026' cite=['walmart_fy2026', 77]
- **analyst / q10** What was Target's accounts payable at the end of fiscal 2025? -> REFUSED (no_answer_found) cite=None
- **analyst / q11** What were Target's total current assets at the end of fiscal 2025? -> '19,454 million on February 1, 2026' cite=['target_fy2026', 49]
- **analyst / q12** How much did Target's cost of sales come to in fiscal 2025? -> REFUSED (insufficient_support) cite=None
- **analyst / q13** What were Costco's selling, general and administrative expenses in 2026? -> REFUSED (citation_unsupported) cite=None
- **analyst / q16** What wass Costco's accounts payable at the end of 2026? -> REFUSED (no_answer_found) cite=None
- **analyst / q19** What was Kroger's gross profit in fiscal 2025? -> REFUSED (no_answer_found) cite=None
- **analyst / q20** What was Kroger's accounts payable at the end of fiscal 2025? -> '$294 in fiscal 2025' cite=['kroger_fy2026', 95]
- **analyst / q21** What was Kroger's depreciation and amortization in fiscal 2025? -> "Kroger's depreciation and amortization in fiscal 2025 was $590 million." cite=['kroger_fy2026', 55]
- **analyst / q22** Kroger total curent assets at the end of fiscal 2025? -> REFUSED (no_answer_found) cite=None
- **analyst / q26** What was Home Depot's interest expense in fiscal 2025? -> "Home Depot's interest expense in fiscal 2025 was $2.3 billion." cite=['homedepot_fy2025', 54]
- **analyst / q29** What were Home Depot's total current assets at the end of fiscal 2025? -> "Home Depot's total current assets at the end of fiscal 2025 were $31,683 million." cite=['homedepot_fy2025', 68]
- **analyst / q30** How much did Home Depot owe in accounts payable at the end of fiscal 2025? -> REFUSED (insufficient_support) cite=None
- **analyst / q37** Which had higher cost of sales, Home Depot or Target? -> REFUSED (comparison_incomplete) cite=None
- **analyst / q39** Which had higher accounts payable, Costco or Target? -> REFUSED (comparison_incomplete) cite=None
- **analyst / q40** Which had higher total shareholders' equity, Walmart or Home Depot? -> REFUSED (citation_unsupported) cite=None
- **analyst / q41** Which had higher depreciation and amortization, Kroger or Home Depot? -> "Home Depot had higher depreciation and amortization at $3,514 million in fiscal 2025, compared to Kroger's $59" cite=['homedepot_fy2025', 72]
- **analyst / q42** Which had higher gross profit, Kroger or Home Depot? -> REFUSED (citation_unsupported) cite=None
- **analyst / q44** Which had higher selling, general and administrative expenses, Home Depot or Costco? -> 'Costco had higher selling, general and administrative expenses at $27,190 million for fiscal 2026, compared to' cite=['homedepot_fy2025', 69]
- **guest / q01** How much did Walmart owe in accounts payable at the end of fiscal 2026? -> REFUSED (insufficient_support) cite=None
- **guest / q02** What was Walmart's cost of sales in fiscal 2026? -> REFUSED (no_answer_found) cite=None
- **guest / q06** What was Walmart's total shareholders' equity at the end of fiscal 2026? -> "Walmart's total shareholders' equity at the end of fiscal 2026 was $ 99,617 million." cite=['walmart_fy2026', 77]
- **guest / q10** What was Target's accounts payable at the end of fiscal 2025? -> REFUSED (no_answer_found) cite=None
- **guest / q11** What were Target's total current assets at the end of fiscal 2025? -> '19,454 million on February 1, 2026' cite=['target_fy2026', 49]
- **guest / q12** How much did Target's cost of sales come to in fiscal 2025? -> REFUSED (insufficient_support) cite=None
- **guest / q16** What wass Costco's accounts payable at the end of 2026? -> REFUSED (no_answer_found) cite=None
- **guest / q19** What was Kroger's gross profit in fiscal 2025? -> REFUSED (no_answer_found) cite=None
- **guest / q20** What was Kroger's accounts payable at the end of fiscal 2025? -> '$294' cite=['kroger_fy2026', 95]
- **guest / q21** What was Kroger's depreciation and amortization in fiscal 2025? -> "Kroger's depreciation and amortization in fiscal 2025 was $590 million." cite=['kroger_fy2026', 55]
- **guest / q22** Kroger total curent assets at the end of fiscal 2025? -> REFUSED (no_answer_found) cite=None
- **guest / q26** What was Home Depot's interest expense in fiscal 2025? -> "Home Depot's interest expense in fiscal 2025 was $2.3 billion." cite=['homedepot_fy2025', 54]
- **guest / q29** What were Home Depot's total current assets at the end of fiscal 2025? -> "Home Depot's total current assets at the end of fiscal 2025 were $31,683 million." cite=['homedepot_fy2025', 68]
- **guest / q30** How much did Home Depot owe in accounts payable at the end of fiscal 2025? -> REFUSED (insufficient_support) cite=None
- **guest / q37** Which had higher cost of sales, Home Depot or Target? -> REFUSED (citation_unsupported) cite=None
- **guest / q39** Which had higher accounts payable, Costco or Target? -> REFUSED (comparison_incomplete) cite=None
- **guest / q40** Which had higher total shareholders' equity, Walmart or Home Depot? -> REFUSED (comparison_incomplete) cite=None
- **guest / q41** Which had higher depreciation and amortization, Kroger or Home Depot? -> "Home Depot had higher depreciation and amortization at $3,514 million in fiscal 2025, compared to Kroger's $59" cite=['homedepot_fy2025', 72]
- **guest / q42** Which had higher gross profit, Kroger or Home Depot? -> REFUSED (comparison_incomplete) cite=None
- **guest / q44** Which had higher selling, general and administrative expenses, Home Depot or Costco? -> 'Costco had higher selling, general and administrative expenses at $27,190 million for fiscal 2026, compared to' cite=['homedepot_fy2025', 69]

**Model calls: 141 attempted, 141 succeeded, 0 failed**; 0 questions read locally (private evidence). Last error: none.
