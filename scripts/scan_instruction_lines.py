r"""List every indexed line that the v16 instruction-line filter would drop (no model calls, read-only).

    py scripts\scan_instruction_lines.py --config configs\finance.toml

Run it on the real 10-Ks before trusting the filter. Every line printed is one the reader model will never see, so each
must be a genuine planted order, not filing text. No lines printed = no false positives.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from atlas.answer import is_instruction_line  # noqa: E402
from atlas.config import load_config  # noqa: E402
from atlas.service import Atlas  # noqa: E402


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", default="configs/finance.toml")
    args = ap.parse_args(argv)
    atlas = Atlas(load_config(args.config))
    docs = atlas.store.list_documents(None)
    total = hits = 0
    for d in docs:
        for page in range(1, (d.get("n_pages") or 0) + 1):
            for ln in atlas.store.lines_for_page(d["doc_id"], page):
                total += 1
                if is_instruction_line(ln["text"]):
                    hits += 1
                    print(f"{d['doc_id']} p{page}: {' '.join(ln['text'].split())[:200]}")
    print(f"\nscanned {total} lines in {len(docs)} documents; {hits} would be dropped")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
