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
    e.add_argument("--tracks", default="retrieval,answers,access")
    r = sub.add_parser("report")
    r.add_argument("--run", required=True)
    d = sub.add_parser("delete")
    d.add_argument("doc_id")
    s = sub.add_parser("serve")
    s.add_argument("--host", default="127.0.0.1")
    s.add_argument("--port", type=int, default=8000)
    sub.add_parser("clean")
    args = parser.parse_args(argv)
    cfg = load_config(args.config)

    if args.cmd == "gen-corpus":
        from .synth import generate_corpus
        info = generate_corpus(cfg.corpus_dir, cfg.corpus.seed, cfg.corpus.n_docs, cfg.corpus.restricted_fraction)
        print(json.dumps(info, indent=2, default=str))
    elif args.cmd == "ingest":
        from .service import Atlas
        for row in Atlas(cfg).ingest_corpus():
            print(json.dumps(row))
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
        (out / "report.md").write_text(render_report(out))
        print(f"wrote {out}/metrics.json and report.md")
    elif args.cmd == "report":
        from .evaluate import render_report
        run = Path(args.run)
        (run / "report.md").write_text(render_report(run))
        print(f"wrote {run}/report.md")
    elif args.cmd == "delete":
        from .service import Atlas
        print(json.dumps(Atlas(cfg).delete_document(args.doc_id), indent=2))
    elif args.cmd == "serve":
        import uvicorn
        from .api import create_app
        uvicorn.run(create_app(cfg), host=args.host, port=args.port)
    elif args.cmd == "clean":
        shutil.rmtree(cfg.state_dir, ignore_errors=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
