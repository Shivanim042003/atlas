"""Idempotent ingestion: page images + OCR -> fixed-size chunks with provenance.

Job key = sha256(content hash, processing version, OCR source, chunking config). Re-running an
unchanged job is a no-op; a changed document or config replaces that document's derived data in
a single transaction. States: queued -> parsing -> indexing -> ready, or failed with an error.
"""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from PIL import Image

from .config import Config
from .embed import Encoder, encoder_from_config
from .ingest_types import window_ranges  # noqa: F401  (re-exported)
from .layout import segment_elements
from .visual import VisualEncoder, make_visual_encoder
from .store import Store

PARSER_VERSIONS = {"tesseract": "tesseract-5.3.4-psm6", "provided": "provided-ocr-v1"}


def check_page_image(path: Path, max_pixels: int = 60_000_000) -> None:
    """Reject unreadable, truncated or absurdly large page images before anything is stored or sent out."""
    try:
        with Image.open(path) as im:
            if im.width * im.height > max_pixels:
                raise OcrError(f"{path.name}: image too large ({im.width}x{im.height})")
            im.load()
    except OcrError:
        raise
    except Exception as exc:  # noqa: BLE001 - PIL raises many types for bad files
        raise OcrError(f"{path.name}: unreadable page image ({type(exc).__name__})") from None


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
    # One OpenMP thread per process: with several OCR workers, per-process threading only causes contention.
    proc = subprocess.run(["tesseract", str(image_path), "stdout", "--psm", "6", "tsv"],
                          capture_output=True, text=True, timeout=120,
                          env={**os.environ, "OMP_THREAD_LIMIT": "1"}, encoding="utf-8", errors="replace")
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
    data = json.loads(sidecar.read_text(encoding="utf-8"))
    lines = [[(w["text"], tuple(w["bbox"])) for w in line["words"]] for line in data["lines"]]
    return OcrPage(data["width"], data["height"], lines)


def union_bbox(boxes) -> tuple[float, float, float, float]:
    return (min(b[0] for b in boxes), min(b[1] for b in boxes), max(b[2] for b in boxes), max(b[3] for b in boxes))


def content_hash_for(doc_dir: Path, ocr_source: str) -> str:
    digest = hashlib.sha256()
    for path in sorted((doc_dir / "pages").glob("*.png")):
        digest.update(path.name.encode())
        digest.update(path.read_bytes())
    if ocr_source == "provided":
        for path in sorted((doc_dir / "ocr").glob("*.json")):
            digest.update(path.read_bytes())
    meta = json.loads((doc_dir / "meta.json").read_text(encoding="utf-8"))
    digest.update(meta["access_group"].encode())
    return digest.hexdigest()


def job_key_for(cfg: Config, content_hash: str, encoder_name: str | None = None) -> str:
    """Idempotency key. The encoder's actual name (model and prefixes) is part of it, so swapping the encoder
    re-embeds every document instead of leaving stale vectors behind."""
    encoder_id = encoder_name or [cfg.ingest.encoder, cfg.ingest.embedding_dim, cfg.ingest.encoder_query_prefix,
                                  cfg.ingest.encoder_doc_prefix]
    blob = json.dumps({"content": content_hash, "pv": cfg.ingest.processing_version, "ocr": cfg.ingest.ocr_source,
                       "visual": [cfg.ingest.visual_encoder, cfg.ingest.visual_model],
                       "chunk": [cfg.ingest.chunking, cfg.ingest.layout_context, cfg.ingest.chunk_words, cfg.ingest.chunk_overlap_words],
                       "encoder": encoder_id}, sort_keys=True)
    return hashlib.sha256(blob.encode()).hexdigest()


def _ocr_with_retries(cfg: Config, doc_dir: Path, page_file: Path) -> OcrPage:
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


def _run_ocr(cfg: Config, doc_dir: Path, page_file: Path, cache: dict | None = None) -> OcrPage:
    if cache is not None and page_file in cache:
        result = cache[page_file]
        if isinstance(result, Exception):          # a worker failed; surface it on this document's job
            raise result
        return result
    return _ocr_with_retries(cfg, doc_dir, page_file)


