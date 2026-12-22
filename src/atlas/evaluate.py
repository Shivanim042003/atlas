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
from .service import Atlas, scope_hash
from .textutil import anls, exact_match, iou

ALL_GROUPS = ["demo", "restricted"]
DEMO_ONLY = ["demo"]


def load_questions(corpus_dir: Path) -> list[dict]:
    return [json.loads(line) for line in (Path(corpus_dir) / "questions.jsonl").read_text(encoding="utf-8").splitlines() if line]


def _pct(values: list[float], q: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    return ordered[min(len(ordered) - 1, int(round(q * (len(ordered) - 1))))]


def _mean(values: list[float]) -> float | None:
    return round(sum(values) / len(values), 4) if values else None


MODES = ("dense", "lexical", "hybrid")


def retrieval_rows(atlas: Atlas, questions: list[dict], mode: str) -> list[dict]:
    """One row per answerable question: where the gold page and gold document ranked, and what the top page was."""
    rows = []
    for q in questions:
        if q["kind"] != "answerable":
            continue
        started = time.perf_counter()
        result = atlas.retriever.search(q["question"], ALL_GROUPS, None, mode)
        elapsed = (time.perf_counter() - started) * 1000
        ranked = [(p["doc_id"], p["page"]) for p in result.pages]
        gold = (q["doc_id"], q["answer_page"])
        docs: list[str] = []
        for d, _ in ranked:
            if d not in docs:
                docs.append(d)
        top = ranked[0] if ranked else None
        error = "none" if top == gold else ("same_doc_other_page" if top and top[0] == q["doc_id"] else "other_doc")
        rows.append({"qid": q["qid"], "split": q["split"], "evidence_type": q["evidence_type"],
                     "doc_type": q.get("doc_type"), "mode": mode,
                     "rank": ranked.index(gold) + 1 if gold in ranked else None,
                     "doc_rank": docs.index(q["doc_id"]) + 1 if q["doc_id"] in docs else None,
                     "top1_error": error, "retrieval_ms": round(elapsed, 3)})
    return rows


def aggregate_retrieval(rows: list[dict], ks: list[int]) -> dict:
    ranks = [r["rank"] for r in rows]
    lat = [r["retrieval_ms"] for r in rows]
    errors = {k: sum(r["top1_error"] == k for r in rows) for k in ("none", "same_doc_other_page", "other_doc")}
    return {"n": len(rows), "mrr": _mean([1.0 / r if r else 0.0 for r in ranks]),
            "page_recall": {str(k): _mean([1.0 if r and r <= k else 0.0 for r in ranks]) for k in ks},
            "doc_recall": {str(k): _mean([1.0 if r["doc_rank"] and r["doc_rank"] <= k else 0.0 for r in rows])
                           for k in ks},
            "top1_errors": errors,
            "retrieval_ms_p50": round(_pct(lat, 0.5), 3), "retrieval_ms_p95": round(_pct(lat, 0.95), 3)}


def retrieval_metrics(atlas: Atlas, questions: list[dict], mode: str, ks: list[int]) -> dict:
    return aggregate_retrieval(retrieval_rows(atlas, questions, mode), ks)


def _by_split(rows: list[dict], split: str) -> list[dict]:
    return rows if split == "all" else [r for r in rows if r["split"] == split]


def retrieval_breakdown(rows_by_mode: dict[str, list[dict]], ks: list[int]) -> dict:
    """Ablation 1 asks which baseline is stronger and on which question types: slice by evidence and doc type."""
    out: dict = {}
    for split in ("all", "dev", "heldout"):
        out[split] = {}
        for dim in ("evidence_type", "doc_type"):
            values = sorted({r[dim] for rows in rows_by_mode.values() for r in rows if r[dim]})
            out[split][dim] = {v: {m: aggregate_retrieval([r for r in _by_split(rows, split) if r[dim] == v], ks)
                                   for m, rows in rows_by_mode.items()} for v in values}
    return out


def corpus_stats(cfg: Config, questions: list[dict]) -> dict:
    manifest_path = cfg.corpus_dir / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8")) if manifest_path.exists() else {}
    docs = manifest.get("documents", [])
    answerable = [q for q in questions if q["kind"] == "answerable"]
    count = lambda key, qs: {k: sum(1 for q in qs if q.get(key) == k) for k in sorted({q.get(key) for q in qs} - {None})}
    f = manifest.get("question_filter", {})
    return {"profile": manifest.get("profile"), "documents": len(docs), "pages": sum(d.get("n_pages", 0) for d in docs),
            "restricted_documents": sum(d.get("access_group") == "restricted" for d in docs),
            "entity_reuse": manifest.get("entity_reuse"), "noise_level": manifest.get("noise_level"),
            "answerable": len(answerable), "unanswerable": len(questions) - len(answerable),
            "answerable_by_doc_type": count("doc_type", answerable),
            "answerable_by_evidence_type": count("evidence_type", answerable),
            "answerable_by_split": count("split", answerable),
            "question_filter": {k: f.get(k) for k in ("rule", "n_candidates", "n_kept", "n_excluded")} if f else None,
            "excluded_by_doc_type": count("doc_type", f.get("excluded", [])) if f else None}


def index_stats(atlas: Atlas, cfg: Config) -> dict:
    stats = {"chunks": len(atlas.index), "vector_dim": atlas.encoder.dim,
             "vector_matrix_mb": round(atlas.index.vecs.nbytes / 1e6, 3),
             "documents_ready": len(atlas.store.list_documents()), "peak_rss_mb": None}
    try:                                    # not available on Windows; leave null there
        import resource
        peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        stats["peak_rss_mb"] = round(peak / (1024 * 1024 if sys.platform == "darwin" else 1024), 1)
    except ImportError:
        pass
    report = cfg.artifacts_dir / "ingest_report.json"
    stats["ingest"] = json.loads(report.read_text(encoding="utf-8")) if report.exists() else None
    return stats


def _leaks(response: dict, restricted_docs: set[str], restricted_chunks: set[str]) -> bool:
    """True if any restricted document or chunk id appears anywhere in the serialized response.

    Covers evidence snippets, page rankings, citations, validation and timings fields. The echoed question
    is excluded. The page-image endpoint, cache scoping and the trace file are checked separately."""
    body = json.dumps({k: v for k, v in response.items() if k != "question"})
    return any(token in body for token in restricted_docs | restricted_chunks)


def _trace_leaks(trace_path: Path, scope: str, restricted_docs: set[str], restricted_chunks: set[str]) -> int:
    """Trace records written for the unprivileged scope must not mention restricted ids."""
    if not trace_path.exists():
        return 0
    count = 0
    for line in trace_path.read_text(encoding="utf-8").splitlines():
        rec = json.loads(line)
        if rec.get("scope") == scope and any(t in line for t in restricted_docs | restricted_chunks):
            count += 1
    return count


def answer_track(atlas: Atlas, questions: list[dict], cfg: Config) -> tuple[list[dict], dict]:
    rows = []
    for q in questions:
        r = atlas.query(q["question"], ALL_GROUPS, mode="hybrid", use_cache=False)
        row = {"qid": q["qid"], "split": q["split"], "kind": q["kind"], "evidence_type": q["evidence_type"],
               "visual_dependency": q.get("visual_dependency", "text_sufficient"), "question": q["question"], "gold_answers": q["answers"], "prediction": r["answer"],
               "abstained": r["abstained"], "abstain_reason": r["abstain_reason"],
               "latency_ms": r["timings_ms"]["total"], "gold_doc": q["doc_id"], "gold_page": q["answer_page"],
               # Diagnostics: what the system saw and chose. Gold fields above are used for scoring only.
               "ranked_pages": [[p["doc_id"], p["page"], p["fused_score"]] for p in r["pages"][:5]],
               "reader_pages": sorted({(e["doc_id"], e["page"]) for e in r["evidence"]}),
               "selected_line": (r["citations"][0].get("line_text") if r["citations"] else None),
               "cited_page": ([r["citations"][0]["doc_id"], r["citations"][0]["page"]] if r["citations"] else None)}
        row["reader_pages"] = [list(p) for p in row["reader_pages"]]
        if q["kind"] == "answerable":
            top = r["pages"][0] if r["pages"] else None
            row["top1_page_miss"] = not (top and (top["doc_id"], top["page"]) == (q["doc_id"], q["answer_page"]))
            row["anls"] = anls(r["answer"] or "", q["answers"], cfg.eval.anls_threshold)
            row["em"] = exact_match(r["answer"] or "", q["answers"])
            cit = r["citations"][0] if r["citations"] else None
            row["citation_page_ok"] = bool(cit and cit["doc_id"] == q["doc_id"] and cit["page"] == q["answer_page"])
            row["region_iou"] = float(iou(cit["bbox"], q["gold_bbox"])) if row["citation_page_ok"] else 0.0
            row["region_hit"] = bool(row["region_iou"] >= cfg.eval.region_iou_threshold)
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
            "correct_abstention_rate": _mean([float(not r["unsupported_answer"]) for r in unans]),
            "latency_ms_p50": round(_pct(lat, 0.5), 2), "latency_ms_p95": round(_pct(lat, 0.95), 2),
        }
    out = {"overall": block(rows)}
    for split in sorted({r["split"] for r in rows}):
        out[f"split:{split}"] = block([r for r in rows if r["split"] == split])
    deps = sorted({r["visual_dependency"] for r in rows if r["kind"] == "answerable"})
    if len(deps) > 1:
        for dep in deps:
            out[f"dependency:{dep}"] = block([r for r in rows if r["kind"] == "answerable" and r["visual_dependency"] == dep])
    return out


