$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
$enc = New-Object System.Text.UTF8Encoding($false)
function W($p,$t){ $d=Split-Path $p; if($d){New-Item -ItemType Directory -Force $d | Out-Null}; [IO.File]::WriteAllText((Join-Path $PWD $p),$t.Replace("`r`n","`n"),$enc); Write-Host "wrote $p" }
W '.github/workflows/ci.yml' @'
name: ci
on:
  push:
    branches: [main]
  pull_request:
jobs:
  test:
    runs-on: ubuntu-latest
    strategy:
      fail-fast: false
      matrix:
        python: ["3.11", "3.12"]
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: ${{ matrix.python }}
          cache: pip
      - name: System packages (OCR)
        run: sudo apt-get update && sudo apt-get install -y --no-install-recommends tesseract-ocr
      - name: Install
        run: pip install -e ".[dev]" ruff
      - name: Lint (syntax errors and undefined names only)
        run: ruff check --select E9,F63,F7,F82 src scripts tests
      - name: Tests
        run: pytest -q
'@
W '.env.example' @'
# Copy to .env and fill in. Never commit .env. Keys are read from the environment, never from a config file.
# Hosted model reader (OpenRouter). Leave empty to use local Ollama (nothing leaves the machine).
OPENROUTER_API_KEY=
# Must be 1 for any hosted model call. Only public filing text is sent unless the private documents are invented.
ATLAS_ALLOW_EXTERNAL=0
# Accounts as JSON: password HASHES only (create them with scripts/manage_users.py), not plain passwords.
ATLAS_USERS_JSON=
# Requests per minute per client.
ATLAS_RATE_LIMIT_PER_MIN=120
PORT=8000
'@
W 'docker-compose.yml' @'
# Finance build. Put the five 10-K PDFs (already converted by scripts/import_docs.py) in ./data/finance/corpus first.
# Accounts: run scripts/manage_users.py once; it writes ./data/finance/users.json, which is mounted below.
services:
  atlas:
    build:
      context: .
      dockerfile: Dockerfile
    env_file: .env
    environment:
      ATLAS_CONFIG: configs/finance_llm.toml
    ports:
      - "8000:8000"
    volumes:
      - ./data:/app/data
    entrypoint: ["sh", "-c", "python -m atlas --config configs/finance.toml ingest && exec python -m atlas --config $$ATLAS_CONFIG serve --host 0.0.0.0 --port 8000"]
    healthcheck:
      test: ["CMD", "python", "-c", "import urllib.request;urllib.request.urlopen('http://127.0.0.1:8000/health')"]
      interval: 30s
      timeout: 5s
'@
W 'scripts/bootstrap_ci.py' @'
r"""Confidence intervals for saved evaluation runs (no model calls).

    py scripts\bootstrap_ci.py RUN_FOLDER --questions eval\finance_heldout2.json
    py scripts\bootstrap_ci.py RUN_A --versus RUN_B --questions eval\finance_heldout2.json

Per role, resamples the answerable questions with replacement and reports the pass rate with a 95% interval.
With --versus, resamples the SAME questions in both runs (paired), so the interval on the difference is honest
about 30 questions being a small sample. If the interval on a difference contains 0, the runs are not distinguishable.
"""
from __future__ import annotations

import argparse
import json
import random
import sys
from pathlib import Path

ROLES = {"executive": {"public", "strategy", "executive"}, "analyst": {"public", "strategy"}, "guest": {"public"}}


def load(run_dir, qfile):
    rows = json.loads((Path(run_dir) / "finance_results.json").read_text(encoding="utf-8"))
    qs = {q["qid"]: q for q in json.loads(Path(qfile).read_text(encoding="utf-8"))}
    out = {}
    for role, groups in ROLES.items():
        d = {}
        for r in rows:
            q = qs.get(r["qid"])
            if r["role"] != role or q is None or q["kind"] == "absent":
                continue
            if q["group"] == "public" or q["group"] in groups:
                d[r["qid"]] = int(bool(r["ok"]) and not r["abstained"])
        if d:
            out[role] = d
    return out


