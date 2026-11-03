"""Hybrid retrieval: dense + BM25 chunk lists -> page ranks -> weighted RRF over pages -> evidence.

All branches are mapped to page identities before fusion; chunks are then selected within the
fused page candidates. Every stage records ranks, contributions and timings for the inspector.
"""
from __future__ import annotations

import time
from dataclasses import dataclass, field

from .config import RetrievalCfg
from .embed import HashingEncoder
from .index import SearchIndex

PageKey = tuple[str, int]


@dataclass
class RetrievalResult:
    pages: list[dict] = field(default_factory=list)       # fused page ranking with branch contributions
    evidence: list[dict] = field(default_factory=list)    # selected chunk-level evidence units
    timings_ms: dict[str, float] = field(default_factory=dict)
    mode: str = "hybrid"


def aggregate_pages(ranked: list[tuple[int, float]], index: SearchIndex, limit: int) -> list[dict]:
    """Best-ranked chunk sets each page's rank (deterministic rule, unchanged across comparisons)."""
    seen: dict[PageKey, dict] = {}
    for rank, (idx, score) in enumerate(ranked, 1):
        key = (index.doc_ids[idx], index.pages[idx])
        if key not in seen:
            if len(seen) >= limit:
                break
            seen[key] = {"key": key, "rank": len(seen) + 1, "best_chunk": idx, "score": score, "chunk_rank": rank}
    return list(seen.values())


class Retriever:
    def __init__(self, index: SearchIndex, cfg: RetrievalCfg, encoder: HashingEncoder):
        self.index, self.cfg, self.encoder = index, cfg, encoder

    def search(self, query: str, groups: list[str], doc_filter: str | None = None,
               mode: str | None = None) -> RetrievalResult:
        cfg, mode = self.cfg, mode or self.cfg.mode
        if mode not in ("dense", "lexical", "hybrid"):
            raise ValueError(f"unknown retrieval mode {mode!r}")
        timings: dict[str, float] = {}
        t0 = time.perf_counter()
        mask = self.index.mask(groups, doc_filter)          # authorization first
        timings["authorize"] = (time.perf_counter() - t0) * 1000

        branches: dict[str, list[tuple[int, float]]] = {}
        weights = {"dense": cfg.weight_dense, "lexical": cfg.weight_lexical}
        if mode in ("dense", "hybrid"):
            t = time.perf_counter()
            qvec = self.encoder.encode(query)
            timings["encode_query"] = (time.perf_counter() - t) * 1000
            t = time.perf_counter()
            branches["dense"] = self.index.dense(qvec, mask, cfg.dense_top_k)
            timings["dense"] = (time.perf_counter() - t) * 1000
        if mode in ("lexical", "hybrid"):
            t = time.perf_counter()
            branches["lexical"] = self.index.lexical(query, mask, cfg.lexical_top_k)
            timings["lexical"] = (time.perf_counter() - t) * 1000

        t = time.perf_counter()
        page_ranks = {name: aggregate_pages(ranked, self.index, cfg.pages_per_branch)
                      for name, ranked in branches.items()}
        fused: dict[PageKey, dict] = {}
        for name, pages in page_ranks.items():
            for p in pages:
                entry = fused.setdefault(p["key"], {"doc_id": p["key"][0], "page": p["key"][1],
                                                    "fused_score": 0.0, "branches": {}})
                contribution = weights[name] / (cfg.rrf_k + p["rank"])
                entry["fused_score"] += contribution
                entry["branches"][name] = {"rank": p["rank"], "score": round(p["score"], 4),
                                           "rrf": round(contribution, 6)}
        pages_sorted = sorted(fused.values(), key=lambda e: (-e["fused_score"], e["doc_id"], e["page"]))
        for rank, entry in enumerate(pages_sorted, 1):
            entry["rank"] = rank
            entry["fused_score"] = round(entry["fused_score"], 6)
        timings["fuse"] = (time.perf_counter() - t) * 1000

        t = time.perf_counter()
        chunk_rank = {name: {idx: r for r, (idx, _) in enumerate(ranked, 1)} for name, ranked in branches.items()}
        by_page: dict[PageKey, list[int]] = {}
        for ranks in chunk_rank.values():
            for idx in ranks:
                by_page.setdefault((self.index.doc_ids[idx], self.index.pages[idx]), []).append(idx)
        evidence: list[dict] = []
        for entry in pages_sorted[: cfg.evidence_pages]:
            candidates = sorted(set(by_page.get((entry["doc_id"], entry["page"]), [])))
            scored = []
            for idx in candidates:
                score = sum(weights[n] / (cfg.rrf_k + chunk_rank[n][idx]) for n in chunk_rank if idx in chunk_rank[n])
                scored.append((-score, idx))
            for neg, idx in sorted(scored)[: cfg.chunks_per_page]:
                row = self.index.rows[idx]
                evidence.append({
                    "chunk_id": row["chunk_id"], "doc_id": row["doc_id"], "page": row["page_number"],
                    "bbox": [row["x0"], row["y0"], row["x1"], row["y1"]], "text": row["text"],
                    "first_word": row["first_word"], "last_word": row["last_word"],
                    "page_rank": entry["rank"], "fused_score": round(-neg, 6),
                    "branch_ranks": {n: chunk_rank[n][idx] for n in chunk_rank if idx in chunk_rank[n]},
                })
            if len(evidence) >= cfg.max_evidence:
                break
        evidence = evidence[: cfg.max_evidence]
        timings["select_evidence"] = (time.perf_counter() - t) * 1000
        return RetrievalResult(pages=pages_sorted, evidence=evidence, timings_ms=timings, mode=mode)
