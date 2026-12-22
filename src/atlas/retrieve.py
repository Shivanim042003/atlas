"""Hybrid retrieval: dense + BM25 chunk lists -> page ranks -> weighted RRF over pages -> evidence.

All branches are mapped to page identities before fusion; chunks are then selected within the
fused page candidates. Every stage records ranks, contributions and timings for the inspector.
"""
from __future__ import annotations

import time
from dataclasses import dataclass, field

from .synonyms import expand_query
from .config import RetrievalCfg
from .embed import Encoder
from .index import SearchIndex
from .rerank import PageReranker, idf_from_counts, make_reranker
from .textutil import content_stems
from .visual import VisualEncoder, VisualIndex

PageKey = tuple[str, int]


@dataclass
class RetrievalResult:
    pages: list[dict] = field(default_factory=list)       # fused page ranking with branch contributions
    evidence: list[dict] = field(default_factory=list)    # selected chunk-level evidence units
    timings_ms: dict[str, float] = field(default_factory=dict)
    mode: str = "hybrid"


def merge_results(parts: "list[RetrievalResult]") -> "RetrievalResult":
    """Combine per-company searches. Pages are interleaved by rank so every company's best page comes first, and
    evidence follows page order, so a size limit later in the pipeline cannot drop one company entirely."""
    pages: list[dict] = []
    for i in range(max((len(p.pages) for p in parts), default=0)):
        for p in parts:
            if i < len(p.pages):
                pages.append(dict(p.pages[i]))
    new_rank: dict[tuple, int] = {}
    for rank, entry in enumerate(pages, 1):
        entry["rank"] = rank
        new_rank[(entry["doc_id"], entry["page"])] = rank
    evidence = [dict(ev) for p in parts for ev in p.evidence]
    for ev in evidence:
        ev["page_rank"] = new_rank.get((ev["doc_id"], ev["page"]), ev["page_rank"])
    evidence.sort(key=lambda ev: (ev["page_rank"], 0 if ev.get("role") == "child" else 1))
    timings: dict[str, float] = {}
    for p in parts:
        for k, v in p.timings_ms.items():
            timings[k] = timings.get(k, 0.0) + v
    return RetrievalResult(pages=pages, evidence=evidence, timings_ms=timings, mode=parts[0].mode)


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
    def __init__(self, index: SearchIndex, cfg: RetrievalCfg, encoder: Encoder, reranker: PageReranker | None = None,
                 visual_index: VisualIndex | None = None, visual_encoder: VisualEncoder | None = None):
        self.index, self.cfg, self.encoder = index, cfg, encoder
        self.visual_index, self.visual_encoder = visual_index, visual_encoder
        self.reranker = reranker if reranker is not None else make_reranker(cfg)
        self._idf_cache: dict = {}
        self._page_chunks: dict[PageKey, list[int]] = {}
        for i in range(len(index)):
            self._page_chunks.setdefault((index.doc_ids[i], index.pages[i]), []).append(i)

    page_is_segment = None            # set by the service: (doc_id, page) -> True for a page reporting one segment

    def search(self, query: str, groups: list[str], doc_filter: str | None = None,
               mode: str | None = None, skip_segments: bool = False) -> RetrievalResult:
        cfg, mode = self.cfg, mode or self.cfg.mode
        if cfg.synonyms:
            query = expand_query(query)
        if mode not in ("dense", "lexical", "hybrid", "visual"):
            raise ValueError(f"unknown retrieval mode {mode!r}")
        timings: dict[str, float] = {}
        t0 = time.perf_counter()
        auth_mask = self.index.mask(groups)                 # authorization first; statistics come from this set
        mask = auth_mask if doc_filter is None else self.index.mask(groups, doc_filter)
        timings["authorize"] = (time.perf_counter() - t0) * 1000

        branches: dict[str, list[tuple[int, float]]] = {}
        weights = {"dense": cfg.weight_dense, "lexical": cfg.weight_lexical, "visual": cfg.weight_visual}
        use_visual = self.visual_index is not None and (mode == "visual" or (mode == "hybrid" and cfg.weight_visual > 0))
        if mode == "visual" and self.visual_index is None:
            raise ValueError("mode 'visual' needs a visual index (ingest.visual_encoder)")
        if mode == "visual":
            weights["visual"] = weights["visual"] or 1.0
        if mode in ("dense", "hybrid"):
            t = time.perf_counter()
            qvec = self.encoder.encode_query(query)
            timings["encode_query"] = (time.perf_counter() - t) * 1000
            t = time.perf_counter()
            branches["dense"] = self.index.dense(qvec, mask, cfg.dense_top_k)
            timings["dense"] = (time.perf_counter() - t) * 1000
        if mode in ("lexical", "hybrid"):
            t = time.perf_counter()
            branches["lexical"] = self.index.lexical(query, mask, cfg.lexical_top_k, stats_mask=auth_mask)
            timings["lexical"] = (time.perf_counter() - t) * 1000

        t = time.perf_counter()
        page_ranks = {name: aggregate_pages(ranked, self.index, cfg.pages_per_branch)
                      for name, ranked in branches.items()}
        if use_visual:
            tv = time.perf_counter()
            qv = self.visual_encoder.encode_query(query)
            page_ranks["visual"] = self.visual_index.search(qv, groups, doc_filter, cfg.visual_top_k)
            timings["visual"] = (time.perf_counter() - tv) * 1000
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
        if self.reranker is not None and pages_sorted:
            t = time.perf_counter()
            pages_sorted = self._rerank(query, pages_sorted, auth_mask, groups)
            timings["rerank"] = (time.perf_counter() - t) * 1000

        t = time.perf_counter()
        chunk_rank = {name: {idx: r for r, (idx, _) in enumerate(ranked, 1)} for name, ranked in branches.items()}
        by_page: dict[PageKey, list[int]] = {}
        for ranks in chunk_rank.values():
            for idx in ranks:
                by_page.setdefault((self.index.doc_ids[idx], self.index.pages[idx]), []).append(idx)
        evidence: list[dict] = []
        chosen = pages_sorted
        if skip_segments and self.page_is_segment is not None:
            # A question about the whole company gets no use from segment pages (they are dropped before answering),
            # so they must not take evidence slots from the consolidated pages ranked just below them.
            chosen = [e for e in pages_sorted if not self.page_is_segment(e["doc_id"], e["page"])] or pages_sorted
        for entry in chosen[: cfg.evidence_pages]:
            candidates = sorted(set(by_page.get((entry["doc_id"], entry["page"]), [])))
            if not candidates:                       # page found only by the visual branch: use its own chunks
                candidates = [i for i in self._page_chunks.get((entry["doc_id"], entry["page"]), []) if auth_mask[i]]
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
        for ev in evidence:
            ev["role"] = "child"
        if cfg.parent_expansion == "page":
            evidence += self._expand_parents(evidence, auth_mask)
        elif cfg.parent_expansion != "none":
            raise ValueError(f"unknown retrieval.parent_expansion {cfg.parent_expansion!r}")
        timings["select_evidence"] = (time.perf_counter() - t) * 1000
        return RetrievalResult(pages=pages_sorted, evidence=evidence, timings_ms=timings, mode=mode)

    def _expand_parents(self, children: list[dict], auth_mask) -> list[dict]:
        """Add sibling chunks from the same (doc, page) as selected children, nearest in reading order first,
        within parent_budget_words per page. Siblings must pass the authorization mask; nothing crosses pages."""
        taken = {c["chunk_id"] for c in children}
        out: list[dict] = []
        for key in dict.fromkeys((c["doc_id"], c["page"]) for c in children):
            anchors = [c["first_word"] for c in children if (c["doc_id"], c["page"]) == key]
            sibs = [i for i in self._page_chunks.get(key, []) if auth_mask[i] and self.index.rows[i]["chunk_id"] not in taken]
            sibs.sort(key=lambda i: (min(abs(self.index.rows[i]["first_word"] - a) for a in anchors), i))
            budget = self.cfg.parent_budget_words
            page_rank = next(c["page_rank"] for c in children if (c["doc_id"], c["page"]) == key)
            for i in sibs:
                row = self.index.rows[i]
                n = len(row["text"].split())
                if n > budget:
                    continue
                budget -= n
                out.append({"chunk_id": row["chunk_id"], "doc_id": row["doc_id"], "page": row["page_number"],
                            "bbox": [row["x0"], row["y0"], row["x1"], row["y1"]], "text": row["text"],
                            "first_word": row["first_word"], "last_word": row["last_word"],
                            "page_rank": page_rank, "fused_score": 0.0, "branch_ranks": {}, "role": "parent"})
        return out

    def _page_idf(self, groups: list[str], auth_mask):
        """Page-level IDF over the authorized set only (cached per group set)."""
        key = tuple(sorted(set(groups)))
        if key not in self._idf_cache:
            df: dict[str, int] = {}
            n_pages = 0
            for page_key, idxs in self._page_chunks.items():
                idxs = [i for i in idxs if auth_mask[i]]
                if not idxs:
                    continue
                n_pages += 1
                for s in set(content_stems(" ".join(self.index.rows[i]["text"] for i in idxs))):
                    df[s] = df.get(s, 0) + 1
            self._idf_cache[key] = idf_from_counts(df, n_pages)
        return self._idf_cache[key]

    def _rerank(self, query: str, pages_sorted: list[dict], auth_mask, groups: list[str]) -> list[dict]:
        n = self.cfg.rerank_top_pages
        head, tail = pages_sorted[:n], pages_sorted[n:]

        page_text, idf = self.page_context(groups, auth_mask)
        scores = self.reranker.score(query, head, page_text, idf)
        for entry, s in zip(head, scores):
            entry["rerank_score"] = round(float(s), 6)
        head = sorted(head, key=lambda e: (-e["rerank_score"], -e["fused_score"], e["doc_id"], e["page"]))
        out = head + tail
        for rank, entry in enumerate(out, 1):
            entry["rank"] = rank
        return out

    def page_context(self, groups: list[str], auth_mask=None):
        """(page_text, idf) callables restricted to the authorized set; used by rerankers and their training."""
        auth_mask = self.index.mask(groups) if auth_mask is None else auth_mask

        def page_text(entry: dict) -> list[str]:
            return [self.index.rows[i]["text"] for i in self._page_chunks.get((entry["doc_id"], entry["page"]), [])
                    if auth_mask[i]]

        return page_text, self._page_idf(groups, auth_mask)