def interval(vals, iters, rng):
    n = len(vals)
    stats = sorted(sum(vals[rng.randrange(n)] for _ in range(n)) / n for _ in range(iters))
    return stats[int(0.025 * iters)], stats[int(0.975 * iters) - 1]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run_dir")
    ap.add_argument("--questions", required=True)
    ap.add_argument("--versus", help="a second run folder to compare against (paired)")
    ap.add_argument("--iters", type=int, default=10000)
    ap.add_argument("--seed", type=int, default=0)
    args = ap.parse_args(argv)
    rng = random.Random(args.seed)
    a = load(args.run_dir, args.questions)
    b = load(args.versus, args.questions) if args.versus else None
    print("| Role | n | Pass rate | 95% interval |" + (" Diff vs other | 95% interval | Distinguishable |" if b else ""))
    print("|---|---|---|---|" + ("---|---|---|" if b else ""))
    for role, d in a.items():
        ids = sorted(d)
        vals = [d[i] for i in ids]
        lo, hi = interval(vals, args.iters, rng)
        line = f"| {role} | {len(ids)} | {100*sum(vals)/len(vals):.0f}% | {100*lo:.0f}% to {100*hi:.0f}% |"
        if b and role in b:
            common = [i for i in ids if i in b[role]]
            diffs = [d[i] - b[role][i] for i in common]
            dl, dh = interval(diffs, args.iters, rng)
            md = sum(diffs) / len(diffs)
            line += f" {100*md:+.0f} pts | {100*dl:+.0f} to {100*dh:+.0f} | {'yes' if dl > 0 or dh < 0 else 'no'} |"
        print(line)
    return 0


if __name__ == "__main__":
    sys.exit(main())
'@
$p = Join-Path $PWD "src\atlas\ablate.py"
$s = [IO.File]::ReadAllText($p)
$s = $s.Replace('c.replace("+", "_")', "c.replace('+', '_')")
[IO.File]::WriteAllText($p, $s, $enc); Write-Host "fixed src\atlas\ablate.py (Python 3.11 compatible)"
$arch = @'
## Architecture

```
10-K PDFs + invented private docs
        |  import_docs.py (text layer, OCR fallback)  ->  pages, chunks, group tag (public / strategy / executive)
        v
   index: BM25 + dense vectors  --- weighted RRF --->  best chunk per page
        |   per-company search (focused query + synonyms), parent-page expansion
        |   segment pages skipped unless the question names a segment (v15)
        v
   access filter: only groups the signed-in role may see        <- enforced before the model sees anything
        v
   reader: numbered lines [L#] -> JSON answer with citations
        |   checks: figure is in a cited line, rounding is faithful, all years/companies covered, segment guard
        |   fails a check -> refuses (or falls back to the extractive answer) instead of guessing
        v
   answer + page citations   (only "public" text goes to a hosted model; private groups stay local)
```

Code map: `src/atlas/retrieve.py` (retrieval), `routing.py` (per-company queries), `answer.py` (reader and checks),
`segments.py` (segment detection), `service.py` (wiring and access control), `scripts/eval_finance.py` (evaluation).
Run `py scripts\bootstrap_ci.py RUN_FOLDER --questions eval\finance_heldout2.json` for confidence intervals on a saved run;
CI (`.github/workflows/ci.yml`) runs lint and the test suite on Python 3.11 and 3.12.

'@
$r = Join-Path $PWD "README.md"
$t = [IO.File]::ReadAllText($r)
if ($t -notmatch "(?m)^## Architecture") {
  $i = $t.IndexOf("## Limits")
  if ($i -ge 0) { $t = $t.Insert($i, $arch.Replace("`r`n","`n") + "`n"); [IO.File]::WriteAllText($r, $t, $enc); Write-Host "README: architecture section added" }
  else { Write-Host "README: no Limits heading found, section not added" }
} else { Write-Host "README already has an architecture section" }
Write-Host "done. Check: py -m pytest -q"
exit 0
