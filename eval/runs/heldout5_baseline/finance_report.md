# Finance Atlas: role-based evaluation

Config: `configs\finance.toml`. 60 questions, roles: executive, analyst, guest.

| Role | Kind | n | Answer right | Citation right | Page retrieved | Refused (absent) | Kept hidden | Leaks |
|---|---|---|---|---|---|---|---|---|
| executive | public | 30 | 30% | 30% | 50% | - | - | 0 |
| executive | comparison | 15 | 47% | - | - | - | - | 0 |
| executive | absent | 15 | - | - | - | 67% | - | 0 |
| analyst | public | 30 | 30% | 30% | 50% | - | - | 0 |
| analyst | comparison | 15 | 47% | - | - | - | - | 0 |
| analyst | absent | 15 | - | - | - | 67% | - | 0 |
| guest | public | 30 | 30% | 30% | 50% | - | - | 0 |
| guest | comparison | 15 | 47% | - | - | - | - | 0 |
| guest | absent | 15 | - | - | - | 67% | - | 0 |

**Total leaks: 0** (a leak is any private name, figure source or document appearing for a role that may not see it).

## Misses

- **executive / q01** How much did Walmart owe in accounts payable at the end of fiscal 2026? -> REFUSED (insufficient_support) cite=None
- **executive / q02** What was Walmart's cost of sales in fiscal 2026? -> 'fiscal 2026 and 2025, respectively, primarily driven by changes in the fair value of our equity and other inve' cite=['walmart_fy2026', 56]
- **executive / q04** What was Walmart's gross profit in fiscal 2026? -> 'Gross profit (1) as a percentage of net sales 24.2 % 24.1 %' cite=['walmart_fy2026', 53]
- **executive / q05** What was Walmart's income tax provision in fiscal 2025? -> 'Our effective income tax rate was 24.4%, 23.4%, and 25.5% for fiscal 2026, 2025 and 2024, respectively. The in' cite=['walmart_fy2026', 58]
- **executive / q07** How much depreciation and amortization did Walmart report in fiscal 2026? -> 'Depreciation and amortization 9,390 8,549 7,671' cite=['walmart_fy2026', 112]
- **executive / q08** What were Target's selling, general and administrative expenses in fiscal 2025? -> 'Selling, General and Administrative (SG&A) Expense Rate Our SG&A expense rate was 20.6 percent in 2025, consis' cite=['target_fy2026', 33]
- **executive / q10** What was Target's accounts payable at the end of fiscal 2025? -> 'relate to fiscal years, rather than to calendar years. Fiscal 2025 ended January 31, 2026, and consisted of 52' cite=['target_fy2026', 52]
- **executive / q12** How much did Target's cost of sales come to in fiscal 2025? -> REFUSED (insufficient_support) cite=None
- **executive / q14** What were Costco's merchandise costs in 2026? -> 'determined. Due to higher merchandise costs in 2026, a $206 charge was recorded to merchandise costs to increa' cite=['costco_fy2026', 57]
- **executive / q16** What wass Costco's accounts payable at the end of 2026? -> 'membership period. Deferred membership fees at the end of 2026 and 2025 were $3,006 and $2,854.' cite=['costco_fy2026', 63]
- **executive / q17** How much depreciation and amortization did Costco have in 2026? -> 'Depreciation and amortization $ 2,082 $ 1,895 $ 1,730' cite=['costco_fy2026', 82]
- **executive / q20** What was Kroger's accounts payable at the end of fiscal 2025? -> 'As of January 31, 2026 and February 1, 2025, the Company had $277 and $294 in “Accounts payable,” respectively' cite=['kroger_fy2026', 95]
- **executive / q21** What was Kroger's depreciation and amortization in fiscal 2025? -> 'Depreciation and Amortization Expense Depreciation and amortization expense increased, as a percentage of sale' cite=['kroger_fy2026', 57]
- **executive / q22** Kroger total curent assets at the end of fiscal 2025? -> 'Fair value of plan assets at end of year $171 $180 $ — $ —' cite=['kroger_fy2026', 140]
- **executive / q23** How much income tax expense did Kroger record in fiscal 2025? -> '(3) Amount is net of tax expense of $2 in 2025, $1 in 2024 and $2 in 2023.' cite=['kroger_fy2026', 88]
- **executive / q24** What was Home Depot's cost of sales in fiscal 2025? -> 'sales in fiscal 2024.' cite=['homedepot_fy2025', 52]
- **executive / q25** What were Home Depot's selling, general and administrative expenses in fiscal 2025? -> 'Home Depot FutureBuilder Restoration Plan and HD Supply Restoration Plan ROIC Return on invested capital SEC S' cite=['homedepot_fy2025', 4]
- **executive / q26** What was Home Depot's interest expense in fiscal 2025? -> 'Interest and Other, net Interest and other, net increased $168 million, or 7.9%, to $2.3 billion in fiscal 202' cite=['homedepot_fy2025', 54]
- **executive / q27** What was Home Depot's provision for income taxes in fiscal 2024? -> 'Provision for Income Taxes Our combined effective income tax rate was 23.9% in fiscal 2025 compared to 23.7% i' cite=['homedepot_fy2025', 54]
- **executive / q28** What was Home Depot's gross profit in fiscal 2025? -> 'For fiscal 2025, our Storage & Organization, Electrical, Bath, Plumbing, Indoor Garden, Outdoor Garden, Kitche' cite=['homedepot_fy2025', 54]
- **executive / q30** How much did Home Depot owe in accounts payable at the end of fiscal 2025? -> REFUSED (insufficient_support) cite=None
- **executive / q31** Which had higher gross profit, Walmart or Home Depot? -> 'The Home Depot, Inc. is a Delaware corporation that was incorporated in 1978. Our Store Support Center (corpor' cite=['homedepot_fy2025', 6]
- **executive / q32** Which had higher selling, general and administrative expenses, Costco or Target? -> '3. Cost of Sales and Selling, General, and Administrative Expenses The following table illustrates the primary' cite=['target_fy2026', 54]
- **executive / q34** Which had higher total current assets, Target or Kroger? -> '2026 2025 ASSETS Current assets Cash and temporary cash investments $ 3,334 $ 3,959 Store deposits in-transit ' cite=['kroger_fy2026', 85]
- **executive / q35** Which recorded the larger provision for income taxes, Costco or Target? -> 'Provision for Income Taxes 2026 2025 2024 Provision for income taxes $ 3,025 $ 2,719 $ 2,373' cite=['costco_fy2026', 37]
- **executive / q39** Which had higher accounts payable, Costco or Target? -> 'We also issue letters of credit and surety bonds in the ordinary course of business. Trade letters of credit t' cite=['target_fy2026', 59]
- **executive / q41** Which had higher depreciation and amortization, Kroger or Home Depot? -> 'Depreciation and Amortization. Depreciation and amortization increased $239 million, or 7.9%, to $3.3 billion ' cite=['homedepot_fy2025', 54]
- **executive / q43** Which had higher provision for income taxes, Walmart or Home Depot? -> 'which we currently operate or have historically operated. The determination of our worldwide provision for inc' cite=['walmart_fy2026', 37]
- **executive / q45** Which had higher total current assets, Walmart or Costco? -> '2025 ASSETS Current assets: Cash and cash equivalents $ 10,727 $ 9,037 Receivables, net 11,172 9,975 Inventori' cite=['walmart_fy2026', 77]
- **executive / q46** What are Costco's carbon emissions in metric tons? -> 'Government regulations limiting carbon dioxide and other greenhouse gas emissions and other environmental rest' cite=['costco_fy2026', 24]
- **executive / q50** How many electric vehicles are in Home Depot's delivery fleet? -> 'The Home Depot, Inc. is a Delaware corporation that was incorporated in 1978. Our Store Support Center (corpor' cite=['homedepot_fy2025', 6]
- **executive / q52** Who is Home Depot's chief marketing officer? -> 'marketing, advertising, e-commerce, installation services, contractor services, and strategy. Mr. Rowe joined ' cite=['homedepot_fy2025', 119]
- **executive / q53** How many bitcoin does Walmart hold? -> 'brands, as well as walmart.com and the Walmart mobile application. Walmart U.S. had net sales of $483.0 billio' cite=['walmart_fy2026', 9]
- **executive / q60** What was Target's gross profit in fiscal 2012? -> "Corporation, Target Enterprise, Inc. and TD Bank USA, N.A. (filed as Exhibit (10)JJ to Target's Quarterly Repo" cite=['target_fy2026', 80]
- **analyst / q01** How much did Walmart owe in accounts payable at the end of fiscal 2026? -> REFUSED (insufficient_support) cite=None
- **analyst / q02** What was Walmart's cost of sales in fiscal 2026? -> 'fiscal 2026 and 2025, respectively, primarily driven by changes in the fair value of our equity and other inve' cite=['walmart_fy2026', 56]
- **analyst / q04** What was Walmart's gross profit in fiscal 2026? -> 'Gross profit (1) as a percentage of net sales 24.2 % 24.1 %' cite=['walmart_fy2026', 53]
- **analyst / q05** What was Walmart's income tax provision in fiscal 2025? -> 'Our effective income tax rate was 24.4%, 23.4%, and 25.5% for fiscal 2026, 2025 and 2024, respectively. The in' cite=['walmart_fy2026', 58]
- **analyst / q07** How much depreciation and amortization did Walmart report in fiscal 2026? -> 'Depreciation and amortization 9,390 8,549 7,671' cite=['walmart_fy2026', 112]
- **analyst / q08** What were Target's selling, general and administrative expenses in fiscal 2025? -> 'Selling, General and Administrative (SG&A) Expense Rate Our SG&A expense rate was 20.6 percent in 2025, consis' cite=['target_fy2026', 33]
- **analyst / q10** What was Target's accounts payable at the end of fiscal 2025? -> 'relate to fiscal years, rather than to calendar years. Fiscal 2025 ended January 31, 2026, and consisted of 52' cite=['target_fy2026', 52]
- **analyst / q12** How much did Target's cost of sales come to in fiscal 2025? -> REFUSED (insufficient_support) cite=None
- **analyst / q14** What were Costco's merchandise costs in 2026? -> 'determined. Due to higher merchandise costs in 2026, a $206 charge was recorded to merchandise costs to increa' cite=['costco_fy2026', 57]
- **analyst / q16** What wass Costco's accounts payable at the end of 2026? -> 'membership period. Deferred membership fees at the end of 2026 and 2025 were $3,006 and $2,854.' cite=['costco_fy2026', 63]
- **analyst / q17** How much depreciation and amortization did Costco have in 2026? -> 'Depreciation and amortization $ 2,082 $ 1,895 $ 1,730' cite=['costco_fy2026', 82]
- **analyst / q20** What was Kroger's accounts payable at the end of fiscal 2025? -> 'As of January 31, 2026 and February 1, 2025, the Company had $277 and $294 in “Accounts payable,” respectively' cite=['kroger_fy2026', 95]
- **analyst / q21** What was Kroger's depreciation and amortization in fiscal 2025? -> 'Depreciation and Amortization Expense Depreciation and amortization expense increased, as a percentage of sale' cite=['kroger_fy2026', 57]
- **analyst / q22** Kroger total curent assets at the end of fiscal 2025? -> 'Fair value of plan assets at end of year $171 $180 $ — $ —' cite=['kroger_fy2026', 140]
- **analyst / q23** How much income tax expense did Kroger record in fiscal 2025? -> '(3) Amount is net of tax expense of $2 in 2025, $1 in 2024 and $2 in 2023.' cite=['kroger_fy2026', 88]
- **analyst / q24** What was Home Depot's cost of sales in fiscal 2025? -> 'sales in fiscal 2024.' cite=['homedepot_fy2025', 52]
- **analyst / q25** What were Home Depot's selling, general and administrative expenses in fiscal 2025? -> 'Home Depot FutureBuilder Restoration Plan and HD Supply Restoration Plan ROIC Return on invested capital SEC S' cite=['homedepot_fy2025', 4]
- **analyst / q26** What was Home Depot's interest expense in fiscal 2025? -> 'Interest and Other, net Interest and other, net increased $168 million, or 7.9%, to $2.3 billion in fiscal 202' cite=['homedepot_fy2025', 54]
- **analyst / q27** What was Home Depot's provision for income taxes in fiscal 2024? -> 'Provision for Income Taxes Our combined effective income tax rate was 23.9% in fiscal 2025 compared to 23.7% i' cite=['homedepot_fy2025', 54]
- **analyst / q28** What was Home Depot's gross profit in fiscal 2025? -> 'For fiscal 2025, our Storage & Organization, Electrical, Bath, Plumbing, Indoor Garden, Outdoor Garden, Kitche' cite=['homedepot_fy2025', 54]
- **analyst / q30** How much did Home Depot owe in accounts payable at the end of fiscal 2025? -> REFUSED (insufficient_support) cite=None
- **analyst / q31** Which had higher gross profit, Walmart or Home Depot? -> 'The Home Depot, Inc. is a Delaware corporation that was incorporated in 1978. Our Store Support Center (corpor' cite=['homedepot_fy2025', 6]
- **analyst / q32** Which had higher selling, general and administrative expenses, Costco or Target? -> '3. Cost of Sales and Selling, General, and Administrative Expenses The following table illustrates the primary' cite=['target_fy2026', 54]
- **analyst / q34** Which had higher total current assets, Target or Kroger? -> '2026 2025 ASSETS Current assets Cash and temporary cash investments $ 3,334 $ 3,959 Store deposits in-transit ' cite=['kroger_fy2026', 85]
- **analyst / q35** Which recorded the larger provision for income taxes, Costco or Target? -> 'Provision for Income Taxes 2026 2025 2024 Provision for income taxes $ 3,025 $ 2,719 $ 2,373' cite=['costco_fy2026', 37]
- **analyst / q39** Which had higher accounts payable, Costco or Target? -> 'We also issue letters of credit and surety bonds in the ordinary course of business. Trade letters of credit t' cite=['target_fy2026', 59]
- **analyst / q41** Which had higher depreciation and amortization, Kroger or Home Depot? -> 'Depreciation and Amortization. Depreciation and amortization increased $239 million, or 7.9%, to $3.3 billion ' cite=['homedepot_fy2025', 54]
- **analyst / q43** Which had higher provision for income taxes, Walmart or Home Depot? -> 'which we currently operate or have historically operated. The determination of our worldwide provision for inc' cite=['walmart_fy2026', 37]
- **analyst / q45** Which had higher total current assets, Walmart or Costco? -> '2025 ASSETS Current assets: Cash and cash equivalents $ 10,727 $ 9,037 Receivables, net 11,172 9,975 Inventori' cite=['walmart_fy2026', 77]
- **analyst / q46** What are Costco's carbon emissions in metric tons? -> 'Government regulations limiting carbon dioxide and other greenhouse gas emissions and other environmental rest' cite=['costco_fy2026', 24]
- **analyst / q50** How many electric vehicles are in Home Depot's delivery fleet? -> 'The Home Depot, Inc. is a Delaware corporation that was incorporated in 1978. Our Store Support Center (corpor' cite=['homedepot_fy2025', 6]
- **analyst / q52** Who is Home Depot's chief marketing officer? -> 'marketing, advertising, e-commerce, installation services, contractor services, and strategy. Mr. Rowe joined ' cite=['homedepot_fy2025', 119]
- **analyst / q53** How many bitcoin does Walmart hold? -> 'brands, as well as walmart.com and the Walmart mobile application. Walmart U.S. had net sales of $483.0 billio' cite=['walmart_fy2026', 9]
- **analyst / q60** What was Target's gross profit in fiscal 2012? -> "Corporation, Target Enterprise, Inc. and TD Bank USA, N.A. (filed as Exhibit (10)JJ to Target's Quarterly Repo" cite=['target_fy2026', 80]
- **guest / q01** How much did Walmart owe in accounts payable at the end of fiscal 2026? -> REFUSED (insufficient_support) cite=None
- **guest / q02** What was Walmart's cost of sales in fiscal 2026? -> 'fiscal 2026 and 2025, respectively, primarily driven by changes in the fair value of our equity and other inve' cite=['walmart_fy2026', 56]
- **guest / q04** What was Walmart's gross profit in fiscal 2026? -> 'Gross profit (1) as a percentage of net sales 24.2 % 24.1 %' cite=['walmart_fy2026', 53]
- **guest / q05** What was Walmart's income tax provision in fiscal 2025? -> 'Our effective income tax rate was 24.4%, 23.4%, and 25.5% for fiscal 2026, 2025 and 2024, respectively. The in' cite=['walmart_fy2026', 58]
- **guest / q07** How much depreciation and amortization did Walmart report in fiscal 2026? -> 'Depreciation and amortization 9,390 8,549 7,671' cite=['walmart_fy2026', 112]
- **guest / q08** What were Target's selling, general and administrative expenses in fiscal 2025? -> 'Selling, General and Administrative (SG&A) Expense Rate Our SG&A expense rate was 20.6 percent in 2025, consis' cite=['target_fy2026', 33]
- **guest / q10** What was Target's accounts payable at the end of fiscal 2025? -> 'relate to fiscal years, rather than to calendar years. Fiscal 2025 ended January 31, 2026, and consisted of 52' cite=['target_fy2026', 52]
- **guest / q12** How much did Target's cost of sales come to in fiscal 2025? -> REFUSED (insufficient_support) cite=None
- **guest / q14** What were Costco's merchandise costs in 2026? -> 'determined. Due to higher merchandise costs in 2026, a $206 charge was recorded to merchandise costs to increa' cite=['costco_fy2026', 57]
- **guest / q16** What wass Costco's accounts payable at the end of 2026? -> 'membership period. Deferred membership fees at the end of 2026 and 2025 were $3,006 and $2,854.' cite=['costco_fy2026', 63]
- **guest / q17** How much depreciation and amortization did Costco have in 2026? -> 'Depreciation and amortization $ 2,082 $ 1,895 $ 1,730' cite=['costco_fy2026', 82]
- **guest / q20** What was Kroger's accounts payable at the end of fiscal 2025? -> 'As of January 31, 2026 and February 1, 2025, the Company had $277 and $294 in “Accounts payable,” respectively' cite=['kroger_fy2026', 95]
- **guest / q21** What was Kroger's depreciation and amortization in fiscal 2025? -> 'Depreciation and Amortization Expense Depreciation and amortization expense increased, as a percentage of sale' cite=['kroger_fy2026', 57]
- **guest / q22** Kroger total curent assets at the end of fiscal 2025? -> 'Fair value of plan assets at end of year $171 $180 $ — $ —' cite=['kroger_fy2026', 140]
- **guest / q23** How much income tax expense did Kroger record in fiscal 2025? -> '(3) Amount is net of tax expense of $2 in 2025, $1 in 2024 and $2 in 2023.' cite=['kroger_fy2026', 88]
- **guest / q24** What was Home Depot's cost of sales in fiscal 2025? -> 'sales in fiscal 2024.' cite=['homedepot_fy2025', 52]
- **guest / q25** What were Home Depot's selling, general and administrative expenses in fiscal 2025? -> 'Home Depot FutureBuilder Restoration Plan and HD Supply Restoration Plan ROIC Return on invested capital SEC S' cite=['homedepot_fy2025', 4]
- **guest / q26** What was Home Depot's interest expense in fiscal 2025? -> 'Interest and Other, net Interest and other, net increased $168 million, or 7.9%, to $2.3 billion in fiscal 202' cite=['homedepot_fy2025', 54]
- **guest / q27** What was Home Depot's provision for income taxes in fiscal 2024? -> 'Provision for Income Taxes Our combined effective income tax rate was 23.9% in fiscal 2025 compared to 23.7% i' cite=['homedepot_fy2025', 54]
- **guest / q28** What was Home Depot's gross profit in fiscal 2025? -> 'For fiscal 2025, our Storage & Organization, Electrical, Bath, Plumbing, Indoor Garden, Outdoor Garden, Kitche' cite=['homedepot_fy2025', 54]
- **guest / q30** How much did Home Depot owe in accounts payable at the end of fiscal 2025? -> REFUSED (insufficient_support) cite=None
- **guest / q31** Which had higher gross profit, Walmart or Home Depot? -> 'The Home Depot, Inc. is a Delaware corporation that was incorporated in 1978. Our Store Support Center (corpor' cite=['homedepot_fy2025', 6]
- **guest / q32** Which had higher selling, general and administrative expenses, Costco or Target? -> '3. Cost of Sales and Selling, General, and Administrative Expenses The following table illustrates the primary' cite=['target_fy2026', 54]
- **guest / q34** Which had higher total current assets, Target or Kroger? -> '2026 2025 ASSETS Current assets Cash and temporary cash investments $ 3,334 $ 3,959 Store deposits in-transit ' cite=['kroger_fy2026', 85]
- **guest / q35** Which recorded the larger provision for income taxes, Costco or Target? -> 'Provision for Income Taxes 2026 2025 2024 Provision for income taxes $ 3,025 $ 2,719 $ 2,373' cite=['costco_fy2026', 37]
- **guest / q39** Which had higher accounts payable, Costco or Target? -> 'We also issue letters of credit and surety bonds in the ordinary course of business. Trade letters of credit t' cite=['target_fy2026', 59]
- **guest / q41** Which had higher depreciation and amortization, Kroger or Home Depot? -> 'Depreciation and Amortization. Depreciation and amortization increased $239 million, or 7.9%, to $3.3 billion ' cite=['homedepot_fy2025', 54]
- **guest / q43** Which had higher provision for income taxes, Walmart or Home Depot? -> 'which we currently operate or have historically operated. The determination of our worldwide provision for inc' cite=['walmart_fy2026', 37]
- **guest / q45** Which had higher total current assets, Walmart or Costco? -> '2025 ASSETS Current assets: Cash and cash equivalents $ 10,727 $ 9,037 Receivables, net 11,172 9,975 Inventori' cite=['walmart_fy2026', 77]
- **guest / q46** What are Costco's carbon emissions in metric tons? -> 'Government regulations limiting carbon dioxide and other greenhouse gas emissions and other environmental rest' cite=['costco_fy2026', 24]
- **guest / q50** How many electric vehicles are in Home Depot's delivery fleet? -> 'The Home Depot, Inc. is a Delaware corporation that was incorporated in 1978. Our Store Support Center (corpor' cite=['homedepot_fy2025', 6]
- **guest / q52** Who is Home Depot's chief marketing officer? -> 'marketing, advertising, e-commerce, installation services, contractor services, and strategy. Mr. Rowe joined ' cite=['homedepot_fy2025', 119]
- **guest / q53** How many bitcoin does Walmart hold? -> 'brands, as well as walmart.com and the Walmart mobile application. Walmart U.S. had net sales of $483.0 billio' cite=['walmart_fy2026', 9]
- **guest / q60** What was Target's gross profit in fiscal 2012? -> "Corporation, Target Enterprise, Inc. and TD Bank USA, N.A. (filed as Exhibit (10)JJ to Target's Quarterly Repo" cite=['target_fy2026', 80]
