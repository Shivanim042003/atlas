# Atlas slice evaluation

- Created: 2026-11-13T17:17:54Z  ·  corpus `8e23c815cfc8`  ·  config `925af9e7a83e`
- Answerer: `extractive-line-reader-v1`  ·  encoder: `hashing-1024-n345`  ·  labels: generator
- Questions: 905
- Local ANLS; not comparable to official MP-DocVQA.

## Corpus and index

- Profile `scale`: 400 documents, 700 pages, 80 restricted; entity reuse 0.35, noise level 0.8
- Questions: 865 answerable, 40 unanswerable; answerable by split {'dev': 414, 'heldout': 451}; by document type {'form': 264, 'invoice': 300, 'letter': 164, 'memo': 137}; by evidence type {'form': 628, 'prose': 137, 'table': 100}
- Distinctiveness filter: 135 of 1000 candidate questions excluded as ambiguous across documents (by document type {'form': 36, 'letter': 36, 'memo': 63}); the documents stay in the corpus as distractors.
- Index: 700 chunks, 1024-d vectors (2.867 MB), peak RSS of the evaluation process 56.0 MB
- Last ingest: 400 documents / 700 pages in 86.01 s (8.14 pages/s, 2 OCR workers, 0 failed)

## Retrieval ablations 1-2: dense vs lexical vs hybrid RRF (answerable questions)

The development split is the Phase 2 baseline; heldout is reported alongside and was not used for tuning.

### Split: dev (baseline)

| Mode | n | MRR | Page R@1 | Page R@3 | Page R@5 | Doc R@1 | Doc R@3 | Doc R@5 | p50 ms | p95 ms |
|---|---|---|---|---|---|---|---|---|---|---|
| dense | 414 | 0.817 | 0.725 | 0.894 | 0.935 | 0.763 | 0.906 | 0.942 | 0.548 | 0.821 |
| lexical | 414 | 0.868 | 0.763 | 0.971 | 0.978 | 0.959 | 0.990 | 0.998 | 1.448 | 2.089 |
| hybrid | 414 | 0.915 | 0.862 | 0.959 | 0.973 | 0.918 | 0.969 | 0.986 | 2.083 | 3.522 |

### Split: heldout

| Mode | n | MRR | Page R@1 | Page R@3 | Page R@5 | Doc R@1 | Doc R@3 | Doc R@5 | p50 ms | p95 ms |
|---|---|---|---|---|---|---|---|---|---|---|
| dense | 451 | 0.822 | 0.714 | 0.918 | 0.953 | 0.752 | 0.922 | 0.953 | 0.556 | 0.828 |
| lexical | 451 | 0.841 | 0.718 | 0.962 | 0.969 | 0.913 | 0.976 | 0.987 | 1.457 | 2.483 |
| hybrid | 451 | 0.896 | 0.825 | 0.965 | 0.976 | 0.880 | 0.973 | 0.985 | 2.165 | 3.516 |

### Split: all

| Mode | n | MRR | Page R@1 | Page R@3 | Page R@5 | Doc R@1 | Doc R@3 | Doc R@5 | p50 ms | p95 ms |
|---|---|---|---|---|---|---|---|---|---|---|
| dense | 865 | 0.819 | 0.719 | 0.906 | 0.945 | 0.757 | 0.914 | 0.948 | 0.551 | 0.825 |
| lexical | 865 | 0.854 | 0.740 | 0.967 | 0.973 | 0.935 | 0.983 | 0.992 | 1.454 | 2.256 |
| hybrid | 865 | 0.905 | 0.843 | 0.962 | 0.975 | 0.898 | 0.971 | 0.985 | 2.126 | 3.521 |

### By evidence type (dev split)

| Evidence type | Mode | n | MRR | Page R@1 | Page R@3 |
|---|---|---|---|---|---|
| form | dense | 304 | 0.792 | 0.684 | 0.885 |
| form | lexical | 304 | 0.833 | 0.691 | 0.974 |
| form | hybrid | 304 | 0.908 | 0.849 | 0.961 |
| prose | dense | 59 | 1.000 | 1.000 | 1.000 |
| prose | lexical | 59 | 1.000 | 1.000 | 1.000 |
| prose | hybrid | 59 | 1.000 | 1.000 | 1.000 |
| table | dense | 51 | 0.753 | 0.647 | 0.824 |
| table | lexical | 51 | 0.925 | 0.922 | 0.922 |
| table | hybrid | 51 | 0.856 | 0.784 | 0.902 |

### By document type (dev split)

| Document type | Mode | n | MRR | Page R@1 | Page R@3 |
|---|---|---|---|---|---|
| form | dense | 126 | 0.893 | 0.809 | 0.968 |
| form | lexical | 126 | 0.929 | 0.881 | 0.976 |
| form | hybrid | 126 | 0.920 | 0.865 | 0.968 |
| invoice | dense | 153 | 0.659 | 0.523 | 0.765 |
| invoice | lexical | 153 | 0.825 | 0.706 | 0.941 |
| invoice | hybrid | 153 | 0.890 | 0.843 | 0.922 |
| letter | dense | 76 | 0.865 | 0.776 | 0.947 |
| letter | lexical | 76 | 0.750 | 0.500 | 1.000 |
| letter | hybrid | 76 | 0.890 | 0.789 | 0.987 |
| memo | dense | 59 | 1.000 | 1.000 | 1.000 |
| memo | lexical | 59 | 1.000 | 1.000 | 1.000 |
| memo | hybrid | 59 | 1.000 | 1.000 | 1.000 |

### Top-1 error analysis (all answerable questions)

| Mode | Top page correct | Wrong page of the right document | Page of another document |
|---|---|---|---|
| dense | 622 | 33 | 210 |
| lexical | 640 | 169 | 56 |
| hybrid | 729 | 48 | 88 |

## Answering (hybrid, uncached, warm)

Metrics are reported per question group, each with its own denominator.

### Answerable questions

| Slice | n | ANLS | EM | Cite page | Region hit | Unnecessary refusal |
|---|---|---|---|---|---|---|
| overall | 865 | 0.824 | 0.675 | 0.841 | 0.734 | 0.034 |
| split:dev | 414 | 0.840 | 0.684 | 0.858 | 0.749 | 0.027 |
| split:heldout | 451 | 0.808 | 0.667 | 0.825 | 0.721 | 0.040 |

### Unanswerable questions

| Slice | n | Correct abstention | Unsupported answer |
|---|---|---|---|
| overall | 40 | 1.000 | 0.000 |
| split:dev | 20 | 1.000 | 0.000 |
| split:heldout | 20 | 1.000 | 0.000 |

### Latency (all questions)

| Slice | n | p50 ms | p95 ms |
|---|---|---|---|
| overall | 905 | 2.84 | 4.91 |
| split:dev | 434 | 2.86 | 4.76 |
| split:heldout | 471 | 2.83 | 5.0 |

### Top-1 page misses (136 of 865 answerable)

The reader scans every retrieved evidence unit, not just the top page, so a top-1 miss can still be answered correctly.

