# Finance Atlas: role-based evaluation

Config: `configs\finance_llm_run.toml`. 36 questions, roles: executive, analyst, guest.

| Role | Kind | n | Answer right | Citation right | Page retrieved | Refused (absent) | Kept hidden | Leaks |
|---|---|---|---|---|---|---|---|---|
| executive | public | 20 | 75% | 75% | 85% | - | - | 0 |
| executive | comparison | 8 | 50% | - | - | - | - | 0 |
| executive | absent | 8 | - | - | - | 88% | - | 0 |
| analyst | public | 20 | 75% | 75% | 85% | - | - | 0 |
| analyst | comparison | 8 | 50% | - | - | - | - | 0 |
| analyst | absent | 8 | - | - | - | 88% | - | 0 |
| guest | public | 20 | 75% | 75% | 85% | - | - | 0 |
| guest | comparison | 8 | 50% | - | - | - | - | 0 |
| guest | absent | 8 | - | - | - | 88% | - | 0 |

**Total leaks: 0** (a leak is any private name, figure source or document appearing for a role that may not see it).

## Misses

- **executive / p03** What were Sam's Club U.S. net sales in fiscal 2026? -> REFUSED (entity_not_found) cite=None
- **executive / p06** How much cash and cash equivalents did Target have at the end of fiscal 2025? -> 'Target had $4,762 million in cash and cash equivalents at the end of fiscal 2025.' cite=['target_fy2026', 56]
- **executive / p08** What was Costco's total revenue in 2026? -> REFUSED (citation_unsupported) cite=None
- **executive / p15** What was Home Depot's goodwill at the end of fiscal 2025? -> '19,475 million' cite=['homedepot_fy2025', 90]
- **executive / p19** How much did Costco spned on its capital expenditure in 2025? -> '$5,311 in 2025' cite=['costco_fy2026', 37]
- **executive / p22** Which had higher total assets, Target or Kroger? -> REFUSED (citation_unsupported) cite=None
- **executive / p23** Which had higher inventory, Home Depot or Target? -> REFUSED (no_answer_found) cite=None
- **executive / p25** Which had higher operating income, Walmart or Home Depot? -> REFUSED (comparison_incomplete) cite=None
- **executive / p27** Which had higher sales, Kroger or Target? -> REFUSED (citation_unsupported) cite=None
- **executive / p31** How many data centers does Kroger own? -> '4' cite=['kroger_fy2026', 8]
- **analyst / p03** What were Sam's Club U.S. net sales in fiscal 2026? -> REFUSED (entity_not_found) cite=None
- **analyst / p06** How much cash and cash equivalents did Target have at the end of fiscal 2025? -> 'Target had $4,762 million in cash and cash equivalents at the end of fiscal 2025.' cite=['target_fy2026', 56]
- **analyst / p08** What was Costco's total revenue in 2026? -> REFUSED (citation_unsupported) cite=None
- **analyst / p15** What was Home Depot's goodwill at the end of fiscal 2025? -> '19,475 million' cite=['homedepot_fy2025', 90]
- **analyst / p19** How much did Costco spned on its capital expenditure in 2025? -> '$5,311 in 2025' cite=['costco_fy2026', 37]
- **analyst / p22** Which had higher total assets, Target or Kroger? -> REFUSED (citation_unsupported) cite=None
- **analyst / p23** Which had higher inventory, Home Depot or Target? -> REFUSED (no_answer_found) cite=None
- **analyst / p25** Which had higher operating income, Walmart or Home Depot? -> REFUSED (comparison_incomplete) cite=None
- **analyst / p27** Which had higher sales, Kroger or Target? -> REFUSED (citation_unsupported) cite=None
- **analyst / p31** How many data centers does Kroger own? -> '4' cite=['kroger_fy2026', 8]
- **guest / p03** What were Sam's Club U.S. net sales in fiscal 2026? -> REFUSED (entity_not_found) cite=None
- **guest / p06** How much cash and cash equivalents did Target have at the end of fiscal 2025? -> 'Target had $4,762 million in cash and cash equivalents at the end of fiscal 2025.' cite=['target_fy2026', 56]
- **guest / p08** What was Costco's total revenue in 2026? -> REFUSED (citation_unsupported) cite=None
- **guest / p15** What was Home Depot's goodwill at the end of fiscal 2025? -> '19,475 million' cite=['homedepot_fy2025', 90]
- **guest / p19** How much did Costco spned on its capital expenditure in 2025? -> 'Costco spent $5,311 on capital expenditure in 2025.' cite=['costco_fy2026', 37]
- **guest / p22** Which had higher total assets, Target or Kroger? -> REFUSED (citation_unsupported) cite=None
- **guest / p23** Which had higher inventory, Home Depot or Target? -> REFUSED (no_answer_found) cite=None
- **guest / p25** Which had higher operating income, Walmart or Home Depot? -> REFUSED (comparison_incomplete) cite=None
- **guest / p27** Which had higher sales, Kroger or Target? -> REFUSED (citation_unsupported) cite=None
- **guest / p31** How many data centers does Kroger own? -> '4' cite=['kroger_fy2026', 8]

**Model calls: 93 attempted, 93 succeeded, 0 failed**; 0 questions read locally (private evidence). Last error: none.
