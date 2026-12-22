"""Dense text encoders behind one interface.

HashingEncoder (default) is deterministic and offline: words and character n-grams hashed into a fixed-size
vector. It is not a learned semantic model; it captures surface similarity. Learned encoders (fastembed or
sentence-transformers) load lazily so the package runs without them. Select with ingest.encoder:

    "hashing"                          uses ingest.embedding_dim
    "fastembed:BAAI/bge-small-en-v1.5"
    "sentence-transformers:BAAI/bge-small-en-v1.5"

Queries and passages are encoded through separate methods because many retrieval models expect different
prefixes (set ingest.encoder_query_prefix / encoder_doc_prefix). The encoder name, which records the model and
prefixes, is stored with every chunk; an index built with one encoder cannot be searched with another.
"""
from __future__ import annotations

import hashlib
import importlib
import os
import time
from typing import Callable, Protocol

import numpy as np

from .external import ExternalCallError, post_json, require_opt_in
from .textutil import tokenize


class Encoder(Protocol):
    name: str
    dim: int

    def encode_query(self, text: str) -> np.ndarray: ...
    def encode_documents(self, texts: list[str]) -> np.ndarray: ...


def _unit(arr: np.ndarray) -> np.ndarray:
    arr = np.asarray(arr, dtype=np.float32)
    norms = np.linalg.norm(arr, axis=-1, keepdims=True)
    return arr / np.where(norms > 0, norms, 1.0)


class HashingEncoder:
    def __init__(self, dim: int = 1024, ngrams: tuple[int, ...] = (3, 4, 5)):
        self.dim = dim
        self.ngrams = ngrams
        self._cache: dict[str, list[tuple[int, float]]] = {}

    @property
    def name(self) -> str:
        return f"hashing-{self.dim}-n{''.join(map(str, self.ngrams))}"

    def _features(self, token: str) -> list[tuple[int, float]]:
        cached = self._cache.get(token)
        if cached is not None:
            return cached
        feats: list[tuple[int, float]] = []
        grams = [(f"w:{token}", 1.0)]
        padded = f"#{token}#"
        for n in self.ngrams:
            for i in range(max(0, len(padded) - n + 1)):
                grams.append((f"c:{padded[i:i + n]}", 0.5))
        for gram, weight in grams:
            h = int.from_bytes(hashlib.blake2b(gram.encode(), digest_size=8).digest(), "big")
            sign = 1.0 if (h >> 63) & 1 else -1.0
            feats.append((h % self.dim, sign * weight))
        self._cache[token] = feats
        return feats

    def encode(self, text: str) -> np.ndarray:
        vec = np.zeros(self.dim, dtype=np.float32)
        for token in tokenize(text):
            for idx, weight in self._features(token):
                vec[idx] += weight
        norm = float(np.linalg.norm(vec))
        if norm > 0:
            vec /= norm
        return vec

    def encode_query(self, text: str) -> np.ndarray:
        return self.encode(text)

    def encode_documents(self, texts: list[str]) -> np.ndarray:
        if not texts:
            return np.zeros((0, self.dim), dtype=np.float32)
        return np.vstack([self.encode(t) for t in texts])


def _tagged(base: str, query_prefix: str, doc_prefix: str) -> str:
    if not (query_prefix or doc_prefix):
        return base
    tag = hashlib.sha1(f"{query_prefix}|{doc_prefix}".encode()).hexdigest()[:6]
    return f"{base}+p{tag}"


class _PrefixedEncoder:
    """Shared prefix and normalization logic; subclasses implement _embed(list[str]) -> array."""

    def __init__(self, scheme: str, model: str, query_prefix: str = "", doc_prefix: str = "", batch_size: int = 32):
        self.model_name, self.query_prefix, self.doc_prefix, self.batch_size = model, query_prefix, doc_prefix, batch_size
        self.name = _tagged(f"{scheme}:{model}", query_prefix, doc_prefix)
        self.dim = 0

    def _embed(self, texts: list[str]) -> np.ndarray:  # pragma: no cover - interface
        raise NotImplementedError

    def encode_query(self, text: str) -> np.ndarray:
        return _unit(self._embed([self.query_prefix + text]))[0]

    def encode_documents(self, texts: list[str]) -> np.ndarray:
        if not texts:
            return np.zeros((0, self.dim), dtype=np.float32)
        return _unit(self._embed([self.doc_prefix + t for t in texts]))


