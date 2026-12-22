$ErrorActionPreference = "Stop"
function Write-File($p,$c){ $d=Split-Path $p; if($d -and !(Test-Path $d)){New-Item -ItemType Directory -Force $d|Out-Null}; $bom = -not $p.EndsWith(".toml"); [IO.File]::WriteAllText((Join-Path $PWD $p),$c,(New-Object Text.UTF8Encoding $bom)) }
Write-File 'src/atlas/routing.py' @'
"""Company routing: when a question names a company, search only that company's documents.

Many filings share boilerplate ("our disclosure controls were effective"), so a question such as "Who is the CEO of
Kroger?" can match another company's page equally well. The company name is the strongest signal in the question,
so it narrows the search before ranking. Only documents the caller is authorized to see are considered, so routing
never reveals that an unauthorized document exists.

A document's company key is its doc_id without the trailing year part: "homedepot_fy2025" -> "homedepot",
"walmart_fy2026" -> "walmart". A question names it when its words, joined without spaces, spell the key
("Home Depot", "home-depot", "HomeDepot" all match; "targeted" does not match "target").
"""
from __future__ import annotations

import re

_YEAR_SUFFIX = re.compile(r"[_\-]?(fy)?\d{2,4}([_\-].*)?$", re.IGNORECASE)
_WORD = re.compile(r"[a-z0-9]+")


def company_key(doc_id: str) -> str:
    return re.sub(r"[^a-z0-9]", "", _YEAR_SUFFIX.sub("", doc_id.lower()))


def route_documents(question: str, doc_ids: list[str], max_words: int = 3) -> list[str] | None:
    """Documents (from doc_ids) whose company the question names, or None when it names none."""
    keys: dict[str, list[str]] = {}
    for d in doc_ids:
        k = company_key(d)
        if len(k) >= 3:
            keys.setdefault(k, []).append(d)
    words = _WORD.findall(question.lower())
    named: set[str] = set()
    for i in range(len(words)):
        for n in range(1, max_words + 1):
            gram = "".join(words[i:i + n])
            if len(words[i:i + n]) == n and gram in keys:
                named.add(gram)
    if not named:
        return None
    return sorted(d for k in named for d in keys[k])

'@
Write-File 'src/atlas/index.py' @'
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

'@
Write-File 'src/atlas/visual.py' @'
"""Visual pathway: page-image embeddings for retrieval, and a pixel reader for image-only answers.

- VisualEncoder: page images and text queries into one vector space (SigLIP-style). The real adapter needs
  `pip install torch transformers` and a model download, so it only runs where Hugging Face is reachable.
  Tests use a stub; nothing here claims real-model quality.
- VisualIndex: page vectors with the same authorization mask as the text index.
- read_badge: a deliberately narrow stand-in for a vision-language model. It finds the saturated coloured blob on a
  page and names its colour. It answers only "what color is the ... badge" questions and exists so that the
  pixel-only question type can be answered, cited and evaluated end to end without a downloaded model.
"""
from __future__ import annotations

import io
from typing import Protocol

import numpy as np
from PIL import Image

NAMED_COLORS = {"green": (40, 170, 70), "red": (205, 40, 40), "amber": (240, 170, 20), "blue": (40, 90, 200)}
SATURATION_MIN, MIN_PIXELS = 70, 150
DENSITY_WINDOW, DENSITY_MIN = 7, 0.7


