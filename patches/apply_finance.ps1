$ErrorActionPreference = "Stop"
function Write-File($p,$c){ $d=Split-Path $p; if($d -and !(Test-Path $d)){New-Item -ItemType Directory -Force $d|Out-Null}; [IO.File]::WriteAllText((Join-Path $PWD $p),$c,(New-Object Text.UTF8Encoding $true)) }
Write-File 'scripts/import_docs.py' @'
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


def write_text_layer(page, ocr_dir: Path, number: int, width: int, height: int) -> int:
    """Write the PDF page's own words and boxes as a provided-OCR sidecar (normalized 0..1). Returns word count."""
    rect = page.rect
    lines: dict[tuple[int, int], list] = {}
    for x0, y0, x1, y1, word, block, line, _ in page.get_text("words"):
        if not word.strip():
            continue
        box = [round(max(0.0, x0 / rect.width), 5), round(max(0.0, y0 / rect.height), 5),
               round(min(1.0, x1 / rect.width), 5), round(min(1.0, y1 / rect.height), 5)]
        lines.setdefault((block, line), []).append({"text": word, "bbox": box})
    ordered = sorted(lines.values(), key=lambda ws: (min(w["bbox"][1] for w in ws), min(w["bbox"][0] for w in ws)))
    payload = {"width": width, "height": height,
               "lines": [{"line": i, "words": sorted(ws, key=lambda w: w["bbox"][0])} for i, ws in enumerate(ordered)]}
    ocr_dir.mkdir(parents=True, exist_ok=True)
    (ocr_dir / f"{number:03d}.json").write_text(json.dumps(payload, separators=(",", ":")), encoding="utf-8")
    return sum(len(ws) for ws in lines.values())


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
                        if args.text_layer and write_text_layer(page, args.out / doc_id / "ocr", i, pix.width, pix.height) < 5:
                            empty.append(i)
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

'@
Write-File 'configs/finance.toml' @'
# Competitor-analysis Atlas: real 10-K filings read from their PDF text layer (no OCR). Import with: py scripts\import_docs.py <folder> --text-layer --out data\finance\corpus --group public

[paths]
corpus_dir = "data/finance/corpus"
state_dir = "data/finance/state"
artifacts_dir = "artifacts/finance"

[corpus]
seed = 7
n_docs = 0
restricted_fraction = 0.0

[ingest]
processing_version = "slice-v1"
ocr_source = "provided"        # tesseract | provided
ocr_retries = 2
chunk_words = 60                # fixed-size baseline window
chunk_overlap_words = 0
embedding_dim = 1024

[retrieval]
mode = "hybrid"                 # dense | lexical | hybrid
dense_top_k = 120               # chunks
lexical_top_k = 120             # chunks
pages_per_branch = 40           # unique pages kept per branch
rrf_k = 60
weight_dense = 1.0
weight_lexical = 1.0
evidence_pages = 3
chunks_per_page = 2
max_evidence = 6

[answer]
backend = "extractive"          # extractive | openai_compatible
min_weighted_coverage = 0.5
# openai_compatible settings (unused by default)
base_url = ""
model = ""
api_key_env = "ATLAS_LLM_API_KEY"
supports_images = false
supports_streaming = false
max_context_tokens = 8000
max_images_per_request = 0

[eval]
k_values = [1, 3, 5]
anls_threshold = 0.5
region_iou_threshold = 0.5

'@
Write-Host "Wrote scripts\import_docs.py (text-layer mode) and configs\finance.toml. Done."
