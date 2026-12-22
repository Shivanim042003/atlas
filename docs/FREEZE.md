# v16 code freeze

Frozen 2026-12-22 15:52 before any run on set 4 (eval/finance_heldout4.json).
Old code for the before/after run: git tag v15-frozen (commit 7be9dc4).
Instruction-line scan on the five 10-Ks: 18,399 lines, 0 dropped.

| file | sha256 |
|---|---|
| src/atlas/answer.py | 47b99f1c544f779aa58162981284ea3c09d55ae4e5d006237bee9d54e3afb3d9 |
| src/atlas/service.py | 75b1cfe84ecf62a6e340e542a39bc2aa585a4c2b240fb515ee720c43ac88f138 |
| src/atlas/routing.py | 2c9bed6c5b7d1f140047961e28e09e8417e36622c24aebea6ae252a5e4a12d37 |
| src/atlas/retrieve.py | 3dd46279db7c170fbcc9e7a5e968dc6e71841606c484c2101e9b8bd4a34d787a |
| src/atlas/index.py | 0fe4e79eb46b7d73b48f7b443e66b3740c439cfe2173a32a4bf1651d3bce5650 |
| src/atlas/rerank.py | 06cdcd21ee49c12e525758545a5d499137d13c7c8a355c2c3523d1ee9c32ef16 |
| src/atlas/embed.py | 4d75ad12eb72b7bc260c5fbe85e2080324d072f8d93319853768d3e232048d7d |
| src/atlas/segments.py | db5792fbe06f3b52b9a728099926d7789a69dea51286cd517362a94b80f1ae69 |
| src/atlas/synonyms.py | ecce2e57d4947a8ebcdfab88ab1fbc0dddd001072ac1ba34ab56150d71662b2a |
| src/atlas/textutil.py | ffe68f306f04343a0b5478921c94b9822ffd215d547ef89997daeba66e77ffce |
| configs/finance.toml | 52d7d1a861687a0b1740ce382991ec2718b755c93de5e77c380ce0732d162d10 |
| configs/finance_llm.toml | 4fc52ad5ea624bcf45745a60d60d06ca9df33929f17ecc381912f85f96400810 |
| configs/finance_llm_run.toml | b573e168e293dfee491aa0c76029388bc8ff5383ba61a12608e07b56d0ba9f40 |
