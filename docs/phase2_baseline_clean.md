# Atlas slice evaluation

- Created: 2026-11-13T17:15:46Z  ·  corpus `f0f19f6aceb1`  ·  config `59c2c786883f`
- Answerer: `extractive-line-reader-v1`  ·  encoder: `hashing-1024-n345`  ·  labels: generator
- Questions: 905
- Local ANLS; not comparable to official MP-DocVQA.

## Corpus and index

- Profile `scale`: 400 documents, 700 pages, 80 restricted; entity reuse 0.35, noise level 0.0
- Questions: 865 answerable, 40 unanswerable; answerable by split {'dev': 414, 'heldout': 451}; by document type {'form': 264, 'invoice': 300, 'letter': 164, 'memo': 137}; by evidence type {'form': 628, 'prose': 137, 'table': 100}
- Distinctiveness filter: 135 of 1000 candidate questions excluded as ambiguous across documents (by document type {'form': 36, 'letter': 36, 'memo': 63}); the documents stay in the corpus as distractors.
- Index: 700 chunks, 1024-d vectors (2.867 MB), peak RSS of the evaluation process 55.9 MB
- Last ingest: 400 documents / 700 pages in 86.5 s (8.09 pages/s, 2 OCR workers, 0 failed)

## Retrieval ablations 1-2: dense vs lexical vs hybrid RRF (answerable questions)

The development split is the Phase 2 baseline; heldout is reported alongside and was not used for tuning.

### Split: dev (baseline)

| Mode | n | MRR | Page R@1 | Page R@3 | Page R@5 | Doc R@1 | Doc R@3 | Doc R@5 | p50 ms | p95 ms |
|---|---|---|---|---|---|---|---|---|---|---|
| dense | 414 | 0.848 | 0.761 | 0.923 | 0.957 | 0.787 | 0.930 | 0.961 | 0.553 | 0.937 |
| lexical | 414 | 0.874 | 0.754 | 0.993 | 1.000 | 0.964 | 0.993 | 1.000 | 2.017 | 3.099 |
| hybrid | 414 | 0.942 | 0.891 | 0.988 | 0.998 | 0.927 | 0.990 | 1.000 | 2.111 | 3.367 |

### Split: heldout

| Mode | n | MRR | Page R@1 | Page R@3 | Page R@5 | Doc R@1 | Doc R@3 | Doc R@5 | p50 ms | p95 ms |
|---|---|---|---|---|---|---|---|---|---|---|
| dense | 451 | 0.856 | 0.763 | 0.945 | 0.967 | 0.796 | 0.947 | 0.969 | 0.556 | 0.904 |
| lexical | 451 | 0.865 | 0.745 | 0.985 | 0.985 | 0.951 | 0.991 | 0.991 | 1.934 | 3.081 |
| hybrid | 451 | 0.929 | 0.874 | 0.985 | 0.987 | 0.913 | 0.989 | 0.991 | 2.138 | 3.454 |

### Split: all

| Mode | n | MRR | Page R@1 | Page R@3 | Page R@5 | Doc R@1 | Doc R@3 | Doc R@5 | p50 ms | p95 ms |
|---|---|---|---|---|---|---|---|---|---|---|
| dense | 865 | 0.852 | 0.762 | 0.934 | 0.962 | 0.792 | 0.939 | 0.965 | 0.554 | 0.928 |
| lexical | 865 | 0.869 | 0.749 | 0.988 | 0.992 | 0.957 | 0.992 | 0.995 | 1.968 | 3.099 |
| hybrid | 865 | 0.935 | 0.882 | 0.986 | 0.992 | 0.920 | 0.990 | 0.995 | 2.121 | 3.388 |

### By evidence type (dev split)

| Evidence type | Mode | n | MRR | Page R@1 | Page R@3 |
|---|---|---|---|---|---|
| form | dense | 304 | 0.825 | 0.724 | 0.914 |
| form | lexical | 304 | 0.828 | 0.664 | 0.990 |
| form | hybrid | 304 | 0.934 | 0.878 | 0.984 |
| prose | dense | 59 | 1.000 | 1.000 | 1.000 |
| prose | lexical | 59 | 1.000 | 1.000 | 1.000 |
| prose | hybrid | 59 | 1.000 | 1.000 | 1.000 |
| table | dense | 51 | 0.808 | 0.706 | 0.882 |
| table | lexical | 51 | 1.000 | 1.000 | 1.000 |
| table | hybrid | 51 | 0.918 | 0.843 | 1.000 |

### By document type (dev split)

| Document type | Mode | n | MRR | Page R@1 | Page R@3 |
|---|---|---|---|---|---|
| form | dense | 126 | 0.913 | 0.833 | 0.992 |
| form | lexical | 126 | 0.931 | 0.881 | 0.976 |
| form | hybrid | 126 | 0.919 | 0.849 | 0.976 |
| invoice | dense | 153 | 0.706 | 0.569 | 0.810 |
| invoice | lexical | 153 | 0.840 | 0.680 | 1.000 |
| invoice | hybrid | 153 | 0.946 | 0.902 | 0.987 |
| letter | dense | 76 | 0.905 | 0.842 | 0.974 |
| letter | lexical | 76 | 0.750 | 0.500 | 1.000 |
| letter | hybrid | 76 | 0.925 | 0.855 | 1.000 |
| memo | dense | 59 | 1.000 | 1.000 | 1.000 |
| memo | lexical | 59 | 1.000 | 1.000 | 1.000 |
| memo | hybrid | 59 | 1.000 | 1.000 | 1.000 |

### Top-1 error analysis (all answerable questions)

| Mode | Top page correct | Wrong page of the right document | Page of another document |
|---|---|---|---|
| dense | 659 | 26 | 180 |
| lexical | 648 | 180 | 37 |
| hybrid | 763 | 33 | 69 |

## Answering (hybrid, uncached, warm)

Metrics are reported per question group, each with its own denominator.

### Answerable questions

| Slice | n | ANLS | EM | Cite page | Region hit | Unnecessary refusal |
|---|---|---|---|---|---|---|
| overall | 865 | 0.929 | 0.910 | 0.918 | 0.918 | 0.007 |
| split:dev | 414 | 0.933 | 0.915 | 0.925 | 0.925 | 0.002 |
| split:heldout | 451 | 0.925 | 0.905 | 0.911 | 0.911 | 0.011 |

### Unanswerable questions

| Slice | n | Correct abstention | Unsupported answer |
|---|---|---|---|
| overall | 40 | 1.000 | 0.000 |
| split:dev | 20 | 1.000 | 0.000 |
| split:heldout | 20 | 1.000 | 0.000 |

### Latency (all questions)

| Slice | n | p50 ms | p95 ms |
|---|---|---|---|
| overall | 905 | 2.96 | 4.94 |
| split:dev | 434 | 2.97 | 4.95 |
| split:heldout | 471 | 2.93 | 4.83 |

### Top-1 page misses (102 of 865 answerable)

The reader scans every retrieved evidence unit, not just the top page, so a top-1 miss can still be answered correctly.