class FastEmbedEncoder(_PrefixedEncoder):
    def __init__(self, model: str, query_prefix: str = "", doc_prefix: str = "", batch_size: int = 32):
        super().__init__("fastembed", model, query_prefix, doc_prefix, batch_size)
        try:
            module = importlib.import_module("fastembed")
        except ImportError as exc:
            raise ImportError("encoder 'fastembed:...' needs the fastembed package: pip install fastembed") from exc
        self._model = module.TextEmbedding(model_name=model)
        self.dim = int(self._embed(["dimension probe"]).shape[-1])

    def _embed(self, texts: list[str]) -> np.ndarray:
        return np.vstack([np.asarray(v, dtype=np.float32) for v in self._model.embed(texts, batch_size=self.batch_size)])


class SentenceTransformerEncoder(_PrefixedEncoder):
    def __init__(self, model: str, query_prefix: str = "", doc_prefix: str = "", batch_size: int = 32):
        super().__init__("sentence-transformers", model, query_prefix, doc_prefix, batch_size)
        try:
            module = importlib.import_module("sentence_transformers")
        except ImportError as exc:
            raise ImportError("encoder 'sentence-transformers:...' needs: pip install sentence-transformers") from exc
        self._model = module.SentenceTransformer(model)
        self.dim = int(self._model.get_sentence_embedding_dimension())

    def _embed(self, texts: list[str]) -> np.ndarray:
        return np.asarray(self._model.encode(texts, batch_size=self.batch_size, convert_to_numpy=True,
                                             normalize_embeddings=True, show_progress_bar=False), dtype=np.float32)


class HostedEmbeddingEncoder(_PrefixedEncoder):
    """OpenAI-compatible /embeddings endpoint. Needs ATLAS_ALLOW_EXTERNAL=1, ATLAS_EMBED_BASE_URL and (usually)
    ATLAS_EMBED_API_KEY in the environment. Sends every chunk's text to that service at ingest, including documents
    in restricted groups; use only where that is acceptable."""

    transport = None            # tests inject an httpx.MockTransport
    sleep = staticmethod(time.sleep)

    def __init__(self, model: str, query_prefix: str = "", doc_prefix: str = "", batch_size: int = 32):
        super().__init__("openai", model, query_prefix, doc_prefix, batch_size)
        require_opt_in("the hosted embedding encoder")
        self.base_url = os.environ.get("ATLAS_EMBED_BASE_URL", "").rstrip("/")
        if not self.base_url:
            raise ValueError("encoder 'openai:<model>' needs ATLAS_EMBED_BASE_URL (for example https://api.openai.com/v1)")
        self.dim = int(self._embed(["dimension probe"]).shape[-1])

    def _embed(self, texts: list[str]) -> np.ndarray:
        headers = {"Content-Type": "application/json"}
        if os.environ.get("ATLAS_EMBED_API_KEY"):
            headers["Authorization"] = "Bearer " + os.environ["ATLAS_EMBED_API_KEY"]
        out: list[list[float]] = []
        for i in range(0, len(texts), self.batch_size):
            batch = texts[i:i + self.batch_size]
            body = post_json(self.base_url + "/embeddings", {"model": self.model_name, "input": batch}, headers,
                             self.transport, sleep=self.sleep)
            try:
                data = sorted(body["data"], key=lambda d: d["index"])
                vecs = [d["embedding"] for d in data]
            except (KeyError, TypeError):
                raise ExternalCallError("unexpected response shape") from None
            if len(vecs) != len(batch):
                raise ExternalCallError("embedding count did not match input count")
            out.extend(vecs)
        return np.asarray(out, dtype=np.float32)


# scheme -> factory(model, query_prefix, doc_prefix, batch_size). Tests and extensions can register more.
ENCODER_FACTORIES: dict[str, Callable[..., Encoder]] = {
    "fastembed": FastEmbedEncoder,
    "sentence-transformers": SentenceTransformerEncoder,
    "openai": HostedEmbeddingEncoder,
}


def encoder_from_config(ingest_cfg) -> Encoder:
    return make_encoder(ingest_cfg.encoder, ingest_cfg.embedding_dim, ingest_cfg.encoder_query_prefix,
                        ingest_cfg.encoder_doc_prefix, ingest_cfg.encoder_batch_size)


def make_encoder(spec: str, hashing_dim: int = 1024, query_prefix: str = "", doc_prefix: str = "",
                 batch_size: int = 32) -> Encoder:
    scheme, _, model = spec.partition(":")
    if scheme == "hashing":
        return HashingEncoder(hashing_dim)
    if scheme not in ENCODER_FACTORIES or not model:
        known = ", ".join(["hashing", *(f"{k}:<model>" for k in ENCODER_FACTORIES)])
        raise ValueError(f"unknown encoder {spec!r}; expected one of: {known}")
    return ENCODER_FACTORIES[scheme](model, query_prefix, doc_prefix, batch_size)