"""A/B/C comparison on a corpus that contains pixel-only questions (python -m atlas matrix).

A  text retrieval + text reader (extractive)
B  text retrieval + text reader + pixel reader (stand-in for a vision-language model)
C  B + a visual retrieval branch fused by RRF (needs a real image-text encoder; skipped when unavailable)

Visual-only retrieval (mode "visual") is also reported for C. All rows report text_sufficient and visual_required
questions separately, so a gain on pixel-only questions is not hidden by (or paid for with) the text questions.
"""
from __future__ import annotations

import copy
import json
import time
from pathlib import Path

from .config import Config
from .evaluate import aggregate_retrieval, load_questions, retrieval_rows, run_eval
from .service import Atlas
from .visual import VisualEncoder, make_visual_encoder


def _cfg(base: Config, out: Path, name: str, backend: str, visual: str = "none", weight_visual: float = 0.0) -> Config:
    cfg = copy.deepcopy(base)
    cfg.answer.backend = backend
    cfg.ingest.visual_encoder = visual
    cfg.retrieval.weight_visual = weight_visual
    cfg.paths.state_dir = str(Path(base.paths.state_dir).parent / ("state_visual" if visual != "none" else "state_text"))
    cfg.paths.artifacts_dir = str(out / name)
    return cfg


def _row(m: dict, split: str = "heldout") -> dict:
    a = m["answers"]
    vis, txt = a.get("dependency:visual_required"), a.get("dependency:text_sufficient")
    pick = lambda b, k: None if b is None else b[k]
    return {"visual_required_anls": pick(vis, "anls"), "visual_required_citation_page": pick(vis, "citation_page_accuracy"),
            "visual_required_region_hit": pick(vis, "region_hit_rate"), "visual_required_n": pick(vis, "n_answerable"),
            "text_sufficient_anls": pick(txt, "anls"), "text_sufficient_n": pick(txt, "n_answerable"),
            "overall_anls": a["overall"]["anls"], "unsupported_answer_rate": a["overall"]["unsupported_answer_rate"],
            "leaks": m["access"]["access_leakage_count"], "trace_leaks": m["access"]["trace_leakage_count"],
            "hybrid_page_r1": m["retrieval"]["all"]["hybrid"]["page_recall"]["1"],
            "hybrid_mrr": m["retrieval"]["all"]["hybrid"]["mrr"]}


def run_matrix(base: Config, out_dir: Path, visual_encoder: VisualEncoder | None = None, try_real: bool = True) -> dict:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    variants: dict[str, dict] = {}
    for name, backend, note in (("A", "extractive", "text retrieval + text reader"),
                                ("B", "extractive+pixel", "A + pixel reader on the retrieved page")):
        cfg = _cfg(base, out, name, backend)
        Atlas(cfg).ingest_corpus()                      # idempotent: B reuses the index A built
        variants[name] = {"note": note, **_row(run_eval(cfg, out / name, ("retrieval", "answers", "access")))}
    c_note = "B + visual retrieval branch (RRF weight 1.0) + visual-only mode"
    cfg_c = _cfg(base, out, "C", "extractive+pixel", "siglip", 1.0)
    enc, skip = visual_encoder, None
    if enc is None and try_real:
        try:
            enc = make_visual_encoder("siglip", base.ingest.visual_model)
        except Exception as exc:  # noqa: BLE001 - missing torch/transformers or no network for the model download
            skip = f"{type(exc).__name__}: {str(exc)[:200]}"
    elif enc is None:
        skip = "not requested"
    if enc is None:
        variants["C"] = {"note": c_note, "skipped": skip}
    else:
        atlas = Atlas(cfg_c, visual_encoder=enc)
        atlas.ingest_corpus()
        questions = load_questions(cfg_c.corpus_dir)
        metrics = run_eval(cfg_c, out / "C", ("retrieval", "answers", "access"), visual_encoder=enc)
        vis_q = [q for q in questions if q.get("visual_dependency") == "visual_required"]
        vonly = aggregate_retrieval(retrieval_rows(atlas, vis_q, "visual"), cfg_c.eval.k_values)
        vhyb = aggregate_retrieval(retrieval_rows(atlas, vis_q, "hybrid"), cfg_c.eval.k_values)
        sweep = visual_weight_sweep(atlas, questions, cfg_c.eval.k_values)
        variants["C"] = {"note": c_note, "visual_weight_sweep": sweep, **_row(metrics), "visual_questions_visual_only_page_r1": vonly["page_recall"]["1"],
                         "visual_questions_hybrid_page_r1": vhyb["page_recall"]["1"], "visual_encoder": enc.name}
    payload = {"created": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "corpus": str(base.corpus_dir),
               "visual_fraction": base.corpus.visual_fraction, "variants": variants}
    (out / "matrix.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")
    (out / "matrix.md").write_text(render_matrix(payload), encoding="utf-8")
    return payload


