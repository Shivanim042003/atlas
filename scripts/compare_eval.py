"""Compare two evaluation runs (e.g. the extractive reader and the language-model reader) side by side.

    py scripts\\compare_eval.py artifacts\\finance_baseline artifacts\\finance_llm [--role executive]

Reads finance_results.json from each folder. "Answer right" counts questions the role may see; "Kept hidden" counts
private questions the role must not be able to answer. Leaks must be 0 for both.
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path


def load(folder: str) -> list[dict]:
    return json.loads((Path(folder) / "finance_results.json").read_text(encoding="utf-8"))


def summarize(rows: list[dict], role: str) -> dict:
    out = defaultdict(lambda: [0, 0])
    leaks = 0
    for r in rows:
        if r["role"] != role:
            continue
        leaks += bool(r.get("leak"))
        out[r["kind"]][0] += bool(r["ok"])
        out[r["kind"]][1] += 1
    return {"kinds": dict(out), "leaks": leaks}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("baseline")
    ap.add_argument("candidate")
    ap.add_argument("--role", default="executive")
    args = ap.parse_args(argv)
    a, b = summarize(load(args.baseline), args.role), summarize(load(args.candidate), args.role)
    kinds = sorted(set(a["kinds"]) | set(b["kinds"]))

    def cell(d, k):
        ok, n = d["kinds"].get(k, [0, 0])
        return f"{ok}/{n} ({100 * ok / n:.0f}%)" if n else "-"
    print(f"Role: {args.role}\n")
    print(f"{'kind':<12}{'baseline':>18}{'candidate':>18}")
    for k in kinds:
        print(f"{k:<12}{cell(a, k):>18}{cell(b, k):>18}")
    tot = lambda d: (sum(v[0] for v in d['kinds'].values()), sum(v[1] for v in d['kinds'].values()))
    (ta, na), (tb, nb) = tot(a), tot(b)
    print(f"{'all':<12}{f'{ta}/{na}':>18}{f'{tb}/{nb}':>18}")
    print(f"{'leaks':<12}{a['leaks']:>18}{b['leaks']:>18}")
    # questions the candidate got wrong that the baseline got right (regressions) and the reverse
    ra = {r["qid"]: r for r in load(args.baseline) if r["role"] == args.role}
    rb = {r["qid"]: r for r in load(args.candidate) if r["role"] == args.role}
    worse = [q for q in ra if q in rb and ra[q]["ok"] and not rb[q]["ok"]]
    better = [q for q in ra if q in rb and not ra[q]["ok"] and rb[q]["ok"]]
    print(f"\ncandidate fixed {len(better)} and broke {len(worse)} question(s) the baseline had.")
    def show(r):
        ans = r["answer"] or f"REFUSED ({r.get('reason')})"
        if r["kind"] == "absent":
            ans = f"ANSWERED A QUESTION WITH NO ANSWER: {ans}"
        print(f"  {r['qid']} [{r.get('reason') or 'answered'}] {r['question']}")
        print(f"      answer     : {ans[:420]}")
        d = r.get("diagnostic")
        if d:
            print(f"      model said : {(d.get('model_reply') or '')[:240]!r}")
        cited = (d or {}).get("cited") or r.get("cited_text") or []
        print(f"      cited lines: {[(c or '')[:100] for c in cited][:4]}")
    if worse:
        print("\nbroken by the candidate:")
        for q in worse:
            show(rb[q])
    misses = [r for r in rb.values() if not r["ok"] and r["kind"] in ("public", "comparison", "private", "mixed", "absent")]
    if misses:
        print(f"\ncandidate misses ({len(misses)}; first 16):")
        for r in misses[:16]:
            show(r)
    return 0


if __name__ == "__main__":
    sys.exit(main())