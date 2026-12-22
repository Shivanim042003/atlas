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