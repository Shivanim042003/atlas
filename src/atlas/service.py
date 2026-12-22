"""The Atlas service: retrieval + answering + validation + cache + traces behind one object."""
from __future__ import annotations

import hashlib
import json
import threading
import time
import uuid
from pathlib import Path

from .answer import admits_missing_side, asks_about_future, comparison_covered, make_answerer, segment_page, support_check, validate_citation, years_missing
from .segments import names_segment
from .config import Config
from .external import ExternalCallError
from .embed import Encoder, encoder_from_config
from .index import SearchIndex
from .ingest import ingest_corpus, ingest_document
from .retrieve import Retriever, merge_results
from .routing import company_key, company_tokens, focused_query, route_documents
from .store import Store
from .visual import VisualEncoder, VisualIndex, make_visual_encoder

REGION_NOTE = "Highlighted boxes are retrieved regions, not verified answer-supporting regions."


def scope_hash(groups: list[str]) -> str:
    return hashlib.sha256(json.dumps(sorted(set(groups))).encode()).hexdigest()[:12]


class IndexVersionMismatch(RuntimeError):
    """The stored chunk vectors were built by a different encoder than the one configured."""


class Atlas:
    def __init__(self, cfg: Config, answerer=None, trace_path: Path | None = None, encoder: Encoder | None = None,
                 visual_encoder: VisualEncoder | None = None):
        self.cfg = cfg
        self.store = Store(cfg.db_path, cfg.objects_dir)
        self.encoder = encoder or encoder_from_config(cfg.ingest)
        self.visual_encoder = visual_encoder or make_visual_encoder(cfg.ingest.visual_encoder, cfg.ingest.visual_model)
        self.answerer = answerer or make_answerer(cfg.answer)
        self.trace_path = Path(trace_path) if trace_path else None
        self.lock = threading.RLock()           # one writer or reader at a time: the SQLite connection and index are shared
        self.index: SearchIndex
        self.retriever: Retriever
        self.reload()

    # ---- lifecycle
    def reload(self) -> None:
        with self.lock:
            self._reload()

    def _reload(self) -> None:
        rows = self.store.ready_chunks()
        versions = sorted({r["index_version"] for r in rows})
        self.index_mismatch: str | None = None
        if versions and versions != [self.encoder.name]:
            # Do not build a searchable index from vectors of another encoder; ingest can still repair it.
            self.index_mismatch = (f"stored chunks were embedded with {versions} but the configured encoder is "
                                   f"{self.encoder.name!r}; re-run ingest (the job key changes with the encoder) "
                                   f"or fix ingest.encoder")
            rows = []
        self.index = SearchIndex(rows, self.encoder.dim)
        self.visual_index = None
        if self.visual_encoder is not None and not self.index_mismatch:
            vrows = self.store.ready_page_vectors()
            if vrows and [r["encoder"] for r in vrows[:1]] != [self.visual_encoder.name]:
                self.index_mismatch = (f"stored page vectors came from {sorted({r['encoder'] for r in vrows})} but the "
                                       f"configured visual encoder is {self.visual_encoder.name!r}; re-run ingest")
                self.index = SearchIndex([], self.encoder.dim)
            else:
                self.visual_index = VisualIndex(vrows, self.visual_encoder.dim)
        self.retriever = Retriever(self.index, self.cfg.retrieval, self.encoder,
                                   visual_index=self.visual_index, visual_encoder=self.visual_encoder)
        seg_cache: dict = {}
        self.retriever.page_is_segment = lambda d, p: seg_cache.setdefault((d, p), segment_page(self.store, d, p))
        self.corpus_version = self.store.corpus_version()

    def ingest_corpus(self, corpus_dir: Path | None = None) -> list[dict]:
        with self.lock:
            out = ingest_corpus(self.cfg, self.store, corpus_dir, self.encoder, self.visual_encoder)
        self.reload()
        return out

    def ingest_document(self, doc_dir: Path) -> dict:
        with self.lock:
            out = ingest_document(self.cfg, self.store, doc_dir, self.encoder, None, self.visual_encoder)
        self.reload()
        return out

    def delete_document(self, doc_id: str) -> dict:
        with self.lock:
            counts = self.store.delete_document(doc_id)
        self.reload()
        counts["residuals"] = self.store.residuals(doc_id)
        return counts

    # ---- query
    def _cache_key(self, question: str, groups: list[str], doc_filter: str | None, mode: str) -> str:
        blob = json.dumps({"q": question.strip(), "scope": scope_hash(groups), "doc": doc_filter,
                           "corpus": self.corpus_version, "answerer": self.answerer.name, "mode": mode,
                           "retrieval": self.cfg.to_dict()["retrieval"], "answer": self.cfg.to_dict()["answer"]},
                          sort_keys=True)
        return hashlib.sha256(blob.encode()).hexdigest()

    def query(self, question: str, groups: list[str] | None = None, doc_filter: str | None = None,
              mode: str | None = None, use_cache: bool = True) -> dict:
        with self.lock:
            return self._query(question, groups, doc_filter, mode, use_cache)

    def _query(self, question: str, groups: list[str] | None, doc_filter: str | None,
               mode: str | None, use_cache: bool) -> dict:
        if self.index_mismatch:
            raise IndexVersionMismatch(self.index_mismatch)
        groups = list(groups or ["demo"])
        mode = mode or self.cfg.retrieval.mode
        started = time.perf_counter()
        request_id = uuid.uuid4().hex[:12]
        key = self._cache_key(question, groups, doc_filter, mode)
        if use_cache:
            hit = self.store.cache_get(key)
            if hit:
                hit.update({"request_id": request_id, "cache_hit": True,
                            "timings_ms": {"total": round((time.perf_counter() - started) * 1000, 3)}})
                self._trace(hit)
                return hit

        routed = None
        if doc_filter is None and self.cfg.retrieval.company_routing:
            visible = sorted({str(d) for d in self.index.docs_arr[self.index.mask(groups)]})
            routed = route_documents(question, visible, own=self.cfg.retrieval.own_company)
            doc_filter = routed
        skip_seg = self.cfg.retrieval.skip_segment_pages and not names_segment(question)
        by_company: dict[str, list[str]] = {}
        if routed and self.cfg.retrieval.per_company:
            for d in routed:
                by_company.setdefault(company_key(d), []).append(d)
        if len(by_company) > 1:
            # Several companies named: search each one's documents on its own, so one company's pages cannot crowd
            # out the other's. Same authorization mask for every search; routing only ever lists visible documents.
            parts = [self.retriever.search(focused_query(question, docs, routed), groups, docs, mode, skip_segments=skip_seg)
                     for _, docs in sorted(by_company.items())[: self.cfg.retrieval.per_company_max]]
            result = merge_results(parts)
        else:
            result = self.retriever.search(question, groups, doc_filter, mode, skip_segments=skip_seg)
        timings = dict(result.timings_ms)
        mask = self.index.mask(groups)          # coverage weights use authorized-set statistics, not the filter

        t = time.perf_counter()
        abstain_reason, answer, validation, coverage = None, None, {"structural_ok": False, "semantic_ok": False}, 0.0
        transient = False
        if self.cfg.answer.abstain_on_future and asks_about_future(question):
            abstain_reason = "asks_about_future"
        elif not result.evidence:
            abstain_reason = "no_authorized_evidence"
        else:
            ok, reason, coverage = support_check(question, result.evidence, self.store, self.index, mask,
                                                 self.cfg.answer.min_weighted_coverage,
                                                 self.answerer.capabilities.supports_images,
                                                 company_tokens(question, routed))
            if not ok:
                abstain_reason = reason
        timings["support_check"] = (time.perf_counter() - t) * 1000

        if abstain_reason is None:
            t = time.perf_counter()
            try:
                answer = self.answerer.answer(question, result.evidence, self.store)
            except ExternalCallError:
                answer, transient = None, True
                abstain_reason = "answerer_unavailable"
            timings["answer"] = (time.perf_counter() - t) * 1000
            if answer is None:
                pass
            elif answer.text is None:
                abstain_reason = "no_answer_found"
            else:
                t = time.perf_counter()
                validation = validate_citation(answer, result.evidence, self.store, groups, question)
                timings["validate"] = (time.perf_counter() - t) * 1000
                if not validation["structural_ok"]:
                    abstain_reason = "citation_invalid_structural"
                elif not validation["semantic_ok"]:
                    abstain_reason = "citation_unsupported"
                elif answer.grounding == "llm":
                    cits = [c for c in [answer.citation, *answer.extra_citations] if c]
                    if not names_segment(question):
                        # The question is about the whole company. A figure read from a segment page (Walmart
                        # International, one Costco country) is the wrong answer even though the line is cited.
                        cits = [c for c in cits if not segment_page(self.store, c["doc_id"], c["page"])]
                        if not cits:
                            abstain_reason = "segment_figure_only"
                    if abstain_reason is None and years_missing(question, cits, self.store):
                        abstain_reason = "year_not_in_evidence"
                    if abstain_reason is None and routed:
                        # A question that names several companies needs evidence for each. Without it a model
                        # will compare against a figure it never saw.
                        named = {company_key(d) for d in routed}
                        if len(named) > 1 and (not comparison_covered(named, cits, company_key)
                                               or admits_missing_side(answer.text)):
                            abstain_reason = "comparison_incomplete"

        abstained = abstain_reason is not None
        citation = None if abstained or not answer else answer.citation
        extra = [] if abstained or not answer else list(answer.extra_citations)
        timings["total"] = (time.perf_counter() - started) * 1000
        response = {
            "request_id": request_id, "question": question, "answer": None if abstained else answer.text,
            "abstained": abstained, "abstain_reason": abstain_reason,
            "citations": ([citation] + extra) if citation else [], "validation": validation,
            "support_coverage": round(coverage, 4), "mode": mode, "answerer": self.answerer.name,
            "answer_method": answer.method if answer else None,
            "evidence": result.evidence, "pages": result.pages[:10],
            "timings_ms": {k: round(v, 3) for k, v in timings.items()},
            "cache_hit": False, "corpus_version": self.corpus_version, "scope": scope_hash(groups),
            "routed_to": routed,
            "note": REGION_NOTE,
        }
        if abstained and answer is not None and self.cfg.answer.keep_rejected:
            response["diagnostic"] = {
                "model_reply": answer.raw, "rejected_text": answer.text,
                "cited": [c.get("line_text") for c in [answer.citation, *answer.extra_citations] if c]}
        if use_cache and not transient:         # never cache an outage as an answer
            self.store.cache_put(key, {k: v for k, v in response.items() if k not in ("request_id", "timings_ms")},
                                 [e["doc_id"] for e in result.evidence])
        self._trace(response)
        return response

    def _trace(self, response: dict) -> None:
        if not self.trace_path:
            return
        self.trace_path.parent.mkdir(parents=True, exist_ok=True)
        record = {"ts": time.time(), "request_id": response["request_id"], "scope": response.get("scope"),
                  "mode": response.get("mode"), "abstained": response.get("abstained"),
                  "abstain_reason": response.get("abstain_reason"), "cache_hit": response.get("cache_hit"),
                  "evidence_chunks": [e["chunk_id"] for e in response.get("evidence", [])],
                  "pages": [(p["doc_id"], p["page"], p["fused_score"]) for p in response.get("pages", [])[:5]],
                  "timings_ms": response.get("timings_ms"), "corpus_version": response.get("corpus_version")}
        with open(self.trace_path, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(record) + "\n")