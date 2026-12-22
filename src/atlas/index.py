"""In-memory dense and BM25 indexes built from the store.

Access control is applied as a mask before any scoring. Corpus statistics (document frequency,
average length) are computed over the authorized subset only, so scores never depend on
documents the caller cannot see.
"""
from __future__ import annotations

import math
from collections import defaultdict

import numpy as np

from .store import Store
from .textutil import tokenize

BM25_K1, BM25_B = 1.5, 0.75


class SearchIndex:
    def __init__(self, rows, dim: int):
        self.chunk_ids = [r["chunk_id"] for r in rows]
        self.index_versions = sorted({r["index_version"] for r in rows})
        self.doc_ids = [r["doc_id"] for r in rows]
        self.pages = [r["page_number"] for r in rows]
        self.groups = np.array([r["access_group"] for r in rows], dtype=object)
        self.docs_arr = np.array(self.doc_ids, dtype=object)
        self.texts = [r["text"] for r in rows]
        self.rows = [dict(r) for r in rows]
        for row in self.rows:
            row.pop("vec", None)
        self.dim = dim
        self.vecs = (np.vstack([np.frombuffer(r["vec"], dtype=np.float32) for r in rows])
                     if rows else np.zeros((0, dim), dtype=np.float32))
        self.doc_lens = np.array([len(tokenize(t)) for t in self.texts], dtype=np.float32)
        self.postings: dict[str, dict[int, int]] = defaultdict(dict)
        for i, text in enumerate(self.texts):
            for tok in tokenize(text):
                self.postings[tok][i] = self.postings[tok].get(i, 0) + 1
        self.index_of = {cid: i for i, cid in enumerate(self.chunk_ids)}

    @classmethod
    def from_store(cls, store: Store, dim: int) -> "SearchIndex":
        return cls(store.ready_chunks(), dim)

    def __len__(self) -> int:
        return len(self.chunk_ids)

    def mask(self, groups: list[str], doc_filter: "str | list[str] | tuple[str, ...] | None" = None) -> np.ndarray:
        m = np.isin(self.groups, list(groups)) if len(self) else np.zeros(0, dtype=bool)
        if doc_filter is not None:
            wanted = [doc_filter] if isinstance(doc_filter, str) else list(doc_filter)
            m = m & np.isin(self.docs_arr, wanted)
        return m

    def dense(self, qvec: np.ndarray, mask: np.ndarray, k: int) -> list[tuple[int, float]]:
        if not mask.any():
            return []
        scores = self.vecs @ qvec
        scores = np.where(mask, scores, -np.inf)
        order = np.argsort(-scores, kind="stable")[:k]
        return [(int(i), float(scores[i])) for i in order if np.isfinite(scores[i])]

    def lexical(self, query: str, mask: np.ndarray, k: int,
                stats_mask: np.ndarray | None = None) -> list[tuple[int, float]]:
        """BM25 over `mask` candidates. Corpus statistics (df, average length) come from `stats_mask`, the
        authorized set; a narrower candidate filter such as one document must not change them."""
        if not mask.any():
            return []
        stats = mask if stats_mask is None else stats_mask
        n_docs = int(stats.sum())
        avgdl = float(self.doc_lens[stats].mean()) or 1.0
        scores = np.zeros(len(self), dtype=np.float64)
        touched = np.zeros(len(self), dtype=bool)
        for term in set(tokenize(query)):
            posting = self.postings.get(term)
            if not posting:
                continue
            idxs = [i for i in posting if mask[i]]
            if not idxs:
                continue
            df = sum(1 for i in posting if stats[i])        # document frequency over the authorized set
            idf = math.log(1 + (n_docs - df + 0.5) / (df + 0.5))
            for i in idxs:
                tf = posting[i]
                denom = tf + BM25_K1 * (1 - BM25_B + BM25_B * self.doc_lens[i] / avgdl)
                scores[i] += idf * tf * (BM25_K1 + 1) / denom
                touched[i] = True
        idx = np.flatnonzero(touched & mask)
        order = idx[np.argsort(-scores[idx], kind="stable")][:k]
        return [(int(i), float(scores[i])) for i in order]

    def vocabulary(self, mask: np.ndarray) -> dict[str, int]:
        """Authorized-subset document frequency per token."""
        out = {}
        for term, posting in self.postings.items():
            df = sum(1 for i in posting if mask[i])
            if df:
                out[term] = df
        return out
