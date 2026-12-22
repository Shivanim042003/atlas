"""Command line: python -m atlas <command>."""
from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

from .config import load_config


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="atlas")
    parser.add_argument("--config", default="configs/slice.toml")
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("gen-corpus")
    sub.add_parser("ingest")
    sub.add_parser("status")
    q = sub.add_parser("query")
    q.add_argument("question")
    q.add_argument("--groups", default="demo")
    q.add_argument("--mode", default=None)
    e = sub.add_parser("eval")
    e.add_argument("--out", default=None)
    e.add_argument("--tracks", default="retrieval,docqa,answers,access")
    r = sub.add_parser("report")
    r.add_argument("--run", required=True)
    d = sub.add_parser("delete")
    d.add_argument("doc_id")
    s = sub.add_parser("serve")
    s.add_argument("--host", default="127.0.0.1")
    s.add_argument("--port", type=int, default=8000)
    mx = sub.add_parser("matrix")
    mx.add_argument("--out", default=None)
    mx.add_argument("--no-real-visual", action="store_true")
    ab = sub.add_parser("ablate")
    ab.add_argument("--out", default=None)
    sub.add_parser("clean")
    args = parser.parse_args(argv)
    cfg = load_config(args.config)

    if args.cmd == "gen-corpus":
        from .synth import generate_corpus
        info = generate_corpus(cfg.corpus_dir, cfg.corpus.seed, cfg.corpus.n_docs, cfg.corpus.restricted_fraction,
                               cfg.corpus.profile, cfg.corpus.entity_reuse, cfg.corpus.noise_level,
                               cfg.corpus.n_unanswerable, cfg.corpus.visual_fraction)
        info = {**info, "documents": f"{len(info['documents'])} documents",
                "question_filter": {k: v for k, v in info["question_filter"].items() if k != "excluded"}}
        print(json.dumps(info, indent=2, default=str))
    elif args.cmd == "ingest":
        from .service import Atlas
        import time

        from .ingest import resolve_workers, summarize_ingest
        atlas = Atlas(cfg)
        started = time.perf_counter()
        results = atlas.ingest_corpus()
        summary = summarize_ingest(results, time.perf_counter() - started, resolve_workers(cfg))
        failures = [r for r in results if r["status"] == "failed"]
        for row in (failures if len(results) > 40 else results):      # keep big runs readable
            print(json.dumps(row))
        print(json.dumps({"ingest_summary": summary}))
        cfg.artifacts_dir.mkdir(parents=True, exist_ok=True)
        (cfg.artifacts_dir / "ingest_report.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    elif args.cmd == "status":
        from .store import Store
        store = Store(cfg.db_path, cfg.objects_dir)
        for doc in store.list_documents(["demo", "restricted"]):
            print(doc["doc_id"], doc["state"], doc["access_group"], doc.get("n_pages"))
    elif args.cmd == "query":
        from .service import Atlas
        resp = Atlas(cfg, trace_path=cfg.artifacts_dir / "traces" / "cli.jsonl").query(
            args.question, args.groups.split(","), mode=args.mode)
        print(json.dumps({k: resp[k] for k in ("answer", "abstained", "abstain_reason", "citations", "validation",
                                                "timings_ms")}, indent=2))
    elif args.cmd == "eval":
        from .evaluate import render_report, run_eval
        out = Path(args.out) if args.out else cfg.artifacts_dir / "latest"
        run_eval(cfg, out, tuple(args.tracks.split(",")))
        (out / "report.md").write_text(render_report(out), encoding="utf-8")
        print(f"wrote {out}/metrics.json and report.md")
    elif args.cmd == "report":
        from .evaluate import render_report
        run = Path(args.run)
        (run / "report.md").write_text(render_report(run), encoding="utf-8")
        print(f"wrote {run}/report.md")
    elif args.cmd == "delete":
        from .service import Atlas
        print(json.dumps(Atlas(cfg).delete_document(args.doc_id), indent=2))
    elif args.cmd == "serve":
        import uvicorn
        from .api import create_app
        uvicorn.run(create_app(cfg), host=args.host, port=args.port)
    elif args.cmd == "matrix":
        from .matrix import render_matrix, run_matrix
        out = Path(args.out) if args.out else cfg.artifacts_dir / "matrix"
        print(render_matrix(run_matrix(cfg, out, try_real=not args.no_real_visual)))
    elif args.cmd == "ablate":
        from .ablate import render_ablations, run_ablations
        out = Path(args.out) if args.out else cfg.artifacts_dir / "ablations"
        payload = run_ablations(cfg, out)
        print(render_ablations(payload))
    elif args.cmd == "clean":
        shutil.rmtree(cfg.state_dir, ignore_errors=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())