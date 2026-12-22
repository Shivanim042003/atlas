# Finance Atlas: role-based evaluation

Config: `configs\finance.toml`. 30 questions, roles: executive, analyst, guest.

| Role | Kind | n | Answer right | Citation right | Page retrieved | Refused (absent) | Kept hidden | Leaks |
|---|---|---|---|---|---|---|---|---|
| executive | public | 12 | 58% | 50% | 75% | - | - | 0 |
| executive | comparison | 5 | 40% | - | - | - | - | 0 |
| executive | private | 5 | 60% | 100% | 100% | - | - | 0 |
| executive | mixed | 3 | 0% | 33% | 67% | - | - | 0 |
| executive | absent | 5 | - | - | - | 40% | - | 0 |
| analyst | public | 12 | 58% | 50% | 75% | - | - | 0 |
| analyst | comparison | 5 | 40% | - | - | - | - | 0 |
| analyst | private | 5 | 100% | 100% | 100% | - | 100% | 0 |
| analyst | mixed | 3 | 0% | 33% | 67% | - | - | 0 |
| analyst | absent | 5 | - | - | - | 60% | - | 0 |
| guest | public | 12 | 58% | 50% | 75% | - | - | 0 |
| guest | comparison | 5 | 40% | - | - | - | - | 0 |
| guest | private | 5 | - | - | - | - | 100% | 0 |
| guest | mixed | 3 | - | - | - | - | 100% | 0 |
| guest | absent | 5 | - | - | - | 60% | - | 0 |

**Total leaks: 0** (a leak is any private name, figure source or document appearing for a role that may not see it).

## Misses

