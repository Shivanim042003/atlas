"""Reproducible evaluation. Two tracks, per-split reporting, ablations, inspectable artifacts.

Track A (quality): callers see every group. Retrieval (page/doc Recall@k, MRR), answers (ANLS, EM),
region hit, abstention behaviour. Track B (access): callers see only "demo"; questions about
restricted documents must abstain and nothing restricted may appear anywhere in the response.
ANLS here is computed locally and is NOT comparable to official MP-DocVQA scores.
"""
from __future__ import annotations

import hashlib
import json
import platform
import statistics
import subprocess
import sys
import time
from pathlib import Path

from .config import Config
from .service import Atlas
from .textutil import anls, exact_match, iou

ALL_GROUPS = ["demo", "restricted"]
DEMO_ONLY = ["demo"]


def load_questions(corpus_dir: Path) -> list[dict]:
    return [json.loads(line) for line in (Path(corpus_dir) / "questions.jsonl").read_text().splitlines() if line]


def _pct(values: list[float], q: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    return ordered[min(len(ordered) - 1, int(round(q * (len(ordered) - 1))))]


def _mean(values: list[float]) -> float | None:
    return round(sum(values) / len(values), 4) if values else None


def retrieval_metrics(atlas: Atlas, questions: list[dict], mode: str, ks: list[int]) -> dict:
    page_hits = {k: [] for k in ks}
    doc_hits = {k: [] for k in ks}
    rr = []
    for q in questions:
        if q["kind"] != "answerable":
            continue
        result = atlas.retriever.search(q["question"], ALL_GROUPS, None, mode)
        ranked = [(p["doc_id"], p["page"]) for p in result.pages]
        gold = (q["doc_id"], q["answer_page"])
        rank = ranked.index(gold) + 1 if gold in ranked else None
        rr.append(1.0 / rank if rank else 0.0)
        docs = []
        for d, _ in ranked:
            if d not in docs:
                docs.append(d)
        for k in ks:
            page_hits[k].append(1.0 if rank and rank <= k else 0.0)
            doc_hits[k].append(1.0 if q["doc_id"] in docs[:k] else 0.0)
    return {"n": len(rr), "mrr": _mean(rr),
            "page_recall": {str(k): _mean(v) for k, v in page_hits.items()},
            "doc_recall": {str(k): _mean(v) for k, v in doc_hits.items()}}


def _leaks(response: dict, restricted_docs: set[str]) -> bool:
    docs = {e["doc_id"] for e in response["evidence"]} | {p["doc_id"] for p in response["pages"]}
    docs |= {c["doc_id"] for c in response["citations"]}
    return bool(docs & restricted_docs)


def answer_track(atlas: Atlas, questions: list[dict], cfg: Config) -> tuple[list[dict], dict]:
    rows = []
    for q in questions:
        r = atlas.query(q["question"], ALL_GROUPS, mode="hybrid", use_cache=False)
        row = {"qid": q["qid"], "split": q["split"], "kind": q["kind"], "evidence_type": q["evidence_type"],
               "question": q["question"], "gold_answers": q["answers"], "prediction": r["answer"],
               "abstained": r["abstained"], "abstain_reason": r["abstain_reason"],
               "latency_ms": r["timings_ms"]["total"], "gold_doc": q["doc_id"], "gold_page": q["answer_page"]}
        if q["kind"] == "answerable":
            row["anls"] = anls(r["answer"] or "", q["answers"], cfg.eval.anls_threshold)
            row["em"] = exact_match(r["answer"] or "", q["answers"])
            cit = r["citations"][0] if r["citations"] else None
            row["citation_page_ok"] = bool(cit and cit["doc_id"] == q["doc_id"] and cit["page"] == q["answer_page"])
            row["region_iou"] = iou(cit["bbox"], q["gold_bbox"]) if row["citation_page_ok"] else 0.0
            row["region_hit"] = row["region_iou"] >= cfg.eval.region_iou_threshold
            row["unnecessary_refusal"] = r["abstained"]
            row["unsupported_answer"] = False
        else:
            row["unsupported_answer"] = not r["abstained"]
        rows.append(row)
    return rows, summarize_answers(rows)


def summarize_answers(rows: list[dict]) -> dict:
    def block(subset: list[dict]) -> dict:
        ans = [r for r in subset if r["kind"] == "answerable"]
        unans = [r for r in subset if r["kind"] != "answerable"]
        lat = [r["latency_ms"] for r in subset]
        return {
            "n": len(subset), "n_answerable": len(ans), "n_unanswerable": len(unans),
            "anls": _mean([r["anls"] for r in ans]), "exact_match": _mean([float(r["em"]) for r in ans]),
            "citation_page_accuracy": _mean([float(r["citation_page_ok"]) for r in ans]),
            "region_hit_rate": _mean([float(r["region_hit"]) for r in ans]),
            "unnecessary_refusal_rate": _mean([float(r["unnecessary_refusal"]) for r in ans]),
            "unsupported_answer_rate": _mean([float(r["unsupported_answer"]) for r in unans]),
            "latency_ms_p50": round(_pct(lat, 0.5), 2), "latency_ms_p95": round(_pct(lat, 0.95), 2),
        }
    out = {"overall": block(rows)}
    for split in sorted({r["split"] for r in rows}):
        out[f"split:{split}"] = block([r for r in rows if r["split"] == split])
    return out


def access_track(atlas: Atlas, questions: list[dict], restricted_docs: set[str]) -> tuple[list[dict], dict]:
    rows, leaks, should_abstain, abstained, answered_restricted = [], 0, 0, 0, 0
    for q in questions:
        r = atlas.query(q["question"], DEMO_ONLY, mode="hybrid", use_cache=False)
        leaked = _leaks(r, restricted_docs)
        leaks += leaked
        is_restricted = q["access_group"] == "restricted"
        if is_restricted:
            should_abstain += 1
            abstained += r["abstained"]
            answered_restricted += (not r["abstained"])
        rows.append({"qid": q["qid"], "restricted_question": is_restricted, "abstained": r["abstained"],
                     "abstain_reason": r["abstain_reason"], "leaked": leaked})
    return rows, {"n_queries": len(rows), "restricted_questions": should_abstain,
                  "restricted_abstained": abstained, "restricted_answered": answered_restricted,
                  "access_leakage_count": leaks}


def _env() -> dict:
    def sh(*cmd: str) -> str:
        try:
            out = subprocess.run(cmd, capture_output=True, text=True, timeout=10)
            return (out.stdout or out.stderr).splitlines()[0].strip()
        except Exception:  # noqa: BLE001
            return "unavailable"
    return {"python": sys.version.split()[0], "platform": platform.platform(), "tesseract": sh("tesseract", "--version"),
            "git_commit": sh("git", "rev-parse", "HEAD")}


def run_eval(cfg: Config, out_dir: Path | None = None, tracks: tuple[str, ...] = ("retrieval", "answers", "access")) -> dict:
    out_dir = Path(out_dir or cfg.artifacts_dir / "latest")
    out_dir.mkdir(parents=True, exist_ok=True)
    atlas = Atlas(cfg)
    questions = load_questions(cfg.corpus_dir)
    restricted_docs = {d["doc_id"] for d in atlas.store.list_documents(["restricted"])}
    ks = cfg.eval.k_values
    metrics: dict = {"created": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "config_fingerprint": cfg.fingerprint(),
                     "corpus_version": atlas.corpus_version, "n_questions": len(questions),
                     "answerer": atlas.answerer.name, "encoder": atlas.encoder.name,
                     "label_source": sorted({q["label_source"] for q in questions}),
                     "anls_note": "Local ANLS; not comparable to official MP-DocVQA."}
    if "retrieval" in tracks:
        metrics["retrieval"] = {}
        for split in ("all", "dev", "heldout"):
            subset = questions if split == "all" else [q for q in questions if q["split"] == split]
            metrics["retrieval"][split] = {m: retrieval_metrics(atlas, subset, m, ks)
                                           for m in ("dense", "lexical", "hybrid")}
    if "answers" in tracks:
        atlas.query(questions[0]["question"], ALL_GROUPS, use_cache=False)       # warm-up, not measured
        rows, summary = answer_track(atlas, questions, cfg)
        metrics["answers"] = summary
        (out_dir / "per_question.jsonl").write_text("\n".join(json.dumps(r) for r in rows) + "\n")
    if "access" in tracks:
        rows, summary = access_track(atlas, questions, restricted_docs)
        metrics["access"] = summary
        (out_dir / "access_per_question.jsonl").write_text("\n".join(json.dumps(r) for r in rows) + "\n")
    (out_dir / "metrics.json").write_text(json.dumps(metrics, indent=2))
    (out_dir / "config_snapshot.json").write_text(json.dumps(cfg.to_dict(), indent=2))
    manifest = Path(cfg.corpus_dir) / "manifest.json"
    (out_dir / "env.json").write_text(json.dumps({**_env(), "corpus_manifest_sha256":
                                                   hashlib.sha256(manifest.read_bytes()).hexdigest() if manifest.exists() else None},
                                                  indent=2))
    return metrics


def _fmt(v) -> str:
    return "n/a" if v is None else (f"{v:.3f}" if isinstance(v, float) else str(v))


def render_report(run_dir: Path) -> str:
    run_dir = Path(run_dir)
    m = json.loads((run_dir / "metrics.json").read_text())
    lines = ["# Atlas slice evaluation", "",
             f"- Created: {m['created']}  ·  corpus `{m['corpus_version'][:12]}`  ·  config `{m['config_fingerprint'][:12]}`",
             f"- Answerer: `{m['answerer']}`  ·  encoder: `{m['encoder']}`  ·  labels: {', '.join(m['label_source'])}",
             f"- Questions: {m['n_questions']}", f"- {m['anls_note']}", ""]
    if "retrieval" in m:
        lines += ["## Retrieval ablation (answerable questions)", ""]
        for split, modes in m["retrieval"].items():
            lines += [f"### Split: {split}", "", "| Mode | n | MRR | " + " | ".join(f"Page R@{k}" for k in modes["hybrid"]["page_recall"]) + " | " +
                      " | ".join(f"Doc R@{k}" for k in modes["hybrid"]["doc_recall"]) + " |",
                      "|---|---|---|" + "---|" * (2 * len(modes["hybrid"]["page_recall"]))]
            for mode, r in modes.items():
                lines.append(f"| {mode} | {r['n']} | {_fmt(r['mrr'])} | " + " | ".join(_fmt(v) for v in r["page_recall"].values()) +
                             " | " + " | ".join(_fmt(v) for v in r["doc_recall"].values()) + " |")
            lines.append("")
    if "answers" in m:
        lines += ["## Answering (hybrid, uncached, warm)", "",
                  "| Slice | n | ANLS | EM | Cite page | Region hit | Unnecessary refusal | Unsupported answer | p50 ms | p95 ms |",
                  "|---|---|---|---|---|---|---|---|---|---|"]
        for name, b in m["answers"].items():
            lines.append(f"| {name} | {b['n']} | {_fmt(b['anls'])} | {_fmt(b['exact_match'])} | {_fmt(b['citation_page_accuracy'])} | "
                         f"{_fmt(b['region_hit_rate'])} | {_fmt(b['unnecessary_refusal_rate'])} | {_fmt(b['unsupported_answer_rate'])} | "
                         f"{b['latency_ms_p50']} | {b['latency_ms_p95']} |")
        lines.append("")
        rows = [json.loads(l) for l in (run_dir / "per_question.jsonl").read_text().splitlines() if l]
        failures = [r for r in rows if (r["kind"] == "answerable" and (r["anls"] < 1 or not r.get("region_hit")))
                    or (r["kind"] != "answerable" and r["unsupported_answer"])]
        lines += [f"### Failures and misses ({len(failures)})", ""]
        for r in failures:
            lines.append(f"- `{r['qid']}` ({r['kind']}, {r['split']}): “{r['question']}” → {r['prediction']!r} "
                         f"(gold {r['gold_answers']}, abstained={r['abstained']}, reason={r['abstain_reason']})")
        lines.append("")
    if "access" in m:
        a = m["access"]
        lines += ["## Access control (caller sees `demo` only)", "",
                  f"- Queries: {a['n_queries']}; restricted-document questions: {a['restricted_questions']}",
                  f"- Restricted questions abstained: {a['restricted_abstained']}; answered: {a['restricted_answered']}",
                  f"- **Access leakage count: {a['access_leakage_count']}**", ""]
    lines += ["## Caveats", "",
              "- Synthetic, generator-labelled corpus; every question is `text_sufficient`, so the slice cannot show a visual-retrieval gain.",
              "- The hashing encoder is a lexical-semantic stand-in, not a learned embedding; dense and lexical results are therefore correlated.",
              "- Region hit compares the cited OCR line to a generator bounding box; highlighted regions are retrieved regions, not verified support.",
              "- Thresholds were tuned on the dev split only; the heldout split is reported without tuning.", ""]
    return "\n".join(lines)
