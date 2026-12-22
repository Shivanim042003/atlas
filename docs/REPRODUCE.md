# Reproduce

Three levels, from quick to full. Commands are PowerShell on Windows; on Linux or macOS use `python` for `py` and
`/` for `\`. Requires Python 3.11 or newer and Tesseract OCR on the PATH.

## 1. Run it and check the access control (about 2 minutes, no keys, no network)

This uses the synthetic corpus the repo can generate. Every command below was run to produce this page.

```powershell
git clone https://github.com/Shivanim042003/atlas.git ; cd atlas
py -m pip install -e ".[dev]"
py -m atlas gen-corpus ; py -m atlas ingest
py -m atlas query "What is the employee ID of Daniel Whitfield?" --groups demo
py -m atlas query "What is the employee ID of Daniel Whitfield?" --groups demo,restricted
```

Expected: the first query refuses (`entity_not_found`); the second answers `E-1321` and cites `doc_010`. That
document is in the `restricted` group, so a caller without the group gets the same refusal as for a name that does
not exist. Then:

```powershell
py -m pytest -q            # about 220 tests; the OCR tests need Tesseract on the PATH
py -m atlas serve          # http://127.0.0.1:8000/
```

## 2. Re-check the reported numbers (no model calls, no keys)

The saved result files of the reported runs are in `eval/runs/`. These commands recompute every interval in the
README from them:

```powershell
py scripts\bootstrap_ci.py eval\runs\heldout4_v16 --questions eval\finance_heldout4.json
py scripts\bootstrap_ci.py eval\runs\heldout4_v16 --versus eval\runs\heldout4_v15 --questions eval\finance_heldout4.json
py scripts\bootstrap_ci.py eval\runs\heldout4_v16 --versus eval\runs\heldout4_baseline --questions eval\finance_heldout4.json
py scripts\metrics_summary.py eval\runs\heldout4_v16 --questions eval\finance_heldout4.json
```

The same works for `heldout2` (v14), `heldout3` (v15) and their baselines. What is verified: the arithmetic from the
saved results. What is not: the model's answers themselves, which need a re-run (level 3) and vary a little from run
to run (about 1 to 2 questions per run, see `docs/FAILURES.md`).

## 3. Re-run the evaluation on the real filings (needs the PDFs, a hosted model and about $0.10)

1. Download the five 10-Ks (Walmart FY2026, Target FY2025, Costco FY2026, Kroger FY2025, Home Depot FY2025) from
   sec.gov and put them in a folder.
2. Import and ingest them as the `public` group: `py scripts\import_docs.py <folder> --group public --text-layer`,
   then `py -m atlas --config configs\finance.toml ingest`.
3. Pick the code version from its git tag, so the run is on frozen code: `git checkout v16-frozen` (or `v15-frozen`).
   `docs/FREEZE.md` lists the file hashes.
4. Run `run_frozen.ps1` (from the project owner) or `py scripts\eval_finance.py --config configs\finance_llm_run.toml
   --questions eval\finance_heldout4.json --out artifacts\run`, with `OPENROUTER_API_KEY` set and
   `ATLAS_ALLOW_EXTERNAL=1`. Only public filing text is sent to the model.

Never send real confidential documents to a hosted model; use a local Ollama model for those (see `SECURITY.md`).

## Latency and cost

```powershell
$env:ATLAS_ALLOW_EXTERNAL = "1"        # and OPENROUTER_API_KEY set
py scripts\latency_cost.py --config configs\finance_llm_run.toml --questions eval\finance_heldout4.json
```

It times each query (p50, p95, mean), counts the tokens the hosted model used, and prices them from OpenRouter's
public model list. Numbers depend on your network and the model's load.
