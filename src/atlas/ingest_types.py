"""Small shared helpers used by ingest and layout."""
from __future__ import annotations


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