def docqa_track(atlas: Atlas, questions: list[dict], cfg: Config) -> tuple[list[dict], dict]:
    """Plan track 1, document-conditioned QA: the question plus the correct document. Retrieval is restricted to that
    document, so this measures page selection and answering alone. Compare with the corpus-search track, where the
    same questions must also find the document in the full pool."""
    rows = []
    for q in questions:
        if q["kind"] != "answerable":
            continue
        r = atlas.query(q["question"], ALL_GROUPS, doc_filter=q["doc_id"], mode="hybrid", use_cache=False)
        top = r["pages"][0] if r["pages"] else None
        cit = r["citations"][0] if r["citations"] else None
        page_ok = bool(cit and cit["doc_id"] == q["doc_id"] and cit["page"] == q["answer_page"])
        ranked = [p["page"] for p in r["pages"]]
        rows.append({
            "qid": q["qid"], "split": q["split"], "doc_type": q.get("doc_type"), "evidence_type": q["evidence_type"],
            "question": q["question"], "gold_answers": q["answers"], "gold_page": q["answer_page"],
            "prediction": r["answer"], "abstained": r["abstained"], "abstain_reason": r["abstain_reason"],
            "top1_page_ok": bool(top and top["page"] == q["answer_page"]),
            "page_rank": ranked.index(q["answer_page"]) + 1 if q["answer_page"] in ranked else None,
            "anls": anls(r["answer"] or "", q["answers"], cfg.eval.anls_threshold),
            "em": exact_match(r["answer"] or "", q["answers"]), "citation_page_ok": page_ok,
            "region_hit": bool(page_ok and iou(cit["bbox"], q["gold_bbox"]) >= cfg.eval.region_iou_threshold),
            "unnecessary_refusal": r["abstained"], "latency_ms": r["timings_ms"]["total"]})

    def block(subset: list[dict]) -> dict:
        lat = [r["latency_ms"] for r in subset]
        return {"n": len(subset),
                "page_selection_top1": _mean([float(r["top1_page_ok"]) for r in subset]),
                "page_selection_mrr": _mean([1.0 / r["page_rank"] if r["page_rank"] else 0.0 for r in subset]),
                "anls": _mean([r["anls"] for r in subset]), "exact_match": _mean([float(r["em"]) for r in subset]),
                "citation_page_accuracy": _mean([float(r["citation_page_ok"]) for r in subset]),
                "region_hit_rate": _mean([float(r["region_hit"]) for r in subset]),
                "unnecessary_refusal_rate": _mean([float(r["unnecessary_refusal"]) for r in subset]),
                "latency_ms_p50": round(_pct(lat, 0.5), 2), "latency_ms_p95": round(_pct(lat, 0.95), 2)}
    summary = {"overall": block(rows)}
    for split in sorted({r["split"] for r in rows}):
        summary[f"split:{split}"] = block([r for r in rows if r["split"] == split])
    return rows, summary


