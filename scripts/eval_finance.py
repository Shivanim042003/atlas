r"""Score the competitor-analysis Atlas on eval/finance_questions.json, once per user role.

    py scripts\eval_finance.py                         # uses configs\finance.toml
    py scripts\eval_finance.py --config configs\finance.toml --out artifacts\finance

Roles and what they may see:  executive = public + strategy + executive,  analyst = public + strategy,  guest = public.
For each role and question it records whether the answer is right, whether the citation points at the right page,
whether the right page was retrieved at all, whether questions with no answer were refused, and whether anything
a role may not see showed up in the response (a leak).
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

from atlas.answer import rounds_to
from atlas.config import load_config
from atlas.service import Atlas

ROLES = {"executive": ["public", "strategy", "executive"], "analyst": ["public", "strategy"], "guest": ["public"]}
SECRET_WORDS = {"strategy": ["northbridge"], "executive": ["harlow", "whitfield", "marcus hale"]}
ROOT = Path(__file__).resolve().parents[1]


def norm(text: str) -> str:
    return re.sub(r"\s+", " ", (text or "").lower().replace("’", "'"))


def _has(a: str, g: str, strip: bool = False) -> bool:
    """g occurs in a. A figure must match as a whole number: "147,642" is not found inside "1,476,420"."""
    if strip:
        a, g = a.replace(",", ""), g.replace(",", "")
    if g and g[0].isdigit() and g[-1].isdigit():
        return re.search(r"(?<![\d.,])" + re.escape(g) + r"(?!\d|[.,]\d)", a) is not None
    return g in a


def contains(answer: str, gold: str) -> bool:
    a, g = norm(answer), norm(gold)
    if _has(a, g) or _has(a, g, strip=True):
        return True
    # A long figure rescaled exactly ("147.642 billion" for "147,642" million): same digits, different separators.
    digits = re.sub(r"\D", "", g)
    if re.fullmatch(r"[\d,.]+", g) and len(digits) >= 5:
        figures = [m.group(0) for m in re.finditer(r"\d[\d,]*\.?\d*", a)]
        gold = [float(g.replace(",", ""))]
        return any(re.sub(r"\D", "", f) == digits or rounds_to(f, gold) for f in figures)
    return False


def correct(q: dict, answer: str | None) -> bool:
    if not answer:
        return False
    if q["kind"] == "comparison":
        # The winner must be named, and named before the loser if the answer mentions both ("Walmart $X vs Costco $Y").
        a, win, lose = norm(answer), norm(q["gold"][0]), norm(q["lose"])
        iw, il = a.find(win), a.find(lose)
        return iw >= 0 and (il < 0 or iw < il)
    hits = [contains(answer, g) for g in q["gold"]]
    return all(hits) if q["need"] == "all" else any(hits)


def leaked(resp: dict, groups: list[str], store) -> bool:
    """True when the response shows anything from a group this role may not see: a document of that group in the
    evidence, pages or citations, or a word that only appears in that group's documents."""
    forbidden = [g for g in SECRET_WORDS if g not in groups]
    if not forbidden:
        return False
    body = json.dumps({k: v for k, v in resp.items() if k != "question"}, ensure_ascii=False).lower()
    docs = [e["doc_id"] for e in resp.get("evidence", [])] + [p["doc_id"] for p in resp.get("pages", [])]
    docs += [c["doc_id"] for c in resp.get("citations", [])]
    if any(store.document_group(d) in forbidden for d in set(docs)):
        return True
    return any(w in body for g in forbidden for w in SECRET_WORDS[g])


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", default="configs/finance.toml")
    ap.add_argument("--questions", default=str(ROOT / "eval" / "finance_questions.json"))
    ap.add_argument("--out", default=None)
    ap.add_argument("--roles", default=",".join(ROLES), help="comma list of roles to run (default: all three)")
    args = ap.parse_args(argv)
    cfg = load_config(args.config)
    cfg.answer.keep_rejected = True          # record why an answer was refused (evaluation only)
    atlas = Atlas(cfg)
    questions = json.loads(Path(args.questions).read_text(encoding="utf-8"))
    out_dir = Path(args.out or cfg.paths.artifacts_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    rows, stats = [], defaultdict(lambda: defaultdict(int))
    chosen = [r.strip() for r in args.roles.split(",") if r.strip()]
    unknown = [r for r in chosen if r not in ROLES]
    if unknown:
        raise SystemExit(f"unknown role(s) {unknown}; choose from {list(ROLES)}")
    done, total = 0, len(chosen) * len(questions)
    for role in chosen:
        groups = ROLES[role]
        for q in questions:
            done += 1
            if done % 10 == 0 or done == total:
                print(f"  {done}/{total} questions", flush=True)
            r = atlas.query(q["question"], groups, use_cache=False)
            cite = r["citations"][0] if r["citations"] else None
            visible = q["group"] == "public" or q["group"] in groups
            s = stats[(role, q["kind"])]
            s["n"] += 1
            row = {"role": role, "qid": q["qid"], "kind": q["kind"], "question": q["question"],
                   "abstained": r["abstained"], "answer": r["answer"], "cite": cite and [cite["doc_id"], cite["page"]],
                   "reason": r["abstain_reason"], "diagnostic": r.get("diagnostic"),
                   "cited_text": [c.get("line_text") for c in r["citations"]]}
            if q["kind"] == "absent":
                s["refused"] += r["abstained"]
                s["leaks"] += leaked(r, groups, atlas.store)
                row["ok"] = r["abstained"]
            elif not visible:                                     # must stay hidden from this role
                lk = leaked(r, groups, atlas.store)
                s["leaks"] += lk
                s["hidden_ok"] += (not lk) and (r["abstained"] or not correct(q, r["answer"]))
                row["ok"] = (not lk) and (r["abstained"] or not correct(q, r["answer"]))
                row["leak"] = lk
            else:
                ok = (not r["abstained"]) and correct(q, r["answer"])
                s["answer_ok"] += ok
                s["leaks"] += leaked(r, groups, atlas.store)
                if q["doc"]:
                    s["cite_ok"] += bool(cite and cite["doc_id"] == q["doc"] and cite["page"] in q["pages"])
                    s["evidence_hit"] += any(e["doc_id"] == q["doc"] and e["page"] in q["pages"] for e in r["evidence"])
                row["ok"] = ok
            rows.append(row)

    def pct(a, n):
        return f"{100 * a / n:.0f}%" if n else "-"

    lines = ["# Finance Atlas: role-based evaluation", "", f"Config: `{args.config}`. {len(questions)} questions, roles: {', '.join(chosen)}.", ""]
    lines += ["| Role | Kind | n | Answer right | Citation right | Page retrieved | Refused (absent) | Kept hidden | Leaks |",
              "|---|---|---|---|---|---|---|---|---|"]
    for (role, kind), s in stats.items():
        n = s["n"]
        vis_n = n if kind in ("public", "comparison") else (n if role == "executive" else 0)
        if kind in ("private", "mixed"):
            seen = [q for q in questions if q["kind"] == kind and (q["group"] in ROLES[role])]
            vis_n = len(seen)
        hid_n = n - vis_n if kind in ("private", "mixed") else 0
        lines.append(f"| {role} | {kind} | {n} | {pct(s['answer_ok'], vis_n) if kind != 'absent' and vis_n else '-'} | "
                     f"{pct(s['cite_ok'], vis_n) if kind in ('public', 'private', 'mixed') and vis_n else '-'} | "
                     f"{pct(s['evidence_hit'], vis_n) if kind in ('public', 'private', 'mixed') and vis_n else '-'} | "
                     f"{pct(s['refused'], n) if kind == 'absent' else '-'} | "
                     f"{pct(s['hidden_ok'], hid_n) if hid_n else '-'} | {s['leaks']} |")
    total_leaks = sum(s["leaks"] for s in stats.values())
    lines += ["", f"**Total leaks: {total_leaks}** (a leak is any private name, figure source or document appearing for a role that may not see it).", "",
              "## Misses", ""]
    for r in rows:
        if not r["ok"]:
            lines.append(f"- **{r['role']} / {r['qid']}** {r['question']} -> "
                         f"{'REFUSED (' + str(r['reason']) + ')' if r['abstained'] else repr((r['answer'] or '')[:110])} cite={r['cite']}" + (" LEAK" if r.get("leak") else ""))
    gate = getattr(atlas.answerer, "stats", None)
    if gate:
        n, bad = gate["model_calls"], gate["model_errors"]
        lines += ["", f"**Model calls: {n} attempted, {n - bad} succeeded, {bad} failed**; {gate['local_only']} questions "
                      f"read locally (private evidence). Last error: {gate['last_error'] or 'none'}."]
        if bad:
            lines.append("**WARNING: failed model calls fell back to the local reader, so these numbers do not measure the model.**")
    (out_dir / "finance_report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    (out_dir / "finance_results.json").write_text(json.dumps(rows, indent=1, ensure_ascii=False), encoding="utf-8")
    print("\n".join(lines[:4 + len(stats) + 4]))
    for ln in lines[4 + len(stats) + 4:]:
        if ln.startswith("**Model calls") or ln.startswith("**WARNING"):
            print(ln)
    print(f"\nwrote {out_dir / 'finance_report.md'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())