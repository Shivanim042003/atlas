"""Layout-aware chunking: OCR lines -> structural elements -> child chunks.

Elements: form fields ("Label: value"), table rows (with the column header carried along), paragraphs and
headings. Page footers are dropped. The segmentation uses only OCR text and line geometry, no generator labels,
so it applies to real OCR output. Each element becomes one child chunk; its word range indexes the page's word
sequence (so answers can still be tied back to OCR lines) and its bbox is the union of its lines.
"""
from __future__ import annotations

import re

from .ingest_types import window_ranges
from .textutil import is_numeric_like

FIELD_RE = re.compile(r"^[A-Z][A-Za-z0-9 ./#-]{0,30}:\s*\S")
FOOTER_RE = re.compile(r"^page\s+\d+\s+of\s+\d+$", re.I)
HEIGHT_TOLERANCE = 0.15
MAX_HEADING_WORDS = 8


def _height(line: dict) -> float:
    return max(line["y1"] - line["y0"], 1e-6)


def classify(line: dict) -> str:
    text = line["text"].strip()
    words = text.split()
    if FOOTER_RE.match(text):
        return "footer"
    if FIELD_RE.match(text):
        return "field"
    if len(words) >= 2 and is_numeric_like(words[-1]):
        return "table_row"
    return "other"


def _union(lines: list[dict]) -> tuple[float, float, float, float]:
    return (min(l["x0"] for l in lines), min(l["y0"] for l in lines),
            max(l["x1"] for l in lines), max(l["y1"] for l in lines))


def _spec(kind: str, lines: list[dict], text: str | None = None, first: int | None = None, last: int | None = None) -> dict:
    return {"element_type": kind, "first_word": lines[0]["first_word"] if first is None else first,
            "last_word": lines[-1]["last_word"] if last is None else last, "text": text, "bbox": _union(lines)}


def segment_elements(lines: list[dict], max_words: int = 60) -> list[dict]:
    """Return chunk specs in reading order: {element_type, first_word, last_word, text (override or None), bbox}."""
    kinds = [classify(l) for l in lines]
    specs: list[dict] = []
    consumed: set[int] = set()

    # Table rows, each carrying the nearest header line above the run (a short line without a colon or numeric tail).
    i = 0
    while i < len(lines):
        if kinds[i] == "table_row":
            j = i
            while j < len(lines) and kinds[j] == "table_row":
                j += 1
            header = None
            if i > 0 and kinds[i - 1] == "other" and (i - 1) not in consumed:
                h = lines[i - 1]["text"].split()
                if 2 <= len(h) <= 4 and not is_numeric_like(h[-1]):
                    header = lines[i - 1]
                    consumed.add(i - 1)
            for k in range(i, j):
                prefix = header["text"] + " " if header else ""
                specs.append(_spec("table_row", [lines[k]], text=prefix + lines[k]["text"]))
                consumed.add(k)
            i = j
        else:
            i += 1

    # Fields: one child chunk per field.
    for idx, kind in enumerate(kinds):
        if kind == "field":
            specs.append(_spec("field", [lines[idx]]))
            consumed.add(idx)

    # Paragraphs and headings: consecutive remaining lines of similar height; footers dropped.
    group: list[dict] = []

    def flush() -> None:
        if not group:
            return
        n_words = sum(len(l["text"].split()) for l in group)
        if len(group) == 1 and n_words <= MAX_HEADING_WORDS:
            specs.append(_spec("heading", group))
        elif n_words <= max_words:
            specs.append(_spec("paragraph", group))
        else:                                              # long paragraph: split into word windows
            first, last = group[0]["first_word"], group[-1]["last_word"]
            for a, b in window_ranges(last - first + 1, max_words, 0):
                specs.append(_spec("paragraph", group, first=first + a, last=first + b))
        group.clear()

    for idx, line in enumerate(lines):
        if idx in consumed or kinds[idx] == "footer":
            flush()
            continue
        if group and abs(_height(line) - _height(group[0])) / _height(group[0]) > HEIGHT_TOLERANCE:
            flush()
        group.append(line)
    flush()

    return sorted(specs, key=lambda s: (s["first_word"], s["last_word"]))