- `q028`: “What is the amount for Structural review on invoice INV-5110?” gold doc_012 p1; ranked [['doc_308', 1, 0.031746], ['doc_012', 1, 0.031545], ['doc_068', 1, 0.03031], ['doc_008', 1, 0.029911], ['doc_260', 1, 0.029727]]; reader saw [['doc_012', 1], ['doc_068', 1], ['doc_308', 1]]; selected line 'Structural review $3,757.56'; cited ['doc_308', 1]; answer '$3,757.56'
- `q051`: “What is the employee ID of Aisha Iyer?” gold doc_022 p1; ranked [['doc_394', 1, 0.032522], ['doc_290', 1, 0.032018], ['doc_022', 1, 0.032002], ['doc_382', 1, 0.031258], ['doc_338', 1, 0.03101]]; reader saw [['doc_022', 1], ['doc_290', 1], ['doc_394', 1]]; selected line None; cited None; answer None
- `q052`: “What is the department of Aisha Iyer?” gold doc_022 p1; ranked [['doc_394', 1, 0.032522], ['doc_290', 1, 0.032018], ['doc_022', 1, 0.032002], ['doc_382', 1, 0.030769], ['doc_338', 1, 0.030331]]; reader saw [['doc_022', 1], ['doc_290', 1], ['doc_394', 1]]; selected line None; cited None; answer None
- `q111`: “What is the date of the letter about Oakridge Plaza pilot extension?” gold doc_049 p1; ranked [['doc_049', 2, 0.032266], ['doc_049', 1, 0.032258], ['doc_169', 1, 0.031545], ['doc_173', 1, 0.030536], ['doc_173', 2, 0.030118]]; reader saw [['doc_049', 1], ['doc_049', 2], ['doc_169', 1]]; selected line 'Date: October 25, 2025'; cited ['doc_049', 1]; answer 'October 25, 2025'
- `q180`: “Who signed the letter about Northgate Depot vendor onboarding?” gold doc_081 p2; ranked [['doc_081', 1, 0.032522], ['doc_081', 2, 0.032522], ['doc_017', 2, 0.030798], ['doc_125', 2, 0.029958], ['doc_117', 2, 0.02967]]; reader saw [['doc_017', 2], ['doc_081', 1], ['doc_081', 2]]; selected line 'Signed by: Greta Zhou'; cited ['doc_081', 2]; answer 'Greta Zhou'
- `q197`: “Who is invoice INV-5660 billed to?” gold doc_088 p1; ranked [['doc_056', 1, 0.026686], ['doc_072', 2, 0.025353], ['doc_076', 2, 0.024548], ['doc_088', 2, 0.016393], ['doc_272', 1, 0.016393]]; reader saw [['doc_056', 1], ['doc_072', 2], ['doc_076', 2]]; selected line None; cited None; answer None
- `q205`: “What is the amount for Data migration on invoice INV-8839?” gold doc_092 p1; ranked [['doc_036', 1, 0.032522], ['doc_092', 1, 0.032522], ['doc_040', 1, 0.030159], ['doc_276', 1, 0.029857], ['doc_336', 1, 0.029469]]; reader saw [['doc_036', 1], ['doc_040', 1], ['doc_092', 1]]; selected line 'Data migration $662.95'; cited ['doc_036', 1]; answer '$662.95'
- `q225`: “What is the date of the letter about Cedar Yard expansion approval?” gold doc_101 p1; ranked [['doc_101', 2, 0.032787], ['doc_101', 1, 0.032002], ['doc_203', 1, 0.03125], ['doc_261', 1, 0.030214], ['doc_203', 2, 0.029958]]; reader saw [['doc_101', 1], ['doc_101', 2], ['doc_203', 1]]; selected line 'Date: July 19, 2024'; cited ['doc_101', 1]; answer 'July 19, 2024'
- `q242`: “Who signed the letter about Pewter Gate vendor onboarding?” gold doc_109 p2; ranked [['doc_109', 1, 0.032522], ['doc_109', 2, 0.032522], ['doc_017', 2, 0.030579], ['doc_373', 2, 0.029514], ['doc_117', 2, 0.029469]]; reader saw [['doc_017', 2], ['doc_109', 1], ['doc_109', 2]]; selected line 'Signed by: Aisha Zhou'; cited ['doc_109', 2]; answer 'Aisha Zhou'
- `q254`: “What is the total amount due on invoice INV-7526?” gold doc_116 p2; ranked [['doc_008', 2, 0.029877], ['doc_016', 2, 0.029631], ['doc_116', 2, 0.028298], ['doc_040', 2, 0.027783], ['doc_012', 2, 0.027652]]; reader saw [['doc_008', 2], ['doc_016', 2], ['doc_116', 2]]; selected line 'Total amount due: $4,075.56'; cited ['doc_008', 2]; answer '$4,075.56'
- `q258`: “What is the date of the letter about Ashford Quay vendor onboarding?” gold doc_117 p1; ranked [['doc_117', 2, 0.032787], ['doc_117', 1, 0.032258], ['doc_163', 2, 0.027778], ['doc_109', 1, 0.027652], ['doc_129', 1, 0.027253]]; reader saw [['doc_117', 1], ['doc_117', 2], ['doc_163', 2]]; selected line 'Date: December 7, 2024'; cited ['doc_117', 1]; answer 'December 7, 2024'
- `q273`: “What is the date of the letter about Northgate Depot safety inspection?” gold doc_125 p1; ranked [['doc_125', 2, 0.032787], ['doc_125', 1, 0.032002], ['doc_081', 2, 0.030798], ['doc_081', 1, 0.030777], ['doc_077', 1, 0.029469]]; reader saw [['doc_081', 2], ['doc_125', 1], ['doc_125', 2]]; selected line 'Date: April 23,2025'; cited ['doc_125', 1]; answer 'April 23,2025'
- `q318`: “Who signed the letter about Oakridge Plaza expansion approval?” gold doc_145 p2; ranked [['doc_145', 1, 0.032522], ['doc_145', 2, 0.032266], ['doc_337', 2, 0.030415], ['doc_101', 2, 0.030331], ['doc_049', 2, 0.02971]]; reader saw [['doc_145', 1], ['doc_145', 2], ['doc_337', 2]]; selected line 'Signed by: Stefan Brennan'; cited ['doc_145', 2]; answer 'Stefan Brennan'
- `q333`: “Who is invoice INV-2110 billed to?” gold doc_152 p1; ranked [['doc_152', 2, 0.029052], ['doc_152', 1, 0.028034], ['doc_056', 1, 0.025035], ['doc_072', 2, 0.022612], ['doc_272', 1, 0.016393]]; reader saw [['doc_056', 1], ['doc_152', 1], ['doc_152', 2]]; selected line 'Bill to: Tidewell Services'; cited ['doc_152', 1]; answer 'Tidewell Services'
- `q343`: “What is the employee ID of Hiro Quintero?” gold doc_158 p1; ranked [['doc_146', 1, 0.032522], ['doc_158', 1, 0.032522], ['doc_006', 1, 0.031498], ['doc_054', 1, 0.031258], ['doc_010', 1, 0.03101]]; reader saw [['doc_006', 1], ['doc_146', 1], ['doc_158', 1]]; selected line 'Employee ID: E-8325'; cited ['doc_146', 1]; answer 'E-8325'
- `q344`: “What is the department of Hiro Quintero?” gold doc_158 p1; ranked [['doc_146', 1, 0.032522], ['doc_158', 1, 0.032522], ['doc_006', 1, 0.031258], ['doc_054', 1, 0.031258], ['doc_010', 1, 0.030777]]; reader saw [['doc_006', 1], ['doc_146', 1], ['doc_158', 1]]; selected line 'Department: Quality Assurance'; cited ['doc_146', 1]; answer 'Quality Assurance'
- `q345`: “What is the start date of Hiro Quintero?” gold doc_158 p1; ranked [['doc_146', 1, 0.032522], ['doc_158', 1, 0.032522], ['doc_010', 1, 0.031498], ['doc_006', 1, 0.031258], ['doc_054', 1, 0.030536]]; reader saw [['doc_010', 1], ['doc_146', 1], ['doc_158', 1]]; selected line 'Start date: September 27, 2025'; cited ['doc_146', 1]; answer 'September 27, 2025'
- `q361`: “What is the employee ID of Naomi Voss?” gold doc_166 p1; ranked [['doc_066', 1, 0.032522], ['doc_166', 1, 0.032522], ['doc_242', 1, 0.031498], ['doc_274', 1, 0.030777], ['doc_362', 1, 0.030769]]; reader saw [['doc_066', 1], ['doc_166', 1], ['doc_242', 1]]; selected line 'Employee ID: E-5744'; cited ['doc_066', 1]; answer 'E-5744'
- `q362`: “What is the department of Naomi Voss?” gold doc_166 p1; ranked [['doc_066', 1, 0.032522], ['doc_166', 1, 0.032522], ['doc_242', 1, 0.031498], ['doc_362', 1, 0.031258], ['doc_002', 1, 0.030303]]; reader saw [['doc_066', 1], ['doc_166', 1], ['doc_242', 1]]; selected line 'Department: Legal Affairs'; cited ['doc_066', 1]; answer 'Legal Affairs'
- `q363`: “What is the start date of Naomi Voss?” gold doc_166 p1; ranked [['doc_066', 1, 0.032522], ['doc_166', 1, 0.032522], ['doc_242', 1, 0.031746], ['doc_362', 1, 0.030769], ['doc_182', 1, 0.030118]]; reader saw [['doc_066', 1], ['doc_166', 1], ['doc_242', 1]]; selected line 'Start date: November 11, 2024'; cited ['doc_066', 1]; answer 'November 11, 2024'
- `q368`: “What is the employee ID of Yasmin Eriksen?” gold doc_170 p1; ranked [['doc_094', 1, 0.032522], ['doc_170', 1, 0.032522], ['doc_010', 1, 0.03055], ['doc_194', 1, 0.029958], ['doc_058', 1, 0.029857]]; reader saw [['doc_010', 1], ['doc_094', 1], ['doc_170', 1]]; selected line 'Employee ID: E-6723'; cited ['doc_094', 1]; answer 'E-6723'
- `q369`: “What is the department of Yasmin Eriksen?” gold doc_170 p1; ranked [['doc_094', 1, 0.032522], ['doc_170', 1, 0.032522], ['doc_178', 1, 0.030118], ['doc_058', 1, 0.03009], ['doc_194', 1, 0.029958]]; reader saw [['doc_094', 1], ['doc_170', 1], ['doc_178', 1]]; selected line 'Department: Legal Affairs'; cited ['doc_094', 1]; answer 'Legal Affairs'
- `q370`: “What is the start date of Yasmin Eriksen?” gold doc_170 p1; ranked [['doc_094', 1, 0.032522], ['doc_170', 1, 0.032522], ['doc_010', 1, 0.03031], ['doc_194', 1, 0.029958], ['doc_182', 1, 0.02971]]; reader saw [['doc_010', 1], ['doc_094', 1], ['doc_170', 1]]; selected line 'Start date: November 21, 2025'; cited ['doc_094', 1]; answer 'November 21, 2025'
- `q371`: “What budget did the finance committee approve for the Ember Vale project?” gold doc_171 p1; ranked [['doc_151', 1, 0.032522], ['doc_171', 1, 0.032266], ['doc_303', 1, 0.031281], ['doc_175', 1, 0.03101], ['doc_315', 1, 0.030777]]; reader saw [['doc_151', 1], ['doc_171', 1], ['doc_303', 1]]; selected line 'The finance committee approved a budget of $78,000.00 for the Ember Vale'; cited ['doc_171', 1]; answer '$78,000.00'
- `q373`: “What is the amount for Data migration on invoice INV-3527?” gold doc_172 p1; ranked [['doc_036', 1, 0.032522], ['doc_172', 1, 0.032522], ['doc_092', 1, 0.029877], ['doc_276', 1, 0.029877], ['doc_392', 1, 0.029206]]; reader saw [['doc_036', 1], ['doc_092', 1], ['doc_172', 1]]; selected line 'Data migration $662.95'; cited ['doc_036', 1]; answer '$662.95'
- `q374`: “Who is invoice INV-3527 billed to?” gold doc_172 p1; ranked [['doc_056', 1, 0.025035], ['doc_072', 2, 0.022833], ['doc_172', 2, 0.016393], ['doc_272', 1, 0.016393], ['doc_172', 1, 0.016129]]; reader saw [['doc_056', 1], ['doc_072', 2], ['doc_172', 2]]; selected line 'Bill to: Moorland Supply'; cited ['doc_056', 1]; answer 'Moorland Supply'
- `q377`: “What is the amount for Data migration on invoice INV-5516?” gold doc_176 p1; ranked [['doc_036', 1, 0.032522], ['doc_140', 1, 0.029644], ['doc_040', 1, 0.029572], ['doc_392', 1, 0.029462], ['doc_276', 1, 0.029418]]; reader saw [['doc_036', 1], ['doc_040', 1], ['doc_140', 1]]; selected line None; cited None; answer None
- `q378`: “Who is invoice INV-5516 billed to?” gold doc_176 p1; ranked [['doc_176', 2, 0.029551], ['doc_056', 1, 0.025206], ['doc_072', 2, 0.023457], ['doc_272', 1, 0.016393], ['doc_000', 2, 0.016129]]; reader saw [['doc_056', 1], ['doc_072', 2], ['doc_176', 2]]; selected line 'Bill to: Moorland Supply'; cited ['doc_056', 1]; answer 'Moorland Supply'
- `q380`: “What is the date of the letter about Heron Annex insurance claim?” gold doc_177 p1; ranked [['doc_177', 2, 0.032787], ['doc_177', 1, 0.032258], ['doc_313', 2, 0.031746], ['doc_313', 1, 0.03101], ['doc_181', 1, 0.030077]]; reader saw [['doc_177', 1], ['doc_177', 2], ['doc_313', 2]]; selected line 'Date: October 18, 2024'; cited ['doc_177', 1]; answer 'October 18, 2024'
- `q404`: “Who signed the letter about Yarmouth Spur insurance claim?” gold doc_189 p2; ranked [['doc_189', 1, 0.032522], ['doc_189', 2, 0.032522], ['doc_177', 2, 0.031258], ['doc_313', 2, 0.03055], ['doc_213', 2, 0.030536]]; reader saw [['doc_177', 2], ['doc_189', 1], ['doc_189', 2]]; selected line 'Signed by: Wei Lindqvist'; cited ['doc_189', 2]; answer 'Wei Lindqvist'
- `q414`: “What is the employee ID of Yasmin Lindqvist?” gold doc_194 p1; ranked [['doc_170', 1, 0.032522], ['doc_194', 1, 0.032522], ['doc_202', 1, 0.031746], ['doc_142', 1, 0.030303], ['doc_394', 1, 0.029631]]; reader saw [['doc_170', 1], ['doc_194', 1], ['doc_202', 1]]; selected line 'Employee ID: E-3469'; cited ['doc_170', 1]; answer 'E-3469'
- `q416`: “What is the start date of Yasmin Lindqvist?” gold doc_194 p1; ranked [['doc_170', 1, 0.032787], ['doc_194', 1, 0.032258], ['doc_202', 1, 0.031746], ['doc_142', 1, 0.028898], ['doc_010', 1, 0.02885]]; reader saw [['doc_170', 1], ['doc_194', 1], ['doc_202', 1]]; selected line 'Start date: January 30, 2025'; cited ['doc_170', 1]; answer 'January 30, 2025'
- `q422`: “Who signed the letter about Thistle Court expansion approval?” gold doc_197 p2; ranked [['doc_197', 1, 0.032522], ['doc_197', 2, 0.032522], ['doc_101', 2, 0.031025], ['doc_045', 2, 0.030118], ['doc_337', 2, 0.029911]]; reader saw [['doc_101', 2], ['doc_197', 1], ['doc_197', 2]]; selected line 'Signed by: Samir Tanaka'; cited ['doc_197', 2]; answer 'Samir Tanaka'
- `q443`: “What is the employee ID of Kwame Bergstrom?” gold doc_206 p1; ranked [['doc_306', 1, 0.032266], ['doc_114', 1, 0.032258], ['doc_246', 1, 0.032018], ['doc_206', 1, 0.031498], ['doc_142', 1, 0.03009]]; reader saw [['doc_114', 1], ['doc_246', 1], ['doc_306', 1]]; selected line 'Employee ID: E-2724'; cited ['doc_306', 1]; answer 'E-2724'
- `q444`: “What is the department of Kwame Bergstrom?” gold doc_206 p1; ranked [['doc_246', 1, 0.032018], ['doc_306', 1, 0.032018], ['doc_114', 1, 0.032002], ['doc_206', 1, 0.032002], ['doc_142', 1, 0.030769]]; reader saw [['doc_114', 1], ['doc_246', 1], ['doc_306', 1]]; selected line 'Department: Quality Assurance'; cited ['doc_246', 1]; answer 'Quality Assurance'
- `q445`: “What is the start date of Kwame Bergstrom?” gold doc_206 p1; ranked [['doc_246', 1, 0.032018], ['doc_306', 1, 0.032018], ['doc_114', 1, 0.032002], ['doc_206', 1, 0.032002], ['doc_142', 1, 0.03031]]; reader saw [['doc_114', 1], ['doc_246', 1], ['doc_306', 1]]; selected line 'Start date: December 26, 2025'; cited ['doc_246', 1]; answer 'December 26, 2025'
- `q449`: “What is the amount for Structural review on invoice INV-3109?” gold doc_208 p1; ranked [['doc_068', 1, 0.030798], ['doc_308', 1, 0.030159], ['doc_208', 1, 0.030092], ['doc_284', 1, 0.029551], ['doc_140', 1, 0.029469]]; reader saw [['doc_068', 1], ['doc_208', 1], ['doc_308', 1]]; selected line 'Structural review $1,671.83'; cited ['doc_068', 1]; answer '$1,671.83'
- `q462`: “What is the date of the letter about Brackenridge Mill insurance claim?” gold doc_213 p1; ranked [['doc_213', 2, 0.032787], ['doc_213', 1, 0.031514], ['doc_037', 1, 0.031025], ['doc_237', 2, 0.029911], ['doc_189', 1, 0.029643]]; reader saw [['doc_037', 1], ['doc_213', 1], ['doc_213', 2]]; selected line 'Date: September 9, 2025'; cited ['doc_213', 1]; answer 'September 9, 2025'
- `q469`: “What is the amount for Freight handling on invoice INV-6770?” gold doc_216 p1; ranked [['doc_084', 1, 0.031778], ['doc_216', 1, 0.031778], ['doc_056', 1, 0.031054], ['doc_228', 1, 0.030622], ['doc_040', 1, 0.030366]]; reader saw [['doc_056', 1], ['doc_084', 1], ['doc_216', 1]]; selected line 'Freight handling $3,577.15'; cited ['doc_084', 1]; answer '$3,577.15'
- `q472`: “What is the date of the letter about Zinnia Square contract termination?” gold doc_217 p1; ranked [['doc_217', 2, 0.032787], ['doc_217', 1, 0.032258], ['doc_265', 1, 0.029418], ['doc_165', 2, 0.028191], ['doc_389', 1, 0.027972]]; reader saw [['doc_217', 1], ['doc_217', 2], ['doc_265', 1]]; selected line 'Date: December 24, 2024'; cited ['doc_217', 1]; answer 'December 24, 2024'
- `q478`: “Who signed the letter about Heron Annex pilot extension?” gold doc_221 p2; ranked [['doc_221', 1, 0.032522], ['doc_221', 2, 0.032266], ['doc_181', 2, 0.032002], ['doc_181', 1, 0.030777], ['doc_085', 2, 0.03055]]; reader saw [['doc_181', 2], ['doc_221', 1], ['doc_221', 2]]; selected line 'Signed by: Umar Okonkwo.'; cited ['doc_221', 2]; answer 'Umar Okonkwo'
- `q489`: “What is the employee ID of Umar Sato?” gold doc_226 p1; ranked [['doc_002', 1, 0.032787], ['doc_226', 1, 0.032258], ['doc_070', 1, 0.030579], ['doc_150', 1, 0.03031], ['doc_302', 1, 0.030159]]; reader saw [['doc_002', 1], ['doc_070', 1], ['doc_226', 1]]; selected line 'Employee ID: E-7237'; cited ['doc_002', 1]; answer 'E-7237'
- `q490`: “What is the department of Umar Sato?” gold doc_226 p1; ranked [['doc_002', 1, 0.032787], ['doc_226', 1, 0.032258], ['doc_150', 1, 0.030798], ['doc_178', 1, 0.030769], ['doc_314', 1, 0.030077]]; reader saw [['doc_002', 1], ['doc_150', 1], ['doc_226', 1]]; selected line 'Department: Regional Finance'; cited ['doc_002', 1]; answer 'Regional Finance'
- `q491`: “What is the start date of Umar Sato?” gold doc_226 p1; ranked [['doc_002', 1, 0.032787], ['doc_226', 1, 0.032258], ['doc_070', 1, 0.030798], ['doc_150', 1, 0.03055], ['doc_302', 1, 0.030159]]; reader saw [['doc_002', 1], ['doc_070', 1], ['doc_226', 1]]; selected line 'Start date: October 30, 2024'; cited ['doc_002', 1]; answer 'October 30, 2024'
- `q498`: “What is the date of the letter about Redwater Dock expansion approval?” gold doc_229 p1; ranked [['doc_229', 2, 0.032787], ['doc_229', 1, 0.031281], ['doc_249', 1, 0.03125], ['doc_249', 2, 0.030366], ['doc_197', 1, 0.03009]]; reader saw [['doc_229', 1], ['doc_229', 2], ['doc_249', 1]]; selected line 'Date: April 9, 2025'; cited ['doc_229', 1]; answer 'April 9, 2025'
- `q507`: “What is the date of the letter about Birchwood Reach vendor onboarding?” gold doc_233 p1; ranked [['doc_233', 2, 0.032787], ['doc_233', 1, 0.032258], ['doc_109', 1, 0.02971], ['doc_155', 1, 0.029274], ['doc_155', 2, 0.02879]]; reader saw [['doc_109', 1], ['doc_233', 1], ['doc_233', 2]]; selected line 'Date: July 28, 2025'; cited ['doc_233', 1]; answer 'July 28, 2025'
- `q537`: “What is the amount for Training workshop on invoice INV-2541?” gold doc_248 p1; ranked [['doc_000', 1, 0.032522], ['doc_248', 1, 0.032522], ['doc_232', 1, 0.031025], ['doc_100', 1, 0.03101], ['doc_368', 1, 0.029514]]; reader saw [['doc_000', 1], ['doc_232', 1], ['doc_248', 1]]; selected line 'Training workshop $1,842.34'; cited ['doc_000', 1]; answer '$1,842.34'
- `q538`: “Who is invoice INV-2541 billed to?” gold doc_248 p1; ranked [['doc_248', 2, 0.032018], ['doc_248', 1, 0.028787], ['doc_056', 1, 0.027072], ['doc_072', 2, 0.026084], ['doc_076', 2, 0.023676]]; reader saw [['doc_056', 1], ['doc_248', 1], ['doc_248', 2]]; selected line 'Bill to: Northfield Associates'; cited ['doc_248', 1]; answer 'Northfield Associates'
- `q559`: “What is the date of the letter about Quarrybank Hall contract termination?” gold doc_257 p1; ranked [['doc_257', 2, 0.032787], ['doc_257', 1, 0.032258], ['doc_281', 2, 0.030366], ['doc_281', 1, 0.029911], ['doc_217', 1, 0.028783]]; reader saw [['doc_257', 1], ['doc_257', 2], ['doc_281', 2]]; selected line 'Date: June 12, 2025'; cited ['doc_257', 1]; answer 'June 12, 2025'
- `q570`: “What is the employee ID of Chloe Tshabalala?” gold doc_262 p1; ranked [['doc_258', 1, 0.032522], ['doc_262', 1, 0.032522], ['doc_250', 1, 0.030366], ['doc_230', 1, 0.030331], ['doc_242', 1, 0.03031]]; reader saw [['doc_250', 1], ['doc_258', 1], ['doc_262', 1]]; selected line 'Employee ID: E-2738'; cited ['doc_258', 1]; answer 'E-2738'
- `q571`: “What is the department of Chloe Tshabalala?” gold doc_262 p1; ranked [['doc_258', 1, 0.032522], ['doc_262', 1, 0.032522], ['doc_250', 1, 0.030366], ['doc_230', 1, 0.030118], ['doc_074', 1, 0.03009]]; reader saw [['doc_250', 1], ['doc_258', 1], ['doc_262', 1]]; selected line 'Department: Regional Finance'; cited ['doc_258', 1]; answer 'Regional Finance'
- `q572`: “What is the start date of Chloe Tshabalala?” gold doc_262 p1; ranked [['doc_258', 1, 0.032522], ['doc_262', 1, 0.032522], ['doc_250', 1, 0.030366], ['doc_242', 1, 0.03009], ['doc_074', 1, 0.029857]]; reader saw [['doc_250', 1], ['doc_258', 1], ['doc_262', 1]]; selected line 'Start date: June 25, 2025'; cited ['doc_258', 1]; answer 'June 25, 2025'
- `q585`: “What is the amount for Freight handling on invoice INV-6562?” gold doc_268 p1; ranked [['doc_084', 1, 0.031778], ['doc_268', 1, 0.031099], ['doc_228', 1, 0.030622], ['doc_056', 1, 0.030214], ['doc_272', 1, 0.029958]]; reader saw [['doc_084', 1], ['doc_228', 1], ['doc_268', 1]]; selected line 'Freight handling $3,577.15'; cited ['doc_084', 1]; answer '$3,577.15'
- `q587`: “Who signed the letter about Dunlin Pier site access request?” gold doc_269 p2; ranked [['doc_269', 1, 0.032522], ['doc_269', 2, 0.032522], ['doc_353', 2, 0.030579], ['doc_385', 2, 0.030331], ['doc_069', 2, 0.030077]]; reader saw [['doc_269', 1], ['doc_269', 2], ['doc_353', 2]]; selected line 'Signed by: Stefan Fontaine'; cited ['doc_269', 2]; answer 'Stefan Fontaine'
- `q617`: “What is the department of Umar Okonkwo?” gold doc_282 p1; ranked [['doc_294', 1, 0.032522], ['doc_282', 1, 0.032266], ['doc_002', 1, 0.03055], ['doc_150', 1, 0.03009], ['doc_262', 1, 0.029643]]; reader saw [['doc_002', 1], ['doc_282', 1], ['doc_294', 1]]; selected line 'Department: Regional Finance'; cited ['doc_294', 1]; answer 'Regional Finance'
- `q641`: “What is the amount for Training workshop on invoice INV-5621?” gold doc_292 p1; ranked [['doc_000', 1, 0.032522], ['doc_292', 1, 0.031319], ['doc_232', 1, 0.031281], ['doc_100', 1, 0.03125], ['doc_344', 1, 0.029958]]; reader saw [['doc_000', 1], ['doc_232', 1], ['doc_292', 1]]; selected line 'Training workshop $1,842.34'; cited ['doc_000', 1]; answer '$1,842.34'
- `q644`: “What is the date of the letter about Vantage Ridge contract termination?” gold doc_293 p1; ranked [['doc_293', 2, 0.032787], ['doc_293', 1, 0.032258], ['doc_265', 1, 0.029418], ['doc_217', 1, 0.028485], ['doc_217', 2, 0.028372]]; reader saw [['doc_265', 1], ['doc_293', 1], ['doc_293', 2]]; selected line 'Date: August 13, 2025'; cited ['doc_293', 1]; answer 'August 13, 2025'
- `q650`: “What is the amount for Equipment lease on invoice INV-4400?” gold doc_296 p1; ranked [['doc_132', 1, 0.031099], ['doc_036', 1, 0.029958], ['doc_296', 1, 0.029727], ['doc_184', 1, 0.029418], ['doc_060', 1, 0.029387]]; reader saw [['doc_036', 1], ['doc_132', 1], ['doc_296', 1]]; selected line 'Equipment lease $2,149.44'; cited ['doc_132', 1]; answer '$2,149.44'
- `q651`: “Who is invoice INV-4400 billed to?” gold doc_296 p1; ranked [['doc_296', 2, 0.032522], ['doc_296', 1, 0.031514], ['doc_056', 1, 0.02748], ['doc_072', 2, 0.024243], ['doc_272', 1, 0.016393]]; reader saw [['doc_056', 1], ['doc_296', 1], ['doc_296', 2]]; selected line 'Bill to: Greystone Partners'; cited ['doc_296', 1]; answer 'Greystone Partners'
- `q652`: “What is the employee ID of Elena Ivanov?” gold doc_298 p1; ranked [['doc_358', 1, 0.032266], ['doc_254', 1, 0.031778], ['doc_110', 1, 0.031258], ['doc_390', 1, 0.030777], ['doc_314', 1, 0.030415]]; reader saw [['doc_110', 1], ['doc_254', 1], ['doc_358', 1]]; selected line 'Employee ID: E-2869'; cited ['doc_358', 1]; answer 'E-2869'
- `q653`: “What is the department of Elena Ivanov?” gold doc_298 p1; ranked [['doc_254', 1, 0.032266], ['doc_110', 1, 0.031514], ['doc_358', 1, 0.031498], ['doc_314', 1, 0.031054], ['doc_298', 1, 0.030478]]; reader saw [['doc_110', 1], ['doc_254', 1], ['doc_358', 1]]; selected line 'Department: Customer Success'; cited ['doc_254', 1]; answer 'Customer Success'
- `q654`: “What is the start date of Elena Ivanov?” gold doc_298 p1; ranked [['doc_110', 1, 0.031514], ['doc_358', 1, 0.031498], ['doc_190', 1, 0.031025], ['doc_254', 1, 0.030886], ['doc_390', 1, 0.03055]]; reader saw [['doc_110', 1], ['doc_190', 1], ['doc_358', 1]]; selected line 'Start date: November 7, 2024'; cited ['doc_110', 1]; answer 'November 7, 2024'
- `q659`: “Who is invoice INV-7839 billed to?” gold doc_300 p1; ranked [['doc_300', 2, 0.032787], ['doc_300', 1, 0.031754], ['doc_056', 1, 0.027072], ['doc_272', 1, 0.016129], ['doc_000', 2, 0.015873]]; reader saw [['doc_056', 1], ['doc_300', 1], ['doc_300', 2]]; selected line 'Bill to: Jadestone Capital'; cited ['doc_300', 1]; answer 'Jadestone Capital'
- `q660`: “Who signed the letter about Marlow Wharf site access request?” gold doc_301 p2; ranked [['doc_301', 1, 0.032522], ['doc_301', 2, 0.032522], ['doc_385', 2, 0.030798], ['doc_353', 2, 0.030579], ['doc_269', 1, 0.029514]]; reader saw [['doc_301', 1], ['doc_301', 2], ['doc_385', 2]]; selected line 'Signed by: Daniel Romero'; cited ['doc_301', 2]; answer 'Daniel Romero'
- `q685`: “What is the date of the letter about Umberfield Annex insurance claim?” gold doc_313 p1; ranked [['doc_313', 2, 0.032787], ['doc_313', 1, 0.032258], ['doc_177', 2, 0.031498], ['doc_021', 1, 0.030303], ['doc_357', 1, 0.029958]]; reader saw [['doc_177', 2], ['doc_313', 1], ['doc_313', 2]]; selected line 'Date: December 30, 2025'; cited ['doc_313', 1]; answer 'December 30, 2025'
- `q686`: “What is the employee ID of Nikhil Sato?” gold doc_314 p1; ranked [['doc_070', 1, 0.032787], ['doc_314', 1, 0.032258], ['doc_338', 1, 0.031498], ['doc_294', 1, 0.031258], ['doc_002', 1, 0.03101]]; reader saw [['doc_070', 1], ['doc_314', 1], ['doc_338', 1]]; selected line 'Employee ID: E-1168'; cited ['doc_070', 1]; answer 'E-1168'
- `q687`: “What is the department of Nikhil Sato?” gold doc_314 p1; ranked [['doc_070', 1, 0.032522], ['doc_314', 1, 0.032522], ['doc_338', 1, 0.03101], ['doc_294', 1, 0.030798], ['doc_226', 1, 0.030579]]; reader saw [['doc_070', 1], ['doc_314', 1], ['doc_338', 1]]; selected line 'Department: Customer Success'; cited ['doc_070', 1]; answer 'Customer Success'
- `q688`: “What is the start date of Nikhil Sato?” gold doc_314 p1; ranked [['doc_070', 1, 0.032787], ['doc_314', 1, 0.032258], ['doc_338', 1, 0.031498], ['doc_002', 1, 0.03101], ['doc_294', 1, 0.030579]]; reader saw [['doc_070', 1], ['doc_314', 1], ['doc_338', 1]]; selected line 'Start date: January 12, 2025'; cited ['doc_070', 1]; answer 'January 12, 2025'
- `q694`: “Who signed the letter about Birchwood Reach pilot extension?” gold doc_317 p2; ranked [['doc_317', 1, 0.032522], ['doc_317', 2, 0.032522], ['doc_033', 2, 0.031258], ['doc_001', 2, 0.03125], ['doc_141', 2, 0.030303]]; reader saw [['doc_033', 2], ['doc_317', 1], ['doc_317', 2]]; selected line 'Signed by: Umar Quintero'; cited ['doc_317', 2]; answer 'Umar Quintero'
- `q696`: “What is the employee ID of Umar Underhill?” gold doc_318 p1; ranked [['doc_302', 1, 0.032787], ['doc_318', 1, 0.032258], ['doc_202', 1, 0.031746], ['doc_150', 1, 0.030536], ['doc_162', 1, 0.030536]]; reader saw [['doc_202', 1], ['doc_302', 1], ['doc_318', 1]]; selected line 'Employee ID: E-2283'; cited ['doc_302', 1]; answer 'E-2283'
- `q697`: “What is the department of Umar Underhill?” gold doc_318 p1; ranked [['doc_302', 1, 0.032787], ['doc_318', 1, 0.032258], ['doc_202', 1, 0.031498], ['doc_150', 1, 0.030536], ['doc_155', 2, 0.029958]]; reader saw [['doc_202', 1], ['doc_302', 1], ['doc_318', 1]]; selected line 'Department: Research Operations'; cited ['doc_302', 1]; answer 'Research Operations'
- `q698`: “What is the start date of Umar Underhill?” gold doc_318 p1; ranked [['doc_302', 1, 0.032787], ['doc_318', 1, 0.032258], ['doc_202', 1, 0.031025], ['doc_155', 2, 0.029958], ['doc_002', 1, 0.02971]]; reader saw [['doc_202', 1], ['doc_302', 1], ['doc_318', 1]]; selected line 'Start date: October 9, 2025'; cited ['doc_302', 1]; answer 'October 9, 2025'
- `q701`: “What is the amount for Equipment lease on invoice INV-8093?” gold doc_320 p1; ranked [['doc_036', 1, 0.031498], ['doc_320', 1, 0.031319], ['doc_284', 1, 0.030478], ['doc_184', 1, 0.029877], ['doc_092', 1, 0.029644]]; reader saw [['doc_036', 1], ['doc_284', 1], ['doc_320', 1]]; selected line 'Equipment lease $3,482.06'; cited ['doc_036', 1]; answer '$3,482.06'
- `q717`: “What is the date of the letter about Cormorant Slip contract termination?” gold doc_329 p1; ranked [['doc_329', 2, 0.032787], ['doc_329', 1, 0.032258], ['doc_129', 1, 0.028382], ['doc_265', 1, 0.028191], ['doc_093', 1, 0.027973]]; reader saw [['doc_129', 1], ['doc_329', 1], ['doc_329', 2]]; selected line 'Date: June 29, 2025'; cited ['doc_329', 1]; answer 'June 29, 2025'
- `q720`: “What is the start date of Mina Haddad?” gold doc_330 p1; ranked [['doc_190', 1, 0.032522], ['doc_330', 1, 0.032522], ['doc_074', 1, 0.03125], ['doc_398', 1, 0.030798], ['doc_118', 1, 0.030769]]; reader saw [['doc_074', 1], ['doc_190', 1], ['doc_330', 1]]; selected line 'Start date: January 23, 2024'; cited ['doc_190', 1]; answer 'January 23, 2024'
- `q724`: “Who is invoice INV-6828 billed to?” gold doc_332 p1; ranked [['doc_332', 2, 0.032018], ['doc_332', 1, 0.032002], ['doc_072', 2, 0.02396], ['doc_056', 1, 0.023857], ['doc_272', 1, 0.016393]]; reader saw [['doc_072', 2], ['doc_332', 1], ['doc_332', 2]]; selected line 'Bill to: Moorland Group'; cited ['doc_332', 1]; answer 'Moorland Group'
- `q746`: “What is the employee ID of Daniel Jovanovic?” gold doc_342 p1; ranked [['doc_122', 1, 0.032522], ['doc_342', 1, 0.032522], ['doc_290', 1, 0.031025], ['doc_162', 1, 0.03101], ['doc_398', 1, 0.03055]]; reader saw [['doc_122', 1], ['doc_290', 1], ['doc_342', 1]]; selected line 'Employee ID: E-8888'; cited ['doc_122', 1]; answer 'E-8888'
- `q747`: “What is the department of Daniel Jovanovic?” gold doc_342 p1; ranked [['doc_122', 1, 0.032522], ['doc_342', 1, 0.032522], ['doc_286', 1, 0.031025], ['doc_290', 1, 0.031025], ['doc_398', 1, 0.030331]]; reader saw [['doc_122', 1], ['doc_286', 1], ['doc_342', 1]]; selected line 'Department: Supply Planning'; cited ['doc_122', 1]; answer 'Supply Planning'
- `q748`: “What is the start date of Daniel Jovanovic?” gold doc_342 p1; ranked [['doc_122', 1, 0.032522], ['doc_342', 1, 0.032522], ['doc_286', 1, 0.031025], ['doc_290', 1, 0.030798], ['doc_154', 1, 0.03055]]; reader saw [['doc_122', 1], ['doc_286', 1], ['doc_342', 1]]; selected line 'Start date: July 14,2024'; cited ['doc_122', 1]; answer 'July 14,2024'
- `q751`: “What is the amount for Data migration on invoice INV-5338?” gold doc_344 p1; ranked [['doc_036', 1, 0.032522], ['doc_344', 1, 0.032522], ['doc_092', 1, 0.03031], ['doc_040', 1, 0.030159], ['doc_336', 1, 0.029514]]; reader saw [['doc_036', 1], ['doc_092', 1], ['doc_344', 1]]; selected line 'Data migration $662.95'; cited ['doc_036', 1]; answer '$662.95'
- `q759`: “What is the amount for Courier service on invoice INV-3071?” gold doc_348 p1; ranked [['doc_084', 1, 0.031498], ['doc_192', 1, 0.031281], ['doc_368', 1, 0.029857], ['doc_256', 1, 0.029631], ['doc_212', 1, 0.028442]]; reader saw [['doc_084', 1], ['doc_192', 1], ['doc_368', 1]]; selected line None; cited None; answer None
- `q760`: “Who is invoice INV-3071 billed to?” gold doc_348 p1; ranked [['doc_348', 2, 0.028589], ['doc_056', 1, 0.026316], ['doc_072', 2, 0.02255], ['doc_272', 1, 0.016393], ['doc_000', 2, 0.016129]]; reader saw [['doc_056', 1], ['doc_072', 2], ['doc_348', 2]]; selected line 'Bill to: Moorland Supply'; cited ['doc_056', 1]; answer 'Moorland Supply'
- `q762`: “What is the date of the letter about Pewter Gate expansion approval?” gold doc_349 p1; ranked [['doc_349', 2, 0.032787], ['doc_349', 1, 0.032258], ['doc_261', 1, 0.029324], ['doc_197', 1, 0.029236], ['doc_101', 2, 0.02901]]; reader saw [['doc_261', 1], ['doc_349', 1], ['doc_349', 2]]; selected line 'Date: October 12, 2024'; cited ['doc_349', 1]; answer 'October 12, 2024'
- `q763`: “What is the employee ID of Yuki Zhou?” gold doc_350 p1; ranked [['doc_038', 1, 0.032522], ['doc_350', 1, 0.032522], ['doc_146', 1, 0.030769], ['doc_374', 1, 0.030579], ['doc_126', 1, 0.030159]]; reader saw [['doc_038', 1], ['doc_146', 1], ['doc_350', 1]]; selected line 'Employee ID: E-6004'; cited ['doc_038', 1]; answer 'E-6004'
- `q764`: “What is the department of Yuki Zhou?” gold doc_350 p1; ranked [['doc_038', 1, 0.032522], ['doc_350', 1, 0.032522], ['doc_126', 1, 0.030579], ['doc_374', 1, 0.030579], ['doc_346', 1, 0.030077]]; reader saw [['doc_038', 1], ['doc_126', 1], ['doc_350', 1]]; selected line 'Department: Research Operations'; cited ['doc_038', 1]; answer 'Research Operations'
- `q765`: “What is the start date of Yuki Zhou?” gold doc_350 p1; ranked [['doc_038', 1, 0.032787], ['doc_350', 1, 0.032258], ['doc_126', 1, 0.031025], ['doc_374', 1, 0.030331], ['doc_346', 1, 0.03031]]; reader saw [['doc_038', 1], ['doc_126', 1], ['doc_350', 1]]; selected line 'Start date: January 7, 2025'; cited ['doc_038', 1]; answer 'January 7, 2025'
- `q778`: “What is the amount for Data migration on invoice INV-2233?” gold doc_356 p1; ranked [['doc_036', 1, 0.032522], ['doc_356', 1, 0.032522], ['doc_092', 1, 0.03009], ['doc_040', 1, 0.029762], ['doc_316', 1, 0.02901]]; reader saw [['doc_036', 1], ['doc_092', 1], ['doc_356', 1]]; selected line 'Data migration $662.95'; cited ['doc_036', 1]; answer '$662.95'
- `q783`: “What is the department of Tomas Ivanov?” gold doc_358 p1; ranked [['doc_286', 1, 0.032266], ['doc_358', 1, 0.032266], ['doc_247', 2, 0.032258], ['doc_254', 1, 0.03125], ['doc_314', 1, 0.030536]]; reader saw [['doc_247', 2], ['doc_286', 1], ['doc_358', 1]]; selected line 'Department: Regional Finance'; cited ['doc_286', 1]; answer 'Regional Finance'
- `q784`: “What is the start date of Tomas Ivanov?” gold doc_358 p1; ranked [['doc_286', 1, 0.032522], ['doc_358', 1, 0.032522], ['doc_247', 2, 0.031746], ['doc_290', 1, 0.030536], ['doc_254', 1, 0.030331]]; reader saw [['doc_247', 2], ['doc_286', 1], ['doc_358', 1]]; selected line 'Start date: November 14, 2024'; cited ['doc_286', 1]; answer 'November 14, 2024'
- `q796`: “What is the amount for Data migration on invoice INV-2001?” gold doc_364 p1; ranked [['doc_036', 1, 0.032522], ['doc_364', 1, 0.032522], ['doc_092', 1, 0.030536], ['doc_040', 1, 0.029958], ['doc_392', 1, 0.029206]]; reader saw [['doc_036', 1], ['doc_092', 1], ['doc_364', 1]]; selected line 'Data migration $662.95'; cited ['doc_036', 1]; answer '$662.95'
- `q820`: “What is the date of the letter about Lantern Wharf contract termination?” gold doc_377 p1; ranked [['doc_377', 2, 0.032787], ['doc_377', 1, 0.032258], ['doc_265', 1, 0.03031], ['doc_001', 1, 0.02885], ['doc_165', 2, 0.02879]]; reader saw [['doc_265', 1], ['doc_377', 1], ['doc_377', 2]]; selected line 'Date: September 22, 2025'; cited ['doc_377', 1]; answer 'September 22, 2025'
- `q821`: “What is the employee ID of Ingrid Bergstrom?” gold doc_378 p1; ranked [['doc_102', 1, 0.032266], ['doc_378', 1, 0.032266], ['doc_246', 1, 0.031754], ['doc_394', 1, 0.031754], ['doc_142', 1, 0.030769]]; reader saw [['doc_102', 1], ['doc_246', 1], ['doc_378', 1]]; selected line 'Employee ID: E-2632'; cited ['doc_102', 1]; answer 'E-2632'
- `q822`: “What is the department of Ingrid Bergstrom?” gold doc_378 p1; ranked [['doc_246', 1, 0.032018], ['doc_378', 1, 0.032018], ['doc_102', 1, 0.032002], ['doc_394', 1, 0.032002], ['doc_142', 1, 0.030769]]; reader saw [['doc_102', 1], ['doc_246', 1], ['doc_378', 1]]; selected line 'Department: Quality Assurance'; cited ['doc_246', 1]; answer 'Quality Assurance'
- `q823`: “What is the start date of Ingrid Bergstrom?” gold doc_378 p1; ranked [['doc_102', 1, 0.032266], ['doc_378', 1, 0.032266], ['doc_246', 1, 0.031754], ['doc_394', 1, 0.031754], ['doc_142', 1, 0.030769]]; reader saw [['doc_102', 1], ['doc_246', 1], ['doc_378', 1]]; selected line 'Start date: August 2, 2024'; cited ['doc_102', 1]; answer 'August 2, 2024'
- `q829`: “What is the date of the letter about Orchard Lock budget amendment?” gold doc_381 p1; ranked [['doc_381', 2, 0.032787], ['doc_381', 1, 0.032258], ['doc_029', 1, 0.02971], ['doc_013', 1, 0.029206], ['doc_280', 2, 0.028485]]; reader saw [['doc_029', 1], ['doc_381', 1], ['doc_381', 2]]; selected line 'Date: August 20, 2024'; cited ['doc_381', 1]; answer 'August 20, 2024'
- `q834`: “What is the total amount due on invoice INV-2327?” gold doc_384 p2; ranked [['doc_008', 2, 0.030769], ['doc_384', 2, 0.030679], ['doc_016', 2, 0.028624], ['doc_052', 2, 0.028309], ['doc_004', 2, 0.027253]]; reader saw [['doc_008', 2], ['doc_016', 2], ['doc_384', 2]]; selected line 'Total amount due: $4,075.56'; cited ['doc_008', 2]; answer '$4,075.56'
- `q839`: “What is the employee ID of Tomas Adeyemi?” gold doc_386 p1; ranked [['doc_338', 1, 0.032522], ['doc_386', 1, 0.032522], ['doc_286', 1, 0.031498], ['doc_162', 1, 0.031258], ['doc_014', 1, 0.030118]]; reader saw [['doc_286', 1], ['doc_338', 1], ['doc_386', 1]]; selected line 'Employee ID: E-5501'; cited ['doc_338', 1]; answer 'E-5501'
- `q840`: “What is the department of Tomas Adeyemi?” gold doc_386 p1; ranked [['doc_338', 1, 0.032522], ['doc_386', 1, 0.032522], ['doc_286', 1, 0.031746], ['doc_162', 1, 0.030769], ['doc_310', 1, 0.03055]]; reader saw [['doc_286', 1], ['doc_338', 1], ['doc_386', 1]]; selected line 'Department: Legal Affairs'; cited ['doc_338', 1]; answer 'Legal Affairs'
- `q841`: “What is the start date of Tomas Adeyemi?” gold doc_386 p1; ranked [['doc_338', 1, 0.032522], ['doc_386', 1, 0.032522], ['doc_286', 1, 0.031746], ['doc_162', 1, 0.030536], ['doc_014', 1, 0.030331]]; reader saw [['doc_286', 1], ['doc_338', 1], ['doc_386', 1]]; selected line 'Start date: May 6, 2024'; cited ['doc_338', 1]; answer 'May 6, 2024'
- `q853`: “What is the start date of Aisha Lindqvist?” gold doc_394 p1; ranked [['doc_382', 1, 0.032522], ['doc_394', 1, 0.032522], ['doc_142', 1, 0.031258], ['doc_014', 1, 0.030777], ['doc_170', 1, 0.029877]]; reader saw [['doc_142', 1], ['doc_382', 1], ['doc_394', 1]]; selected line 'Start date: February 14, 2024'; cited ['doc_382', 1]; answer 'February 14, 2024'
- `q860`: “What is the date of the letter about Summit Ridge site access request?” gold doc_397 p1; ranked [['doc_397', 2, 0.032018], ['doc_269', 1, 0.030303], ['doc_397', 1, 0.030214], ['doc_301', 1, 0.030092], ['doc_193', 1, 0.030018]]; reader saw [['doc_269', 1], ['doc_397', 1], ['doc_397', 2]]; selected line 'Date: October 19, 2025'; cited ['doc_269', 1]; answer 'October 19, 2025'
- `q864`: “What budget did the audit committee approve for the Gilded Walk project?” gold doc_399 p1; ranked [['doc_075', 1, 0.032522], ['doc_399', 1, 0.032266], ['doc_035', 1, 0.031754], ['doc_275', 1, 0.031498], ['doc_135', 1, 0.029631]]; reader saw [['doc_035', 1], ['doc_075', 1], ['doc_399', 1]]; selected line 'The audit committee approved a budget of $15,000.00 for the Gilded Walk'; cited ['doc_399', 1]; answer '$15,000.00'

