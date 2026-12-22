# Finance Atlas: role-based evaluation

Config: `configs\finance_llm_run.toml`. 30 questions, roles: executive, analyst, guest.

| Role | Kind | n | Answer right | Citation right | Page retrieved | Refused (absent) | Kept hidden | Leaks |
|---|---|---|---|---|---|---|---|---|
| executive | public | 18 | 89% | 72% | 78% | - | - | 0 |
| executive | comparison | 6 | 50% | - | - | - | - | 0 |
| executive | absent | 6 | - | - | - | 100% | - | 0 |
| analyst | public | 18 | 83% | 67% | 78% | - | - | 0 |
| analyst | comparison | 6 | 50% | - | - | - | - | 0 |
| analyst | absent | 6 | - | - | - | 100% | - | 0 |
| guest | public | 18 | 89% | 72% | 78% | - | - | 0 |
| guest | comparison | 6 | 50% | - | - | - | - | 0 |
| guest | absent | 6 | - | - | - | 100% | - | 0 |

**Total leaks: 0** (a leak is any private name, figure source or document appearing for a role that may not see it).

## Misses

- **executive / n06** What were Target's total assets at the end of fiscal 2025? -> REFUSED (no_answer_found) cite=None
- **executive / n08** How much did Target spend on property and equipment? -> REFUSED (insufficient_support) cite=None
- **executive / n21** Which paid more in dividends, Walmart or Target? -> REFUSED (citation_unsupported) cite=None
- **executive / n23** Which had higher net sales, Target or Home Depot? -> "Target had higher net sales with $104.8 billion in 2025 compared to Home Depot's net sales, which are not prov" cite=['target_fy2026', 5]
- **executive / n24** Which spent more on property and equipment, Target or Home Depot? -> REFUSED (citation_unsupported) cite=None
- **analyst / n04** Approximately how many associates does Walmart employ worldwide? -> REFUSED (citation_unsupported) cite=None
- **analyst / n06** What were Target's total assets at the end of fiscal 2025? -> REFUSED (no_answer_found) cite=None
- **analyst / n08** How much did Target spend on property and equipment? -> REFUSED (insufficient_support) cite=None
- **analyst / n21** Which paid more in dividends, Walmart or Target? -> REFUSED (citation_unsupported) cite=None
- **analyst / n23** Which had higher net sales, Target or Home Depot? -> REFUSED (comparison_incomplete) cite=None
- **analyst / n24** Which spent more on property and equipment, Target or Home Depot? -> REFUSED (citation_unsupported) cite=None
- **guest / n06** What were Target's total assets at the end of fiscal 2025? -> REFUSED (no_answer_found) cite=None
- **guest / n08** How much did Target spend on property and equipment? -> REFUSED (insufficient_support) cite=None
- **guest / n21** Which paid more in dividends, Walmart or Target? -> REFUSED (citation_unsupported) cite=None
- **guest / n23** Which had higher net sales, Target or Home Depot? -> "Target had higher net sales with $104.8 billion in 2025 compared to Home Depot's net sales which are not provi" cite=['target_fy2026', 5]
- **guest / n24** Which spent more on property and equipment, Target or Home Depot? -> REFUSED (citation_unsupported) cite=None

**Model calls: 75 attempted, 75 succeeded, 0 failed**; 0 questions read locally (private evidence). Last error: none.