def _dense(mask: np.ndarray, w: int) -> np.ndarray:
    """Fraction of True pixels in a w x w window around each pixel (integral image)."""
    pad = np.pad(mask.astype(np.float32), w // 2)
    ii = np.pad(pad.cumsum(0).cumsum(1), ((1, 0), (1, 0)))
    h, wd = mask.shape
    s = ii[w:w + h, w:w + wd] - ii[:h, w:w + wd] - ii[w:w + h, :wd] + ii[:h, :wd]
    return s / (w * w)


class VisualEncoder(Protocol):
    name: str
    dim: int

    def encode_images(self, images: list[bytes]) -> np.ndarray: ...
    def encode_query(self, text: str) -> np.ndarray: ...


def as_tensor(out):
    """transformers 4.x returns a tensor from get_*_features; newer releases return a model-output object whose
    pooler_output holds the projected embedding. Accept both."""
    return out.pooler_output if hasattr(out, "pooler_output") else out


class SiglipEncoder:
    """SigLIP via transformers (e.g. google/siglip-base-patch16-224). Unverified in the build sandbox."""

    def __init__(self, model_name: str = "google/siglip-base-patch16-224"):
        try:
            import torch
            from transformers import AutoModel, AutoProcessor
        except ImportError as exc:
            raise RuntimeError("visual retrieval needs `pip install torch transformers pillow`") from exc
        self._torch = torch
        self.model = AutoModel.from_pretrained(model_name).eval()
        self.processor = AutoProcessor.from_pretrained(model_name)
        self.name = f"siglip:{model_name}"
        self.dim = int(self.encode_images([_probe_png()]).shape[-1])      # measured, not read from the config

    @staticmethod
    def _norm(x):
        return x / np.maximum(np.linalg.norm(x, axis=1, keepdims=True), 1e-9)

    def encode_images(self, images: list[bytes]) -> np.ndarray:
        pics = [Image.open(io.BytesIO(b)).convert("RGB") for b in images]
        out = []
        with self._torch.no_grad():
            for i in range(0, len(pics), 8):
                inputs = self.processor(images=pics[i:i + 8], return_tensors="pt")
                out.append(as_tensor(self.model.get_image_features(**inputs)).cpu().numpy())
        return self._norm(np.vstack(out)).astype(np.float32)

    def encode_query(self, text: str) -> np.ndarray:
        with self._torch.no_grad():
            inputs = self.processor(text=[text], padding="max_length", return_tensors="pt")
            vec = as_tensor(self.model.get_text_features(**inputs)).cpu().numpy()
        return self._norm(vec)[0].astype(np.float32)


def _probe_png() -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (64, 64), "white").save(buf, "PNG")
    return buf.getvalue()


def make_visual_encoder(kind: str, model: str = "") -> VisualEncoder | None:
    if kind in ("", "none"):
        return None
    if kind == "siglip":
        return SiglipEncoder(model or "google/siglip-base-patch16-224")
    raise ValueError(f"unknown ingest.visual_encoder {kind!r}")


class VisualIndex:
    def __init__(self, rows, dim: int):
        self.keys = [(r["doc_id"], r["page_number"]) for r in rows]
        self.encoders = sorted({r["encoder"] for r in rows})
        self.groups = np.array([r["access_group"] for r in rows], dtype=object)
        self.docs = np.array([k[0] for k in self.keys], dtype=object)
        self.vecs = (np.vstack([np.frombuffer(r["vec"], dtype=np.float32) for r in rows])
                     if rows else np.zeros((0, dim), dtype=np.float32))

    def __len__(self) -> int:
        return len(self.keys)

    def search(self, qvec: np.ndarray, groups: list[str], doc_filter: str | None, k: int) -> list[dict]:
        if not len(self):
            return []
        mask = np.isin(self.groups, list(groups))
        if doc_filter is not None:
            mask &= np.isin(self.docs, [doc_filter] if isinstance(doc_filter, str) else list(doc_filter))
        if not mask.any():
            return []
        scores = np.where(mask, self.vecs @ qvec, -np.inf)
        order = [i for i in np.argsort(-scores, kind="stable")[:k] if np.isfinite(scores[i])]
        return [{"key": self.keys[i], "rank": r, "score": float(scores[i])} for r, i in enumerate(order, 1)]


def read_badge(png: bytes) -> tuple[str, list[float]] | None:
    """Colour name and normalized bbox of the page's saturated blob, or None if the page has none."""
    arr = np.asarray(Image.open(io.BytesIO(png)).convert("RGB"), dtype=np.int16)
    sat = arr.max(axis=2) - arr.min(axis=2)
    mask = _dense(sat > SATURATION_MIN, DENSITY_WINDOW) > DENSITY_MIN   # scan noise is sparse, a badge is solid
    if mask.sum() < MIN_PIXELS:
        return None
    ys, xs = np.nonzero(mask)
    mean = arr[mask].mean(axis=0)
    color = min(NAMED_COLORS, key=lambda c: float(np.linalg.norm(mean - np.asarray(NAMED_COLORS[c]))))
    h, w = mask.shape
    return color, [round(float(xs.min()) / w, 5), round(float(ys.min()) / h, 5),
                   round(float(xs.max() + 1) / w, 5), round(float(ys.max() + 1) / h, 5)]

