r"""Controlled retrieval experiment: does a different embedding model or reranker find the gold page more often?

    py scripts\retrieval_ab.py                       # baseline vs bge-small vs cross-encoder vs both
    py scripts\retrieval_ab.py --variants baseline,bge

No language model is called and no answer is scored: for every question that has a gold page, did the right page
appear among the evidence pages the reader would be given. Each variant gets its own index (an index is tied to its
encoder), written under artifacts\retrieval_ab\<variant>. The first bge / cross-encoder run downloads a model
(fastembed bge-small about 130 MB; the cross-encoder needs sentence-transformers and torch).

It scores eval\finance_questions.json and eval\finance_heldout.json, both already used for tuning. It will NOT touch
eval\finance_heldout2.json (the clean test) unless you pass --fresh-final, which you should do at most once, after
choosing a variant from the two tuned sets.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

from atlas.config import load_config
from atlas.service import Atlas

ROOT = Path(__file__).resolve().parents[1]
ALL = ["public", "strategy", "executive"]
BGE = {"ingest.encoder": "fastembed:BAAI/bge-small-en-v1.5",
       "ingest.encoder_query_prefix": "Represent this sentence for searching relevant passages: "}
CROSS = {"retrieval.reranker": "cross_encoder", "retrieval.reranker_model": "cross-encoder/ms-marco-MiniLM-L-6-v2",
         "retrieval.rerank_top_pages": 12}
SKIPSEG = {"retrieval.skip_segment_pages": True}
VARIANTS = {"baseline": {}, "skipseg": SKIPSEG, "bge": BGE, "rerank": CROSS, "bge+rerank": {**BGE, **CROSS}}
# the settings the model reader runs with (configs/finance_llm.toml)
COMMON = {"retrieval.skip_segment_pages": False, "retrieval.evidence_pages": 4, "retrieval.max_evidence": 8, "retrieval.synonyms": True,
          "retrieval.per_company": True, "retrieval.parent_expansion": "page"}


def apply(cfg, overrides: dict) -> None:
    for key, value in overrides.items():
        section, name = key.split(".")
        if not hasattr(getattr(cfg, section), name):
            raise SystemExit(f"config has no {key}")
        setattr(getattr(cfg, section), name, value)


def run_variant(name: str, sets: list[str], config: str, out: Path) -> dict:
    cfg = load_config(config)
    apply(cfg, {**COMMON, **VARIANTS[name]})
    cfg.paths.state_dir = str(out / name / "state")
    cfg.paths.artifacts_dir = str(out / name / "artifacts")
    started = time.perf_counter()
    atlas = Atlas(cfg)
    atlas.ingest_corpus()
    atlas.reload()
    result = {"variant": name, "index_seconds": round(time.perf_counter() - started, 1), "sets": {}}
    for s in sets:
        qs = [q for q in json.loads((ROOT / "eval" / f"{s}.json").read_text(encoding="utf-8"))
              if q.get("doc") and q["kind"] in ("public", "private")]
        miss = []
        for q in qs:
            r = atlas.query(q["question"], ALL, use_cache=False)
            if not any(e["doc_id"] == q["doc"] and e["page"] in q["pages"] for e in r["evidence"]):
                miss.append(q["qid"])
        result["sets"][s] = {"hit": len(qs) - len(miss), "n": len(qs), "missed": miss}
    return result


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", default="configs/finance.toml")
    ap.add_argument("--variants", default="baseline,bge,rerank,bge+rerank")
    ap.add_argument("--out", default="artifacts/retrieval_ab")
    ap.add_argument("--fresh-final", action="store_true", help="also score the clean test set (use once)")
    args = ap.parse_args(argv)
    sets = ["finance_questions", "finance_heldout"] + (["finance_heldout2"] if args.fresh_final else [])
    names = [v.strip() for v in args.variants.split(",") if v.strip()]
    bad = [v for v in names if v not in VARIANTS]
    if bad:
        print("unknown variant(s):", bad, "choose from", list(VARIANTS)); return 1
    out, rows = Path(args.out), []
    for v in names:
        print(f"== {v}", flush=True)
        try:
            rows.append(run_variant(v, sets, args.config, out))
        except Exception as exc:  # noqa: BLE001 - a missing optional model must not stop the other variants
            print(f"   skipped: {type(exc).__name__}: {exc}")
    if not rows:
        return 1
    lines = ["| Variant | " + " | ".join(sets) + " | Index time |", "|---|" + "---|" * (len(sets) + 1)]
    for r in rows:
        cells = [f"{r['sets'][s]['hit']}/{r['sets'][s]['n']}" for s in sets]
        lines.append(f"| {r['variant']} | " + " | ".join(cells) + f" | {r['index_seconds']} s |")
    print("\n" + "\n".join(lines) + "\n")
    base = next((r for r in rows if r["variant"] == "baseline"), None)
    for r in rows:
        for s in sets:
            if base and r is not base:
                fixed = sorted(set(base["sets"][s]["missed"]) - set(r["sets"][s]["missed"]))
                broke = sorted(set(r["sets"][s]["missed"]) - set(base["sets"][s]["missed"]))
                print(f"{r['variant']:11} {s}: fixed {fixed or '-'}  broke {broke or '-'}")
    out.mkdir(parents=True, exist_ok=True)
    (out / "retrieval_ab.json").write_text(json.dumps(rows, indent=1), encoding="utf-8")
    print(f"\nwrote {out / 'retrieval_ab.json'}")
    print("Adopt a variant only if it fixes more than it breaks on BOTH sets; one question is noise at these sizes.")
    return 0


if __name__ == "__main__":
    sys.exit(main())