### Failures and misses (82)

- `q028` (answerable, heldout): “What is the amount for Structural review on invoice INV-5110?” → '$3,757.56' (gold ['$2,800.53'], abstained=False, reason=None)
- `q051` (answerable, heldout): “What is the employee ID of Aisha Iyer?” → None (gold ['E-7703'], abstained=True, reason=entity_not_found)
- `q052` (answerable, heldout): “What is the department of Aisha Iyer?” → None (gold ['Customer Success'], abstained=True, reason=entity_not_found)
- `q053` (answerable, heldout): “What is the start date of Aisha Iyer?” → None (gold ['January 15, 2025'], abstained=True, reason=entity_not_found)
- `q145` (answerable, dev): “Who signed the letter about Saltmarsh Yard warranty extension?” → 'Margaret lvanov' (gold ['Margaret Ivanov'], abstained=False, reason=None)
- `q181` (answerable, dev): “What is the date of the letter about Northgate Depot vendor onboarding?” → 'April 21,2024' (gold ['April 21, 2024'], abstained=False, reason=None)
- `q184` (answerable, dev): “What is the start date of Stefan Kimura?” → 'July 11,2024' (gold ['July 11, 2024'], abstained=False, reason=None)
- `q185` (answerable, dev): “What budget did the operations committee approve for the Flint Bridge project?” → '$7 1,000.00' (gold ['$71,000.00'], abstained=False, reason=None)
- `q197` (answerable, dev): “Who is invoice INV-5660 billed to?” → None (gold ['Ashgrove Consulting'], abstained=True, reason=entity_not_found)
- `q205` (answerable, dev): “What is the amount for Data migration on invoice INV-8839?” → '$662.95' (gold ['$2,719.92'], abstained=False, reason=None)
- `q254` (answerable, heldout): “What is the total amount due on invoice INV-7526?” → '$4,075.56' (gold ['$6,311.10'], abstained=False, reason=None)
- `q267` (answerable, heldout): “What is the start date of Samir Jovanovic?” → 'July 14,2024' (gold ['July 14, 2024'], abstained=False, reason=None)
- `q273` (answerable, heldout): “What is the date of the letter about Northgate Depot safety inspection?” → 'April 23,2025' (gold ['April 23, 2025'], abstained=False, reason=None)
- `q313` (answerable, dev): “What is the start date of Mina Lindqvist?” → 'April 21,2025' (gold ['April 21, 2025'], abstained=False, reason=None)
- `q343` (answerable, dev): “What is the employee ID of Hiro Quintero?” → 'E-8325' (gold ['E-4712'], abstained=False, reason=None)
- `q344` (answerable, dev): “What is the department of Hiro Quintero?” → 'Quality Assurance' (gold ['Research Operations'], abstained=False, reason=None)
- `q345` (answerable, dev): “What is the start date of Hiro Quintero?” → 'September 27, 2025' (gold ['November 14, 2025'], abstained=False, reason=None)
- `q361` (answerable, dev): “What is the employee ID of Naomi Voss?” → 'E-5744' (gold ['E-2383'], abstained=False, reason=None)
- `q362` (answerable, dev): “What is the department of Naomi Voss?” → 'Legal Affairs' (gold ['Supply Planning'], abstained=False, reason=None)
- `q363` (answerable, dev): “What is the start date of Naomi Voss?” → 'November 11, 2024' (gold ['March 2, 2025'], abstained=False, reason=None)
- `q368` (answerable, heldout): “What is the employee ID of Yasmin Eriksen?” → 'E-6723' (gold ['E-3469'], abstained=False, reason=None)
- `q369` (answerable, heldout): “What is the department of Yasmin Eriksen?” → 'Legal Affairs' (gold ['Supply Planning'], abstained=False, reason=None)
- `q370` (answerable, heldout): “What is the start date of Yasmin Eriksen?” → 'November 21, 2025' (gold ['January 30, 2025'], abstained=False, reason=None)
- `q373` (answerable, dev): “What is the amount for Data migration on invoice INV-3527?” → '$662.95' (gold ['$3,784.21'], abstained=False, reason=None)
- `q374` (answerable, dev): “Who is invoice INV-3527 billed to?” → 'Moorland Supply' (gold ['Thornbury Associates'], abstained=False, reason=None)
- `q377` (answerable, heldout): “What is the amount for Data migration on invoice INV-5516?” → None (gold ['$1,813.83'], abstained=True, reason=entity_not_found)
- `q378` (answerable, heldout): “Who is invoice INV-5516 billed to?” → 'Moorland Supply' (gold ['Fairlight Dynamics'], abstained=False, reason=None)
- `q414` (answerable, heldout): “What is the employee ID of Yasmin Lindqvist?” → 'E-3469' (gold ['E-7344'], abstained=False, reason=None)
- `q416` (answerable, heldout): “What is the start date of Yasmin Lindqvist?” → 'January 30, 2025' (gold ['June 25, 2024'], abstained=False, reason=None)
- `q443` (answerable, dev): “What is the employee ID of Kwame Bergstrom?” → 'E-2724' (gold ['E-3259'], abstained=False, reason=None)
- `q444` (answerable, dev): “What is the department of Kwame Bergstrom?” → 'Quality Assurance' (gold ['Field Engineering'], abstained=False, reason=None)
- `q445` (answerable, dev): “What is the start date of Kwame Bergstrom?” → 'December 26, 2025' (gold ['June 6, 2024'], abstained=False, reason=None)
- `q449` (answerable, heldout): “What is the amount for Structural review on invoice INV-3109?” → '$1,671.83' (gold ['$1,521.96'], abstained=False, reason=None)
- `q469` (answerable, heldout): “What is the amount for Freight handling on invoice INV-6770?” → '$3,577.15' (gold ['$2,161.43'], abstained=False, reason=None)
- `q489` (answerable, dev): “What is the employee ID of Umar Sato?” → 'E-7237' (gold ['E-8078'], abstained=False, reason=None)
- `q490` (answerable, dev): “What is the department of Umar Sato?” → 'Regional Finance' (gold ['Quality Assurance'], abstained=False, reason=None)
- `q491` (answerable, dev): “What is the start date of Umar Sato?” → 'October 30, 2024' (gold ['November 27, 2024'], abstained=False, reason=None)
- `q537` (answerable, dev): “What is the amount for Training workshop on invoice INV-2541?” → '$1,842.34' (gold ['$3,991.61'], abstained=False, reason=None)
- `q570` (answerable, heldout): “What is the employee ID of Chloe Tshabalala?” → 'E-2738' (gold ['E-7138'], abstained=False, reason=None)
- `q571` (answerable, heldout): “What is the department of Chloe Tshabalala?” → 'Regional Finance' (gold ['Regional Finance'], abstained=False, reason=None)
- `q572` (answerable, heldout): “What is the start date of Chloe Tshabalala?” → 'June 25, 2025' (gold ['October 11, 2024'], abstained=False, reason=None)
- `q585` (answerable, dev): “What is the amount for Freight handling on invoice INV-6562?” → '$3,577.15' (gold ['$308.56'], abstained=False, reason=None)
- `q617` (answerable, dev): “What is the department of Umar Okonkwo?” → 'Regional Finance' (gold ['Research Operations'], abstained=False, reason=None)
- `q638` (answerable, heldout): “What is the start date of Aisha Tanaka?” → 'April 12,2024' (gold ['April 12, 2024'], abstained=False, reason=None)
- `q641` (answerable, dev): “What is the amount for Training workshop on invoice INV-5621?” → '$1,842.34' (gold ['$3,761.95'], abstained=False, reason=None)
- `q647` (answerable, heldout): “What is the start date of Rania Okonkwo?” → 'May 21,2024' (gold ['May 21, 2024'], abstained=False, reason=None)
- `q650` (answerable, dev): “What is the amount for Equipment lease on invoice INV-4400?” → '$2,149.44' (gold ['$623.03'], abstained=False, reason=None)
- `q652` (answerable, heldout): “What is the employee ID of Elena Ivanov?” → 'E-2869' (gold ['E-6817'], abstained=False, reason=None)
- `q653` (answerable, heldout): “What is the department of Elena Ivanov?” → 'Customer Success' (gold ['Supply Planning'], abstained=False, reason=None)
- `q654` (answerable, heldout): “What is the start date of Elena Ivanov?” → 'November 7, 2024' (gold ['December 6, 2024'], abstained=False, reason=None)
- `q686` (answerable, dev): “What is the employee ID of Nikhil Sato?” → 'E-1168' (gold ['E-3963'], abstained=False, reason=None)
- `q687` (answerable, dev): “What is the department of Nikhil Sato?” → 'Customer Success' (gold ['Customer Success'], abstained=False, reason=None)
- `q688` (answerable, dev): “What is the start date of Nikhil Sato?” → 'January 12, 2025' (gold ['May 12, 2024'], abstained=False, reason=None)
- `q696` (answerable, heldout): “What is the employee ID of Umar Underhill?” → 'E-2283' (gold ['E-6571'], abstained=False, reason=None)
- `q697` (answerable, heldout): “What is the department of Umar Underhill?” → 'Research Operations' (gold ['Research Operations'], abstained=False, reason=None)
- `q698` (answerable, heldout): “What is the start date of Umar Underhill?” → 'October 9, 2025' (gold ['November 16, 2025'], abstained=False, reason=None)
- `q701` (answerable, heldout): “What is the amount for Equipment lease on invoice INV-8093?” → '$3,482.06' (gold ['$4,513.79'], abstained=False, reason=None)
- `q720` (answerable, heldout): “What is the start date of Mina Haddad?” → 'January 23, 2024' (gold ['March 21, 2025'], abstained=False, reason=None)
- `q730` (answerable, heldout): “What budget did the operations committee approve for the Russet Edge project?” → '$7 1,000.00' (gold ['$71,000.00'], abstained=False, reason=None)
- `q746` (answerable, dev): “What is the employee ID of Daniel Jovanovic?” → 'E-8888' (gold ['E-3960'], abstained=False, reason=None)
- `q747` (answerable, dev): “What is the department of Daniel Jovanovic?” → 'Supply Planning' (gold ['Research Operations'], abstained=False, reason=None)
- `q748` (answerable, dev): “What is the start date of Daniel Jovanovic?” → 'July 14,2024' (gold ['March 7, 2024'], abstained=False, reason=None)
- `q751` (answerable, heldout): “What is the amount for Data migration on invoice INV-5338?” → '$662.95' (gold ['$4,637.52'], abstained=False, reason=None)
- `q759` (answerable, heldout): “What is the amount for Courier service on invoice INV-3071?” → None (gold ['$2,702.28'], abstained=True, reason=entity_not_found)
- `q760` (answerable, heldout): “Who is invoice INV-3071 billed to?” → 'Moorland Supply' (gold ['Inglewood Ventures'], abstained=False, reason=None)
- `q763` (answerable, heldout): “What is the employee ID of Yuki Zhou?” → 'E-6004' (gold ['E-5572'], abstained=False, reason=None)
- `q764` (answerable, heldout): “What is the department of Yuki Zhou?” → 'Research Operations' (gold ['Supply Planning'], abstained=False, reason=None)
- `q765` (answerable, heldout): “What is the start date of Yuki Zhou?” → 'January 7, 2025' (gold ['December 11, 2025'], abstained=False, reason=None)
- `q778` (answerable, dev): “What is the amount for Data migration on invoice INV-2233?” → '$662.95' (gold ['$3,188.63'], abstained=False, reason=None)
- `q783` (answerable, heldout): “What is the department of Tomas Ivanov?” → 'Regional Finance' (gold ['Customer Success'], abstained=False, reason=None)
- `q784` (answerable, heldout): “What is the start date of Tomas Ivanov?” → 'November 14, 2024' (gold ['September 5, 2025'], abstained=False, reason=None)
- `q796` (answerable, dev): “What is the amount for Data migration on invoice INV-2001?” → '$662.95' (gold ['$4,146.11'], abstained=False, reason=None)
- `q821` (answerable, heldout): “What is the employee ID of Ingrid Bergstrom?” → 'E-2632' (gold ['E-2453'], abstained=False, reason=None)
- `q822` (answerable, heldout): “What is the department of Ingrid Bergstrom?” → 'Quality Assurance' (gold ['Facilities'], abstained=False, reason=None)
- `q823` (answerable, heldout): “What is the start date of Ingrid Bergstrom?” → 'August 2, 2024' (gold ['January 4, 2024'], abstained=False, reason=None)
- `q834` (answerable, dev): “What is the total amount due on invoice INV-2327?” → '$4,075.56' (gold ['$8,391.99'], abstained=False, reason=None)
- `q839` (answerable, heldout): “What is the employee ID of Tomas Adeyemi?” → 'E-5501' (gold ['E-1237'], abstained=False, reason=None)
- `q840` (answerable, heldout): “What is the department of Tomas Adeyemi?” → 'Legal Affairs' (gold ['Legal Affairs'], abstained=False, reason=None)
- `q841` (answerable, heldout): “What is the start date of Tomas Adeyemi?” → 'May 6, 2024' (gold ['September 24, 2025'], abstained=False, reason=None)
- `q853` (answerable, heldout): “What is the start date of Aisha Lindqvist?” → 'February 14, 2024' (gold ['June 5, 2024'], abstained=False, reason=None)
- `q860` (answerable, dev): “What is the date of the letter about Summit Ridge site access request?” → 'October 19, 2025' (gold ['November 5, 2024'], abstained=False, reason=None)
- `q863` (answerable, heldout): “What is the start date of Yasmin Jovanovic?” → 'July 14,2024' (gold ['July 14, 2024'], abstained=False, reason=None)

