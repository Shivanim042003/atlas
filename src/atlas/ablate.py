"""One-command ablation runner (python -m atlas ablate).

Variants differ in exactly the stated knobs; everything else comes from the base config. Tuned choices (RRF weights,
reranker weights) are fitted on the dev split only and every variant is reported on dev and heldout. Paired
comparisons against the baseline count questions whose top-1 page flipped, because differences of a few
questions are not evidence of improvement.
"""
from __future__ import annotations

import copy
import json
import time
from pathlib import Path

import numpy as np

from .config import Config
from .evaluate import ALL_GROUPS, aggregate_retrieval, load_questions, retrieval_rows, run_eval
from .ingest import resolve_workers, summarize_ingest
from .rerank import page_features, train_feature_reranker
from .service import Atlas

RRF_GRID = [{"weight_dense": wd, "rrf_k": k} for wd in (0.25, 0.5, 1.0, 2.0, 4.0) for k in (10, 30, 60)]


def _cfg_for(base: Config, chunking: str, out_dir: Path, **retrieval) -> Config:
    cfg = copy.deepcopy(base)
    cfg.ingest.chunking = chunking.split("+")[0]
    cfg.ingest.layout_context = chunking.endswith("+context")
    cfg.paths.state_dir = str(Path(base.paths.state_dir).parent / f"state_{chunking.replace('+', '_')}")
    cfg.paths.artifacts_dir = str(out_dir)
    for k, v in retrieval.items():
        setattr(cfg.retrieval, k, v)
    return cfg


def _ensure_index(cfg: Config) -> dict:
    atlas = Atlas(cfg)
    started = time.perf_counter()
    results = atlas.ingest_corpus()
    failed = [r for r in results if r["status"] == "failed"]
    if failed:
        raise RuntimeError(f"ingest failed for {len(failed)} documents, e.g. {failed[0]}")
    return summarize_ingest(results, time.perf_counter() - started, resolve_workers(cfg))


def tune_rrf(atlas: Atlas, questions: list[dict], ks: list[int]) -> tuple[dict, list[dict]]:
    """Grid over dense weight and RRF k (lexical weight fixed at 1). Objective: dev hybrid page MRR."""
    dev = [q for q in questions if q["split"] == "dev"]
    keep = {k: getattr(atlas.cfg.retrieval, k) for k in ("weight_dense", "rrf_k")}
    table = []
    for point in RRF_GRID:
        for k, v in point.items():
            setattr(atlas.cfg.retrieval, k, v)
        agg = aggregate_retrieval(retrieval_rows(atlas, dev, "hybrid"), ks)
        table.append({**point, "dev_mrr": agg["mrr"], "dev_page_r1": agg["page_recall"]["1"]})
    for k, v in keep.items():
        setattr(atlas.cfg.retrieval, k, v)
    default = (keep["weight_dense"], keep["rrf_k"])
    best = max(table, key=lambda r: (r["dev_mrr"], r["dev_page_r1"], -abs(r["weight_dense"] - default[0]),
                                     -abs(r["rrf_k"] - default[1])))
    return {"weight_dense": best["weight_dense"], "rrf_k": best["rrf_k"]}, table


def train_reranker(atlas: Atlas, questions: list[dict], out_path: Path) -> dict:
    """Fit the feature reranker on dev answerable questions only, under the atlas's current retrieval settings."""
    atlas.retriever.reranker = None
    top_n = atlas.cfg.retrieval.rerank_top_pages
    page_text, idf = atlas.retriever.page_context(ALL_GROUPS)
    groups, hit = [], 0
    dev = [q for q in questions if q["split"] == "dev" and q["kind"] == "answerable"]
    for q in dev:
        pages = atlas.retriever.search(q["question"], ALL_GROUPS).pages[:top_n]
        if not pages:
            continue
        y = [1.0 if (p["doc_id"], p["page"]) == (q["doc_id"], q["answer_page"]) else 0.0 for p in pages]
        hit += any(y)
        groups.append((page_features(q["question"], pages, page_text, idf), np.asarray(y)))
    model = train_feature_reranker(groups, meta={"trained_on": "dev", "n_questions": len(groups),
                                                 "gold_in_candidates": hit, "top_pages": top_n})
    model.save(out_path)
    return model.meta


def _summ(m: dict) -> dict:
    out = {}
    for split in ("dev", "heldout"):
        h = m["retrieval"][split]["hybrid"]
        a = m["answers"][f"split:{split}"]
        d = m["docqa"][f"split:{split}"]
        out[split] = {"page_mrr": h["mrr"], "page_r1": h["page_recall"]["1"], "doc_r1": h["doc_recall"]["1"],
                      "answers_anls": a["anls"], "answers_citation_page": a["citation_page_accuracy"],
                      "unsupported": a["unsupported_answer_rate"], "docqa_anls": d["anls"]}
    out["leaks"] = m["access"]["access_leakage_count"]
    out["trace_leaks"] = m["access"]["trace_leakage_count"]
    return out