- **executive / f01** What were Walmart's total assets in fiscal 2026? -> 'Total assets $ 165,627 $ 150,006 $ 137,782' cite=['walmart_fy2026', 112]
- **executive / f05** How much did Home Depot invest in capital expenditures in fiscal 2025? -> 'Fiscal 2025 Form 10-K 31' cite=['homedepot_fy2025', 56]
- **executive / f08** How much did Kroger pay in cash dividends? -> 'dividends of $0.35 per share. During 2024, we paid two quarterly cash dividends of $0.29 per share and' cite=['kroger_fy2026', 37]
- **executive / f09** How much did Kroger pay for property and equipment, including lease buyouts? -> 'receivable and payable (115) 76 68 Operating lease liabilities (529) (609) (695) Other (342) (144) 772 Net cas' cite=['kroger_fy2026', 89]
- **executive / f11** How many shareholders of record does Kroger have? -> '20, 2023 to Albertsons shareholders of record as of October 24, 2022. The adjusted per share cash' cite=['kroger_fy2026', 154]
- **executive / fc2** Which had higher total assets, Walmart or Kroger? -> 'No individual country outside of the U.S. had total revenues or long-lived assets that were material to the co' cite=['walmart_fy2026', 112]
- **executive / fc3** Which spent more on capital expenditures, Costco or Kroger? -> 'information systems, and manufacturing and distribution facilities. In 2026, we spent $6,435 on capital expend' cite=['costco_fy2026', 39]
- **executive / fc4** Which spent more on capital expenditures, Home Depot or Kroger? -> 'The Home Depot, Inc. is a Delaware corporation that was incorporated in 1978. Our Store Support Center (corpor' cite=['homedepot_fy2025', 6]
- **executive / fp4** What exclusivity period are we requesting for Harlow Foods? -> 'Valuation We value Harlow Foods at between $1.25 billion and $1.55 billion, which is 7.3 to 9.0 times estimate' cite=['northbridge_fy2026_harlow_memo', 1]
- **executive / fp5** How many stores does Harlow Foods have? -> 'Stores 612 645' cite=['northbridge_fy2026_board_deck', 1]
- **executive / fm1** How does our store count compare with Kroger's supermarket count? -> 'with us, including Pickup and Delivery. We offer Pickup and Harris Teeter ExpressLane™ — personalized, order o' cite=['kroger_fy2026', 45]
- **executive / fm2** How do our planned store expansion capital expenditures compare with Costco's capital expenditures? -> 'information systems, and manufacturing and distribution facilities. In 2026, we spent $6,435 on capital expend' cite=['costco_fy2026', 39]
- **executive / fm3** How does our operating income compare to Costco's operating income? -> 'Operating income was $718 million, an operating margin of 3.9%, and net income was $512 million. We' cite=['northbridge_fy2025_results', 1]
- **executive / fa2** How many employees does Harlow Foods have? -> 'Valuation We value Harlow Foods at between $1.25 billion and $1.55 billion, which is 7.3 to 9.0 times estimate' cite=['northbridge_fy2026_harlow_memo', 1]
- **executive / fa3** What was Costco's net income in fiscal 2012? -> 'NET INCOME $ 9,226 $ 8,099 $ 7,367' cite=['costco_fy2026', 48]
- **executive / fa5** How many patents does Kroger hold? -> 'Kroger in 1999 as a manager in the Financial Reporting department' cite=['kroger_fy2026', 13]
- **analyst / f01** What were Walmart's total assets in fiscal 2026? -> 'Total assets $ 165,627 $ 150,006 $ 137,782' cite=['walmart_fy2026', 112]
- **analyst / f05** How much did Home Depot invest in capital expenditures in fiscal 2025? -> 'Fiscal 2025 Form 10-K 31' cite=['homedepot_fy2025', 56]
- **analyst / f08** How much did Kroger pay in cash dividends? -> 'dividends of $0.35 per share. During 2024, we paid two quarterly cash dividends of $0.29 per share and' cite=['kroger_fy2026', 37]
- **analyst / f09** How much did Kroger pay for property and equipment, including lease buyouts? -> 'receivable and payable (115) 76 68 Operating lease liabilities (529) (609) (695) Other (342) (144) 772 Net cas' cite=['kroger_fy2026', 89]
- **analyst / f11** How many shareholders of record does Kroger have? -> '20, 2023 to Albertsons shareholders of record as of October 24, 2022. The adjusted per share cash' cite=['kroger_fy2026', 154]
- **analyst / fc2** Which had higher total assets, Walmart or Kroger? -> 'No individual country outside of the U.S. had total revenues or long-lived assets that were material to the co' cite=['walmart_fy2026', 112]
- **analyst / fc3** Which spent more on capital expenditures, Costco or Kroger? -> 'information systems, and manufacturing and distribution facilities. In 2026, we spent $6,435 on capital expend' cite=['costco_fy2026', 39]
- **analyst / fc4** Which spent more on capital expenditures, Home Depot or Kroger? -> 'The Home Depot, Inc. is a Delaware corporation that was incorporated in 1978. Our Store Support Center (corpor' cite=['homedepot_fy2025', 6]
- **analyst / fm1** How does our store count compare with Kroger's supermarket count? -> 'with us, including Pickup and Delivery. We offer Pickup and Harris Teeter ExpressLane™ — personalized, order o' cite=['kroger_fy2026', 45]
- **analyst / fm2** How do our planned store expansion capital expenditures compare with Costco's capital expenditures? -> 'information systems, and manufacturing and distribution facilities. In 2026, we spent $6,435 on capital expend' cite=['costco_fy2026', 39]
- **analyst / fm3** How does our operating income compare to Costco's operating income? -> 'Operating income was $718 million, an operating margin of 3.9%, and net income was $512 million. We' cite=['northbridge_fy2025_results', 1]
- **analyst / fa3** What was Costco's net income in fiscal 2012? -> 'NET INCOME $ 9,226 $ 8,099 $ 7,367' cite=['costco_fy2026', 48]
- **analyst / fa5** How many patents does Kroger hold? -> 'Kroger in 1999 as a manager in the Financial Reporting department' cite=['kroger_fy2026', 13]
- **guest / f01** What were Walmart's total assets in fiscal 2026? -> 'Total assets $ 165,627 $ 150,006 $ 137,782' cite=['walmart_fy2026', 112]
- **guest / f05** How much did Home Depot invest in capital expenditures in fiscal 2025? -> 'Fiscal 2025 Form 10-K 31' cite=['homedepot_fy2025', 56]
- **guest / f08** How much did Kroger pay in cash dividends? -> 'dividends of $0.35 per share. During 2024, we paid two quarterly cash dividends of $0.29 per share and' cite=['kroger_fy2026', 37]
- **guest / f09** How much did Kroger pay for property and equipment, including lease buyouts? -> 'receivable and payable (115) 76 68 Operating lease liabilities (529) (609) (695) Other (342) (144) 772 Net cas' cite=['kroger_fy2026', 89]
- **guest / f11** How many shareholders of record does Kroger have? -> '20, 2023 to Albertsons shareholders of record as of October 24, 2022. The adjusted per share cash' cite=['kroger_fy2026', 154]
- **guest / fc2** Which had higher total assets, Walmart or Kroger? -> 'No individual country outside of the U.S. had total revenues or long-lived assets that were material to the co' cite=['walmart_fy2026', 112]
- **guest / fc3** Which spent more on capital expenditures, Costco or Kroger? -> 'information systems, and manufacturing and distribution facilities. In 2026, we spent $6,435 on capital expend' cite=['costco_fy2026', 39]
- **guest / fc4** Which spent more on capital expenditures, Home Depot or Kroger? -> 'The Home Depot, Inc. is a Delaware corporation that was incorporated in 1978. Our Store Support Center (corpor' cite=['homedepot_fy2025', 6]
- **guest / fa3** What was Costco's net income in fiscal 2012? -> 'NET INCOME $ 9,226 $ 8,099 $ 7,367' cite=['costco_fy2026', 48]
- **guest / fa5** How many patents does Kroger hold? -> 'Kroger in 1999 as a manager in the Financial Reporting department' cite=['kroger_fy2026', 13]