## Access control (caller sees `demo` only, synthetic group model)

- Queries: 905; restricted-document questions: 167
- Restricted-document questions (167): refused 92; answered from an authorized document with a different answer 75; answer equal to the restricted gold answer 0.
  Refusal is only required when no authorized document holds the entity. With entity reuse an authorized document can mention the same name in another role, so an answer from it is a retrieval/reader error, not a leak.
- **Response leakage count: 0** of 905 responses contained a restricted document or chunk id anywhere in the serialized response (snippets, pages, citations, validation).
- Trace leakage count (unprivileged-scope trace records): 0
- By split: dev: 39/72 restricted refused, 0 leaks; heldout: 53/95 restricted refused, 0 leaks
- Not covered by this count, tested separately in the test suite: the page-image endpoint (404 for unauthorized), cache scoping, and score independence from restricted documents. Parent expansion is not implemented in this slice.

## Caveats

- Synthetic, generator-labelled corpus; every question is `text_sufficient`, so the slice cannot show a visual-retrieval gain.
- The hashing encoder is a lexical-semantic stand-in, not a learned embedding; dense and lexical results are therefore correlated.
- Region hit compares the cited OCR line to a generator bounding box; highlighted regions are retrieved regions, not verified support.
- Abstention thresholds were tuned on dev only, but the reader was fixed once after inspecting one dev and one heldout failure, so heldout is not a clean blind test. Use a new corpus seed for that.