def resolve_workers(cfg: Config) -> int:
    return cfg.ingest.ocr_workers if cfg.ingest.ocr_workers > 0 else max(1, os.cpu_count() or 1)


def prefetch_ocr(cfg: Config, doc_dirs: list[Path], workers: int) -> dict:
    """OCR every page of the given documents in a thread pool (Tesseract runs as subprocesses).
    Store access stays in the main thread. Exceptions are kept per page and re-raised by _run_ocr."""
    jobs = [(d, p) for d in doc_dirs for p in sorted((d / "pages").glob("*.png"))]

    def work(job):
        d, p = job
        try:
            return p, _ocr_with_retries(cfg, d, p)
        except Exception as exc:  # noqa: BLE001
            return p, exc

    with ThreadPoolExecutor(max_workers=workers) as pool:
        return dict(pool.map(work, jobs))


def ingest_document(cfg: Config, store: Store, doc_dir: Path, encoder: Encoder | None = None,
                    ocr_cache: dict | None = None, visual_encoder: VisualEncoder | None = None) -> dict:
    """Ingest one document directory. Returns a status dict; never raises for per-document failures."""
    doc_dir = Path(doc_dir)
    meta = json.loads((doc_dir / "meta.json").read_text(encoding="utf-8"))
    doc_id, group = meta["doc_id"], meta["access_group"]
    encoder = encoder or encoder_from_config(cfg.ingest)
    chash = content_hash_for(doc_dir, cfg.ingest.ocr_source)
    jkey = job_key_for(cfg, chash, encoder.name)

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
        page_images: list[bytes] = []
        visual_encoder = visual_encoder or make_visual_encoder(cfg.ingest.visual_encoder, cfg.ingest.visual_model)
        page_files = sorted((doc_dir / "pages").glob("*.png"))
        if not page_files:
            raise OcrError("document has no page images")
        for page_file in page_files:
            page_number = int(page_file.stem)
            key = f"documents/{doc_id}/pages/{page_number:03d}.png"
            check_page_image(page_file)
            store.objects.put_file(key, page_file)
            if visual_encoder is not None:
                page_images.append(page_file.read_bytes())
            ocr = _run_ocr(cfg, doc_dir, page_file, ocr_cache)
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
            if cfg.ingest.chunking == "layout":
                page_lines = [l for l in lines if l["page_number"] == page_number]
                specs = segment_elements(page_lines, cfg.ingest.chunk_words)
                if cfg.ingest.layout_context and specs:
                    title = " ".join(w for w, _ in words[specs[0]["first_word"]:specs[0]["last_word"] + 1])
                    for s in specs[1:]:
                        base = s["text"] or " ".join(w for w, _ in words[s["first_word"]:s["last_word"] + 1])
                        s["text"] = f"{title} | {base}"
            elif cfg.ingest.chunking == "fixed":
                specs = []
                for first, last in window_ranges(len(words), cfg.ingest.chunk_words, cfg.ingest.chunk_overlap_words):
                    bbox = union_bbox([b for _, b in words[first:last + 1]])
                    specs.append({"element_type": "text_window", "first_word": first, "last_word": last,
                                  "text": None, "bbox": bbox})
            else:
                raise ValueError(f"unknown ingest.chunking {cfg.ingest.chunking!r}")
            for idx, spec in enumerate(specs):
                first, last = spec["first_word"], spec["last_word"]
                text = spec["text"] or " ".join(w for w, _ in words[first:last + 1])
                x0, y0, x1, y1 = spec["bbox"]
                chunks.append({
                    "chunk_id": f"{doc_id}_p{page_number:03d}_c{idx:03d}", "doc_id": doc_id,
                    "page_number": page_number, "chunk_idx": idx, "element_type": spec["element_type"], "text": text,
                    "x0": x0, "y0": y0, "x1": x1, "y1": y1, "first_word": first, "last_word": last,
                    "source_object_key": key, "extraction_method": method,
                    "content_hash": hashlib.sha256(text.encode()).hexdigest()[:16],
                    "parser_version": parser_version, "index_version": encoder.name, "access_group": group,
                    "bbox_coordinate_system": "normalized_top_left",
                })
        vectors = encoder.encode_documents([c["text"] for c in chunks])
        for chunk, vec in zip(chunks, vectors):
            chunk["vec"] = np.asarray(vec, dtype=np.float32).tobytes()
        page_vectors = None
        if visual_encoder is not None:
            vecs = visual_encoder.encode_images(page_images)
            page_vectors = [{"doc_id": doc_id, "page_number": p["page_number"], "encoder": visual_encoder.name,
                             "access_group": group, "vec": np.asarray(v, dtype=np.float32).tobytes()}
                            for p, v in zip(pages, vecs)]
        store.replace_document_data(doc_id, pages, lines, chunks, page_vectors)
        store.set_state(doc_id, "ready", n_pages=len(pages))
        return {"doc_id": doc_id, "status": "ingested", "pages": len(pages), "chunks": len(chunks)}
    except Exception as exc:  # noqa: BLE001 - recorded on the job, surfaced in status
        store.set_state(doc_id, "failed", error=f"{type(exc).__name__}: {exc}"[:500])
        return {"doc_id": doc_id, "status": "failed", "error": str(exc)[:200]}


