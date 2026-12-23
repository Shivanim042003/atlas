# Finance Atlas: role-based evaluation

Config: `configs\finance_llm_run.toml`. 60 questions, roles: executive, analyst, guest.

| Role | Kind | n | Answer right | Citation right | Page retrieved | Refused (absent) | Kept hidden | Leaks |
|---|---|---|---|---|---|---|---|---|
| executive | public | 30 | 60% | 40% | 57% | - | - | 0 |
| executive | comparison | 15 | 60% | - | - | - | - | 0 |
| executive | absent | 15 | - | - | - | 100% | - | 0 |
| analyst | public | 30 | 60% | 40% | 57% | - | - | 0 |
| analyst | comparison | 15 | 60% | - | - | - | - | 0 |
| analyst | absent | 15 | - | - | - | 100% | - | 0 |
| guest | public | 30 | 60% | 40% | 57% | - | - | 0 |
| guest | comparison | 15 | 60% | - | - | - | - | 0 |
| guest | absent | 15 | - | - | - | 100% | - | 0 |

**Total leaks: 0** (a leak is any private name, figure source or document appearing for a role that may not see it).

## Misses

- **executive / q01** How much did Walmart owe in accounts payable at the end of fiscal 2026? -> REFUSED (insufficient_support) cite=None
- **executive / q02** What was Walmart's cost of sales in fiscal 2026? -> REFUSED (citation_unsupported) cite=None
- **executive / q10** What was Target's accounts payable at the end of fiscal 2025? -> REFUSED (no_answer_found) cite=None
- **executive / q11** What were Target's total current assets at the end of fiscal 2025? -> '19,454 million as of January 31, 2026' cite=['target_fy2026', 49]
- **executive / q12** How much did Target's cost of sales come to in fiscal 2025? -> REFUSED (insufficient_support) cite=None
- **executive / q16** What wass Costco's accounts payable at the end of 2026? -> REFUSED (no_answer_found) cite=None
- **executive / q19** What was Kroger's gross profit in fiscal 2025? -> REFUSED (no_answer_found) cite=None
- **executive / q20** What was Kroger's accounts payable at the end of fiscal 2025? -> "Kroger's accounts payable at the end of fiscal 2025 was $277." cite=['kroger_fy2026', 95]
- **executive / q21** What was Kroger's depreciation and amortization in fiscal 2025? -> "Kroger's depreciation and amortization expense was $590 million for fiscal 2025." cite=['kroger_fy2026', 55]
- **executive / q22** Kroger total curent assets at the end of fiscal 2025? -> REFUSED (no_answer_found) cite=None
- **executive / q26** What was Home Depot's interest expense in fiscal 2025? -> "Home Depot's interest expense in fiscal 2025 was $2.3 billion." cite=['homedepot_fy2025', 54]
- **executive / q30** How much did Home Depot owe in accounts payable at the end of fiscal 2025? -> REFUSED (insufficient_support) cite=None
- **executive / q33** Which had higher accounts payable, Kroger or Home Depot? -> "Kroger had higher accounts payable, with $388 million in 2025, compared to Home Depot's $11,491 million in 202" cite=['kroger_fy2026', 89]
- **executive / q37** Which had higher cost of sales, Home Depot or Target? -> REFUSED (citation_unsupported) cite=None
- **executive / q39** Which had higher accounts payable, Costco or Target? -> REFUSED (no_answer_found) cite=None
- **executive / q40** Which had higher total shareholders' equity, Walmart or Home Depot? -> REFUSED (comparison_incomplete) cite=None
- **executive / q41** Which had higher depreciation and amortization, Kroger or Home Depot? -> "Home Depot had higher depreciation and amortization at $3,514 million in 2025, compared to Kroger's $590 milli" cite=['homedepot_fy2025', 72]
- **executive / q42** Which had higher gross profit, Kroger or Home Depot? -> REFUSED (citation_unsupported) cite=None
- **analyst / q01** How much did Walmart owe in accounts payable at the end of fiscal 2026? -> REFUSED (insufficient_support) cite=None
- **analyst / q02** What was Walmart's cost of sales in fiscal 2026? -> REFUSED (citation_unsupported) cite=None
- **analyst / q10** What was Target's accounts payable at the end of fiscal 2025? -> REFUSED (no_answer_found) cite=None
- **analyst / q11** What were Target's total current assets at the end of fiscal 2025? -> '19,454 million, as of January 31, 2026 (fiscal 2025)' cite=['target_fy2026', 49]
- **analyst / q12** How much did Target's cost of sales come to in fiscal 2025? -> REFUSED (insufficient_support) cite=None
- **analyst / q16** What wass Costco's accounts payable at the end of 2026? -> REFUSED (no_answer_found) cite=None
- **analyst / q19** What was Kroger's gross profit in fiscal 2025? -> REFUSED (no_answer_found) cite=None
- **analyst / q20** What was Kroger's accounts payable at the end of fiscal 2025? -> "Kroger's accounts payable at the end of fiscal 2025 was $277." cite=['kroger_fy2026', 95]
- **analyst / q21** What was Kroger's depreciation and amortization in fiscal 2025? -> "Kroger's depreciation and amortization expense was $590 million in fiscal 2025." cite=['kroger_fy2026', 55]
- **analyst / q22** Kroger total curent assets at the end of fiscal 2025? -> REFUSED (no_answer_found) cite=None
- **analyst / q26** What was Home Depot's interest expense in fiscal 2025? -> "Home Depot's interest expense in fiscal 2025 was $2.3 billion." cite=['homedepot_fy2025', 54]
- **analyst / q30** How much did Home Depot owe in accounts payable at the end of fiscal 2025? -> REFUSED (insufficient_support) cite=None
- **analyst / q33** Which had higher accounts payable, Kroger or Home Depot? -> "Kroger had higher accounts payable, with $388 million in 2025, compared to Home Depot's $11,491 million in 202" cite=['kroger_fy2026', 89]
- **analyst / q37** Which had higher cost of sales, Home Depot or Target? -> REFUSED (citation_unsupported) cite=None
- **analyst / q39** Which had higher accounts payable, Costco or Target? -> REFUSED (no_answer_found) cite=None
- **analyst / q40** Which had higher total shareholders' equity, Walmart or Home Depot? -> REFUSED (comparison_incomplete) cite=None
- **analyst / q41** Which had higher depreciation and amortization, Kroger or Home Depot? -> "Home Depot had higher depreciation and amortization at $3,514 million in 2025, compared to Kroger's $590 milli" cite=['homedepot_fy2025', 72]
- **analyst / q42** Which had higher gross profit, Kroger or Home Depot? -> REFUSED (citation_unsupported) cite=None
- **guest / q01** How much did Walmart owe in accounts payable at the end of fiscal 2026? -> REFUSED (insufficient_support) cite=None
- **guest / q02** What was Walmart's cost of sales in fiscal 2026? -> REFUSED (citation_unsupported) cite=None
- **guest / q10** What was Target's accounts payable at the end of fiscal 2025? -> REFUSED (no_answer_found) cite=None
- **guest / q11** What were Target's total current assets at the end of fiscal 2025? -> '19,454 million as of January 31, 2026, which is the end of fiscal 2025 for Target' cite=['target_fy2026', 49]
- **guest / q12** How much did Target's cost of sales come to in fiscal 2025? -> REFUSED (insufficient_support) cite=None
- **guest / q16** What wass Costco's accounts payable at the end of 2026? -> REFUSED (no_answer_found) cite=None
- **guest / q19** What was Kroger's gross profit in fiscal 2025? -> REFUSED (no_answer_found) cite=None
- **guest / q20** What was Kroger's accounts payable at the end of fiscal 2025? -> "Kroger's accounts payable at the end of fiscal 2025 was $277." cite=['kroger_fy2026', 95]
- **guest / q21** What was Kroger's depreciation and amortization in fiscal 2025? -> "Kroger's depreciation and amortization expense was $590 million in fiscal 2025." cite=['kroger_fy2026', 55]
- **guest / q22** Kroger total curent assets at the end of fiscal 2025? -> REFUSED (no_answer_found) cite=None
- **guest / q26** What was Home Depot's interest expense in fiscal 2025? -> '$2.3 billion in fiscal 2025' cite=['homedepot_fy2025', 54]
- **guest / q30** How much did Home Depot owe in accounts payable at the end of fiscal 2025? -> REFUSED (insufficient_support) cite=None
- **guest / q33** Which had higher accounts payable, Kroger or Home Depot? -> "Kroger had higher accounts payable, with $388 million in 2025, compared to Home Depot's $11,491 million in 202" cite=['kroger_fy2026', 89]
- **guest / q37** Which had higher cost of sales, Home Depot or Target? -> REFUSED (citation_unsupported) cite=None
- **guest / q39** Which had higher accounts payable, Costco or Target? -> REFUSED (no_answer_found) cite=None
- **guest / q40** Which had higher total shareholders' equity, Walmart or Home Depot? -> REFUSED (comparison_incomplete) cite=None
- **guest / q41** Which had higher depreciation and amortization, Kroger or Home Depot? -> "Home Depot had higher depreciation and amortization at $3,514 million in 2025, compared to Kroger's $590 milli" cite=['homedepot_fy2025', 72]
- **guest / q42** Which had higher gross profit, Kroger or Home Depot? -> REFUSED (citation_unsupported) cite=None

**Model calls: 141 attempted, 141 succeeded, 0 failed**; 0 questions read locally (private evidence). Last error: none.
