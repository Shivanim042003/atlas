"""Idempotent ingestion: page images + OCR -> fixed-size chunks with provenance.

Job key = sha256(content hash, processing version, OCR source, chunking config). Re-running an
unchanged job is a no-op; a changed document or config replaces that document's derived data in
a single transaction. States: queued -> parsing -> indexing -> ready, or failed with an error.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
import time
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from PIL import Image

from .config import Config
from .embed import HashingEncoder
from .store import Store

PARSER_VERSIONS = {"tesseract": "tesseract-5.3.4-psm6", "provided": "provided-ocr-v1"}


class OcrError(RuntimeError):
    pass


@dataclass
class OcrPage:
    width: int
    height: int
    lines: list[list[tuple[str, tuple[float, float, float, float]]]]  # per line: (word, normalized bbox)


def _tesseract_version() -> str:
    try:
        out = subprocess.run(["tesseract", "--version"], capture_output=True, text=True, timeout=10)
        return (out.stdout or out.stderr).splitlines()[0].strip()
    except Exception:  # noqa: BLE001
        return "tesseract-unavailable"


def ocr_tesseract(image_path: Path) -> OcrPage:
    with Image.open(image_path) as img:
        width, height = img.size
    proc = subprocess.run(["tesseract", str(image_path), "stdout", "--psm", "6", "tsv"],
                          capture_output=True, text=True, timeout=120)
    if proc.returncode != 0:
        raise OcrError(f"tesseract failed on {image_path.name}: {proc.stderr.strip()[:200]}")
    grouped: dict[tuple[int, int, int], list[tuple[str, tuple[float, float, float, float]]]] = {}
    for row in proc.stdout.splitlines()[1:]:
        parts = row.split("\t")
        if len(parts) < 12 or parts[0] != "5":
            continue
        text = parts[11].strip()
        if not text or float(parts[10]) < 0:
            continue
        left, top, w, h = (int(parts[6]), int(parts[7]), int(parts[8]), int(parts[9]))
        key = (int(parts[2]), int(parts[3]), int(parts[4]))
        bbox = (left / width, top / height, (left + w) / width, (top + h) / height)
        grouped.setdefault(key, []).append((text, bbox))
    lines = [sorted(words, key=lambda wb: wb[1][0]) for words in grouped.values()]
    lines.sort(key=lambda words: (min(b[1] for _, b in words), min(b[0] for _, b in words)))
    return OcrPage(width, height, lines)


def ocr_provided(sidecar: Path) -> OcrPage:
    data = json.loads(sidecar.read_text())
    lines = [[(w["text"], tuple(w["bbox"])) for w in line["words"]] for line in data["lines"]]
    return OcrPage(data["width"], data["height"], lines)


def union_bbox(boxes) -> tuple[float, float, float, float]:
    return (min(b[0] for b in boxes), min(b[1] for b in boxes), max(b[2] for b in boxes), max(b[3] for b in boxes))


def window_ranges(n_words: int, size: int, overlap: int) -> list[tuple[int, int]]:
    """Fixed-size word windows as inclusive (first, last) ranges."""
    if n_words == 0:
        return []
    step = max(1, size - overlap)
    out, start = [], 0
    while start < n_words:
        out.append((start, min(start + size, n_words) - 1))
        if start + size >= n_words:
            break
        start += step
    return out


def content_hash_for(doc_dir: Path, ocr_source: str) -> str:
    digest = hashlib.sha256()
    for path in sorted((doc_dir / "pages").glob("*.png")):
        digest.update(path.name.encode())
        digest.update(path.read_bytes())
    if ocr_source == "provided":
        for path in sorted((doc_dir / "ocr").glob("*.json")):
            digest.update(path.read_bytes())
    meta = json.loads((doc_dir / "meta.json").read_text())
    digest.update(meta["access_group"].encode())
    return digest.hexdigest()


def job_key_for(cfg: Config, content_hash: str) -> str:
    blob = json.dumps({"content": content_hash, "pv": cfg.ingest.processing_version, "ocr": cfg.ingest.ocr_source,
                       "chunk": [cfg.ingest.chunk_words, cfg.ingest.chunk_overlap_words],
                       "dim": cfg.ingest.embedding_dim}, sort_keys=True)
    return hashlib.sha256(blob.encode()).hexdigest()


def _run_ocr(cfg: Config, doc_dir: Path, page_file: Path) -> OcrPage:
    if cfg.ingest.ocr_source == "provided":
        return ocr_provided(doc_dir / "ocr" / f"{page_file.stem}.json")
    last: Exception | None = None
    for attempt in range(cfg.ingest.ocr_retries + 1):
        try:
            return ocr_tesseract(page_file)
        except (OcrError, subprocess.TimeoutExpired) as exc:
            last = exc
            time.sleep(0.2 * (attempt + 1))
    raise OcrError(str(last))


def ingest_document(cfg: Config, store: Store, doc_dir: Path, encoder: HashingEncoder | None = None) -> dict:
    """Ingest one document directory. Returns a status dict; never raises for per-document failures."""
    doc_dir = Path(doc_dir)
    meta = json.loads((doc_dir / "meta.json").read_text())
    doc_id, group = meta["doc_id"], meta["access_group"]
    encoder = encoder or HashingEncoder(cfg.ingest.embedding_dim)
    chash = content_hash_for(doc_dir, cfg.ingest.ocr_source)
    jkey = job_key_for(cfg, chash)

    existing = store.get_document(doc_id)
    if existing and existing["job_key"] == jkey and existing["state"] == "ready":
        return {"doc_id": doc_id, "status": "skipped_unchanged"}

    store.upsert_document(doc_id, chash, jkey, cfg.ingest.processing_version, cfg.ingest.ocr_source, group)
    attempts = (existing["attempts"] if existing else 0) + 1
    store.set_state(doc_id, "parsing", attempts=attempts)
    try:
        method = cfg.ingest.ocr_source
        parser_version = PARSER_VERSIONS[method]
        if method == "tesseract":
            parser_version = _tesseract_version()
        pages, lines, chunks = [], [], []
        page_files = sorted((doc_dir / "pages").glob("*.png"))
        if not page_files:
            raise OcrError("document has no page images")
        for page_file in page_files:
            page_number = int(page_file.stem)
            key = f"documents/{doc_id}/pages/{page_number:03d}.png"
            store.objects.put_file(key, page_file)
            ocr = _run_ocr(cfg, doc_dir, page_file)
            words: list[tuple[str, tuple[float, float, float, float]]] = []
            for line_idx, line_words in enumerate(ocr.lines):
                first = len(words)
                words.extend(line_words)
                boxes = [b for _, b in line_words]
                x0, y0, x1, y1 = union_bbox(boxes)
                lines.append({"doc_id": doc_id, "page_number": page_number, "line_idx": line_idx,
                              "text": " ".join(w for w, _ in line_words), "x0": x0, "y0": y0, "x1": x1, "y1": y1,
                              "first_word": first, "last_word": len(words) - 1})
            pages.append({"doc_id": doc_id, "page_number": page_number, "object_key": key,
                          "width": ocr.width, "height": ocr.height, "n_words": len(words)})
            store.set_state(doc_id, "indexing")
            for idx, (first, last) in enumerate(window_ranges(len(words), cfg.ingest.chunk_words,
                                                              cfg.ingest.chunk_overlap_words)):
                span = words[first:last + 1]
                text = " ".join(w for w, _ in span)
                x0, y0, x1, y1 = union_bbox([b for _, b in span])
                chunks.append({
                    "chunk_id": f"{doc_id}_p{page_number:03d}_c{idx:03d}", "doc_id": doc_id,
                    "page_number": page_number, "chunk_idx": idx, "element_type": "text_window", "text": text,
                    "x0": x0, "y0": y0, "x1": x1, "y1": y1, "first_word": first, "last_word": last,
                    "source_object_key": key, "extraction_method": method,
                    "content_hash": hashlib.sha256(text.encode()).hexdigest()[:16],
                    "parser_version": parser_version, "index_version": encoder.name, "access_group": group,
                    "bbox_coordinate_system": "normalized_top_left",
                    "vec": encoder.encode(text).astype(np.float32).tobytes(),
                })
        store.replace_document_data(doc_id, pages, lines, chunks)
        store.set_state(doc_id, "ready", n_pages=len(pages))
        return {"doc_id": doc_id, "status": "ingested", "pages": len(pages), "chunks": len(chunks)}
    except Exception as exc:  # noqa: BLE001 - recorded on the job, surfaced in status
        store.set_state(doc_id, "failed", error=f"{type(exc).__name__}: {exc}"[:500])
        return {"doc_id": doc_id, "status": "failed", "error": str(exc)[:200]}


def ingest_corpus(cfg: Config, store: Store, corpus_dir: Path | None = None) -> list[dict]:
    corpus_dir = Path(corpus_dir or cfg.corpus_dir)
    encoder = HashingEncoder(cfg.ingest.embedding_dim)
    return [ingest_document(cfg, store, d, encoder)
            for d in sorted(p for p in corpus_dir.iterdir() if (p / "meta.json").exists())]