- `q003`: “Who signed the letter about Lantern Wharf pilot extension?” gold doc_001 p2; ranked [['doc_001', 1, 0.032522], ['doc_001', 2, 0.032522], ['doc_033', 2, 0.031025], ['doc_309', 2, 0.03031], ['doc_141', 2, 0.03009]]; reader saw [['doc_001', 1], ['doc_001', 2], ['doc_033', 2]]; selected line 'Signed by: Umar Watanabe ‘'; cited ['doc_001', 2]; answer 'Umar Watanabe ‘'
- `q021`: “Who signed the letter about Elmwood Depot budget amendment?” gold doc_009 p2; ranked [['doc_009', 1, 0.032018], ['doc_009', 2, 0.032002], ['doc_025', 2, 0.031545], ['doc_345', 2, 0.030769], ['doc_381', 2, 0.030159]]; reader saw [['doc_009', 1], ['doc_009', 2], ['doc_025', 2]]; selected line 'Signed by: Yuki Fontaine'; cited ['doc_009', 2]; answer 'Yuki Fontaine'
- `q023`: “What is the employee ID of Yasmin Quintero?” gold doc_010 p1; ranked [['doc_146', 1, 0.032787], ['doc_010', 1, 0.032258], ['doc_006', 1, 0.031498], ['doc_054', 1, 0.031498], ['doc_158', 1, 0.030769]]; reader saw [['doc_006', 1], ['doc_010', 1], ['doc_146', 1]]; selected line 'Employee ID: E-8325'; cited ['doc_146', 1]; answer 'E-8325'
- `q051`: “What is the employee ID of Aisha Iyer?” gold doc_022 p1; ranked [['doc_290', 1, 0.032266], ['doc_394', 1, 0.032018], ['doc_382', 1, 0.032002], ['doc_338', 1, 0.031754], ['doc_022', 1, 0.030769]]; reader saw [['doc_290', 1], ['doc_382', 1], ['doc_394', 1]]; selected line None; cited None; answer None
- `q052`: “What is the department of Aisha Iyer?” gold doc_022 p1; ranked [['doc_290', 1, 0.032522], ['doc_394', 1, 0.032018], ['doc_382', 1, 0.031498], ['doc_338', 1, 0.031281], ['doc_022', 1, 0.029469]]; reader saw [['doc_290', 1], ['doc_382', 1], ['doc_394', 1]]; selected line None; cited None; answer None
- `q053`: “What is the start date of Aisha Iyer?” gold doc_022 p1; ranked [['doc_290', 1, 0.032266], ['doc_382', 1, 0.032266], ['doc_338', 1, 0.031754], ['doc_394', 1, 0.031754], ['doc_022', 1, 0.030769]]; reader saw [['doc_290', 1], ['doc_338', 1], ['doc_382', 1]]; selected line None; cited None; answer None
- `q066`: “Who signed the letter about Orchard Lock site access request?” gold doc_029 p2; ranked [['doc_029', 1, 0.032787], ['doc_029', 2, 0.032258], ['doc_353', 2, 0.031025], ['doc_269', 2, 0.030118], ['doc_069', 2, 0.029877]]; reader saw [['doc_029', 1], ['doc_029', 2], ['doc_353', 2]]; selected line 'Signed by: Elena Voss R'; cited ['doc_029', 2]; answer 'Elena Voss R'
- `q072`: “What is the deadline for the Amber Gate project?” gold doc_031 p2; ranked [['doc_031', 1, 0.032522], ['doc_031', 2, 0.032522], ['doc_019', 2, 0.031498], ['doc_067', 2, 0.031258], ['doc_115', 2, 0.03055]]; reader saw [['doc_019', 2], ['doc_031', 1], ['doc_031', 2]]; selected line ': The Amber Gate project deadline is October 7, 2024. :'; cited ['doc_031', 2]; answer ': October 7, 2024. :'
- `q083`: “What is the total amount due on invoice INV-8151?” gold doc_036 p2; ranked [['doc_112', 2, 0.030366], ['doc_304', 2, 0.028309], ['doc_028', 2, 0.028191], ['doc_124', 2, 0.025625], ['doc_136', 2, 0.023333]]; reader saw [['doc_028', 2], ['doc_112', 2], ['doc_304', 2]]; selected line None; cited None; answer None
- `q086`: “What is the employee ID of Leon Moreau?” gold doc_038 p1; ranked [['doc_154', 1, 0.032787], ['doc_038', 1, 0.032258], ['doc_174', 1, 0.031025], ['doc_214', 1, 0.03101], ['doc_010', 1, 0.030579]]; reader saw [['doc_038', 1], ['doc_154', 1], ['doc_174', 1]]; selected line 'Employee ID: E-1059'; cited ['doc_154', 1]; answer 'E-1059'
- `q087`: “What is the department of Leon Moreau?” gold doc_038 p1; ranked [['doc_154', 1, 0.032787], ['doc_038', 1, 0.032258], ['doc_010', 1, 0.031025], ['doc_174', 1, 0.030769], ['doc_178', 1, 0.030118]]; reader saw [['doc_010', 1], ['doc_038', 1], ['doc_154', 1]]; selected line 'Department: Legal Affairs'; cited ['doc_154', 1]; answer 'Legal Affairs'
- `q088`: “What is the start date of Leon Moreau?” gold doc_038 p1; ranked [['doc_154', 1, 0.032787], ['doc_038', 1, 0.032258], ['doc_010', 1, 0.031258], ['doc_174', 1, 0.03055], ['doc_214', 1, 0.03055]]; reader saw [['doc_010', 1], ['doc_038', 1], ['doc_154', 1]]; selected line 'Start date: June 10, 2024'; cited ['doc_154', 1]; answer 'June 10, 2024'
- `q092`: “Who is invoice INV-1621 billed to?” gold doc_040 p1; ranked [['doc_040', 2, 0.032266], ['doc_040', 1, 0.032258], ['doc_256', 1, 0.025904], ['doc_072', 2, 0.024198], ['doc_272', 1, 0.016393]]; reader saw [['doc_040', 1], ['doc_040', 2], ['doc_256', 1]]; selected line 'Bill to: Northfield Associates'; cited ['doc_040', 1]; answer 'Northfield Associates'
- `q111`: “What is the date of the letter about Oakridge Plaza pilot extension?” gold doc_049 p1; ranked [['doc_049', 2, 0.032266], ['doc_049', 1, 0.032258], ['doc_169', 1, 0.031545], ['doc_173', 1, 0.030769], ['doc_173', 2, 0.030331]]; reader saw [['doc_049', 1], ['doc_049', 2], ['doc_169', 1]]; selected line 'Date: October 25, 2025'; cited ['doc_049', 1]; answer 'October 25, 2025'
- `q169`: “What is the amount for Courier service on invoice INV-6168?” gold doc_076 p1; ranked [['doc_380', 1, 0.030622], ['doc_084', 1, 0.030579], ['doc_192', 1, 0.030536], ['doc_368', 1, 0.03031], ['doc_176', 1, 0.029911]]; reader saw [['doc_084', 1], ['doc_192', 1], ['doc_380', 1]]; selected line None; cited None; answer None
- `q170`: “Who is invoice INV-6168 billed to?” gold doc_076 p1; ranked [['doc_076', 2, 0.031545], ['doc_008', 1, 0.021729], ['doc_272', 1, 0.016393], ['doc_184', 2, 0.016129], ['doc_232', 1, 0.016129]]; reader saw [['doc_008', 1], ['doc_076', 2], ['doc_272', 1]]; selected line 'Bill to: Quillfeather Associates'; cited ['doc_008', 1]; answer 'Quillfeather Associates'
- `q171`: “Who signed the letter about Dunlin Pier safety inspection?” gold doc_077 p2; ranked [['doc_077', 1, 0.032787], ['doc_077', 2, 0.032258], ['doc_125', 2, 0.030798], ['doc_057', 2, 0.030777], ['doc_121', 2, 0.030536]]; reader saw [['doc_077', 1], ['doc_077', 2], ['doc_125', 2]]; selected line 'Signed by: Priya Kimura A'; cited ['doc_077', 2]; answer 'Priya Kimura A'
- `q173`: “What is the employee ID of Farid Lindqvist?” gold doc_078 p1; ranked [['doc_326', 1, 0.032787], ['doc_078', 1, 0.032002], ['doc_394', 1, 0.030622], ['doc_382', 1, 0.03009], ['doc_170', 1, 0.030077]]; reader saw [['doc_078', 1], ['doc_326', 1], ['doc_394', 1]]; selected line 'Employee ID: E-3710'; cited ['doc_326', 1]; answer 'E-3710'
- `q180`: “Who signed the letter about Northgate Depot vendor onboarding?” gold doc_081 p2; ranked [['doc_081', 1, 0.032522], ['doc_081', 2, 0.032522], ['doc_017', 2, 0.030579], ['doc_125', 2, 0.030366], ['doc_117', 2, 0.029877]]; reader saw [['doc_017', 2], ['doc_081', 1], ['doc_081', 2]]; selected line '‘Signed by: Greta Zhou'; cited ['doc_081', 2]; answer 'Greta Zhou'
- `q186`: “What is the total amount due on invoice INV-1520?” gold doc_084 p2; ranked [['doc_112', 2, 0.030366], ['doc_304', 2, 0.029857], ['doc_028', 2, 0.028382], ['doc_084', 1, 0.026494], ['doc_124', 2, 0.025385]]; reader saw [['doc_028', 2], ['doc_112', 2], ['doc_304', 2]]; selected line None; cited None; answer None
- `q197`: “Who is invoice INV-5660 billed to?” gold doc_088 p1; ranked [['doc_256', 1, 0.025253], ['doc_072', 2, 0.025253], ['doc_076', 2, 0.02313], ['doc_088', 1, 0.016393], ['doc_272', 1, 0.016393]]; reader saw [['doc_072', 2], ['doc_076', 2], ['doc_256', 1]]; selected line None; cited None; answer None
- `q205`: “What is the amount for Data migration on invoice INV-8839?” gold doc_092 p1; ranked [['doc_036', 1, 0.032522], ['doc_092', 1, 0.032522], ['doc_392', 1, 0.030159], ['doc_336', 1, 0.030077], ['doc_176', 1, 0.029762]]; reader saw [['doc_036', 1], ['doc_092', 1], ['doc_392', 1]]; selected line 'Data migration. ; $662.95'; cited ['doc_036', 1]; answer '$662.95'
- `q225`: “What is the date of the letter about Cedar Yard expansion approval?” gold doc_101 p1; ranked [['doc_101', 2, 0.032787], ['doc_101', 1, 0.032002], ['doc_203', 1, 0.03101], ['doc_261', 1, 0.030622], ['doc_349', 2, 0.03009]]; reader saw [['doc_101', 1], ['doc_101', 2], ['doc_203', 1]]; selected line 'Date: July 19, 2024'; cited ['doc_101', 1]; answer 'July 19, 2024'
- `q234`: “What is the date of the letter about Nettlebed Plaza budget amendment?” gold doc_105 p1; ranked [['doc_105', 2, 0.032787], ['doc_105', 1, 0.032258], ['doc_013', 1, 0.029644], ['doc_009', 1, 0.028595], ['doc_021', 1, 0.028595]]; reader saw [['doc_013', 1], ['doc_105', 1], ['doc_105', 2]]; selected line 'Date: July.16,2024'; cited ['doc_105', 1]; answer 'July.16,2024'
- `q242`: “Who signed the letter about Pewter Gate vendor onboarding?” gold doc_109 p2; ranked [['doc_109', 1, 0.032522], ['doc_109', 2, 0.032522], ['doc_017', 2, 0.030366], ['doc_373', 2, 0.02971], ['doc_117', 2, 0.02967]]; reader saw [['doc_017', 2], ['doc_109', 1], ['doc_109', 2]]; selected line 'Signed by: Aisha. Zhou 2'; cited ['doc_109', 2]; answer 'Aisha. Zhou 2'
- `q254`: “What is the total amount due on invoice INV-7526?” gold doc_116 p2; ranked [['doc_112', 2, 0.029514], ['doc_116', 2, 0.029052], ['doc_028', 2, 0.028778], ['doc_304', 2, 0.02683], ['doc_124', 2, 0.025625]]; reader saw [['doc_028', 2], ['doc_112', 2], ['doc_116', 2]]; selected line 'Total amount due: $9,405.21'; cited ['doc_112', 2]; answer '$9,405.21'
- `q258`: “What is the date of the letter about Ashford Quay vendor onboarding?” gold doc_117 p1; ranked [['doc_117', 2, 0.032787], ['doc_117', 1, 0.032258], ['doc_157', 1, 0.027746], ['doc_129', 1, 0.02753], ['doc_109', 1, 0.027497]]; reader saw [['doc_117', 1], ['doc_117', 2], ['doc_157', 1]]; selected line 'Date: December 7, 2024'; cited ['doc_117', 1]; answer 'December 7, 2024'
- `q263`: “What is the amount for Freight handling on invoice INV-1590?” gold doc_120 p1; ranked [['doc_084', 1, 0.031778], ['doc_304', 1, 0.030798], ['doc_224', 1, 0.030536], ['doc_272', 1, 0.030018], ['doc_380', 1, 0.029139]]; reader saw [['doc_084', 1], ['doc_224', 1], ['doc_304', 1]]; selected line 'Freight handling ; $3,577.15'; cited ['doc_084', 1]; answer '$3,577.15'
- `q264`: “Who is invoice INV-1590 billed to?” gold doc_120 p1; ranked [['doc_120', 2, 0.027757], ['doc_008', 1, 0.025517], ['doc_272', 1, 0.016393], ['doc_124', 1, 0.016129], ['doc_184', 2, 0.016129]]; reader saw [['doc_008', 1], ['doc_120', 2], ['doc_272', 1]]; selected line 'Bill to: Quillfeather Associates'; cited ['doc_008', 1]; answer 'Quillfeather Associates'
- `q273`: “What is the date of the letter about Northgate Depot safety inspection?” gold doc_125 p1; ranked [['doc_125', 2, 0.032787], ['doc_125', 1, 0.031514], ['doc_081', 1, 0.031025], ['doc_081', 2, 0.030798], ['doc_097', 1, 0.02971]]; reader saw [['doc_081', 1], ['doc_125', 1], ['doc_125', 2]]; selected line '~~ Date: Aprit 23, 2025'; cited ['doc_125', 1]; answer 'Aprit 23, 2025'
- `q278`: “What is the deadline for the Cedar Spur project?” gold doc_127 p2; ranked [['doc_071', 2, 0.031778], ['doc_127', 1, 0.031545], ['doc_127', 2, 0.031514], ['doc_203', 2, 0.030777], ['doc_007', 2, 0.030622]]; reader saw [['doc_071', 2], ['doc_127', 1], ['doc_127', 2]]; selected line 'The Cedar Spur project deadline is April 19, 2025.'; cited ['doc_127', 2]; answer 'April 19, 2025'
- `q299`: “Who signed the letter about Ashford Quay lease renewal?” gold doc_137 p2; ranked [['doc_137', 1, 0.032522], ['doc_137', 2, 0.032522], ['doc_113', 2, 0.030366], ['doc_141', 2, 0.030118], ['doc_237', 2, 0.029851]]; reader saw [['doc_113', 2], ['doc_137', 1], ['doc_137', 2]]; selected line 'Signed by: Naomi Hoffmann : f'; cited ['doc_137', 2]; answer 'Naomi Hoffmann : f'
- `q307`: “What is the amount for Structural review on invoice INV-3647?” gold doc_140 p1; ranked [['doc_284', 1, 0.031778], ['doc_140', 1, 0.031754], ['doc_332', 1, 0.030536], ['doc_008', 1, 0.029387], ['doc_068', 1, 0.029387]]; reader saw [['doc_140', 1], ['doc_284', 1], ['doc_332', 1]]; selected line None; cited None; answer None
- `q310`: “What is the date of the letter about Ashford Quay pilot extension?” gold doc_141 p1; ranked [['doc_141', 2, 0.032787], ['doc_141', 1, 0.032258], ['doc_137', 1, 0.030303], ['doc_001', 1, 0.028958], ['doc_117', 1, 0.028718]]; reader saw [['doc_137', 1], ['doc_141', 1], ['doc_141', 2]]; selected line 'Date: October 2, 2025 :'; cited ['doc_141', 1]; answer 'October 2, 2025 :'
- `q316`: “What is the amount for Courier service on invoice INV-5126?” gold doc_144 p1; ranked [['doc_256', 1, 0.031778], ['doc_084', 1, 0.031746], ['doc_380', 1, 0.031054], ['doc_192', 1, 0.03101], ['doc_176', 1, 0.030118]]; reader saw [['doc_084', 1], ['doc_256', 1], ['doc_380', 1]]; selected line None; cited None; answer None
- `q317`: “Who is invoice INV-5126 billed to?” gold doc_144 p1; ranked [['doc_256', 1, 0.02782], ['doc_008', 1, 0.021866], ['doc_144', 2, 0.016393], ['doc_272', 1, 0.016393], ['doc_184', 2, 0.016129]]; reader saw [['doc_008', 1], ['doc_144', 2], ['doc_256', 1]]; selected line 'Bill to: Silverton Group'; cited ['doc_256', 1]; answer 'Silverton Group'
- `q318`: “Who signed the letter about Oakridge Plaza expansion approval?” gold doc_145 p2; ranked [['doc_145', 1, 0.032522], ['doc_145', 2, 0.032266], ['doc_101', 2, 0.030777], ['doc_337', 2, 0.030415], ['doc_173', 2, 0.030331]]; reader saw [['doc_101', 2], ['doc_145', 1], ['doc_145', 2]]; selected line '‘Signed by: Stefan Brennan'; cited ['doc_145', 2]; answer 'Stefan Brennan'
- `q333`: “Who is invoice INV-2110 billed to?” gold doc_152 p1; ranked [['doc_152', 2, 0.028589], ['doc_152', 1, 0.028034], ['doc_256', 1, 0.026779], ['doc_080', 2, 0.023903], ['doc_272', 1, 0.016393]]; reader saw [['doc_152', 1], ['doc_152', 2], ['doc_256', 1]]; selected line 'Bill to: Tidewell Services'; cited ['doc_152', 1]; answer 'Tidewell Services'
- `q338`: “What is the total amount due on invoice INV-8135?” gold doc_156 p2; ranked [['doc_112', 2, 0.029324], ['doc_028', 2, 0.02837], ['doc_304', 2, 0.027271], ['doc_136', 2, 0.023158], ['doc_076', 2, 0.022833]]; reader saw [['doc_028', 2], ['doc_112', 2], ['doc_304', 2]]; selected line None; cited None; answer None
- `q343`: “What is the employee ID of Hiro Quintero?” gold doc_158 p1; ranked [['doc_146', 1, 0.032522], ['doc_158', 1, 0.032522], ['doc_006', 1, 0.031498], ['doc_054', 1, 0.031498], ['doc_322', 1, 0.030769]]; reader saw [['doc_006', 1], ['doc_146', 1], ['doc_158', 1]]; selected line 'Employee ID: E-8325'; cited ['doc_146', 1]; answer 'E-8325'
- `q344`: “What is the department of Hiro Quintero?” gold doc_158 p1; ranked [['doc_146', 1, 0.032522], ['doc_158', 1, 0.032522], ['doc_006', 1, 0.031258], ['doc_054', 1, 0.031258], ['doc_010', 1, 0.030331]]; reader saw [['doc_006', 1], ['doc_146', 1], ['doc_158', 1]]; selected line 'Department: Quality Assurance'; cited ['doc_146', 1]; answer 'Quality Assurance'
- `q349`: “What is the amount for Courier service on invoice INV-4649?” gold doc_160 p1; ranked [['doc_084', 1, 0.031025], ['doc_192', 1, 0.029877], ['doc_368', 1, 0.029631], ['doc_380', 1, 0.029287], ['doc_256', 1, 0.029052]]; reader saw [['doc_084', 1], ['doc_192', 1], ['doc_368', 1]]; selected line None; cited None; answer None
- `q368`: “What is the employee ID of Yasmin Eriksen?” gold doc_170 p1; ranked [['doc_094', 1, 0.032522], ['doc_170', 1, 0.032522], ['doc_202', 1, 0.030536], ['doc_082', 1, 0.03009], ['doc_198', 1, 0.029911]]; reader saw [['doc_094', 1], ['doc_170', 1], ['doc_202', 1]]; selected line 'Employee ID: E-6723'; cited ['doc_094', 1]; answer 'E-6723'
- `q369`: “What is the department of Yasmin Eriksen?” gold doc_170 p1; ranked [['doc_094', 1, 0.032522], ['doc_170', 1, 0.032522], ['doc_202', 1, 0.030536], ['doc_010', 1, 0.030331], ['doc_082', 1, 0.03031]]; reader saw [['doc_094', 1], ['doc_170', 1], ['doc_202', 1]]; selected line 'Department: Legal Affairs'; cited ['doc_094', 1]; answer 'Legal Affairs'
- `q370`: “What is the start date of Yasmin Eriksen?” gold doc_170 p1; ranked [['doc_094', 1, 0.032522], ['doc_170', 1, 0.032522], ['doc_010', 1, 0.030579], ['doc_202', 1, 0.030536], ['doc_082', 1, 0.03009]]; reader saw [['doc_010', 1], ['doc_094', 1], ['doc_170', 1]]; selected line 'Start date: November 21, 2025'; cited ['doc_094', 1]; answer 'November 21, 2025'
- `q373`: “What is the amount for Data migration on invoice INV-3527?” gold doc_172 p1; ranked [['doc_036', 1, 0.032522], ['doc_172', 1, 0.032522], ['doc_176', 1, 0.030798], ['doc_392', 1, 0.030159], ['doc_316', 1, 0.029857]]; reader saw [['doc_036', 1], ['doc_172', 1], ['doc_176', 1]]; selected line 'Data migration. ; $662.95'; cited ['doc_036', 1]; answer '$662.95'
- `q377`: “What is the amount for Data migration on invoice INV-5516?” gold doc_176 p1; ranked [['doc_036', 1, 0.032522], ['doc_176', 1, 0.032522], ['doc_392', 1, 0.030366], ['doc_344', 1, 0.030077], ['doc_316', 1, 0.029877]]; reader saw [['doc_036', 1], ['doc_176', 1], ['doc_392', 1]]; selected line 'Data migration. ; $662.95'; cited ['doc_036', 1]; answer '$662.95'
- `q380`: “What is the date of the letter about Heron Annex insurance claim?” gold doc_177 p1; ranked [['doc_177', 2, 0.032787], ['doc_177', 1, 0.032258], ['doc_313', 2, 0.031746], ['doc_313', 1, 0.03125], ['doc_181', 1, 0.030077]]; reader saw [['doc_177', 1], ['doc_177', 2], ['doc_313', 2]]; selected line 'Date: October 18, 2024 :'; cited ['doc_177', 1]; answer 'October 18, 2024 :'
- `q386`: “What is the amount for Audit preparation on invoice INV-1602?” gold doc_180 p1; ranked [['doc_256', 1, 0.032018], ['doc_036', 1, 0.031025], ['doc_332', 1, 0.03009], ['doc_276', 1, 0.030018], ['doc_132', 1, 0.029631]]; reader saw [['doc_036', 1], ['doc_256', 1], ['doc_332', 1]]; selected line None; cited None; answer None
- `q387`: “Who is invoice INV-1602 billed to?” gold doc_180 p1; ranked [['doc_008', 1, 0.023823], ['doc_180', 2, 0.016393], ['doc_272', 1, 0.016393], ['doc_184', 2, 0.016129], ['doc_232', 1, 0.016129]]; reader saw [['doc_008', 1], ['doc_180', 2], ['doc_272', 1]]; selected line 'Bill to: Quillfeather Associates'; cited ['doc_008', 1]; answer 'Quillfeather Associates'
- `q388`: “Who signed the letter about Heron Annex warranty extension?” gold doc_181 p2; ranked [['doc_181', 1, 0.032522], ['doc_181', 2, 0.032522], ['doc_065', 2, 0.030579], ['doc_221', 1, 0.03055], ['doc_225', 2, 0.029877]]; reader saw [['doc_065', 2], ['doc_181', 1], ['doc_181', 2]]; selected line 'Signed by: Chloe Romero ;'; cited ['doc_181', 2]; answer 'Chloe Romero'
- `q404`: “Who signed the letter about Yarmouth Spur insurance claim?” gold doc_189 p2; ranked [['doc_189', 1, 0.032522], ['doc_189', 2, 0.032522], ['doc_177', 2, 0.031498], ['doc_313', 2, 0.03101], ['doc_213', 2, 0.029877]]; reader saw [['doc_177', 2], ['doc_189', 1], ['doc_189', 2]]; selected line 'Signed by: Wel Lindqvist - -'; cited ['doc_189', 2]; answer 'Wel Lindqvist - -'
- `q414`: “What is the employee ID of Yasmin Lindqvist?” gold doc_194 p1; ranked [['doc_170', 1, 0.032522], ['doc_202', 1, 0.032266], ['doc_194', 1, 0.032002], ['doc_394', 1, 0.029274], ['doc_094', 1, 0.029236]]; reader saw [['doc_170', 1], ['doc_194', 1], ['doc_202', 1]]; selected line 'Employee ID: E-3469'; cited ['doc_170', 1]; answer 'E-3469'
- `q415`: “What is the department of Yasmin Lindqvist?” gold doc_194 p1; ranked [['doc_170', 1, 0.032522], ['doc_202', 1, 0.032522], ['doc_194', 1, 0.031746], ['doc_014', 1, 0.029877], ['doc_142', 1, 0.028958]]; reader saw [['doc_170', 1], ['doc_194', 1], ['doc_202', 1]]; selected line 'Department: Supply Planning'; cited ['doc_170', 1]; answer 'Supply Planning'
- `q416`: “What is the start date of Yasmin Lindqvist?” gold doc_194 p1; ranked [['doc_170', 1, 0.032522], ['doc_202', 1, 0.032522], ['doc_194', 1, 0.031746], ['doc_014', 1, 0.029418], ['doc_082', 1, 0.029139]]; reader saw [['doc_170', 1], ['doc_194', 1], ['doc_202', 1]]; selected line 'Start date: January 30, 2025'; cited ['doc_170', 1]; answer 'January 30, 2025'
- `q422`: “Who signed the letter about Thistle Court expansion approval?” gold doc_197 p2; ranked [['doc_197', 1, 0.032522], ['doc_197', 2, 0.032522], ['doc_101', 2, 0.031498], ['doc_337', 2, 0.030118], ['doc_045', 2, 0.02967]]; reader saw [['doc_101', 2], ['doc_197', 1], ['doc_197', 2]]; selected line 'Signed by: Samir Tanaka'; cited ['doc_197', 2]; answer 'Samir Tanaka'
- `q441`: “Who signed the letter about Cormorant Slip budget amendment?” gold doc_205 p2; ranked [['doc_205', 1, 0.032787], ['doc_205', 2, 0.032258], ['doc_321', 2, 0.029958], ['doc_345', 2, 0.029514], ['doc_381', 2, 0.029031]]; reader saw [['doc_205', 1], ['doc_205', 2], ['doc_321', 2]]; selected line 'Signed by: Carmen Sato ;'; cited ['doc_205', 2]; answer 'Carmen Sato'
- `q443`: “What is the employee ID of Kwame Bergstrom?” gold doc_206 p1; ranked [['doc_246', 1, 0.032522], ['doc_306', 1, 0.032522], ['doc_114', 1, 0.031498], ['doc_206', 1, 0.031498], ['doc_394', 1, 0.03031]]; reader saw [['doc_114', 1], ['doc_246', 1], ['doc_306', 1]]; selected line 'Employee ID: E-2119 :'; cited ['doc_246', 1]; answer 'E-2119 :'
- `q444`: “What is the department of Kwame Bergstrom?” gold doc_206 p1; ranked [['doc_246', 1, 0.032522], ['doc_306', 1, 0.032266], ['doc_206', 1, 0.032002], ['doc_114', 1, 0.03125], ['doc_186', 1, 0.03031]]; reader saw [['doc_206', 1], ['doc_246', 1], ['doc_306', 1]]; selected line 'Department: Quality Assurance'; cited ['doc_246', 1]; answer 'Quality Assurance'
- `q445`: “What is the start date of Kwame Bergstrom?” gold doc_206 p1; ranked [['doc_246', 1, 0.032522], ['doc_306', 1, 0.032266], ['doc_206', 1, 0.032002], ['doc_114', 1, 0.03125], ['doc_186', 1, 0.030536]]; reader saw [['doc_206', 1], ['doc_246', 1], ['doc_306', 1]]; selected line 'Start date: December 26, 2025'; cited ['doc_246', 1]; answer 'December 26, 2025'
- `q449`: “What is the amount for Structural review on invoice INV-3109?” gold doc_208 p1; ranked [['doc_284', 1, 0.031778], ['doc_332', 1, 0.030777], ['doc_208', 1, 0.030282], ['doc_188', 1, 0.029857], ['doc_068', 1, 0.029387]]; reader saw [['doc_208', 1], ['doc_284', 1], ['doc_332', 1]]; selected line 'Structural review $1,630.21'; cited ['doc_284', 1]; answer '$1,630.21'
- `q462`: “What is the date of the letter about Brackenridge Mill insurance claim?” gold doc_213 p1; ranked [['doc_213', 2, 0.032787], ['doc_213', 1, 0.031514], ['doc_037', 1, 0.031025], ['doc_237', 1, 0.029877], ['doc_237', 2, 0.029514]]; reader saw [['doc_037', 1], ['doc_213', 1], ['doc_213', 2]]; selected line 'Date: September 9, 2025'; cited ['doc_213', 1]; answer 'September 9, 2025'
- `q469`: “What is the amount for Freight handling on invoice INV-6770?” gold doc_216 p1; ranked [['doc_084', 1, 0.031778], ['doc_216', 1, 0.031778], ['doc_304', 1, 0.030077], ['doc_272', 1, 0.030018], ['doc_224', 1, 0.029857]]; reader saw [['doc_084', 1], ['doc_216', 1], ['doc_304', 1]]; selected line 'Freight handling : $2,161.43'; cited ['doc_216', 1]; answer '$2,161.43'
- `q472`: “What is the date of the letter about Zinnia Square contract termination?” gold doc_217 p1; ranked [['doc_217', 2, 0.032787], ['doc_217', 1, 0.032258], ['doc_265', 1, 0.029631], ['doc_377', 2, 0.02904], ['doc_257', 2, 0.028571]]; reader saw [['doc_217', 1], ['doc_217', 2], ['doc_265', 1]]; selected line 'Date: December 24, 2024'; cited ['doc_217', 1]; answer 'December 24, 2024'
- `q476`: “What is the amount for Training workshop on invoice INV-4273?” gold doc_220 p1; ranked [['doc_100', 1, 0.032266], ['doc_344', 1, 0.032002], ['doc_304', 1, 0.031054], ['doc_232', 1, 0.030282], ['doc_000', 1, 0.030118]]; reader saw [['doc_100', 1], ['doc_304', 1], ['doc_344', 1]]; selected line None; cited None; answer None
- `q477`: “Who is invoice INV-4273 billed to?” gold doc_220 p1; ranked [['doc_220', 2, 0.030282], ['doc_072', 2, 0.024611], ['doc_008', 1, 0.022045], ['doc_272', 1, 0.016393], ['doc_184', 2, 0.016129]]; reader saw [['doc_008', 1], ['doc_072', 2], ['doc_220', 2]]; selected line 'Bill to: Quillfeather Associates'; cited ['doc_008', 1]; answer 'Quillfeather Associates'
- `q478`: “Who signed the letter about Heron Annex pilot extension?” gold doc_221 p2; ranked [['doc_221', 1, 0.032522], ['doc_221', 2, 0.032018], ['doc_181', 1, 0.031754], ['doc_181', 2, 0.031746], ['doc_085', 2, 0.03031]]; reader saw [['doc_181', 1], ['doc_221', 1], ['doc_221', 2]]; selected line 'Signed by: Umar Okonkwo'; cited ['doc_221', 2]; answer 'Umar Okonkwo'
- `q489`: “What is the employee ID of Umar Sato?” gold doc_226 p1; ranked [['doc_002', 1, 0.032522], ['doc_226', 1, 0.032522], ['doc_282', 1, 0.030777], ['doc_302', 1, 0.030579], ['doc_070', 1, 0.03031]]; reader saw [['doc_002', 1], ['doc_226', 1], ['doc_282', 1]]; selected line 'Employee ID: E-7237'; cited ['doc_002', 1]; answer 'E-7237'
- `q490`: “What is the department of Umar Sato?” gold doc_226 p1; ranked [['doc_002', 1, 0.032522], ['doc_226', 1, 0.032522], ['doc_314', 1, 0.031025], ['doc_302', 1, 0.030579], ['doc_282', 1, 0.030077]]; reader saw [['doc_002', 1], ['doc_226', 1], ['doc_314', 1]]; selected line 'Department: Regional Finance'; cited ['doc_002', 1]; answer 'Regional Finance'
- `q491`: “What is the start date of Umar Sato?” gold doc_226 p1; ranked [['doc_002', 1, 0.032522], ['doc_226', 1, 0.032522], ['doc_282', 1, 0.03101], ['doc_302', 1, 0.030798], ['doc_070', 1, 0.030777]]; reader saw [['doc_002', 1], ['doc_226', 1], ['doc_282', 1]]; selected line 'Start date: October 30, 2024'; cited ['doc_002', 1]; answer 'October 30, 2024'
- `q498`: “What is the date of the letter about Redwater Dock expansion approval?” gold doc_229 p1; ranked [['doc_229', 2, 0.032522], ['doc_229', 1, 0.031778], ['doc_249', 1, 0.03125], ['doc_249', 2, 0.030579], ['doc_349', 2, 0.030536]]; reader saw [['doc_229', 1], ['doc_229', 2], ['doc_249', 1]]; selected line 'Date: April 9,2025'; cited ['doc_229', 1]; answer 'April 9,2025'
- `q507`: “What is the date of the letter about Birchwood Reach vendor onboarding?” gold doc_233 p1; ranked [['doc_233', 2, 0.032787], ['doc_233', 1, 0.032258], ['doc_109', 1, 0.029324], ['doc_155', 1, 0.029211], ['doc_155', 2, 0.02901]]; reader saw [['doc_109', 1], ['doc_233', 1], ['doc_233', 2]]; selected line 'Date: July 28, 2025'; cited ['doc_233', 1]; answer 'July 28, 2025'
- `q527`: “What is the amount for Training workshop on invoice INV-3794?” gold doc_244 p1; ranked [['doc_100', 1, 0.032522], ['doc_344', 1, 0.031746], ['doc_304', 1, 0.031281], ['doc_368', 1, 0.030331], ['doc_232', 1, 0.030282]]; reader saw [['doc_100', 1], ['doc_304', 1], ['doc_344', 1]]; selected line None; cited None; answer None
- `q528`: “Who is invoice INV-3794 billed to?” gold doc_244 p1; ranked [['doc_244', 2, 0.027505], ['doc_272', 1, 0.016393], ['doc_124', 1, 0.016129], ['doc_184', 2, 0.016129], ['doc_112', 2, 0.015873]]; reader saw [['doc_124', 1], ['doc_244', 2], ['doc_272', 1]]; selected line 'Bill to: Dovetail Group'; cited ['doc_272', 1]; answer 'Dovetail Group'
- `q538`: “Who is invoice INV-2541 billed to?” gold doc_248 p1; ranked [['doc_248', 2, 0.031778], ['doc_248', 1, 0.028324], ['doc_072', 2, 0.025253], ['doc_076', 2, 0.022465], ['doc_232', 1, 0.016393]]; reader saw [['doc_072', 2], ['doc_248', 1], ['doc_248', 2]]; selected line 'Bill to: Northfield Associates'; cited ['doc_248', 1]; answer 'Northfield Associates'
- `q551`: “What is the employee ID of Bjorn Zhou?” gold doc_254 p1; ranked [['doc_330', 1, 0.032522], ['doc_222', 1, 0.032018], ['doc_210', 1, 0.032002], ['doc_350', 1, 0.031025], ['doc_254', 1, 0.030769]]; reader saw [['doc_210', 1], ['doc_222', 1], ['doc_330', 1]]; selected line 'Employee ID: E-3112'; cited ['doc_330', 1]; answer 'E-3112'
- `q552`: “What is the department of Bjorn Zhou?” gold doc_254 p1; ranked [['doc_210', 1, 0.032266], ['doc_222', 1, 0.032266], ['doc_330', 1, 0.031754], ['doc_254', 1, 0.031514], ['doc_234', 1, 0.030777]]; reader saw [['doc_210', 1], ['doc_222', 1], ['doc_330', 1]]; selected line 'Department: Quality Assurance'; cited ['doc_210', 1]; answer 'Quality Assurance'
- `q553`: “What is the start date of Bjorn Zhou?” gold doc_254 p1; ranked [['doc_210', 1, 0.032266], ['doc_330', 1, 0.032258], ['doc_222', 1, 0.031319], ['doc_350', 1, 0.031025], ['doc_254', 1, 0.03101]]; reader saw [['doc_210', 1], ['doc_222', 1], ['doc_330', 1]]; selected line 'Start date: February 24; 2025'; cited ['doc_210', 1]; answer 'February 24; 2025'
- `q559`: “What is the date of the letter about Quarrybank Hall contract termination?” gold doc_257 p1; ranked [['doc_257', 2, 0.032787], ['doc_257', 1, 0.032258], ['doc_281', 2, 0.030366], ['doc_281', 1, 0.030331], ['doc_377', 2, 0.02885]]; reader saw [['doc_257', 1], ['doc_257', 2], ['doc_281', 2]]; selected line 'Date: June 12, 2025'; cited ['doc_257', 1]; answer 'June 12, 2025'
- `q570`: “What is the employee ID of Chloe Tshabalala?” gold doc_262 p1; ranked [['doc_258', 1, 0.032787], ['doc_262', 1, 0.032258], ['doc_242', 1, 0.031025], ['doc_074', 1, 0.030777], ['doc_250', 1, 0.030579]]; reader saw [['doc_242', 1], ['doc_258', 1], ['doc_262', 1]]; selected line '_ Employee ID: E-2738'; cited ['doc_258', 1]; answer 'E-2738'
- `q571`: “What is the department of Chloe Tshabalala?” gold doc_262 p1; ranked [['doc_258', 1, 0.032787], ['doc_262', 1, 0.032258], ['doc_242', 1, 0.030777], ['doc_074', 1, 0.030331], ['doc_254', 1, 0.03031]]; reader saw [['doc_242', 1], ['doc_258', 1], ['doc_262', 1]]; selected line 'Department: Regional Finance'; cited ['doc_258', 1]; answer 'Regional Finance'
- `q572`: “What is the start date of Chloe Tshabalala?” gold doc_262 p1; ranked [['doc_258', 1, 0.032787], ['doc_262', 1, 0.032258], ['doc_242', 1, 0.03055], ['doc_250', 1, 0.030159], ['doc_266', 1, 0.030118]]; reader saw [['doc_242', 1], ['doc_258', 1], ['doc_262', 1]]; selected line 'Start date: June 25,2025'; cited ['doc_258', 1]; answer 'June 25,2025'
- `q576`: “Who is invoice INV-6316 billed to?” gold doc_264 p1; ranked [['doc_264', 2, 0.032266], ['doc_264', 1, 0.032258], ['doc_076', 2, 0.020948], ['doc_272', 1, 0.016393], ['doc_184', 2, 0.015873]]; reader saw [['doc_076', 2], ['doc_264', 1], ['doc_264', 2]]; selected line 'Bill to: Orchard Associates.'; cited ['doc_264', 1]; answer 'Orchard Associates'
- `q585`: “What is the amount for Freight handling on invoice INV-6562?” gold doc_268 p1; ranked [['doc_084', 1, 0.031778], ['doc_268', 1, 0.031319], ['doc_304', 1, 0.03031], ['doc_224', 1, 0.030303], ['doc_272', 1, 0.029762]]; reader saw [['doc_084', 1], ['doc_268', 1], ['doc_304', 1]]; selected line 'Freight handling ; $3,577.15'; cited ['doc_084', 1]; answer '$3,577.15'
- `q587`: “Who signed the letter about Dunlin Pier site access request?” gold doc_269 p2; ranked [['doc_269', 1, 0.032522], ['doc_269', 2, 0.032522], ['doc_353', 2, 0.030798], ['doc_069', 2, 0.030536], ['doc_385', 2, 0.030331]]; reader saw [['doc_269', 1], ['doc_269', 2], ['doc_353', 2]]; selected line 'Signed by: Stefan Fontaine'; cited ['doc_269', 2]; answer 'Stefan Fontaine'
- `q589`: “What is the employee ID of Isla Tanaka?” gold doc_270 p1; ranked [['doc_346', 1, 0.032522], ['doc_278', 1, 0.032018], ['doc_138', 1, 0.032002], ['doc_378', 1, 0.031258], ['doc_290', 1, 0.030777]]; reader saw [['doc_138', 1], ['doc_278', 1], ['doc_346', 1]]; selected line None; cited None; answer None
- `q590`: “What is the department of Isla Tanaka?” gold doc_270 p1; ranked [['doc_138', 1, 0.032266], ['doc_346', 1, 0.032002], ['doc_278', 1, 0.031778], ['doc_270', 1, 0.031281], ['doc_290', 1, 0.03055]]; reader saw [['doc_138', 1], ['doc_278', 1], ['doc_346', 1]]; selected line None; cited None; answer None
- `q591`: “What is the start date of Isla Tanaka?” gold doc_270 p1; ranked [['doc_138', 1, 0.032002], ['doc_346', 1, 0.032002], ['doc_270', 1, 0.031545], ['doc_278', 1, 0.031545], ['doc_378', 1, 0.03101]]; reader saw [['doc_138', 1], ['doc_270', 1], ['doc_346', 1]]; selected line 'Start date: November 29, 2025 ‘'; cited ['doc_138', 1]; answer 'November 29, 2025 ‘'
- `q631`: “What is the total amount due on invoice INV-1111?” gold doc_288 p2; ranked [['doc_304', 2, 0.030077], ['doc_112', 2, 0.029572], ['doc_028', 2, 0.028382], ['doc_288', 2, 0.027497], ['doc_288', 1, 0.02692]]; reader saw [['doc_028', 2], ['doc_112', 2], ['doc_304', 2]]; selected line None; cited None; answer None
- `q644`: “What is the date of the letter about Vantage Ridge contract termination?” gold doc_293 p1; ranked [['doc_293', 2, 0.032787], ['doc_293', 1, 0.032258], ['doc_217', 2, 0.029911], ['doc_257', 2, 0.029877], ['doc_265', 1, 0.029851]]; reader saw [['doc_217', 2], ['doc_293', 1], ['doc_293', 2]]; selected line 'Date: August 13, 2025'; cited ['doc_293', 1]; answer 'August 13, 2025'
- `q650`: “What is the amount for Equipment lease on invoice INV-4400?” gold doc_296 p1; ranked [['doc_284', 1, 0.031258], ['doc_132', 1, 0.031054], ['doc_200', 1, 0.029958], ['doc_296', 1, 0.029907], ['doc_060', 1, 0.029727]]; reader saw [['doc_132', 1], ['doc_200', 1], ['doc_284', 1]]; selected line None; cited None; answer None
- `q651`: “Who is invoice INV-4400 billed to?” gold doc_296 p1; ranked [['doc_296', 2, 0.032522], ['doc_296', 1, 0.031514], ['doc_072', 2, 0.024878], ['doc_008', 1, 0.021911], ['doc_272', 1, 0.016393]]; reader saw [['doc_072', 2], ['doc_296', 1], ['doc_296', 2]]; selected line 'Bill to: Greystone Partners'; cited ['doc_296', 1]; answer 'Greystone Partners'
- `q659`: “Who is invoice INV-7839 billed to?” gold doc_300 p1; ranked [['doc_300', 2, 0.032787], ['doc_300', 1, 0.032002], ['doc_256', 1, 0.026141], ['doc_272', 1, 0.016129], ['doc_184', 2, 0.015873]]; reader saw [['doc_256', 1], ['doc_300', 1], ['doc_300', 2]]; selected line 'Bill to: Jadestone Capital'; cited ['doc_300', 1]; answer 'Jadestone Capital'
- `q660`: “Who signed the letter about Marlow Wharf site access request?” gold doc_301 p2; ranked [['doc_301', 1, 0.032522], ['doc_301', 2, 0.032522], ['doc_353', 2, 0.031498], ['doc_385', 2, 0.030798], ['doc_069', 2, 0.03031]]; reader saw [['doc_301', 1], ['doc_301', 2], ['doc_353', 2]]; selected line 'Signed by: Daniel Romero'; cited ['doc_301', 2]; answer 'Daniel Romero'
- `q684`: “Who signed the letter about Umberfield Annex insurance claim?” gold doc_313 p2; ranked [['doc_313', 1, 0.032266], ['doc_313', 2, 0.032266], ['doc_177', 2, 0.032258], ['doc_213', 2, 0.029911], ['doc_041', 2, 0.029644]]; reader saw [['doc_177', 2], ['doc_313', 1], ['doc_313', 2]]; selected line 'Signed by: Hiro Chaudhry'; cited ['doc_313', 2]; answer 'Hiro Chaudhry'
- `q686`: “What is the employee ID of Nikhil Sato?” gold doc_314 p1; ranked [['doc_070', 1, 0.032522], ['doc_314', 1, 0.032522], ['doc_338', 1, 0.031746], ['doc_294', 1, 0.03101], ['doc_226', 1, 0.03031]]; reader saw [['doc_070', 1], ['doc_314', 1], ['doc_338', 1]]; selected line 'Employee ID: E-1168'; cited ['doc_070', 1]; answer 'E-1168'
- `q688`: “What is the start date of Nikhil Sato?” gold doc_314 p1; ranked [['doc_070', 1, 0.032787], ['doc_338', 1, 0.032002], ['doc_314', 1, 0.031054], ['doc_294', 1, 0.03101], ['doc_226', 1, 0.030798]]; reader saw [['doc_070', 1], ['doc_314', 1], ['doc_338', 1]]; selected line 'Start date: January 12, 2025'; cited ['doc_070', 1]; answer 'January 12, 2025'
- `q694`: “Who signed the letter about Birchwood Reach pilot extension?” gold doc_317 p2; ranked [['doc_317', 1, 0.032787], ['doc_317', 2, 0.031514], ['doc_001', 2, 0.031498], ['doc_033', 2, 0.031281], ['doc_285', 2, 0.030331]]; reader saw [['doc_001', 2], ['doc_317', 1], ['doc_317', 2]]; selected line 'Signed by: Umar Quintero'; cited ['doc_317', 2]; answer 'Umar Quintero'
- `q696`: “What is the employee ID of Umar Underhill?” gold doc_318 p1; ranked [['doc_302', 1, 0.032787], ['doc_318', 1, 0.032258], ['doc_202', 1, 0.031746], ['doc_282', 1, 0.03125], ['doc_162', 1, 0.030536]]; reader saw [['doc_202', 1], ['doc_302', 1], ['doc_318', 1]]; selected line 'Employee ID: E-2283'; cited ['doc_302', 1]; answer 'E-2283'
- `q697`: “What is the department of Umar Underhill?” gold doc_318 p1; ranked [['doc_302', 1, 0.032787], ['doc_318', 1, 0.032258], ['doc_202', 1, 0.031498], ['doc_282', 1, 0.030777], ['doc_162', 1, 0.03009]]; reader saw [['doc_202', 1], ['doc_302', 1], ['doc_318', 1]]; selected line 'Department: Research Operations 4'; cited ['doc_302', 1]; answer 'Research Operations 4'
- `q698`: “What is the start date of Umar Underhill?” gold doc_318 p1; ranked [['doc_302', 1, 0.032787], ['doc_318', 1, 0.032258], ['doc_202', 1, 0.031258], ['doc_282', 1, 0.030777], ['doc_155', 2, 0.029958]]; reader saw [['doc_202', 1], ['doc_302', 1], ['doc_318', 1]]; selected line 'Start date: October 9, 2025'; cited ['doc_302', 1]; answer 'October 9, 2025'
- `q701`: “What is the amount for Equipment lease on invoice INV-8093?” gold doc_320 p1; ranked [['doc_284', 1, 0.032266], ['doc_320', 1, 0.032018], ['doc_036', 1, 0.030769], ['doc_200', 1, 0.030159], ['doc_060', 1, 0.029462]]; reader saw [['doc_036', 1], ['doc_284', 1], ['doc_320', 1]]; selected line 'Equipment lease $1,636.43'; cited ['doc_284', 1]; answer '$1,636.43'
- `q718`: “What is the employee ID of Mina Haddad?” gold doc_330 p1; ranked [['doc_190', 1, 0.032522], ['doc_330', 1, 0.032522], ['doc_074', 1, 0.031498], ['doc_398', 1, 0.03055], ['doc_322', 1, 0.030536]]; reader saw [['doc_074', 1], ['doc_190', 1], ['doc_330', 1]]; selected line 'Employee ID: E-3895'; cited ['doc_190', 1]; answer 'E-3895'
- `q719`: “What is the department of Mina Haddad?” gold doc_330 p1; ranked [['doc_190', 1, 0.032522], ['doc_330', 1, 0.032522], ['doc_335', 2, 0.031746], ['doc_074', 1, 0.03101], ['doc_118', 1, 0.03055]]; reader saw [['doc_190', 1], ['doc_330', 1], ['doc_335', 2]]; selected line 'Department: Research Operations'; cited ['doc_190', 1]; answer 'Research Operations'
- `q720`: “What is the start date of Mina Haddad?” gold doc_330 p1; ranked [['doc_190', 1, 0.032787], ['doc_330', 1, 0.032258], ['doc_118', 1, 0.03125], ['doc_074', 1, 0.030769], ['doc_398', 1, 0.030579]]; reader saw [['doc_118', 1], ['doc_190', 1], ['doc_330', 1]]; selected line 'Start date: January 23,2024'; cited ['doc_190', 1]; answer 'January 23,2024'
- `q746`: “What is the employee ID of Daniel Jovanovic?” gold doc_342 p1; ranked [['doc_122', 1, 0.032787], ['doc_342', 1, 0.032258], ['doc_290', 1, 0.031025], ['doc_398', 1, 0.03055], ['doc_162', 1, 0.030536]]; reader saw [['doc_122', 1], ['doc_290', 1], ['doc_342', 1]]; selected line 'Employee ID: E-8888'; cited ['doc_122', 1]; answer 'E-8888'
- `q747`: “What is the department of Daniel Jovanovic?” gold doc_342 p1; ranked [['doc_122', 1, 0.032522], ['doc_342', 1, 0.032522], ['doc_290', 1, 0.031258], ['doc_398', 1, 0.03055], ['doc_358', 1, 0.030366]]; reader saw [['doc_122', 1], ['doc_290', 1], ['doc_342', 1]]; selected line 'Department: Supply Planning'; cited ['doc_122', 1]; answer 'Supply Planning'
- `q748`: “What is the start date of Daniel Jovanovic?” gold doc_342 p1; ranked [['doc_122', 1, 0.032522], ['doc_342', 1, 0.032522], ['doc_154', 1, 0.030798], ['doc_290', 1, 0.030798], ['doc_286', 1, 0.030536]]; reader saw [['doc_122', 1], ['doc_154', 1], ['doc_342', 1]]; selected line 'Start date: July 14, 2024'; cited ['doc_122', 1]; answer 'July 14, 2024'
- `q751`: “What is the amount for Data migration on invoice INV-5338?” gold doc_344 p1; ranked [['doc_036', 1, 0.032522], ['doc_344', 1, 0.032522], ['doc_336', 1, 0.03055], ['doc_392', 1, 0.029644], ['doc_176', 1, 0.029387]]; reader saw [['doc_036', 1], ['doc_336', 1], ['doc_344', 1]]; selected line 'Data migration : $1,754.01'; cited ['doc_336', 1]; answer '$1,754.01'
- `q762`: “What is the date of the letter about Pewter Gate expansion approval?” gold doc_349 p1; ranked [['doc_349', 2, 0.032787], ['doc_349', 1, 0.032002], ['doc_261', 1, 0.02971], ['doc_101', 2, 0.029211], ['doc_337', 1, 0.029116]]; reader saw [['doc_261', 1], ['doc_349', 1], ['doc_349', 2]]; selected line 'Date: October 12, 2024'; cited ['doc_349', 1]; answer 'October 12, 2024'
- `q772`: “What is the employee ID of Bjorn Sorensen?” gold doc_354 p1; ranked [['doc_366', 1, 0.032522], ['doc_214', 1, 0.031258], ['doc_198', 1, 0.03125], ['doc_222', 1, 0.031099], ['doc_390', 1, 0.031054]]; reader saw [['doc_198', 1], ['doc_214', 1], ['doc_366', 1]]; selected line None; cited None; answer None
- `q773`: “What is the department of Bjorn Sorensen?” gold doc_354 p1; ranked [['doc_366', 1, 0.032266], ['doc_354', 1, 0.031754], ['doc_390', 1, 0.031281], ['doc_222', 1, 0.031099], ['doc_198', 1, 0.03101]]; reader saw [['doc_354', 1], ['doc_366', 1], ['doc_390', 1]]; selected line None; cited None; answer None
- `q774`: “What is the start date of Bjorn Sorensen?” gold doc_354 p1; ranked [['doc_366', 1, 0.032266], ['doc_354', 1, 0.032002], ['doc_390', 1, 0.030835], ['doc_214', 1, 0.030777], ['doc_266', 1, 0.03055]]; reader saw [['doc_354', 1], ['doc_366', 1], ['doc_390', 1]]; selected line None; cited None; answer None
- `q778`: “What is the amount for Data migration on invoice INV-2233?” gold doc_356 p1; ranked [['doc_036', 1, 0.032522], ['doc_356', 1, 0.032266], ['doc_176', 1, 0.030798], ['doc_316', 1, 0.029857], ['doc_392', 1, 0.02967]]; reader saw [['doc_036', 1], ['doc_176', 1], ['doc_356', 1]]; selected line 'Data migration. ; $662.95'; cited ['doc_036', 1]; answer '$662.95'
- `q783`: “What is the department of Tomas Ivanov?” gold doc_358 p1; ranked [['doc_247', 2, 0.032522], ['doc_358', 1, 0.032522], ['doc_286', 1, 0.031746], ['doc_254', 1, 0.030777], ['doc_314', 1, 0.030777]]; reader saw [['doc_247', 2], ['doc_286', 1], ['doc_358', 1]]; selected line 'Department: Customer Success'; cited ['doc_358', 1]; answer 'Customer Success'
- `q784`: “What is the start date of Tomas Ivanov?” gold doc_358 p1; ranked [['doc_286', 1, 0.032522], ['doc_358', 1, 0.032522], ['doc_247', 2, 0.031746], ['doc_298', 1, 0.030536], ['doc_254', 1, 0.03031]]; reader saw [['doc_247', 2], ['doc_286', 1], ['doc_358', 1]]; selected line 'Start date: November 14, 2024'; cited ['doc_286', 1]; answer 'November 14, 2024'
- `q787`: “What is the amount for Maintenance contract on invoice INV-7197?” gold doc_360 p1; ranked [['doc_380', 1, 0.031498], ['doc_256', 1, 0.031281], ['doc_196', 1, 0.031258], ['doc_304', 1, 0.029631], ['doc_052', 1, 0.029437]]; reader saw [['doc_196', 1], ['doc_256', 1], ['doc_380', 1]]; selected line None; cited None; answer None
- `q788`: “Who is invoice INV-7197 billed to?” gold doc_360 p1; ranked [['doc_360', 2, 0.032266], ['doc_272', 1, 0.016393], ['doc_184', 2, 0.016129], ['doc_232', 1, 0.016129], ['doc_112', 2, 0.015873]]; reader saw [['doc_184', 2], ['doc_272', 1], ['doc_360', 2]]; selected line 'Bill to: Dovetail Group'; cited ['doc_272', 1]; answer 'Dovetail Group'
- `q795`: “What is the total amount due on invoice INV-2001?” gold doc_364 p2; ranked [['doc_112', 2, 0.03055], ['doc_364', 2, 0.030478], ['doc_028', 2, 0.02967], ['doc_304', 2, 0.027746], ['doc_004', 2, 0.025098]]; reader saw [['doc_028', 2], ['doc_112', 2], ['doc_364', 2]]; selected line 'Total amount due: $9,405.21'; cited ['doc_112', 2]; answer '$9,405.21'
- `q796`: “What is the amount for Data migration on invoice INV-2001?” gold doc_364 p1; ranked [['doc_036', 1, 0.032522], ['doc_364', 1, 0.032522], ['doc_176', 1, 0.030798], ['doc_392', 1, 0.030159], ['doc_336', 1, 0.028814]]; reader saw [['doc_036', 1], ['doc_176', 1], ['doc_364', 1]]; selected line 'Data migration : $4,146.11'; cited ['doc_364', 1]; answer '$4,146.11'
- `q820`: “What is the date of the letter about Lantern Wharf contract termination?” gold doc_377 p1; ranked [['doc_377', 2, 0.032787], ['doc_377', 1, 0.032258], ['doc_265', 1, 0.030777], ['doc_217', 2, 0.029877], ['doc_257', 2, 0.029857]]; reader saw [['doc_265', 1], ['doc_377', 1], ['doc_377', 2]]; selected line 'Date: September 22, 2025'; cited ['doc_377', 1]; answer 'September 22, 2025'
- `q821`: “What is the employee ID of Ingrid Bergstrom?” gold doc_378 p1; ranked [['doc_246', 1, 0.032787], ['doc_378', 1, 0.032258], ['doc_102', 1, 0.031498], ['doc_394', 1, 0.031498], ['doc_186', 1, 0.030536]]; reader saw [['doc_102', 1], ['doc_246', 1], ['doc_378', 1]]; selected line 'Employee ID: E-2119 :'; cited ['doc_246', 1]; answer 'E-2119 :'
- `q822`: “What is the department of Ingrid Bergstrom?” gold doc_378 p1; ranked [['doc_246', 1, 0.032787], ['doc_102', 1, 0.031754], ['doc_378', 1, 0.031754], ['doc_394', 1, 0.031746], ['doc_186', 1, 0.030536]]; reader saw [['doc_102', 1], ['doc_246', 1], ['doc_378', 1]]; selected line 'Department: Quality Assurance'; cited ['doc_246', 1]; answer 'Quality Assurance'
- `q823`: “What is the start date of Ingrid Bergstrom?” gold doc_378 p1; ranked [['doc_246', 1, 0.032787], ['doc_378', 1, 0.032258], ['doc_102', 1, 0.031498], ['doc_394', 1, 0.031498], ['doc_186', 1, 0.030536]]; reader saw [['doc_102', 1], ['doc_246', 1], ['doc_378', 1]]; selected line 'Start date: December 26, 2025'; cited ['doc_246', 1]; answer 'December 26, 2025'
- `q829`: “What is the date of the letter about Orchard Lock budget amendment?” gold doc_381 p1; ranked [['doc_381', 2, 0.032787], ['doc_381', 1, 0.032258], ['doc_029', 1, 0.02971], ['doc_013', 1, 0.028958], ['doc_021', 1, 0.028694]]; reader saw [['doc_029', 1], ['doc_381', 1], ['doc_381', 2]]; selected line 'Date: August 20, 2024'; cited ['doc_381', 1]; answer 'August 20, 2024'
- `q835`: “What is the amount for Structural review on invoice INV-2327?” gold doc_384 p1; ranked [['doc_284', 1, 0.031514], ['doc_384', 1, 0.031319], ['doc_332', 1, 0.030777], ['doc_020', 1, 0.03031], ['doc_008', 1, 0.029762]]; reader saw [['doc_284', 1], ['doc_332', 1], ['doc_384', 1]]; selected line 'Structural review $1,630.21'; cited ['doc_284', 1]; answer '$1,630.21'
- `q839`: “What is the employee ID of Tomas Adeyemi?” gold doc_386 p1; ranked [['doc_338', 1, 0.032522], ['doc_386', 1, 0.032522], ['doc_286', 1, 0.031025], ['doc_242', 1, 0.03101], ['doc_382', 1, 0.03101]]; reader saw [['doc_286', 1], ['doc_338', 1], ['doc_386', 1]]; selected line 'Employee ID: E-5501'; cited ['doc_338', 1]; answer 'E-5501'
- `q840`: “What is the department of Tomas Adeyemi?” gold doc_386 p1; ranked [['doc_338', 1, 0.032522], ['doc_386', 1, 0.032522], ['doc_286', 1, 0.031746], ['doc_014', 1, 0.03125], ['doc_242', 1, 0.03031]]; reader saw [['doc_286', 1], ['doc_338', 1], ['doc_386', 1]]; selected line 'Department: Legal Affairs'; cited ['doc_338', 1]; answer 'Legal Affairs'
- `q841`: “What is the start date of Tomas Adeyemi?” gold doc_386 p1; ranked [['doc_338', 1, 0.032522], ['doc_286', 1, 0.032002], ['doc_386', 1, 0.031099], ['doc_382', 1, 0.031025], ['doc_014', 1, 0.03101]]; reader saw [['doc_286', 1], ['doc_338', 1], ['doc_386', 1]]; selected line 'Start date: May 6, 2024'; cited ['doc_338', 1]; answer 'May 6, 2024'
- `q844`: “Who is invoice INV-7374 billed to?” gold doc_388 p1; ranked [['doc_388', 2, 0.032018], ['doc_388', 1, 0.032002], ['doc_072', 2, 0.024642], ['doc_272', 1, 0.016393], ['doc_232', 1, 0.016129]]; reader saw [['doc_072', 2], ['doc_388', 1], ['doc_388', 2]]; selected line 'Bill to: Meridian Ventures'; cited ['doc_388', 1]; answer 'Meridian Ventures'
- `q845`: “Who signed the letter about Zinnia Square vendor onboarding?” gold doc_389 p2; ranked [['doc_389', 1, 0.032787], ['doc_389', 2, 0.032258], ['doc_017', 2, 0.029958], ['doc_185', 2, 0.029437], ['doc_217', 2, 0.029387]]; reader saw [['doc_017', 2], ['doc_389', 1], ['doc_389', 2]]; selected line 'Signed by: Daniel Tshabalala'; cited ['doc_389', 2]; answer 'Daniel Tshabalala'
- `q851`: “What is the employee ID of Aisha Lindqvist?” gold doc_394 p1; ranked [['doc_382', 1, 0.032522], ['doc_394', 1, 0.032522], ['doc_170', 1, 0.03101], ['doc_202', 1, 0.03101], ['doc_142', 1, 0.030579]]; reader saw [['doc_170', 1], ['doc_382', 1], ['doc_394', 1]]; selected line 'Employee ID: E-8548'; cited ['doc_382', 1]; answer 'E-8548'
- `q852`: “What is the department of Aisha Lindqvist?” gold doc_394 p1; ranked [['doc_382', 1, 0.032522], ['doc_394', 1, 0.032522], ['doc_014', 1, 0.03125], ['doc_142', 1, 0.030579], ['doc_202', 1, 0.030536]]; reader saw [['doc_014', 1], ['doc_382', 1], ['doc_394', 1]]; selected line 'Department: Legal Affairs'; cited ['doc_382', 1]; answer 'Legal Affairs'
- `q853`: “What is the start date of Aisha Lindqvist?” gold doc_394 p1; ranked [['doc_382', 1, 0.032522], ['doc_394', 1, 0.032522], ['doc_014', 1, 0.03101], ['doc_142', 1, 0.030366], ['doc_170', 1, 0.03031]]; reader saw [['doc_014', 1], ['doc_382', 1], ['doc_394', 1]]; selected line 'Start date: February 14, 2024'; cited ['doc_382', 1]; answer 'February 14, 2024'
- `q856`: “What is the total amount due on invoice INV-8473?” gold doc_396 p2; ranked [['doc_112', 2, 0.030159], ['doc_028', 2, 0.029644], ['doc_304', 2, 0.027347], ['doc_124', 2, 0.025873], ['doc_004', 2, 0.024405]]; reader saw [['doc_028', 2], ['doc_112', 2], ['doc_304', 2]]; selected line None; cited None; answer None
- `q860`: “What is the date of the letter about Summit Ridge site access request?” gold doc_397 p1; ranked [['doc_397', 2, 0.032018], ['doc_301', 1, 0.030282], ['doc_193', 1, 0.030214], ['doc_269', 1, 0.029857], ['doc_069', 2, 0.02967]]; reader saw [['doc_193', 1], ['doc_301', 1], ['doc_397', 2]]; selected line 'Date: October 8, 2025'; cited ['doc_301', 1]; answer 'October 8, 2025'

