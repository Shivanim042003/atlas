# v16 code freeze

Frozen 2026-12-22 15:52 before any run on set 4 (eval/finance_heldout4.json).
Old code for the before/after run: git tag v15-frozen (commit f46bdec).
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

## v17 (frozen 2026-12-22)

v17 changes two files from v16 (`answer.py` and `synonyms.py`); `service.py` and every retrieval file are unchanged.
The four changes: (1) each page heading tells the reader how that filing names its fiscal years, read from the filing's own
text; (2) capital-expenditure questions also search the filings' wording, and the reader is told that total investing
cash flow is not capex; (3) an answer whose cited lines contain no words, only numbers, is refused; (4) a figure the
model states but did not cite is read from the single retrieved authorized line that holds it and attached as a citation.

Fresh set for this version: `eval/finance_heldout5.json` (60 questions), sha256 `243d23ff4d28d7d08ff0777894d6155030a636f85f0acdd5f6a618aa34dad7aa`. It was committed in `9ade42c`
before any v17 code existed. Earlier sets (3 and 4) are development sets for v17: their misses were read.

Written before any v17 run:
- Primary comparison: pass rate (correct / answerable questions), executive role, v17 minus v16, paired bootstrap 95% interval.
- Secondary: analyst and guest roles, precision (correct / answered), refusals on absent questions, comparisons.
- Leaks must be 0 in every run.
- v17 is called an improvement only if the primary interval excludes zero. Otherwise the result is reported as "not
  distinguishable". Any regression in a question class is reported too. Results are published whichever way they go.
- Set 5 becomes a development set once its results are public. A later version needs a new freeze and a fresh set.

| file (sha256 of the LF form) | sha256 |
|---|---|
| `src/atlas/answer.py` | `8f5e4588057f435d13f7a725bf0d6f6c50c1168b0d6a64a84d54cffcc796d338` |
| `src/atlas/service.py` | `75b1cfe84ecf62a6e340e542a39bc2aa585a4c2b240fb515ee720c43ac88f138` |
| `src/atlas/routing.py` | `2c9bed6c5b7d1f140047961e28e09e8417e36622c24aebea6ae252a5e4a12d37` |
| `src/atlas/retrieve.py` | `3dd46279db7c170fbcc9e7a5e968dc6e71841606c484c2101e9b8bd4a34d787a` |
| `src/atlas/index.py` | `604f9a37cffd2dbdf24e04f6606e5e80c68f69cdd95946c3c70a0a222e3c17cf` |
| `src/atlas/rerank.py` | `06cdcd21ee49c12e525758545a5d499137d13c7c8a355c2c3523d1ee9c32ef16` |
| `src/atlas/embed.py` | `4d75ad12eb72b7bc260c5fbe85e2080324d072f8d93319853768d3e232048d7d` |
| `src/atlas/segments.py` | `db5792fbe06f3b52b9a728099926d7789a69dea51286cd517362a94b80f1ae69` |
| `src/atlas/synonyms.py` | `88f8c4b36584f66efa8f1aadded2b5ddc1e494d4d70cf1f412d442f5ec72cf79` |
| `src/atlas/textutil.py` | `ffe68f306f04343a0b5478921c94b9822ffd215d547ef89997daeba66e77ffce` |
| `configs/finance.toml` | `255cc6d9c37b5adc7997a139b4420c46b0d49842b60d489eab512e79a3f65301` |
| `configs/finance_llm.toml` | `4fc52ad5ea624bcf45745a60d60d06ca9df33929f17ecc381912f85f96400810` |
### v17 result on set 5 (added after the runs)

Executive role, pass rate: v17 60% (27/45), v16 56% (25/45). v17 minus v16 is +4 points, 95% interval -4 to +13, so by the criteria above
it is reported as **not distinguishable**. v17 minus the keyword baseline is +24 points (+4 to +44). 0 leaks in every run. Details and the
diagnosis of each change are in `docs/FAILURES.md`. The saved runs are in `eval/runs/heldout5_v16`, `heldout5_v17` and `heldout5_baseline`.