'@
Write-File 'src/atlas/config.py' @'
from __future__ import annotations

import hashlib
import json
import tomllib
from dataclasses import asdict, dataclass, field, fields
from pathlib import Path
from typing import Any


@dataclass
class Paths:
    corpus_dir: str = "data/corpus"
    state_dir: str = "data/state"
    artifacts_dir: str = "artifacts"


@dataclass
class CorpusCfg:
    seed: int = 7
    n_docs: int = 20
    restricted_fraction: float = 0.2
    profile: str = "slice"            # "slice" or "scale"
    entity_reuse: float = 0.0          # scale profile: fraction of repeated entities
    noise_level: float = 0.0           # 0 = clean scan, 1 = heavy noise/blur/fading
    n_unanswerable: int = 0            # 0 = default rule
    visual_fraction: float = 0.0       # share of invoices with a status badge (pixel-only questions)


@dataclass
class IngestCfg:
    processing_version: str = "slice-v1"
    ocr_source: str = "tesseract"
    ocr_retries: int = 2
    ocr_workers: int = 1               # parallel Tesseract processes; 0 = one per CPU core
    chunking: str = "fixed"            # "fixed" word windows or "layout" (elements: fields, table rows, paragraphs)
    visual_encoder: str = "none"        # none | siglip (page-image embeddings; needs torch + transformers)
    visual_model: str = ""
    layout_context: bool = False        # layout chunking: prefix each element chunk with the page title line
    chunk_words: int = 60
    chunk_overlap_words: int = 0
    embedding_dim: int = 1024          # hashing encoder only; learned encoders define their own
    encoder: str = "hashing"           # "hashing" | "fastembed:<model>" | "sentence-transformers:<model>"
    encoder_query_prefix: str = ""
    encoder_doc_prefix: str = ""
    encoder_batch_size: int = 32


@dataclass
class RetrievalCfg:
    mode: str = "hybrid"
    dense_top_k: int = 120
    lexical_top_k: int = 120
    pages_per_branch: int = 40
    rrf_k: int = 60
    weight_dense: float = 1.0
    weight_lexical: float = 1.0
    evidence_pages: int = 3
    chunks_per_page: int = 2
    max_evidence: int = 6
    parent_expansion: str = "none"      # "none" or "page": add sibling chunks of selected pages as bounded context
    parent_budget_words: int = 150      # extra context words per evidence page
    weight_visual: float = 0.0          # >0 adds the visual branch to hybrid fusion (needs a visual index)
    visual_top_k: int = 40
    reranker: str = "none"             # none | feature | cross_encoder
    reranker_weights: str = ""         # JSON written by train_feature_reranker (feature reranker)
    reranker_model: str = ""           # cross-encoder model name
    rerank_top_pages: int = 10          # fused pages passed to the reranker
    company_routing: bool = False       # a question that names a company searches only that company's documents


@dataclass
class AnswerCfg:
    backend: str = "extractive"
    min_weighted_coverage: float = 0.5
    base_url: str = ""
    model: str = ""
    api_key_env: str = "ATLAS_LLM_API_KEY"
    supports_images: bool = False
    supports_streaming: bool = False
    max_context_tokens: int = 8000
    max_images_per_request: int = 0
    timeout_s: float = 30.0
    max_retries: int = 2
    retry_backoff_s: float = 1.0


@dataclass
class EvalCfg:
    k_values: list[int] = field(default_factory=lambda: [1, 3, 5])
    anls_threshold: float = 0.5
    region_iou_threshold: float = 0.5


@dataclass
class Config:
    paths: Paths = field(default_factory=Paths)
    corpus: CorpusCfg = field(default_factory=CorpusCfg)
    ingest: IngestCfg = field(default_factory=IngestCfg)
    retrieval: RetrievalCfg = field(default_factory=RetrievalCfg)
    answer: AnswerCfg = field(default_factory=AnswerCfg)
    eval: EvalCfg = field(default_factory=EvalCfg)

    @property
    def corpus_dir(self) -> Path:
        return Path(self.paths.corpus_dir)

    @property
    def state_dir(self) -> Path:
        return Path(self.paths.state_dir)

    @property
    def db_path(self) -> Path:
        return self.state_dir / "store.db"

    @property
    def objects_dir(self) -> Path:
        return self.state_dir / "objects"

    @property
    def artifacts_dir(self) -> Path:
        return Path(self.paths.artifacts_dir)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    def fingerprint(self) -> str:
        blob = json.dumps(self.to_dict(), sort_keys=True).encode()
        return hashlib.sha256(blob).hexdigest()[:12]