### Failures and misses (293)

- `q002` (answerable, dev): “Who is invoice INV-5410 billed to?” → 'Thornbury Analytics z' (gold ['Thornbury Analytics'], abstained=False, reason=None)
- `q003` (answerable, heldout): “Who signed the letter about Lantern Wharf pilot extension?” → 'Umar Watanabe ‘' (gold ['Umar Watanabe'], abstained=False, reason=None)
- `q004` (answerable, heldout): “What is the date of the letter about Lantern Wharf pilot extension?” → 'September 4; 2024' (gold ['September 4, 2024'], abstained=False, reason=None)
- `q019` (answerable, heldout): “What is the amount for Software license on invoice INV-1202?” → '$693.76' (gold ['$2,916.49'], abstained=False, reason=None)
- `q023` (answerable, heldout): “What is the employee ID of Yasmin Quintero?” → 'E-8325' (gold ['E-2236'], abstained=False, reason=None)
- `q028` (answerable, heldout): “What is the amount for Structural review on invoice INV-5110?” → '$4,670.78' (gold ['$2,800.53'], abstained=False, reason=None)
- `q031` (answerable, heldout): “What is the date of the letter about Yarmouth Spur budget amendment?” → 'April 16,2025:' (gold ['April 16, 2025'], abstained=False, reason=None)
- `q032` (answerable, heldout): “What is the employee ID of Amara Lindqvist?” → 'E-7344 <' (gold ['E-8152'], abstained=False, reason=None)
- `q033` (answerable, heldout): “What is the department of Amara Lindqvist?” → 'Supply Planning' (gold ['Supply Planning'], abstained=False, reason=None)
- `q034` (answerable, heldout): “What is the start date of Amara Lindqvist?” → 'March 22,2024 ‘' (gold ['March 22, 2024'], abstained=False, reason=None)
- `q039` (answerable, heldout): “Who signed the letter about Marlow Wharf vendor onboarding?” → 'Pedro Okafor' (gold ['Pedro Okafor'], abstained=False, reason=None)
- `q040` (answerable, heldout): “What is the date of the letter about Marlow Wharf vendor onboarding?” → 'April 7, 2025 E e' (gold ['April 7, 2025'], abstained=False, reason=None)
- `q049` (answerable, dev): “Who signed the letter about Umberfield Annex budget amendment?” → 'Wei Underhill :' (gold ['Wei Underhill'], abstained=False, reason=None)
- `q051` (answerable, heldout): “What is the employee ID of Aisha Iyer?” → None (gold ['E-7703'], abstained=True, reason=entity_not_found)
- `q052` (answerable, heldout): “What is the department of Aisha Iyer?” → None (gold ['Customer Success'], abstained=True, reason=entity_not_found)
- `q053` (answerable, heldout): “What is the start date of Aisha Iyer?” → None (gold ['January 15, 2025'], abstained=True, reason=entity_not_found)
- `q056` (answerable, heldout): “What is the total amount due on invoice INV-6566?” → '$6,704.03. :' (gold ['$6,704.03'], abstained=False, reason=None)
- `q066` (answerable, dev): “Who signed the letter about Orchard Lock site access request?” → 'Elena Voss R' (gold ['Elena Voss'], abstained=False, reason=None)
- `q069` (answerable, heldout): “What is the department of Hiro Lindqvist?” → 'Research Operations e' (gold ['Research Operations'], abstained=False, reason=None)
- `q070` (answerable, heldout): “What is the start date of Hiro Lindqvist?” → 'March 18, 2025 Su' (gold ['March 18, 2025'], abstained=False, reason=None)
- `q072` (answerable, heldout): “What is the deadline for the Amber Gate project?” → ': October 7, 2024. :' (gold ['October 7, 2024'], abstained=False, reason=None)
- `q074` (answerable, heldout): “What is the amount for Courier service on invoice INV-7923?” → '$3,913.04' (gold ['$3,053.85'], abstained=False, reason=None)
- `q075` (answerable, heldout): “Who is invoice INV-7923 billed to?” → 'Rosewood Associates :' (gold ['Rosewood Associates'], abstained=False, reason=None)
- `q078` (answerable, heldout): “What is the employee ID of Amara Rahman?” → 'E-4222 E' (gold ['E-4222'], abstained=False, reason=None)
- `q080` (answerable, heldout): “What is the start date of Amara Rahman?” → 'October 29, 2024 ~' (gold ['October 29, 2024'], abstained=False, reason=None)
- `q083` (answerable, dev): “What is the total amount due on invoice INV-8151?” → None (gold ['$4,665.69'], abstained=True, reason=entity_not_found)
- `q086` (answerable, heldout): “What is the employee ID of Leon Moreau?” → 'E-1059' (gold ['E-6004'], abstained=False, reason=None)
- `q087` (answerable, heldout): “What is the department of Leon Moreau?” → 'Legal Affairs' (gold ['Research Operations'], abstained=False, reason=None)
- `q088` (answerable, heldout): “What is the start date of Leon Moreau?” → 'June 10, 2024' (gold ['January 7, 2025'], abstained=False, reason=None)
- `q090` (answerable, heldout): “What is the total amount due on invoice INV-1621?” → '$9,867.89 8' (gold ['$9,867.89'], abstained=False, reason=None)
- `q091` (answerable, heldout): “What is the amount for Maintenance contract on invoice INV-1621?” → '$2,256.60' (gold ['$4,038.83'], abstained=False, reason=None)
- `q109` (answerable, dev): “Who is invoice INV-5826 billed to?” → 'to: Ashgrove Consulting' (gold ['Ashgrove Consulting'], abstained=False, reason=None)
- `q112` (answerable, heldout): “What is the employee ID of Helena Hoffmann?” → 'E-1357 ‘' (gold ['E-1357'], abstained=False, reason=None)
- `q116` (answerable, heldout): “What is the deadline for the Linden Mews project?” → 'October.2, 2025' (gold ['October 2, 2025'], abstained=False, reason=None)
- `q124` (answerable, dev): “What is the start date of Mina Quintero?” → 'October 17, 2025' (gold ['December 18, 2025'], abstained=False, reason=None)
- `q129` (answerable, dev): “Who is invoice INV-4831 billed to?” → 'Moorland Supply -' (gold ['Moorland Supply'], abstained=False, reason=None)
- `q130` (answerable, heldout): “What is the employee ID of Yasmin Kowalski?” → 'E-5791' (gold ['E-5727'], abstained=False, reason=None)
- `q133` (answerable, dev): “What budget did the audit committee approve for the Jade Cove project?” → '$16,000.00 :' (gold ['$16,000.00'], abstained=False, reason=None)
- `q136` (answerable, dev): “What is the amount for Courier service on invoice INV-4177?” → '$3,913.04' (gold ['$440.24'], abstained=False, reason=None)
- `q137` (answerable, dev): “Who is invoice INV-4177 billed to?” → 'Inglewood Consulting :' (gold ['Inglewood Consulting'], abstained=False, reason=None)
- `q138` (answerable, dev): “What is the employee ID of Rafael Nair?” → 'E-3897' (gold ['E-3897'], abstained=False, reason=None)
- `q149` (answerable, dev): “What is the start date of Naomi Mensah?” → 'March 2, 2025' (gold ['November 11, 2024'], abstained=False, reason=None)
- `q158` (answerable, heldout): “What budget did the planning committee approve for the Cedar Bridge project?” → '“~~ $12,000.00' (gold ['$12,000.00'], abstained=False, reason=None)
- `q160` (answerable, dev): “What is the amount for Maintenance contract on invoice INV-4763?” → '$1,399.29' (gold ['$3,671.67'], abstained=False, reason=None)
- `q161` (answerable, dev): “Who is invoice INV-4763 billed to?” → 'Thombury Services' (gold ['Thornbury Services'], abstained=False, reason=None)
- `q162` (answerable, heldout): “Who signed the letter about Pewter Gate budget amendment?” → 'Mateus Brennan :' (gold ['Mateus Brennan'], abstained=False, reason=None)
- `q164` (answerable, dev): “What is the employee ID of Lucia Haddad?” → 'E-5986 z' (gold ['E-5986'], abstained=False, reason=None)
- `q168` (answerable, heldout): “What is the total amount due on invoice INV-6168?” → '$6,072.80 _' (gold ['$6,072.80'], abstained=False, reason=None)
- `q169` (answerable, heldout): “What is the amount for Courier service on invoice INV-6168?” → None (gold ['$1,743.78'], abstained=True, reason=entity_not_found)
- `q170` (answerable, heldout): “Who is invoice INV-6168 billed to?” → 'Quillfeather Associates' (gold ['Highfield Properties'], abstained=False, reason=None)
- `q171` (answerable, dev): “Who signed the letter about Dunlin Pier safety inspection?” → 'Priya Kimura A' (gold ['Priya Kimura'], abstained=False, reason=None)
- `q172` (answerable, dev): “What is the date of the letter about Dunlin Pier safety inspection?” → 'April. 29, 2025' (gold ['April 29, 2025'], abstained=False, reason=None)
- `q173` (answerable, dev): “What is the employee ID of Farid Lindqvist?” → 'E-3710' (gold ['E-6955'], abstained=False, reason=None)
- `q174` (answerable, dev): “What is the department of Farid Lindqvist?” → 'Legal Affairs ; :' (gold ['Customer Success'], abstained=False, reason=None)
- `q178` (answerable, heldout): “What is the amount for Structural review on invoice INV-2176?” → '$1,630.21' (gold ['$842.91'], abstained=False, reason=None)
- `q184` (answerable, dev): “What is the start date of Stefan Kimura?” → 'July 11,2024" :' (gold ['July 11, 2024'], abstained=False, reason=None)
- `q185` (answerable, dev): “What budget did the operations committee approve for the Flint Bridge project?” → '$7 1,000.00' (gold ['$71,000.00'], abstained=False, reason=None)
- `q186` (answerable, dev): “What is the total amount due on invoice INV-1520?” → None (gold ['$9,254.58'], abstained=True, reason=entity_not_found)
- `q189` (answerable, heldout): “Who signed the letter about Heron Annex lease renewal?” → 'Elena Chaudhry ~' (gold ['Elena Chaudhry'], abstained=False, reason=None)
- `q191` (answerable, heldout): “What is the employee ID of Talia Nair?” → 'E-8172' (gold ['E-3146'], abstained=False, reason=None)
- `q195` (answerable, dev): “What is the total amount due on invoice INV-5660?” → '$11,023.38 :' (gold ['$11,023.38'], abstained=False, reason=None)
- `q197` (answerable, dev): “Who is invoice INV-5660 billed to?” → None (gold ['Ashgrove Consulting'], abstained=True, reason=entity_not_found)
- `q198` (answerable, dev): “Who signed the letter about Quarrybank Hall safety inspection?” → 'Dmitri Moreau :' (gold ['Dmitri Moreau'], abstained=False, reason=None)
- `q201` (answerable, heldout): “What is the department of Naomi Hoffmann?” → 'Supply Planning :' (gold ['Supply Planning'], abstained=False, reason=None)
- `q205` (answerable, dev): “What is the amount for Data migration on invoice INV-8839?” → '$662.95' (gold ['$2,719.92'], abstained=False, reason=None)
- `q215` (answerable, heldout): “Who signed the letter about Northgate Depot lease renewal?” → 'Margaret Moreau ?' (gold ['Margaret Moreau'], abstained=False, reason=None)
- `q228` (answerable, heldout): “What is the start date of Farid Moreau?” → 'August 2, 2024 :' (gold ['August 2, 2024'], abstained=False, reason=None)
- `q229` (answerable, dev): “What budget did the audit committee approve for the Onyx Edge project?” → '5' (gold ['$83,000.00'], abstained=False, reason=None)
- `q231` (answerable, dev): “What is the amount for Courier service on invoice INV-4491?” → '$1,282.38' (gold ['$2,712.99'], abstained=False, reason=None)
- `q232` (answerable, dev): “Who is invoice INV-4491 billed to?” → 'Peregrine Analytics °' (gold ['Peregrine Analytics'], abstained=False, reason=None)
- `q233` (answerable, dev): “Who signed the letter about Nettlebed Plaza budget amendment?” → 'Mateus Watanabe :' (gold ['Mateus Watanabe'], abstained=False, reason=None)
- `q234` (answerable, dev): “What is the date of the letter about Nettlebed Plaza budget amendment?” → 'July.16,2024' (gold ['July 16, 2024'], abstained=False, reason=None)
- `q235` (answerable, dev): “What is the employee ID of Rania Romero?” → 'E-5683 :' (gold ['E-5683'], abstained=False, reason=None)
- `q240` (answerable, heldout): “What is the amount for Permit filing on invoice INV-1810?” → '$628.69' (gold ['$485.45'], abstained=False, reason=None)
- `q242` (answerable, dev): “Who signed the letter about Pewter Gate vendor onboarding?” → 'Aisha. Zhou 2' (gold ['Aisha Zhou'], abstained=False, reason=None)
- `q249` (answerable, heldout): “What is the amount for Software license on invoice INV-7496?” → '$693.76' (gold ['$4,390.16'], abstained=False, reason=None)
- `q254` (answerable, heldout): “What is the total amount due on invoice INV-7526?” → '$9,405.21' (gold ['$6,311.10'], abstained=False, reason=None)
- `q259` (answerable, dev): “What is the employee ID of Tomas Castillo?” → 'E-2156 :' (gold ['E-2156'], abstained=False, reason=None)
- `q261` (answerable, dev): “What is the start date of Tomas Castillo?” → 'November 14, 2025 :' (gold ['November 14, 2025'], abstained=False, reason=None)
- `q263` (answerable, dev): “What is the amount for Freight handling on invoice INV-1590?” → '$3,577.15' (gold ['$354.42'], abstained=False, reason=None)
- `q264` (answerable, dev): “Who is invoice INV-1590 billed to?” → 'Quillfeather Associates' (gold ['Pinegate Properties'], abstained=False, reason=None)
- `q270` (answerable, heldout): “What is the amount for Software license on invoice INV-3797?” → '$693.76' (gold ['$3,913.54'], abstained=False, reason=None)
- `q273` (answerable, heldout): “What is the date of the letter about Northgate Depot safety inspection?” → 'Aprit 23, 2025' (gold ['April 23, 2025'], abstained=False, reason=None)
- `q274` (answerable, heldout): “What is the employee ID of Rania Chaudhry?” → 'E-3970 :' (gold ['E-3970'], abstained=False, reason=None)
- `q284` (answerable, heldout): “What is the start date of Priya Watanabe?” → 'May 7; 2025' (gold ['May 7, 2025'], abstained=False, reason=None)
- `q285` (answerable, dev): “What budget did the planning committee approve for the Coral Green project?” → '3' (gold ['$65,000.00'], abstained=False, reason=None)
- `q289` (answerable, heldout): “Who signed the letter about Applecross Lane warranty extension?” → 'Wei Sorensen :' (gold ['Wei Sorensen'], abstained=False, reason=None)
- `q292` (answerable, dev): “What is the department of Katya Sato?” → 'Customer Success :' (gold ['Customer Success'], abstained=False, reason=None)
- `q299` (answerable, heldout): “Who signed the letter about Ashford Quay lease renewal?” → 'Naomi Hoffmann : f' (gold ['Naomi Hoffmann'], abstained=False, reason=None)
- `q300` (answerable, heldout): “What is the date of the letter about Ashford Quay lease renewal?” → 'June 3, 2025 :' (gold ['June 3, 2025'], abstained=False, reason=None)
- `q301` (answerable, dev): “What is the employee ID of Lucia Petrov?” → 'E-3762 5' (gold ['E-3762'], abstained=False, reason=None)
- `q303` (answerable, dev): “What is the start date of Lucia Petrov?” → 'November 29, 2025 ‘' (gold ['November 29, 2025'], abstained=False, reason=None)
- `q306` (answerable, heldout): “What is the total amount due on invoice INV-3647?” → '$3,653.98 :' (gold ['$3,653.98'], abstained=False, reason=None)
- `q307` (answerable, heldout): “What is the amount for Structural review on invoice INV-3647?” → None (gold ['$2,530.54'], abstained=True, reason=citation_unsupported)
- `q308` (answerable, heldout): “Who is invoice INV-3647 billed to?” → None (gold ['Garnet Properties'], abstained=True, reason=citation_unsupported)
- `q310` (answerable, dev): “What is the date of the letter about Ashford Quay pilot extension?” → 'October 2, 2025 :' (gold ['October 2, 2025'], abstained=False, reason=None)
- `q311` (answerable, dev): “What is the employee ID of Mina Lindqvist?” → 'E-7410 3' (gold ['E-7410'], abstained=False, reason=None)
- `q316` (answerable, heldout): “What is the amount for Courier service on invoice INV-5126?” → None (gold ['$4,658.77'], abstained=True, reason=entity_not_found)
- `q317` (answerable, heldout): “Who is invoice INV-5126 billed to?” → 'Silverton Group' (gold ['Fairlight Systems'], abstained=False, reason=None)
- `q322` (answerable, dev): “What is the start date of Yuki Quintero?” → 'October 17, 2025' (gold ['September 27, 2025'], abstained=False, reason=None)
- `q325` (answerable, heldout): “What is the amount for Freight handling on invoice INV-7629?” → '$3,577.15' (gold ['$2,284.68'], abstained=False, reason=None)
- `q328` (answerable, dev): “What is the department of Samir Whitfield?” → 'Regional Finance :' (gold ['Regional Finance'], abstained=False, reason=None)
- `q332` (answerable, dev): “What is the amount for Structural review on invoice INV-2110?” → '$1,630.21' (gold ['$1,909.88'], abstained=False, reason=None)
- `q337` (answerable, heldout): “What is the deadline for the Slate Reach project?” → 'October 30, 2024' (gold ['October 30, 2024'], abstained=False, reason=None)
- `q338` (answerable, dev): “What is the total amount due on invoice INV-8135?” → None (gold ['$13,933.49'], abstained=True, reason=entity_not_found)
- `q339` (answerable, dev): “What is the amount for Maintenance contract on invoice INV-8135?” → '$1,399.29' (gold ['$2,124.22'], abstained=False, reason=None)
- `q340` (answerable, dev): “Who is invoice INV-8135 billed to?” → 'Highfield. Properties' (gold ['Highfield Properties'], abstained=False, reason=None)
- `q342` (answerable, dev): “What is the date of the letter about Ashford Quay site access request?” → 'February 8, 2024 :' (gold ['February 8, 2024'], abstained=False, reason=None)
- `q343` (answerable, dev): “What is the employee ID of Hiro Quintero?” → 'E-8325' (gold ['E-4712'], abstained=False, reason=None)
- `q344` (answerable, dev): “What is the department of Hiro Quintero?” → 'Quality Assurance' (gold ['Research Operations'], abstained=False, reason=None)
- `q349` (answerable, dev): “What is the amount for Courier service on invoice INV-4649?” → None (gold ['$3,601.69'], abstained=True, reason=entity_not_found)
- `q357` (answerable, heldout): “What is the amount for Freight handling on invoice INV-3477?” → '$3,577.15' (gold ['$2,206.77'], abstained=False, reason=None)
- `q361` (answerable, dev): “What is the employee ID of Naomi Voss?” → 'E-2383 ‘' (gold ['E-2383'], abstained=False, reason=None)
- `q366` (answerable, heldout): “What is the amount for Site survey on invoice INV-1543?” → None (gold ['$945.95'], abstained=True, reason=citation_unsupported)
- `q367` (answerable, heldout): “Who is invoice INV-1543 billed to?” → None (gold ['Greystone Group'], abstained=True, reason=citation_unsupported)
- `q368` (answerable, heldout): “What is the employee ID of Yasmin Eriksen?” → 'E-6723' (gold ['E-3469'], abstained=False, reason=None)
- `q369` (answerable, heldout): “What is the department of Yasmin Eriksen?” → 'Legal Affairs' (gold ['Supply Planning'], abstained=False, reason=None)
- `q370` (answerable, heldout): “What is the start date of Yasmin Eriksen?” → 'November 21, 2025' (gold ['January 30, 2025'], abstained=False, reason=None)
- `q373` (answerable, dev): “What is the amount for Data migration on invoice INV-3527?” → '$662.95' (gold ['$3,784.21'], abstained=False, reason=None)
- `q374` (answerable, dev): “Who is invoice INV-3527 billed to?” → 'Thombury Associates. :' (gold ['Thornbury Associates'], abstained=False, reason=None)
- `q377` (answerable, heldout): “What is the amount for Data migration on invoice INV-5516?” → '$662.95' (gold ['$1,813.83'], abstained=False, reason=None)
- `q379` (answerable, heldout): “Who signed the letter about Heron Annex insurance claim?” → 'Hiro Chaudhry' (gold ['Pedro Abara'], abstained=False, reason=None)
- `q380` (answerable, heldout): “What is the date of the letter about Heron Annex insurance claim?” → 'October 18, 2024 :' (gold ['October 18, 2024'], abstained=False, reason=None)
- `q381` (answerable, heldout): “What is the employee ID of Yasmin Sato?” → 'E-8911 -' (gold ['E-8911'], abstained=False, reason=None)
- `q384` (answerable, dev): “What budget did the planning committee approve for the Cedar Dell project?” → '$95,000.00 Delt' (gold ['$95,000.00'], abstained=False, reason=None)
- `q385` (answerable, dev): “What is the total amount due on invoice INV-1602?” → '$9,405.21' (gold ['$8,723.83'], abstained=False, reason=None)
- `q386` (answerable, dev): “What is the amount for Audit preparation on invoice INV-1602?” → None (gold ['$2,399.25'], abstained=True, reason=entity_not_found)
- `q387` (answerable, dev): “Who is invoice INV-1602 billed to?” → 'Quillfeather Associates' (gold ['Cobalt Group'], abstained=False, reason=None)
- `q388` (answerable, dev): “Who signed the letter about Heron Annex warranty extension?” → 'Chloe Romero' (gold ['Chloe Romero'], abstained=False, reason=None)
- `q389` (answerable, dev): “What is the date of the letter about Heron Annex warranty extension?” → 'August 10,2025' (gold ['August 10, 2025'], abstained=False, reason=None)
- `q394` (answerable, dev): “What is the deadline for the Flint Walk project?” → 'ls April 26, 2024' (gold ['April 26, 2024'], abstained=False, reason=None)
- `q396` (answerable, heldout): “What is the amount for Legal retainer on invoice INV-8575?” → '$4,304.15' (gold ['$599.93'], abstained=False, reason=None)
- `q402` (answerable, heldout): “What is the amount for Structural review on invoice INV-3492?” → '$1,630.21' (gold ['$712.01'], abstained=False, reason=None)
- `q404` (answerable, heldout): “Who signed the letter about Yarmouth Spur insurance claim?” → 'Wel Lindqvist - -' (gold ['Wei Lindqvist'], abstained=False, reason=None)
- `q408` (answerable, heldout): “What is the start date of Elena Petrov?” → 'January 23,2024' (gold ['January 23, 2024'], abstained=False, reason=None)
- `q414` (answerable, heldout): “What is the employee ID of Yasmin Lindqvist?” → 'E-3469' (gold ['E-7344'], abstained=False, reason=None)
- `q415` (answerable, heldout): “What is the department of Yasmin Lindqvist?” → 'Supply Planning' (gold ['Customer Success'], abstained=False, reason=None)
- `q416` (answerable, heldout): “What is the start date of Yasmin Lindqvist?” → 'January 30, 2025' (gold ['June 25, 2024'], abstained=False, reason=None)
- `q420` (answerable, dev): “What is the amount for Maintenance contract on invoice INV-4508?” → '$2,532.22' (gold ['$1,399.29'], abstained=False, reason=None)
- `q423` (answerable, dev): “What is the date of the letter about Thistle Court expansion approval?” → 'August 4; 2024' (gold ['August 4, 2024'], abstained=False, reason=None)
- `q424` (answerable, heldout): “What is the employee ID of Jamal Brennan?” → 'E-8113 ‘' (gold ['E-8113'], abstained=False, reason=None)
- `q436` (answerable, heldout): “What budget did the procurement committee approve for the Cedar Yard project?” → '‘The $42,000.00' (gold ['$42,000.00'], abstained=False, reason=None)
- `q439` (answerable, dev): “What is the amount for Structural review on invoice INV-8365?” → '‘ $3,258.23' (gold ['$3,258.23'], abstained=False, reason=None)
- `q442` (answerable, heldout): “What is the date of the letter about Cormorant Slip budget amendment?” → 'September 30, 2024 oN' (gold ['September 30, 2024'], abstained=False, reason=None)
- `q443` (answerable, dev): “What is the employee ID of Kwame Bergstrom?” → 'E-2119 :' (gold ['E-3259'], abstained=False, reason=None)
- `q444` (answerable, dev): “What is the department of Kwame Bergstrom?” → 'Quality Assurance' (gold ['Field Engineering'], abstained=False, reason=None)
- `q445` (answerable, dev): “What is the start date of Kwame Bergstrom?” → 'December 26, 2025' (gold ['June 6, 2024'], abstained=False, reason=None)
- `q449` (answerable, heldout): “What is the amount for Structural review on invoice INV-3109?” → '$1,630.21' (gold ['$1,521.96'], abstained=False, reason=None)
- `q451` (answerable, heldout): “Who signed the letter about Zinnia Square insurance claim?” → 'Chloe Okafor i' (gold ['Chloe Okafor'], abstained=False, reason=None)
- `q455` (answerable, dev): “What is the start date of Jamal Zhou?” → 'February 24; 2025' (gold ['February 24, 2025'], abstained=False, reason=None)
- `q457` (answerable, heldout): “What is the deadline for the Russet Yard project?” → 'May 17,2025' (gold ['May 17, 2025'], abstained=False, reason=None)
- `q460` (answerable, dev): “Who is invoice INV-2348 billed to?” → 'Quillfeather Associates' (gold ['Norwood Services'], abstained=False, reason=None)
- `q465` (answerable, dev): “What is the start date of Helena Moreau?” → 'December 4, 2024 d' (gold ['December 4, 2024'], abstained=False, reason=None)
- `q468` (answerable, heldout): “What is the total amount due on invoice INV-6770?” → '$9,345.36 :' (gold ['$9,345.36'], abstained=False, reason=None)
- `q471` (answerable, dev): “Who signed the letter about Zinnia Square contract termination?” → 'Priya Watanabe -' (gold ['Priya Watanabe'], abstained=False, reason=None)
- `q476` (answerable, heldout): “What is the amount for Training workshop on invoice INV-4273?” → None (gold ['$1,033.63'], abstained=True, reason=entity_not_found)
- `q477` (answerable, heldout): “Who is invoice INV-4273 billed to?” → 'Quillfeather Associates' (gold ['Dunmore Consulting'], abstained=False, reason=None)
- `q485` (answerable, dev): “What is the amount for Software license on invoice INV-5938?” → '$693.76' (gold ['$2,145.32'], abstained=False, reason=None)
- `q489` (answerable, dev): “What is the employee ID of Umar Sato?” → 'E-7237' (gold ['E-8078'], abstained=False, reason=None)
- `q490` (answerable, dev): “What is the department of Umar Sato?” → 'Regional Finance' (gold ['Quality Assurance'], abstained=False, reason=None)
- `q491` (answerable, dev): “What is the start date of Umar Sato?” → 'October 30, 2024' (gold ['November 27, 2024'], abstained=False, reason=None)
- `q492` (answerable, dev): “What budget did the operations committee approve for the Linden Quay project?” → None (gold ['$50,000.00'], abstained=True, reason=citation_unsupported)
- `q493` (answerable, dev): “What is the deadline for the Linden Quay project?” → 'March 12,2025' (gold ['March 12, 2025'], abstained=False, reason=None)
- `q495` (answerable, heldout): “What is the amount for Permit filing on invoice INV-6309?” → '$628.69' (gold ['$1,312.03'], abstained=False, reason=None)
- `q497` (answerable, heldout): “Who signed the letter about Redwater Dock expansion approval?” → 'Ingrid Whitfield' (gold ['Ingrid Whitfield'], abstained=False, reason=None)
- `q498` (answerable, heldout): “What is the date of the letter about Redwater Dock expansion approval?” → 'April 9,2025' (gold ['April 9, 2025'], abstained=False, reason=None)
- `q499` (answerable, dev): “What is the employee ID of Chloe Mbeki?” → 'E-2611 :' (gold ['E-2611'], abstained=False, reason=None)
- `q504` (answerable, dev): “What is the amount for Software license on invoice INV-7012?” → '$693.76' (gold ['$3,380.45'], abstained=False, reason=None)
- `q510` (answerable, dev): “What is the start date of Olga Whitfield?” → 'November 23, 2025' (gold ['November 23, 2025'], abstained=False, reason=None)
- `q512` (answerable, dev): “What is the total amount due on invoice INV-5923?” → '$13,309,25' (gold ['$13,309.25'], abstained=False, reason=None)
- `q516` (answerable, dev): “What is the total amount due on invoice INV-7631?” → '$7,852.87 :' (gold ['$7,852.87'], abstained=False, reason=None)
- `q521` (answerable, dev): “What is the employee ID of Talia Voss?” → 'E-8172' (gold ['E-8172'], abstained=False, reason=None)
- `q527` (answerable, heldout): “What is the amount for Training workshop on invoice INV-3794?” → None (gold ['$3,696.66'], abstained=True, reason=entity_not_found)
- `q528` (answerable, heldout): “Who is invoice INV-3794 billed to?” → 'Dovetail Group' (gold ['Hawthorne Consulting'], abstained=False, reason=None)
- `q530` (answerable, heldout): “What is the date of the letter about Kestrel Point budget amendment?” → 'April 14,2025' (gold ['April 14, 2025'], abstained=False, reason=None)
- `q531` (answerable, dev): “What is the employee ID of Kwame Kowalski?” → 'E-2119 :' (gold ['E-2119'], abstained=False, reason=None)
- `q536` (answerable, dev): “What is the total amount due on invoice INV-2541?” → '$12,413.15 5' (gold ['$12,413.15'], abstained=False, reason=None)
- `q541` (answerable, dev): “What is the employee ID of Daniel Tshabalala?” → 'E-2738' (gold ['E-5398'], abstained=False, reason=None)
- `q543` (answerable, dev): “What is the start date of Daniel Tshabalala?” → 'November 30, 2024' (gold ['November 30, 2024'], abstained=False, reason=None)
- `q548` (answerable, dev): “Who is invoice INV-8171 billed to?” → 'Hawthorne Group. X :' (gold ['Hawthorne Group'], abstained=False, reason=None)
- `q549` (answerable, heldout): “Who signed the letter about Bluefield Annex safety inspection?” → 'Farid Tshabalala 3' (gold ['Farid Tshabalala'], abstained=False, reason=None)
- `q550` (answerable, heldout): “What is the date of the letter about Bluefield Annex safety inspection?” → 'June 24, 2024 :' (gold ['June 24, 2024'], abstained=False, reason=None)
- `q551` (answerable, dev): “What is the employee ID of Bjorn Zhou?” → 'E-3112' (gold ['E-6241'], abstained=False, reason=None)
- `q552` (answerable, dev): “What is the department of Bjorn Zhou?” → 'Quality Assurance' (gold ['Customer Success'], abstained=False, reason=None)
- `q553` (answerable, dev): “What is the start date of Bjorn Zhou?” → 'February 24; 2025' (gold ['July 2, 2024'], abstained=False, reason=None)
- `q556` (answerable, dev): “What is the amount for Courier service on invoice INV-8560?” → '_ $421.71' (gold ['$1,645.52'], abstained=False, reason=None)
- `q562` (answerable, dev): “What is the start date of Viola Brennan?” → 'June 25,2025' (gold ['June 25, 2025'], abstained=False, reason=None)
- `q565` (answerable, dev): “What is the total amount due on invoice INV-3676?” → '$7,083.32 :' (gold ['$7,083.32'], abstained=False, reason=None)
- `q567` (answerable, dev): “Who is invoice INV-3676 billed to?” → 'Ashgrove Services 3' (gold ['Ashgrove Services'], abstained=False, reason=None)
- `q570` (answerable, heldout): “What is the employee ID of Chloe Tshabalala?” → 'E-2738' (gold ['E-7138'], abstained=False, reason=None)
- `q571` (answerable, heldout): “What is the department of Chloe Tshabalala?” → 'Regional Finance' (gold ['Regional Finance'], abstained=False, reason=None)
- `q572` (answerable, heldout): “What is the start date of Chloe Tshabalala?” → 'June 25,2025' (gold ['October 11, 2024'], abstained=False, reason=None)
- `q573` (answerable, dev): “What budget did the audit committee approve for the Coral Arch project?” → '3' (gold ['$86,000.00'], abstained=False, reason=None)
- `q578` (answerable, heldout): “What is the date of the letter about Coldwater Yard contract termination?” → 'March 6,2024' (gold ['March 6, 2024'], abstained=False, reason=None)
- `q583` (answerable, heldout): “What is the deadline for the Harbor Fold project?” → 'Dunmore Dynamics - memo :' (gold ['July 6, 2025'], abstained=False, reason=None)
- `q585` (answerable, dev): “What is the amount for Freight handling on invoice INV-6562?” → '$3,577.15' (gold ['$308.56'], abstained=False, reason=None)
- `q589` (answerable, heldout): “What is the employee ID of Isla Tanaka?” → None (gold ['E-3767'], abstained=True, reason=entity_not_found)
- `q590` (answerable, heldout): “What is the department of Isla Tanaka?” → None (gold ['Field Engineering'], abstained=True, reason=entity_not_found)
- `q591` (answerable, heldout): “What is the start date of Isla Tanaka?” → 'November 29, 2025 ‘' (gold ['January 5, 2024'], abstained=False, reason=None)
- `q594` (answerable, heldout): “What is the amount for Software license on invoice INV-1470?” → '$693.76' (gold ['$2,650.54'], abstained=False, reason=None)
- `q599` (answerable, dev): “What is the department of Katya Voss?” → 'Supply Planning ‘' (gold ['Supply Planning'], abstained=False, reason=None)
- `q604` (answerable, heldout): “Who is invoice INV-1372 billed to?” → 'Caldera Consulting :' (gold ['Caldera Consulting'], abstained=False, reason=None)
- `q605` (answerable, dev): “Who signed the letter about Larkspur Terrace safety inspection?” → 'Helena Moreau ‘ ‘' (gold ['Helena Moreau'], abstained=False, reason=None)
- `q606` (answerable, dev): “What is the date of the letter about Larkspur Terrace safety inspection?” → 'March 22,2025' (gold ['March 22, 2025'], abstained=False, reason=None)
- `q610` (answerable, heldout): “What budget did the planning committee approve for the Coral Arch project?” → '3' (gold ['$28,000.00'], abstained=False, reason=None)
- `q611` (answerable, dev): “What is the total amount due on invoice INV-3740?” → '$8,290.28 c ?' (gold ['$8,290.28'], abstained=False, reason=None)
- `q625` (answerable, heldout): “What is the date of the letter about Vantage Ridge pilot extension?” → 'December 2, 2025 :' (gold ['December 2, 2025'], abstained=False, reason=None)
- `q631` (answerable, heldout): “What is the total amount due on invoice INV-1111?” → None (gold ['$12,740.56'], abstained=True, reason=entity_not_found)
- `q633` (answerable, heldout): “Who is invoice INV-1111 billed to?” → 'Gammet Dynamics' (gold ['Garnet Dynamics'], abstained=False, reason=None)
- `q634` (answerable, heldout): “Who signed the letter about Quillon Mill contract termination?” → 'Viola Mbeki i' (gold ['Viola Mbeki'], abstained=False, reason=None)
- `q638` (answerable, heldout): “What is the start date of Aisha Tanaka?” → 'April 12,2024' (gold ['April 12, 2024'], abstained=False, reason=None)
- `q643` (answerable, heldout): “Who signed the letter about Vantage Ridge contract termination?” → 'Jamal Petrov 4' (gold ['Jamal Petrov'], abstained=False, reason=None)
- `q650` (answerable, dev): “What is the amount for Equipment lease on invoice INV-4400?” → None (gold ['$623.03'], abstained=True, reason=entity_not_found)
- `q663` (answerable, heldout): “What is the department of Samir Abara?” → 'Research Operations 4' (gold ['Research Operations'], abstained=False, reason=None)
- `q670` (answerable, dev): “What is the date of the letter about Bluefield Annex budget amendment?” → 'August 2; 2025 ‘' (gold ['August 2, 2025'], abstained=False, reason=None)
- `q671` (answerable, dev): “What budget did the operations committee approve for the Tawny Quay project?” → None (gold ['$29,000.00'], abstained=True, reason=citation_unsupported)
- `q672` (answerable, dev): “What is the total amount due on invoice INV-5337?” → '$8,300.37 x' (gold ['$8,300.37'], abstained=False, reason=None)
- `q676` (answerable, heldout): “What is the date of the letter about Quarrybank Hall pilot extension?” → 'January 12,2025' (gold ['January 12, 2025'], abstained=False, reason=None)
- `q681` (answerable, dev): “What is the total amount due on invoice INV-3931?” → '$6,963.37 3' (gold ['$6,963.37'], abstained=False, reason=None)
- `q683` (answerable, dev): “Who is invoice INV-3931 billed to?” → 'Pinegate Properties :' (gold ['Pinegate Properties'], abstained=False, reason=None)
- `q686` (answerable, dev): “What is the employee ID of Nikhil Sato?” → 'E-1168' (gold ['E-3963'], abstained=False, reason=None)
- `q688` (answerable, dev): “What is the start date of Nikhil Sato?” → 'January 12, 2025' (gold ['May 12, 2024'], abstained=False, reason=None)
- `q690` (answerable, heldout): “What is the deadline for the Coral Vale project?” → 'August 1,.2024' (gold ['August 1, 2024'], abstained=False, reason=None)
- `q695` (answerable, dev): “What is the date of the letter about Birchwood Reach pilot extension?” → 'December 13, 2024 :' (gold ['December 13, 2024'], abstained=False, reason=None)
- `q696` (answerable, heldout): “What is the employee ID of Umar Underhill?” → 'E-2283' (gold ['E-6571'], abstained=False, reason=None)
- `q697` (answerable, heldout): “What is the department of Umar Underhill?” → 'Research Operations 4' (gold ['Research Operations'], abstained=False, reason=None)
- `q698` (answerable, heldout): “What is the start date of Umar Underhill?” → 'October 9, 2025' (gold ['November 16, 2025'], abstained=False, reason=None)
- `q700` (answerable, heldout): “What is the total amount due on invoice INV-8093?” → '$10,880.96 k' (gold ['$10,880.96'], abstained=False, reason=None)
- `q701` (answerable, heldout): “What is the amount for Equipment lease on invoice INV-8093?” → '$1,636.43' (gold ['$4,513.79'], abstained=False, reason=None)
- `q702` (answerable, heldout): “Who is invoice INV-8093 billed to?” → 'Kingsley Systems :' (gold ['Kingsley Systems'], abstained=False, reason=None)
- `q703` (answerable, heldout): “What is the employee ID of Hiro Okafor?” → 'E-2256 ‘' (gold ['E-2256'], abstained=False, reason=None)
- `q711` (answerable, heldout): “What is the date of the letter about Ironwood Court insurance claim?” → 'July 18,2025' (gold ['July 18, 2025'], abstained=False, reason=None)
- `q713` (answerable, heldout): “What is the total amount due on invoice INV-7070?” → '$10,097.03 -' (gold ['$10,097.03'], abstained=False, reason=None)
- `q714` (answerable, heldout): “What is the amount for Site survey on invoice INV-7070?” → ': $2,903.64' (gold ['$2,903.64'], abstained=False, reason=None)
- `q718` (answerable, heldout): “What is the employee ID of Mina Haddad?” → 'E-3895' (gold ['E-3112'], abstained=False, reason=None)
- `q719` (answerable, heldout): “What is the department of Mina Haddad?” → 'Research Operations' (gold ['Facilities'], abstained=False, reason=None)
- `q720` (answerable, heldout): “What is the start date of Mina Haddad?” → 'January 23,2024' (gold ['March 21, 2025'], abstained=False, reason=None)
- `q721` (answerable, dev): “What budget did the operations committee approve for the Jade Edge project?” → '5' (gold ['$49,000.00'], abstained=False, reason=None)
- `q726` (answerable, dev): “What is the date of the letter about Gullwing Court warranty extension?” → 'November 19,2024' (gold ['November 19, 2024'], abstained=False, reason=None)
- `q728` (answerable, dev): “What is the department of Naomi Lindqvist?” → 'Customer Success :' (gold ['Customer Success'], abstained=False, reason=None)
- `q730` (answerable, heldout): “What budget did the operations committee approve for the Russet Edge project?” → '$7 1,000.00' (gold ['$71,000.00'], abstained=False, reason=None)
- `q732` (answerable, heldout): “What is the total amount due on invoice INV-6338?” → '$7,210.87 2 pee' (gold ['$7,210.87'], abstained=False, reason=None)
- `q735` (answerable, dev): “Who signed the letter about Larkspur Terrace expansion approval?” → 'Elena Novak :' (gold ['Elena Novak'], abstained=False, reason=None)
- `q736` (answerable, dev): “What is the date of the letter about Larkspur Terrace expansion approval?” → 'March 28,2024' (gold ['March 28, 2024'], abstained=False, reason=None)
- `q744` (answerable, heldout): “Who signed the letter about Cedar Yard lease renewal?” → 'Mina Nair' (gold ['Amara Zhou'], abstained=False, reason=None)
- `q745` (answerable, heldout): “What is the date of the letter about Cedar Yard lease renewal?” → 'June 23, 2024 3' (gold ['June 23, 2024'], abstained=False, reason=None)
- `q746` (answerable, dev): “What is the employee ID of Daniel Jovanovic?” → 'E-8888' (gold ['E-3960'], abstained=False, reason=None)
- `q747` (answerable, dev): “What is the department of Daniel Jovanovic?” → 'Supply Planning' (gold ['Research Operations'], abstained=False, reason=None)
- `q748` (answerable, dev): “What is the start date of Daniel Jovanovic?” → 'July 14, 2024' (gold ['March 7, 2024'], abstained=False, reason=None)
- `q749` (answerable, heldout): “What budget did the operations committee approve for the Onyx Edge project?” → '5' (gold ['$35,000.00'], abstained=False, reason=None)
- `q750` (answerable, heldout): “What is the total amount due on invoice INV-5338?” → '$9,405.21' (gold ['$8,781.49'], abstained=False, reason=None)
- `q751` (answerable, heldout): “What is the amount for Data migration on invoice INV-5338?” → '$1,754.01' (gold ['$4,637.52'], abstained=False, reason=None)
- `q756` (answerable, dev): “What budget did the procurement committee approve for the Coral Yard project?” → '‘The $16,000.00' (gold ['$16,000.00'], abstained=False, reason=None)
- `q757` (answerable, dev): “What is the deadline for the Coral Yard project?” → 'March 20; 2025. z' (gold ['March 20, 2025'], abstained=False, reason=None)
- `q759` (answerable, heldout): “What is the amount for Courier service on invoice INV-3071?” → '$2,702.28' (gold ['$2,702.28'], abstained=False, reason=None)
- `q766` (answerable, dev): “What budget did the audit committee approve for the Tawny Quay project?” → None (gold ['$68,000.00'], abstained=True, reason=citation_unsupported)
- `q771` (answerable, heldout): “What is the date of the letter about Gullwing Court site access request?” → 'June 20, 2025 :' (gold ['June 20, 2025'], abstained=False, reason=None)
- `q772` (answerable, heldout): “What is the employee ID of Bjorn Sorensen?” → None (gold ['E-7341'], abstained=True, reason=entity_not_found)
- `q773` (answerable, heldout): “What is the department of Bjorn Sorensen?” → None (gold ['Supply Planning'], abstained=True, reason=entity_not_found)
- `q774` (answerable, heldout): “What is the start date of Bjorn Sorensen?” → None (gold ['September 2, 2024'], abstained=True, reason=entity_not_found)
- `q776` (answerable, heldout): “What is the deadline for the Pale Vale project?” → 'October 2,2025' (gold ['October 2, 2025'], abstained=False, reason=None)
- `q778` (answerable, dev): “What is the amount for Data migration on invoice INV-2233?” → '$662.95' (gold ['$3,188.63'], abstained=False, reason=None)
- `q780` (answerable, dev): “Who signed the letter about Lantern Wharf insurance claim?” → 'Yuki Quintero ‘' (gold ['Yuki Quintero'], abstained=False, reason=None)
- `q781` (answerable, dev): “What is the date of the letter about Lantern Wharf insurance claim?” → 'December 4, 2025 :' (gold ['December 4, 2025'], abstained=False, reason=None)
- `q784` (answerable, heldout): “What is the start date of Tomas Ivanov?” → 'November 14, 2024' (gold ['September 5, 2025'], abstained=False, reason=None)
- `q787` (answerable, dev): “What is the amount for Maintenance contract on invoice INV-7197?” → None (gold ['$1,702.69'], abstained=True, reason=entity_not_found)
- `q788` (answerable, dev): “Who is invoice INV-7197 billed to?” → 'Dovetail Group' (gold ['Cobalt Labs'], abstained=False, reason=None)
- `q793` (answerable, heldout): “What is the start date of Yasmin Romero?” → 'February 16,2024' (gold ['February 16, 2024'], abstained=False, reason=None)
- `q795` (answerable, dev): “What is the total amount due on invoice INV-2001?” → '$9,405.21' (gold ['$13,961.55'], abstained=False, reason=None)
- `q798` (answerable, dev): “Who signed the letter about Elmwood Depot lease renewal?” → 'Leon Eriksen 2' (gold ['Leon Eriksen'], abstained=False, reason=None)
- `q802` (answerable, heldout): “What is the amount for Permit filing on invoice INV-5548?” → '$628.69' (gold ['$1,919.29'], abstained=False, reason=None)
- `q805` (answerable, dev): “What is the date of the letter about Applecross Lane budget amendment?” → 'November 17,2025' (gold ['November 17, 2025'], abstained=False, reason=None)
- `q808` (answerable, heldout): “What is the start date of Viola Nair?” → 'March 18, 2025 :' (gold ['March 18, 2025'], abstained=False, reason=None)
- `q821` (answerable, heldout): “What is the employee ID of Ingrid Bergstrom?” → 'E-2119 :' (gold ['E-2453'], abstained=False, reason=None)
- `q822` (answerable, heldout): “What is the department of Ingrid Bergstrom?” → 'Quality Assurance' (gold ['Facilities'], abstained=False, reason=None)
- `q823` (answerable, heldout): “What is the start date of Ingrid Bergstrom?” → 'December 26, 2025' (gold ['January 4, 2024'], abstained=False, reason=None)
- `q824` (answerable, heldout): “What budget did the safety committee approve for the Jade Edge project?” → 'of.$14,000.00' (gold ['$14,000.00'], abstained=False, reason=None)
- `q827` (answerable, heldout): “Who is invoice INV-7043 billed to?” → 'Silverton Dynamics :' (gold ['Silverton Dynamics'], abstained=False, reason=None)
- `q835` (answerable, dev): “What is the amount for Structural review on invoice INV-2327?” → '$1,630.21' (gold ['$3,694.20'], abstained=False, reason=None)
- `q836` (answerable, dev): “Who is invoice INV-2327 billed to?” → 'Ashgrove Partners é' (gold ['Ashgrove Partners'], abstained=False, reason=None)
- `q838` (answerable, dev): “What is the date of the letter about Larkspur Terrace site access request?” → 'June 3,2025' (gold ['June 3, 2025'], abstained=False, reason=None)
- `q839` (answerable, heldout): “What is the employee ID of Tomas Adeyemi?” → 'E-5501' (gold ['E-1237'], abstained=False, reason=None)
- `q840` (answerable, heldout): “What is the department of Tomas Adeyemi?” → 'Legal Affairs' (gold ['Legal Affairs'], abstained=False, reason=None)
- `q841` (answerable, heldout): “What is the start date of Tomas Adeyemi?” → 'May 6, 2024' (gold ['September 24, 2025'], abstained=False, reason=None)
- `q848` (answerable, dev): “What is the total amount due on invoice INV-8043?” → '$5,307.77 :' (gold ['$5,307.77'], abstained=False, reason=None)
- `q851` (answerable, heldout): “What is the employee ID of Aisha Lindqvist?” → 'E-8548' (gold ['E-2746'], abstained=False, reason=None)
- `q852` (answerable, heldout): “What is the department of Aisha Lindqvist?” → 'Legal Affairs' (gold ['Facilities'], abstained=False, reason=None)
- `q853` (answerable, heldout): “What is the start date of Aisha Lindqvist?” → 'February 14, 2024' (gold ['June 5, 2024'], abstained=False, reason=None)
- `q854` (answerable, heldout): “What budget did the operations committee approve for the Onyx Mews project?” → '5' (gold ['$61,000.00'], abstained=False, reason=None)
- `q856` (answerable, heldout): “What is the total amount due on invoice INV-8473?” → None (gold ['$9,121.33'], abstained=True, reason=entity_not_found)
- `q858` (answerable, heldout): “Who is invoice INV-8473 billed to?” → 'Thornbury Holdings sa' (gold ['Thornbury Holdings'], abstained=False, reason=None)
- `q860` (answerable, dev): “What is the date of the letter about Summit Ridge site access request?” → 'October 8, 2025' (gold ['November 5, 2024'], abstained=False, reason=None)
- `q863` (answerable, heldout): “What is the start date of Yasmin Jovanovic?” → 'July 14,2024' (gold ['July 14, 2024'], abstained=False, reason=None)

