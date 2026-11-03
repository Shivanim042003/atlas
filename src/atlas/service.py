"""The Atlas service: retrieval + answering + validation + cache + traces behind one object."""
from __future__ import annotations

import hashlib
import json
import time
import uuid
from pathlib import Path

from .answer import make_answerer, support_check, validate_citation
from .config import Config
from .embed import HashingEncoder
from .index import SearchIndex
from .ingest import ingest_corpus, ingest_document
from .retrieve import Retriever
from .store import Store

REGION_NOTE = "Highlighted boxes are retrieved regions, not verified answer-supporting regions."


def scope_hash(groups: list[str]) -> str:
    return hashlib.sha256(json.dumps(sorted(set(groups))).encode()).hexdigest()[:12]


class Atlas:
    def __init__(self, cfg: Config, answerer=None, trace_path: Path | None = None):
        self.cfg = cfg
        self.store = Store(cfg.db_path, cfg.objects_dir)
        self.encoder = HashingEncoder(cfg.ingest.embedding_dim)
        self.answerer = answerer or make_answerer(cfg.answer)
        self.trace_path = Path(trace_path) if trace_path else None
        self.index: SearchIndex
        self.retriever: Retriever
        self.reload()

    # ---- lifecycle
    def reload(self) -> None:
        self.index = SearchIndex.from_store(self.store, self.cfg.ingest.embedding_dim)
        self.retriever = Retriever(self.index, self.cfg.retrieval, self.encoder)
        self.corpus_version = self.store.corpus_version()

    def ingest_corpus(self, corpus_dir: Path | None = None) -> list[dict]:
        out = ingest_corpus(self.cfg, self.store, corpus_dir)
        self.reload()
        return out

    def ingest_document(self, doc_dir: Path) -> dict:
        out = ingest_document(self.cfg, self.store, doc_dir, self.encoder)
        self.reload()
        return out

    def delete_document(self, doc_id: str) -> dict:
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

        result = self.retriever.search(question, groups, doc_filter, mode)
        timings = dict(result.timings_ms)
        mask = self.index.mask(groups, doc_filter)

        t = time.perf_counter()
        abstain_reason, answer, validation, coverage = None, None, {"structural_ok": False, "semantic_ok": False}, 0.0
        if not result.evidence:
            abstain_reason = "no_authorized_evidence"
        else:
            ok, reason, coverage = support_check(question, result.evidence, self.store, self.index, mask,
                                                 self.cfg.answer.min_weighted_coverage)
            if not ok:
                abstain_reason = reason
        timings["support_check"] = (time.perf_counter() - t) * 1000

        if abstain_reason is None:
            t = time.perf_counter()
            answer = self.answerer.answer(question, result.evidence, self.store)
            timings["answer"] = (time.perf_counter() - t) * 1000
            if answer.text is None:
                abstain_reason = "no_answer_found"
            else:
                t = time.perf_counter()
                validation = validate_citation(answer, result.evidence, self.store, groups)
                timings["validate"] = (time.perf_counter() - t) * 1000
                if not validation["structural_ok"]:
                    abstain_reason = "citation_invalid_structural"
                elif not validation["semantic_ok"]:
                    abstain_reason = "citation_unsupported"

        abstained = abstain_reason is not None
        citation = None if abstained or not answer else answer.citation
        timings["total"] = (time.perf_counter() - started) * 1000
        response = {
            "request_id": request_id, "question": question, "answer": None if abstained else answer.text,
            "abstained": abstained, "abstain_reason": abstain_reason,
            "citations": [citation] if citation else [], "validation": validation,
            "support_coverage": round(coverage, 4), "mode": mode, "answerer": self.answerer.name,
            "answer_method": answer.method if answer else None,
            "evidence": result.evidence, "pages": result.pages[:10],
            "timings_ms": {k: round(v, 3) for k, v in timings.items()},
            "cache_hit": False, "corpus_version": self.corpus_version, "scope": scope_hash(groups),
            "note": REGION_NOTE,
        }
        if use_cache:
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
        with open(self.trace_path, "a") as fh:
            fh.write(json.dumps(record) + "\n")
