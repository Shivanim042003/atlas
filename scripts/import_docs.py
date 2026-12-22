r"""Turn your own PDFs and images into an Atlas corpus (data/real/corpus).

    py scripts\import_docs.py C:\path\to\my_docs                   # every PDF/PNG/JPG under that folder
    py scripts\import_docs.py C:\path\to\my_docs --group finance   # access group for these documents (default: demo)
    py scripts\import_docs.py C:\path\to\my_docs --dpi 200
    py scripts\import_docs.py C:\path\to\my_docs --text-layer      # born-digital PDFs: read the PDF's own text (no OCR)
    py scripts\import_docs.py C:\path\to\my_docs --urls urls.txt   # also render web pages (one URL per line)

Saved .html/.htm files in the folder are rendered too. Web pages need a one-time:
    py -m pip install playwright ; py -m playwright install chromium

Each file becomes one document (doc_id from the file name); each PDF page or image becomes one page PNG.
Then:  py -m atlas --config configs\real.toml ingest   and   py -m atlas --config configs\real.toml serve

Everything stays on your machine. Do not upload real documents to the public Hugging Face demo.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
IMAGES = {".png", ".jpg", ".jpeg", ".tif", ".tiff", ".bmp"}
HTML = {".html", ".htm"}


def slug(name: str, used: set[str]) -> str:
    base = re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_") or "doc"
    out, n = base, 2
    while out in used:
        out, n = f"{base}_{n}", n + 1
    used.add(out)
    return out


def visual_lines(words: list[tuple]) -> list[list[tuple]]:
    """Group words into visual rows: words whose vertical centres agree share a row, so a table row such as
    'Total revenues  713,163  680,985' stays one line instead of one line per cell."""
    rows: list[dict] = []
    for w in sorted(words, key=lambda w: ((w[1] + w[3]) / 2, w[0])):
        yc, h = (w[1] + w[3]) / 2, max(w[3] - w[1], 1e-6)
        row = rows[-1] if rows else None
        if row and abs(yc - row["yc"]) <= 0.5 * min(h, row["h"]):
            row["words"].append(w)
            row["yc"] = sum((x[1] + x[3]) / 2 for x in row["words"]) / len(row["words"])
        else:
            rows.append({"yc": yc, "h": h, "words": [w]})
    return [sorted(r["words"], key=lambda w: w[0]) for r in rows]


def write_text_layer(page, ocr_dir: Path, number: int, width: int, height: int, margin: float = 0.045,
                     line_mode: str = "visual") -> int:
    """Write the PDF page's own words and boxes as a provided-OCR sidecar (normalized 0..1). Returns word count."""
    rect = page.rect
    kept = []
    for x0, y0, x1, y1, word, block, line, _ in page.get_text("words"):
        if not word.strip():
            continue
        if y1 / rect.height < margin or y0 / rect.height > 1 - margin:
            continue                    # browser-printed header/footer (date, page title, URL), not document text
        kept.append((max(0.0, x0 / rect.width), max(0.0, y0 / rect.height), min(1.0, x1 / rect.width),
                     min(1.0, y1 / rect.height), word, block, line))
    if line_mode == "visual":
        groups = visual_lines(kept)
    else:                               # the PDF's own block/line structure (better for multi-column papers)
        by: dict[tuple[int, int], list] = {}
        for w in kept:
            by.setdefault((w[5], w[6]), []).append(w)
        groups = sorted(by.values(), key=lambda ws: (min(w[1] for w in ws), min(w[0] for w in ws)))
        groups = [sorted(ws, key=lambda w: w[0]) for ws in groups]
    payload = {"width": width, "height": height,
               "lines": [{"line": i, "words": [{"text": w[4], "bbox": [round(w[0], 5), round(w[1], 5), round(w[2], 5), round(w[3], 5)]}
                                                for w in ws]} for i, ws in enumerate(groups)]}
    ocr_dir.mkdir(parents=True, exist_ok=True)
    (ocr_dir / f"{number:03d}.json").write_text(json.dumps(payload, separators=(",", ":")), encoding="utf-8")
    return len(kept)