SWEEP_WEIGHTS = (0.0, 0.05, 0.1, 0.25, 0.5, 1.0)


def visual_weight_sweep(atlas: Atlas, questions: list[dict], ks: list[int]) -> list[dict]:
    """Hybrid page retrieval as the visual branch's RRF weight rises (text weights stay 1.0). Query embeddings are
    computed once per question. Choose a weight on dev; heldout shows whether it generalizes."""
    enc, cache = atlas.visual_encoder, {}
    real = enc.encode_query
    enc.encode_query = lambda text: cache.setdefault(text, real(text))
    keep = atlas.cfg.retrieval.weight_visual
    out = []
    try:
        for w in SWEEP_WEIGHTS:
            atlas.cfg.retrieval.weight_visual = w
            row = {"weight_visual": w}
            for split in ("dev", "heldout"):
                qs = [q for q in questions if q["split"] == split]
                agg = aggregate_retrieval(retrieval_rows(atlas, qs, "hybrid"), ks)
                row[split] = {"page_r1": agg["page_recall"]["1"], "mrr": agg["mrr"]}
            out.append(row)
    finally:
        atlas.cfg.retrieval.weight_visual = keep
        enc.encode_query = real
    return out


def render_matrix(p: dict) -> str:
    f = lambda v: "n/a" if v is None else (f"{v:.3f}" if isinstance(v, float) else str(v))
    lines = ["# A/B/C matrix", "",
             f"Corpus `{p['corpus']}` (visual_fraction {p['visual_fraction']}); all splits pooled. The pixel reader is a "
             "narrow stand-in for a vision-language model, so rows B and C show what the pipeline does with a working "
             "image reader, not what a real VLM would score.", "",
             "| variant | pixel-only ANLS | pixel-only region hit | text ANLS | unsupported answers | hybrid page R@1 | leaks |",
             "|---|---|---|---|---|---|---|"]
    for name, v in p["variants"].items():
        if "skipped" in v:
            lines.append(f"| {name} | skipped | | | | | |")
            continue
        lines.append(f"| {name} | {f(v['visual_required_anls'])} (n={f(v['visual_required_n'])}) | "
                     f"{f(v['visual_required_region_hit'])} | {f(v['text_sufficient_anls'])} | "
                     f"{f(v['unsupported_answer_rate'])} | {f(v['hybrid_page_r1'])} | {v['leaks']} |")
    lines += [""] + [f"- **{n}**: {v['note']}" + (f" (skipped: {v['skipped']})" if "skipped" in v else "")
                     for n, v in p["variants"].items()]
    c = p["variants"].get("C", {})
    if "visual_questions_visual_only_page_r1" in c:
        lines += ["", f"Visual retrieval on the pixel-only questions: visual-only page R@1 "
                      f"{f(c['visual_questions_visual_only_page_r1'])}, fused page R@1 {f(c['visual_questions_hybrid_page_r1'])} "
                      f"(encoder `{c['visual_encoder']}`)."]
    sweep = c.get("visual_weight_sweep")
    if sweep:
        lines += ["", "## Visual branch weight (hybrid retrieval, all question types)", "",
                  "| visual weight | dev page R@1 | dev MRR | held page R@1 | held MRR |", "|---|---|---|---|---|"]
        lines += [f"| {r['weight_visual']} | {f(r['dev']['page_r1'])} | {f(r['dev']['mrr'])} | "
                  f"{f(r['heldout']['page_r1'])} | {f(r['heldout']['mrr'])} |" for r in sweep]
    return "\n".join(lines) + "\n"