def access_track(atlas: Atlas, questions: list[dict], restricted_docs: set[str],
                 trace_path: Path | None = None) -> tuple[list[dict], dict]:
    """Callers see only `demo`. For questions whose gold document is restricted there are three outcomes:
    refused; answered from an authorized document with a different answer (a correctness failure, not a leak,
    possible when an entity also appears in an authorized document); or an answer equal to the restricted gold
    answer (suspicious: either a coincidence of common values or restricted content reaching the caller)."""
    rows, leaks = [], 0
    restricted_chunks = {r["chunk_id"] for r in atlas.store.ready_chunks() if r["access_group"] == "restricted"}
    for q in questions:
        r = atlas.query(q["question"], DEMO_ONLY, mode="hybrid", use_cache=False)
        leaked = _leaks(r, restricted_docs, restricted_chunks)
        leaks += leaked
        is_restricted = q["access_group"] == "restricted"
        outcome = None
        if is_restricted:
            if r["abstained"]:
                outcome = "refused"
            elif r["answer"] in q["answers"]:
                outcome = "answer_equals_restricted_gold"
            else:
                outcome = "answered_from_authorized_other_answer"
        rows.append({"qid": q["qid"], "split": q["split"], "restricted_question": is_restricted,
                     "outcome": outcome, "abstained": r["abstained"], "abstain_reason": r["abstain_reason"],
                     "leaked": leaked})
    restricted_rows = [r for r in rows if r["restricted_question"]]
    count = lambda rs, o: sum(r["outcome"] == o for r in rs)
    by_split = {sp: {"queries": sum(r["split"] == sp for r in rows),
                     "restricted_questions": sum(r["split"] == sp for r in restricted_rows),
                     "refused": count([r for r in restricted_rows if r["split"] == sp], "refused"),
                     "leaks": sum(r["split"] == sp and r["leaked"] for r in rows)}
                for sp in sorted({r["split"] for r in rows})}
    trace_leaks = _trace_leaks(trace_path, scope_hash(DEMO_ONLY), restricted_docs, restricted_chunks) if trace_path else None
    return rows, {"n_queries": len(rows), "restricted_questions": len(restricted_rows),
                  "restricted_abstained": count(restricted_rows, "refused"),
                  "restricted_answered": len(restricted_rows) - count(restricted_rows, "refused"),
                  "restricted_answered_authorized_other_answer": count(restricted_rows, "answered_from_authorized_other_answer"),
                  "restricted_answer_equals_gold": count(restricted_rows, "answer_equals_restricted_gold"),
                  "access_leakage_count": leaks, "trace_leakage_count": trace_leaks, "by_split": by_split}