def render_web(targets: list[tuple[str, str]], tmp: Path) -> list[tuple[str, Path]]:
    """targets: (name, url-or-file-uri). Returns (name, pdf path) for each page that rendered."""
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print("web pages need:  py -m pip install playwright ; py -m playwright install chromium")
        return []
    out = []
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page()
        for name, url in targets:
            try:
                page.goto(url, wait_until="load", timeout=45000)
                page.emulate_media(media="screen")
                pdf = tmp / (slug(name, set()) + ".pdf")
                page.pdf(path=str(pdf), format="A4", print_background=True)
                out.append((name, pdf))
            except Exception as exc:  # noqa: BLE001
                print(f"skipped {name}: {exc}")
        browser.close()
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("source", type=Path)
    ap.add_argument("--out", type=Path, default=ROOT / "data" / "real" / "corpus")
    ap.add_argument("--group", default="demo")
    ap.add_argument("--dpi", type=int, default=None, help="page image resolution (default 200; 110 with --text-layer)")
    ap.add_argument("--text-layer", action="store_true",
                    help="PDFs/web pages: use the PDF's own text instead of OCR (needs configs with ocr_source=provided)")
    ap.add_argument("--margin", type=float, default=0.045,
                    help="--text-layer: ignore words in this top/bottom fraction of each page (browser headers/footers)")
    ap.add_argument("--line-mode", choices=["visual", "blocks"], default="visual",
                    help="--text-layer: 'visual' keeps table rows on one line (10-K style); 'blocks' follows the PDF's own "
                         "text blocks (better for two-column papers)")
    ap.add_argument("--urls", type=Path, help="text file with one web page URL per line")
    args = ap.parse_args(argv)
    if args.dpi is None:
        args.dpi = 110 if args.text_layer else 200
    try:
        import fitz  # PyMuPDF
    except ImportError:
        print("install the PDF renderer first:  py -m pip install pymupdf pillow")
        return 1
    from PIL import Image

    import tempfile
    tmpdir = Path(tempfile.mkdtemp(prefix="atlas_web_"))
    files = sorted(p for p in args.source.rglob("*") if p.suffix.lower() in IMAGES | {".pdf"})
    web = [(p.stem, p.resolve().as_uri()) for p in sorted(args.source.rglob("*")) if p.suffix.lower() in HTML]
    if args.urls:
        for line in args.urls.read_text(encoding="utf-8").splitlines():
            u = line.strip()
            if u and not u.startswith("#"):
                tail = re.sub(r"^https?://", "", u).rstrip("/")
                web.append((tail.replace("/", "_")[:60], u))
    if web:
        files += [pdf for _, pdf in render_web(web, tmpdir)]
    if not files:
        print(f"no PDF or image files found under {args.source}")
        return 1
    used: set[str] = set()
    total = 0
    for f in files:
        doc_id = slug(f.stem, used)
        pages_dir = args.out / doc_id / "pages"
        pages_dir.mkdir(parents=True, exist_ok=True)
        try:
            if f.suffix.lower() == ".pdf":
                with fitz.open(f) as pdf:
                    empty = []
                    for i, page in enumerate(pdf, 1):
                        pix = page.get_pixmap(dpi=args.dpi)
                        pix.save(pages_dir / f"{i:03d}.png")
                        if args.text_layer and write_text_layer(page, args.out / doc_id / "ocr", i, pix.width, pix.height, args.margin, args.line_mode) < 5 \
                                and page.get_images():
                            empty.append(i)             # near-empty AND contains an image: probably a scan
                    n = len(pdf)
                if empty:
                    print(f"  note: {len(empty)} page(s) have little or no text layer (scanned?): {empty[:10]}")
            else:
                Image.open(f).convert("RGB").save(pages_dir / "001.png")
                n = 1
                if args.text_layer:
                    print(f"  note: {f.name} is an image, so it has no text layer; import it without --text-layer")
        except Exception as exc:  # noqa: BLE001 - skip unreadable files, keep going
            print(f"skipped {f.name}: {exc}")
            continue
        (args.out / doc_id / "meta.json").write_text(json.dumps(
            {"doc_id": doc_id, "doc_type": "real", "access_group": args.group, "n_pages": n,
             "source_file": f.name}), encoding="utf-8")
        total += n
        print(f"{doc_id}: {n} page(s)")
    print(f"imported {total} pages into {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