def _top1(run_dir: Path) -> dict[str, bool]:
    rows = [json.loads(l) for l in (run_dir / "retrieval_per_question.jsonl").read_text(encoding="utf-8").splitlines() if l]
    return {r["qid"]: r["rank"] == 1 for r in rows if r["mode"] == "hybrid" and r["split"] == "heldout"}


def run_ablations(base: Config, out_dir: Path) -> dict:
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    questions = load_questions(base.corpus_dir)
    ks = base.eval.k_values
    ingest = {c: _ensure_index(_cfg_for(base, c, out_dir)) for c in ("fixed", "layout", "layout+context")}

    tuned = {}
    for c in ("fixed", "layout", "layout+context"):
        atlas = Atlas(_cfg_for(base, c, out_dir))
        tuned[c], grid = tune_rrf(atlas, questions, ks)
        (out_dir / f"rrf_grid_{c.replace('+', '_')}.json").write_text(json.dumps(grid, indent=2), encoding="utf-8")

    def feature_variant(label: str, chunking: str, **retrieval):
        cfg = _cfg_for(base, chunking, out_dir, **retrieval)
        path = out_dir / "rerankers" / f"{label}.json"
        meta = train_reranker(Atlas(cfg), questions, path)
        return {**retrieval, "reranker": "feature", "reranker_weights": str(path)}, meta

    t_f, t_l = tuned["fixed"], tuned["layout"]
    rr_f, meta_f = feature_variant("reranker", "fixed")
    rr_c, meta_c = feature_variant("combined", "fixed", parent_expansion="page", **t_f)
    variants = [
        ("baseline", "fixed", {}, "hybrid, 60-word fixed windows, no reranker (ablation 1 baseline)"),
        ("layout", "layout", {}, "layout-aware element chunks (ablation 4)"),
        ("parent", "fixed", {"parent_expansion": "page"}, "baseline + bounded parent expansion (ablation 6)"),
        ("layout+context", "layout+context", {}, "layout chunks, each prefixed with the page title line (ablation 4)"),
        ("layout+parent", "layout", {"parent_expansion": "page"}, "layout chunks + parent expansion (ablations 4+6)"),
        ("rrf_tuned", "fixed", t_f, f"RRF weights tuned on dev: {t_f} (ablation 7)"),
        ("reranker", "fixed", rr_f, f"feature reranker trained on dev (ablation 3); {meta_f}"),
        ("combined", "fixed", rr_c, f"fixed chunks + parent + tuned RRF {t_f} + reranker trained under those settings"),
    ]
    results, tops = {}, {}
    for name, chunking, retrieval, note in variants:
        run_dir = out_dir / name.replace("+", "_")
        cfg = _cfg_for(base, chunking, run_dir, **retrieval)
        metrics = run_eval(cfg, run_dir)
        results[name] = {"note": note, "chunking": chunking, "retrieval_overrides": retrieval, **_summ(metrics)}
        tops[name] = _top1(run_dir)
    base_top = tops["baseline"]
    for name, top in tops.items():
        results[name]["heldout_top1_vs_baseline"] = {
            "fixed": sum(top[q] and not base_top[q] for q in top), "broken": sum(base_top[q] and not top[q] for q in top)}
    payload = {"created": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "corpus": str(base.corpus_dir),
               "ocr_source": base.ingest.ocr_source, "encoder": base.ingest.encoder, "ingest": ingest,
               "tuned_rrf": tuned, "variants": results}
    (out_dir / "ablations.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")
    (out_dir / "ablations.md").write_text(render_ablations(payload), encoding="utf-8")
    return payload


def render_ablations(p: dict) -> str:
    f = lambda v: f"{v:.3f}"
    lines = ["# Ablations", "",
             f"Corpus `{p['corpus']}`, OCR `{p['ocr_source']}`, encoder `{p['encoder']}`. Hybrid retrieval throughout. "
             "RRF weights and reranker weights are fitted on the dev split only; heldout is reported, never tuned on. "
             "Answerer is the extractive reader; ANLS is local, not the official MP-DocVQA metric.", "",
             "| variant | dev MRR | dev page R@1 | held MRR | held page R@1 | held doc R@1 | held ANLS (e2e) | held cite-page | "
             "held top-1 fixed/broken vs baseline | leaks |", "|---|---|---|---|---|---|---|---|---|---|"]
    for name, v in p["variants"].items():
        d, h, c = v["dev"], v["heldout"], v["heldout_top1_vs_baseline"]
        lines.append(f"| {name} | {f(d['page_mrr'])} | {f(d['page_r1'])} | {f(h['page_mrr'])} | {f(h['page_r1'])} | "
                     f"{f(h['doc_r1'])} | {f(h['answers_anls'])} | {f(h['answers_citation_page'])} | "
                     f"{c['fixed']}/{c['broken']} | {v['leaks']} |")
    lines += ["", "## Variants", ""] + [f"- **{n}**: {v['note']}" for n, v in p["variants"].items()]
    lines += ["", "Held-out questions per run: see each variant's metrics.json. A change of a few questions at this size "
              "is within noise; use the fixed/broken counts, not the third decimal."]
    return "\n".join(lines) + "\n"