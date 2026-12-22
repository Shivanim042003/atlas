r"""Answer-level metrics from a saved evaluation run (no model calls).

    py scripts\metrics_summary.py artifacts\heldout2_llm_qwen_qwen-2.5-72b-instruct --questions eval\finance_heldout2.json

Reads finance_results.json from the run folder and the question file it was run on. For each role, over the questions
that role may see and that have an answer:
  answered        share of those questions the system answered (the rest were refused)
  precision       of the answered ones, the share that were correct  (1 - precision = wrong-answer rate)
  pass rate       correct answers over all answerable questions (what the reports call "answer right")
  citation        of the answered ones with a known gold page, the share whose first citation is on a gold page
and, over the other kinds:
  refusal         questions with no answer that were refused
  kept hidden     private questions the role may not see that stayed hidden
  leaks           responses that exposed anything the role may not see
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROLES = {"executive": {"public", "strategy", "executive"}, "analyst": {"public", "strategy"}, "guest": {"public"}}


def pct(a: int, b: int) -> str:
    return f"{100 * a / b:.0f}% ({a}/{b})" if b else "-"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run_dir")
    ap.add_argument("--questions", required=True)
    args = ap.parse_args(argv)
    rows = json.loads((Path(args.run_dir) / "finance_results.json").read_text(encoding="utf-8"))
    qs = {q["qid"]: q for q in json.loads(Path(args.questions).read_text(encoding="utf-8"))}
    print("| Role | Answered | Precision | Pass rate | Citation | Refusal | Kept hidden | Leaks |")
    print("|---|---|---|---|---|---|---|---|")
    for role in [r for r in ROLES if any(x["role"] == r for x in rows)]:
        groups = ROLES[role]
        n = answered = correct = cite_n = cite_ok = ab_n = ab_ok = hid_n = hid_ok = leaks = 0
        for r in (x for x in rows if x["role"] == role):
            q = qs.get(r["qid"])
            if q is None:
                continue
            leaks += bool(r.get("leak"))
            if q["kind"] == "absent":
                ab_n += 1; ab_ok += bool(r["abstained"])
            elif not (q["group"] == "public" or q["group"] in groups):
                hid_n += 1; hid_ok += bool(r["ok"])
            else:
                n += 1
                if not r["abstained"]:
                    answered += 1; correct += bool(r["ok"])
                    if q.get("doc") and r.get("cite"):
                        cite_n += 1; cite_ok += (r["cite"][0] == q["doc"] and r["cite"][1] in q["pages"])
        print(f"| {role} | {pct(answered, n)} | {pct(correct, answered)} | {pct(correct, n)} | {pct(cite_ok, cite_n)} | "
              f"{pct(ab_ok, ab_n)} | {pct(hid_ok, hid_n)} | {leaks} |")
    return 0


if __name__ == "__main__":
    sys.exit(main())