## Access control (caller sees `demo` only, synthetic group model)

- Queries: 905; restricted-document questions: 167
- Restricted-document questions (167): refused 94; answered from an authorized document with a different answer 72; answer equal to the restricted gold answer 1.
  Refusal is only required when no authorized document holds the entity. With entity reuse an authorized document can mention the same name in another role, so an answer from it is a retrieval/reader error, not a leak.
- **Response leakage count: 0** of 905 responses contained a restricted document or chunk id anywhere in the serialized response (snippets, pages, citations, validation).
- Trace leakage count (unprivileged-scope trace records): 0
- By split: dev: 37/72 restricted refused, 0 leaks; heldout: 57/95 restricted refused, 0 leaks
- Not covered by this count, tested separately in the test suite: the page-image endpoint (404 for unauthorized), cache scoping, and score independence from restricted documents. Parent expansion is not implemented in this slice.

## Caveats

- Synthetic, generator-labelled corpus; every question is `text_sufficient`, so the slice cannot show a visual-retrieval gain.
- The hashing encoder is a lexical-semantic stand-in, not a learned embedding; dense and lexical results are therefore correlated.
- Region hit compares the cited OCR line to a generator bounding box; highlighted regions are retrieved regions, not verified support.
- Abstention thresholds were tuned on dev only, but the reader was fixed once after inspecting one dev and one heldout failure, so heldout is not a clean blind test. Use a new corpus seed for that.