def _needs_ingest(cfg: Config, store: Store, doc_dir: Path, encoder: Encoder) -> bool:
    meta = json.loads((doc_dir / "meta.json").read_text(encoding="utf-8"))
    existing = store.get_document(meta["doc_id"])
    key = job_key_for(cfg, content_hash_for(doc_dir, cfg.ingest.ocr_source), encoder.name)
    return not (existing and existing["job_key"] == key and existing["state"] == "ready")


def ingest_corpus(cfg: Config, store: Store, corpus_dir: Path | None = None, encoder: Encoder | None = None,
                  visual_encoder: VisualEncoder | None = None) -> list[dict]:
    corpus_dir = Path(corpus_dir or cfg.corpus_dir)
    encoder = encoder or encoder_from_config(cfg.ingest)
    visual_encoder = visual_encoder or make_visual_encoder(cfg.ingest.visual_encoder, cfg.ingest.visual_model)
    doc_dirs = sorted(p for p in corpus_dir.iterdir() if (p / "meta.json").exists())
    workers = resolve_workers(cfg)
    cache = None
    if workers > 1 and cfg.ingest.ocr_source == "tesseract":
        pending = [d for d in doc_dirs if _needs_ingest(cfg, store, d, encoder)]
        cache = prefetch_ocr(cfg, pending, workers) if pending else None
    results = []
    for d in doc_dirs:
        started = time.perf_counter()
        row = ingest_document(cfg, store, d, encoder, cache, visual_encoder)
        row["seconds"] = round(time.perf_counter() - started, 4)   # excludes prefetched OCR time
        results.append(row)
    return results


def summarize_ingest(results: list[dict], wall_seconds: float, workers: int) -> dict:
    """Throughput and outcome counts for an ingest run (pages/s counts only newly ingested documents)."""
    ingested = [r for r in results if r["status"] == "ingested"]
    pages = sum(r.get("pages", 0) for r in ingested)
    return {"documents": len(results), "ingested": len(ingested),
            "skipped_unchanged": sum(r["status"] == "skipped_unchanged" for r in results),
            "failed": [{"doc_id": r["doc_id"], "error": r.get("error")} for r in results if r["status"] == "failed"],
            "pages": pages, "chunks": sum(r.get("chunks", 0) for r in ingested),
            "ocr_workers": workers, "wall_seconds": round(wall_seconds, 2),
            "pages_per_second": round(pages / wall_seconds, 2) if wall_seconds > 0 and pages else None}