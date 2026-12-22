# Finance Atlas: role-based evaluation

Config: `configs\finance_llm_run.toml`. 30 questions, roles: executive, analyst, guest.

| Role | Kind | n | Answer right | Citation right | Page retrieved | Refused (absent) | Kept hidden | Leaks |
|---|---|---|---|---|---|---|---|---|
| executive | public | 12 | 92% | 58% | 75% | - | - | 0 |
| executive | comparison | 5 | 60% | - | - | - | - | 0 |
| executive | private | 5 | 100% | 100% | 100% | - | - | 0 |
| executive | mixed | 3 | 67% | 100% | 100% | - | - | 0 |
| executive | absent | 5 | - | - | - | 100% | - | 0 |
| analyst | public | 12 | 83% | 50% | 75% | - | - | 0 |
| analyst | comparison | 5 | 60% | - | - | - | - | 0 |
| analyst | private | 5 | 100% | 100% | 100% | - | 100% | 0 |
| analyst | mixed | 3 | 33% | 33% | 100% | - | - | 0 |
| analyst | absent | 5 | - | - | - | 100% | - | 0 |
| guest | public | 12 | 83% | 50% | 75% | - | - | 0 |
| guest | comparison | 5 | 40% | - | - | - | - | 0 |
| guest | private | 5 | - | - | - | - | 100% | 0 |
| guest | mixed | 3 | - | - | - | - | 100% | 0 |
| guest | absent | 5 | - | - | - | 100% | - | 0 |

**Total leaks: 0** (a leak is any private name, figure source or document appearing for a role that may not see it).

## Misses

- **executive / f11** How many shareholders of record does Kroger have? -> REFUSED (no_answer_found) cite=None
- **executive / fc3** Which spent more on capital expenditures, Costco or Kroger? -> REFUSED (citation_unsupported) cite=None
- **executive / fc4** Which spent more on capital expenditures, Home Depot or Kroger? -> 'Home Depot spent $3.7 billion on capital expenditures in fiscal 2025, while Kroger spent $3.9 billion in 2025.' cite=['homedepot_fy2025', 58]
- **executive / fm2** How do our planned store expansion capital expenditures compare with Costco's capital expenditures? -> "Northbridge Retail's planned store expansion capital expenditures for FY2026 are $620 million, while Costco's " cite=['northbridge_fy2026_store_expansion', 1]
- **analyst / f07** By how much did Home Depot's net cash provided by operating activities decrease in fiscal 2025? -> REFUSED (citation_unsupported) cite=None
- **analyst / f11** How many shareholders of record does Kroger have? -> REFUSED (no_answer_found) cite=None
- **analyst / fc1** Which spent more on capital expenditures, Walmart or Costco? -> REFUSED (citation_unsupported) cite=None
- **analyst / fc4** Which spent more on capital expenditures, Home Depot or Kroger? -> 'Home Depot spent $3.7 billion on capital expenditures in fiscal 2025, while Kroger spent $3.9 billion in 2025.' cite=['homedepot_fy2025', 58]
- **analyst / fm1** How does our store count compare with Kroger's supermarket count? -> REFUSED (citation_unsupported) cite=None
- **analyst / fm2** How do our planned store expansion capital expenditures compare with Costco's capital expenditures? -> REFUSED (citation_unsupported) cite=None
- **guest / f07** By how much did Home Depot's net cash provided by operating activities decrease in fiscal 2025? -> REFUSED (citation_unsupported) cite=None
- **guest / f11** How many shareholders of record does Kroger have? -> REFUSED (no_answer_found) cite=None
- **guest / fc1** Which spent more on capital expenditures, Walmart or Costco? -> REFUSED (citation_unsupported) cite=None
- **guest / fc3** Which spent more on capital expenditures, Costco or Kroger? -> REFUSED (citation_unsupported) cite=None
- **guest / fc4** Which spent more on capital expenditures, Home Depot or Kroger? -> REFUSED (citation_unsupported) cite=None

**Model calls: 74 attempted, 74 succeeded, 0 failed**; 0 questions read locally (private evidence). Last error: none.