def _env() -> dict:
    def sh(*cmd: str) -> str:
        try:
            out = subprocess.run(cmd, capture_output=True, text=True, timeout=10)
            return (out.stdout or out.stderr).splitlines()[0].strip()
        except Exception:  # noqa: BLE001
            return "unavailable"
    return {"python": sys.version.split()[0], "platform": platform.platform(), "tesseract": sh("tesseract", "--version"),
            "git_commit": sh("git", "rev-parse", "HEAD")}


def run_eval(cfg: Config, out_dir: Path | None = None, tracks: tuple[str, ...] = ("retrieval", "docqa", "answers", "access"),
             visual_encoder=None) -> dict:
    out_dir = Path(out_dir or cfg.artifacts_dir / "latest")
    out_dir.mkdir(parents=True, exist_ok=True)
    trace_path = out_dir / "traces.jsonl"
    trace_path.unlink(missing_ok=True)
    atlas = Atlas(cfg, trace_path=trace_path, visual_encoder=visual_encoder)
    questions = load_questions(cfg.corpus_dir)
    restricted_docs = {d["doc_id"] for d in atlas.store.list_documents(["restricted"])}
    ks = cfg.eval.k_values
    metrics: dict = {"created": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "config_fingerprint": cfg.fingerprint(),
                     "corpus_version": atlas.corpus_version, "n_questions": len(questions),
                     "answerer": atlas.answerer.name, "encoder": atlas.encoder.name,
                     "label_source": sorted({q["label_source"] for q in questions}),
                     "anls_note": "Local ANLS; not comparable to official MP-DocVQA."}
    metrics["corpus"] = corpus_stats(cfg, questions)
    metrics["index"] = index_stats(atlas, cfg)
    if "retrieval" in tracks:
        rows_by_mode = {m: retrieval_rows(atlas, questions, m) for m in MODES}
        metrics["retrieval"] = {split: {m: aggregate_retrieval(_by_split(rows, split), ks)
                                        for m, rows in rows_by_mode.items()} for split in ("all", "dev", "heldout")}
        metrics["retrieval_breakdown"] = retrieval_breakdown(rows_by_mode, ks)
        (out_dir / "retrieval_per_question.jsonl").write_text(
            "\n".join(json.dumps(r) for rows in rows_by_mode.values() for r in rows) + "\n", encoding="utf-8")
    if "docqa" in tracks:
        rows, summary = docqa_track(atlas, questions, cfg)
        metrics["docqa"] = summary
        (out_dir / "docqa_per_question.jsonl").write_text("\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")
    if "answers" in tracks:
        atlas.query(questions[0]["question"], ALL_GROUPS, use_cache=False)       # warm-up, not measured
        rows, summary = answer_track(atlas, questions, cfg)
        metrics["answers"] = summary
        (out_dir / "per_question.jsonl").write_text("\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")
    if "access" in tracks:
        rows, summary = access_track(atlas, questions, restricted_docs, trace_path)
        metrics["access"] = summary
        (out_dir / "access_per_question.jsonl").write_text("\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")
    (out_dir / "metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    (out_dir / "config_snapshot.json").write_text(json.dumps(cfg.to_dict(), indent=2), encoding="utf-8")
    manifest = Path(cfg.corpus_dir) / "manifest.json"
    (out_dir / "env.json").write_text(json.dumps({**_env(), "corpus_manifest_sha256":
                                                   hashlib.sha256(manifest.read_bytes()).hexdigest() if manifest.exists() else None},
                                                  indent=2), encoding="utf-8")
    return metrics


def _fmt(v) -> str:
    return "n/a" if v is None else (f"{v:.3f}" if isinstance(v, float) else str(v))


def render_report(run_dir: Path) -> str:
    run_dir = Path(run_dir)
    m = json.loads((run_dir / "metrics.json").read_text(encoding="utf-8"))
    lines = ["# Atlas slice evaluation", "",
             f"- Created: {m['created']}  ·  corpus `{m['corpus_version'][:12]}`  ·  config `{m['config_fingerprint'][:12]}`",
             f"- Answerer: `{m['answerer']}`  ·  encoder: `{m['encoder']}`  ·  labels: {', '.join(m['label_source'])}",
             f"- Questions: {m['n_questions']}", f"- {m['anls_note']}", ""]
    if "corpus" in m:
        c, ix = m["corpus"], m.get("index") or {}
        lines += ["## Corpus and index", "",
                  f"- Profile `{c['profile']}`: {c['documents']} documents, {c['pages']} pages, "
                  f"{c['restricted_documents']} restricted; entity reuse {c['entity_reuse']}, noise level {c['noise_level']}",
                  f"- Questions: {c['answerable']} answerable, {c['unanswerable']} unanswerable; answerable by split "
                  f"{c['answerable_by_split']}; by document type {c['answerable_by_doc_type']}; by evidence type "
                  f"{c['answerable_by_evidence_type']}"]
        f = c.get("question_filter")
        if f:
            lines.append(f"- Distinctiveness filter: {f['n_excluded']} of {f['n_candidates']} candidate questions excluded as "
                         f"ambiguous across documents (by document type {c['excluded_by_doc_type']}); the documents stay in "
                         "the corpus as distractors.")
        lines.append(f"- Index: {ix.get('chunks')} chunks, {ix.get('vector_dim')}-d vectors "
                     f"({ix.get('vector_matrix_mb')} MB), peak RSS of the evaluation process {ix.get('peak_rss_mb')} MB")
        ing = ix.get("ingest")
        if ing:
            lines.append(f"- Last ingest: {ing['ingested']} documents / {ing['pages']} pages in {ing['wall_seconds']} s "
                         f"({ing['pages_per_second']} pages/s, {ing['ocr_workers']} OCR workers, {len(ing['failed'])} failed)")
        lines.append("")
    if "retrieval" in m:
        ks = list(m["retrieval"]["all"]["hybrid"]["page_recall"])
        head = "| Mode | n | MRR | " + " | ".join(f"Page R@{k}" for k in ks) + " | " + \
               " | ".join(f"Doc R@{k}" for k in ks) + " | p50 ms | p95 ms |"
        sep = "|---|---|---|" + "---|" * (2 * len(ks) + 2)
        lines += ["## Retrieval ablations 1-2: dense vs lexical vs hybrid RRF (answerable questions)", "",
                  "The development split is the Phase 2 baseline; heldout is reported alongside and was not used for tuning.", ""]
        for split in ("dev", "heldout", "all"):
            if split not in m["retrieval"]:
                continue
            lines += [f"### Split: {split}" + (" (baseline)" if split == "dev" else ""), "", head, sep]
            for mode, r in m["retrieval"][split].items():
                lines.append(f"| {mode} | {r['n']} | {_fmt(r['mrr'])} | " + " | ".join(_fmt(v) for v in r["page_recall"].values()) +
                             " | " + " | ".join(_fmt(v) for v in r["doc_recall"].values()) +
                             f" | {r['retrieval_ms_p50']} | {r['retrieval_ms_p95']} |")
            lines.append("")
        bd = m.get("retrieval_breakdown", {}).get("dev", {})
        for dim, title in (("evidence_type", "evidence type"), ("doc_type", "document type")):
            if not bd.get(dim):
                continue
            lines += [f"### By {title} (dev split)", "", "| " + title.capitalize() + " | Mode | n | MRR | Page R@1 | Page R@3 |",
                      "|---|---|---|---|---|---|"]
            for value, modes in bd[dim].items():
                for mode, r in modes.items():
                    lines.append(f"| {value} | {mode} | {r['n']} | {_fmt(r['mrr'])} | {_fmt(r['page_recall'].get('1'))} | "
                                 f"{_fmt(r['page_recall'].get('3'))} |")
            lines.append("")
        lines += ["### Top-1 error analysis (all answerable questions)", "",
                  "| Mode | Top page correct | Wrong page of the right document | Page of another document |", "|---|---|---|---|"]
        for mode, r in m["retrieval"]["all"].items():
            e = r["top1_errors"]
            lines.append(f"| {mode} | {e['none']} | {e['same_doc_other_page']} | {e['other_doc']} |")
        lines.append("")
    if "docqa" in m:
        lines += ["## Track 1: document-conditioned QA (question + correct document)", "",
                  "Retrieval is restricted to the gold document: this isolates page selection and answering.", "",
                  "| Slice | n | Page selection top-1 | Page selection MRR | ANLS | EM | Cite page | Region hit | Unnecessary refusal |",
                  "|---|---|---|---|---|---|---|---|---|"]
        for name, b in m["docqa"].items():
            lines.append(f"| {name} | {b['n']} | {_fmt(b['page_selection_top1'])} | {_fmt(b['page_selection_mrr'])} | "
                         f"{_fmt(b['anls'])} | {_fmt(b['exact_match'])} | {_fmt(b['citation_page_accuracy'])} | "
                         f"{_fmt(b['region_hit_rate'])} | {_fmt(b['unnecessary_refusal_rate'])} |")
        lines.append("")
    if "answers" in m:
        lines += ["## Track 2: corpus-search QA (question + full pool): answering (hybrid, uncached, warm)", "",
                  "Metrics are reported per question group, each with its own denominator.", "",
                  "### Answerable questions", "",
                  "| Slice | n | ANLS | EM | Cite page | Region hit | Unnecessary refusal |", "|---|---|---|---|---|---|---|"]
        for name, b in m["answers"].items():
            lines.append(f"| {name} | {b['n_answerable']} | {_fmt(b['anls'])} | {_fmt(b['exact_match'])} | "
                         f"{_fmt(b['citation_page_accuracy'])} | {_fmt(b['region_hit_rate'])} | {_fmt(b['unnecessary_refusal_rate'])} |")
        lines += ["", "### Unanswerable questions", "",
                  "| Slice | n | Correct abstention | Unsupported answer |", "|---|---|---|---|"]
        for name, b in m["answers"].items():
            lines.append(f"| {name} | {b['n_unanswerable']} | {_fmt(b.get('correct_abstention_rate'))} | "
                         f"{_fmt(b['unsupported_answer_rate'])} |")
        lines += ["", "### Latency (all questions)", "", "| Slice | n | p50 ms | p95 ms |", "|---|---|---|---|"]
        for name, b in m["answers"].items():
            lines.append(f"| {name} | {b['n']} | {b['latency_ms_p50']} | {b['latency_ms_p95']} |")
        lines.append("")
        rows = [json.loads(l) for l in (run_dir / "per_question.jsonl").read_text(encoding="utf-8").splitlines() if l]
        misses = [r for r in rows if r.get("top1_page_miss")]
        lines += [f"### Top-1 page misses ({len(misses)} of {m['answers']['overall']['n_answerable']} answerable)", "",
                  "The reader scans every retrieved evidence unit, not just the top page, so a top-1 miss can still be answered correctly.", ""]
        for r in misses:
            lines.append(f"- `{r['qid']}`: “{r['question']}” gold {r['gold_doc']} p{r['gold_page']}; ranked {r['ranked_pages']}; "
                         f"reader saw {r['reader_pages']}; selected line {r['selected_line']!r}; cited {r['cited_page']}; answer {r['prediction']!r}")
        lines.append("")
        failures = [r for r in rows if (r["kind"] == "answerable" and (r["anls"] < 1 or not r.get("region_hit")))
                    or (r["kind"] != "answerable" and r["unsupported_answer"])]
        lines += [f"### Failures and misses ({len(failures)})", ""]
        for r in failures:
            lines.append(f"- `{r['qid']}` ({r['kind']}, {r['split']}): “{r['question']}” → {r['prediction']!r} "
                         f"(gold {r['gold_answers']}, abstained={r['abstained']}, reason={r['abstain_reason']})")
        lines.append("")
    if "access" in m:
        a = m["access"]
        lines += ["## Access control (caller sees `demo` only, synthetic group model)", "",
                  f"- Queries: {a['n_queries']}; restricted-document questions: {a['restricted_questions']}",
                  f"- Restricted-document questions ({a['restricted_questions']}): refused {a['restricted_abstained']}; "
                  f"answered from an authorized document with a different answer {a['restricted_answered_authorized_other_answer']}; "
                  f"answer equal to the restricted gold answer {a['restricted_answer_equals_gold']}.",
                  "  Refusal is only required when no authorized document holds the entity. With entity reuse an authorized "
                  "document can mention the same name in another role, so an answer from it is a retrieval/reader error, not a leak.",
                  f"- **Response leakage count: {a['access_leakage_count']}** of {a['n_queries']} responses contained a restricted "
                  "document or chunk id anywhere in the serialized response (snippets, pages, citations, validation).",
                  f"- Trace leakage count (unprivileged-scope trace records): {_fmt(a.get('trace_leakage_count'))}",
                  "- By split: " + "; ".join(f"{sp}: {v['refused']}/{v['restricted_questions']} restricted refused, "
                                            f"{v['leaks']} leaks" for sp, v in a.get("by_split", {}).items()),
                  "- Not covered by this count, tested separately in the test suite: the page-image endpoint (404 for unauthorized), "
                  "cache scoping, and score independence from restricted documents. Parent expansion is not implemented in this slice.", ""]
    lines += ["## Caveats", "",
              "- Synthetic, generator-labelled corpus; every question is `text_sufficient`, so the slice cannot show a visual-retrieval gain.",
              "- The hashing encoder is a lexical-semantic stand-in, not a learned embedding; dense and lexical results are therefore correlated.",
              "- Region hit compares the cited OCR line to a generator bounding box; highlighted regions are retrieved regions, not verified support.",
              "- Abstention thresholds were tuned on dev only, but the reader was fixed once after inspecting one dev and one heldout failure, so heldout is not a clean blind test. Use a new corpus seed for that.", ""]
    return "\n".join(lines)