def _fill(cls, data: dict[str, Any]):
    known = {f.name for f in fields(cls)}
    unknown = set(data) - known
    if unknown:
        raise ValueError(f"unknown keys for {cls.__name__}: {sorted(unknown)}")
    return cls(**data)


def from_dict(data: dict[str, Any]) -> Config:
    return Config(
        paths=_fill(Paths, data.get("paths", {})),
        corpus=_fill(CorpusCfg, data.get("corpus", {})),
        ingest=_fill(IngestCfg, data.get("ingest", {})),
        retrieval=_fill(RetrievalCfg, data.get("retrieval", {})),
        answer=_fill(AnswerCfg, data.get("answer", {})),
        eval=_fill(EvalCfg, data.get("eval", {})),
    )


def load_config(path: str | Path | None = None) -> Config:
    if path is None:
        return Config()
    with open(path, "rb") as fh:
        return from_dict(tomllib.load(fh))

'@
Write-File 'src/atlas/service.py' @'
"""The Atlas service: retrieval + answering + validation + cache + traces behind one object."""
from __future__ import annotations

import hashlib
import json
import threading
import time
import uuid
from pathlib import Path

from .answer import make_answerer, support_check, validate_citation
from .config import Config
from .external import ExternalCallError
from .embed import Encoder, encoder_from_config
from .index import SearchIndex
from .ingest import ingest_corpus, ingest_document
from .retrieve import Retriever
from .routing import route_documents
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
            routed = route_documents(question, visible)
            doc_filter = routed
        result = self.retriever.search(question, groups, doc_filter, mode)
        timings = dict(result.timings_ms)
        mask = self.index.mask(groups)          # coverage weights use authorized-set statistics, not the filter

        t = time.perf_counter()
        abstain_reason, answer, validation, coverage = None, None, {"structural_ok": False, "semantic_ok": False}, 0.0
        transient = False
        if not result.evidence:
            abstain_reason = "no_authorized_evidence"
        else:
            ok, reason, coverage = support_check(question, result.evidence, self.store, self.index, mask,
                                                 self.cfg.answer.min_weighted_coverage,
                                                 self.answerer.capabilities.supports_images)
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
            "routed_to": routed,
            "note": REGION_NOTE,
        }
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
company_routing = true          # a question that names a company searches only that company's filings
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
Write-File 'tests/test_routing.py' @'
from atlas.routing import company_key, route_documents

DOCS = ["costco_fy2026", "homedepot_fy2025", "kroger_fy2026", "target_fy2026", "walmart_fy2026", "walmart_fy2025"]


def test_company_key_strips_year_parts():
    assert company_key("homedepot_fy2025") == "homedepot"
    assert company_key("Walmart-2026") == "walmart"
    assert company_key("home_depot_fy2025") == "homedepot"


def test_names_match_in_several_spellings():
    assert route_documents("Who is the CEO of Kroger?", DOCS) == ["kroger_fy2026"]
    assert route_documents("What did Home Depot report?", DOCS) == ["homedepot_fy2025"]
    assert route_documents("home-depot revenue", DOCS) == ["homedepot_fy2025"]
    assert route_documents("Walmart's total revenues", DOCS) == ["walmart_fy2025", "walmart_fy2026"]


def test_comparison_routes_to_both():
    assert route_documents("Is Costco bigger than Target?", DOCS) == ["costco_fy2026", "target_fy2026"]


def test_no_company_means_no_routing_and_no_partial_word_match():
    assert route_documents("What is the revenue growth?", DOCS) is None
    assert route_documents("Which targeted programs were cut?", DOCS) is None


def test_only_given_documents_are_considered():
    # an unauthorized company is simply absent from the list, so naming it routes nowhere
    assert route_documents("Kroger revenue", ["target_fy2026"]) is None

'@
Write-Host "Company routing installed (src, configs\finance.toml, tests). Done."
