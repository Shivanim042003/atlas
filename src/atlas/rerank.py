"""Page rerankers applied to the top fused pages.

- FeatureReranker: a small logistic model over page-level features (query coverage on the whole page, entity and
  bigram coverage, branch ranks). It is trained on the dev split only (see train_feature_reranker) and the weights
  are a JSON file recorded with the run.
- CrossEncoderReranker: wraps a cross-encoder (sentence-transformers) behind the same interface. The scoring
  function is injectable so the wrapper is testable without a model; real model runs happen where the model can
  be downloaded.

Rerankers see page text only for pages that passed the authorization mask.
"""
from __future__ import annotations

import json
import math
from collections import Counter
from pathlib import Path
from typing import Callable, Protocol

import numpy as np

from .textutil import content_stems, raw_tokens, tokenize

FEATURES = ["fused_norm", "inv_rank", "dense_rrf", "lexical_rrf", "page_cov", "best_chunk_cov", "entity_cov",
            "bigram_cov", "score_gap"]


class PageReranker(Protocol):
    name: str

    def score(self, query: str, pages: list[dict], page_text: Callable[[dict], list[str]], idf: Callable[[str], float]) -> list[float]: ...


def _entity_tokens(query: str) -> list[str]:
    toks = raw_tokens(query)
    return [t.lower() for i, t in enumerate(toks) if (t[:1].isupper() and i > 0) or any(c.isdigit() for c in t)]


def page_features(query: str, pages: list[dict], page_text: Callable[[dict], list[str]], idf: Callable[[str], float]) -> np.ndarray:
    """One feature row per candidate page (same order as `pages`)."""
    q_stems = list(dict.fromkeys(content_stems(query)))
    q_tokens = tokenize(query)
    q_bigrams = set(zip(q_tokens, q_tokens[1:]))
    ents = _entity_tokens(query)
    q_weight = sum(idf(s) for s in q_stems) or 1.0
    top = pages[0]["fused_score"] if pages else 1.0
    rows = []
    for rank, p in enumerate(pages, 1):
        chunks = page_text(p)
        page_stems = set(content_stems(" ".join(chunks)))
        page_toks = tokenize(" ".join(chunks))
        page_bi = set(zip(page_toks, page_toks[1:]))
        page_tok_set = set(page_toks)
        best = 0.0
        for c in chunks:
            cs = set(content_stems(c))
            best = max(best, sum(idf(s) for s in q_stems if s in cs) / q_weight)
        br = p.get("branches", {})
        rows.append([
            p["fused_score"] / top if top else 0.0, 1.0 / rank,
            br.get("dense", {}).get("rrf", 0.0) * 60, br.get("lexical", {}).get("rrf", 0.0) * 60,
            sum(idf(s) for s in q_stems if s in page_stems) / q_weight, best,
            (sum(e in page_tok_set for e in ents) / len(ents)) if ents else 0.0,
            (len(q_bigrams & page_bi) / len(q_bigrams)) if q_bigrams else 0.0,
            (top - p["fused_score"]) / top if top else 0.0,
        ])
    return np.asarray(rows, dtype=np.float64)


class FeatureReranker:
    def __init__(self, weights: list[float], bias: float, mean: list[float], scale: list[float], meta: dict | None = None):
        self.w, self.b = np.asarray(weights), float(bias)
        self.mean, self.scale = np.asarray(mean), np.asarray(scale)
        self.meta = meta or {}
        self.name = "feature-logreg-v1"

    def score(self, query, pages, page_text, idf):
        if not pages:
            return []
        x = (page_features(query, pages, page_text, idf) - self.mean) / self.scale
        return (x @ self.w + self.b).tolist()

    def to_json(self) -> dict:
        return {"features": FEATURES, "weights": self.w.tolist(), "bias": self.b, "mean": self.mean.tolist(),
                "scale": self.scale.tolist(), "meta": self.meta}

    def save(self, path: Path) -> None:
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        Path(path).write_text(json.dumps(self.to_json(), indent=2), encoding="utf-8")

    @classmethod
    def load(cls, path: Path) -> "FeatureReranker":
        d = json.loads(Path(path).read_text(encoding="utf-8"))
        if d["features"] != FEATURES:
            raise ValueError("reranker weights were trained with a different feature set")
        return cls(d["weights"], d["bias"], d["mean"], d["scale"], d.get("meta"))


def fit_logistic(x: np.ndarray, y: np.ndarray, l2: float = 1.0, iters: int = 200) -> tuple[np.ndarray, float]:
    """L2-regularized logistic regression by Newton iterations (numpy only)."""
    n, d = x.shape
    w, b = np.zeros(d), 0.0
    xa = np.hstack([x, np.ones((n, 1))])
    theta = np.zeros(d + 1)
    reg = np.eye(d + 1) * l2
    reg[-1, -1] = 0.0
    for _ in range(iters):
        z = xa @ theta
        p = 1.0 / (1.0 + np.exp(-np.clip(z, -30, 30)))
        grad = xa.T @ (p - y) + reg @ theta
        h = (xa * (p * (1 - p))[:, None]).T @ xa + reg + 1e-6 * np.eye(d + 1)
        step = np.linalg.solve(h, grad)
        theta -= step
        if np.abs(step).max() < 1e-8:
            break
    return theta[:-1], float(theta[-1])


def train_feature_reranker(groups: list[tuple[np.ndarray, np.ndarray]], l2: float = 1.0, meta: dict | None = None) -> FeatureReranker:
    """groups: per question, (feature rows for candidate pages, 0/1 labels). Questions without the gold page among
    the candidates still contribute negatives."""
    x = np.vstack([g[0] for g in groups])
    y = np.concatenate([g[1] for g in groups])
    mean, scale = x.mean(0), x.std(0)
    scale[scale < 1e-9] = 1.0
    w, b = fit_logistic((x - mean) / scale, y, l2)
    return FeatureReranker(w.tolist(), b, mean.tolist(), scale.tolist(), meta)


class CrossEncoderReranker:
    """Scores (query, page text) pairs with a cross-encoder. `scorer(pairs) -> list[float]` is injectable."""

    def __init__(self, model_name: str = "cross-encoder/ms-marco-MiniLM-L-6-v2", scorer: Callable | None = None,
                 max_words: int = 200):
        self.model_name, self.max_words, self._scorer = model_name, max_words, scorer
        self.name = f"cross-encoder:{model_name}"

    def _load(self):
        if self._scorer is None:
            try:
                from sentence_transformers import CrossEncoder
            except ImportError as exc:
                raise RuntimeError("cross-encoder reranking needs `pip install sentence-transformers` and a model "
                                   "download; run it where Hugging Face is reachable") from exc
            model = CrossEncoder(self.model_name)      # load once, not on every query
            self._scorer = lambda pairs: model.predict(pairs).tolist()
        return self._scorer

    def score(self, query, pages, page_text, idf):
        if not pages:
            return []
        pairs = [(query, " ".join(" ".join(page_text(p)).split()[: self.max_words])) for p in pages]
        return [float(s) for s in self._load()(pairs)]


def make_reranker(cfg, artifacts_dir: Path | None = None) -> PageReranker | None:
    kind = cfg.reranker
    if kind == "none":
        return None
    if kind == "feature":
        if not cfg.reranker_weights:
            raise ValueError("retrieval.reranker = 'feature' needs retrieval.reranker_weights (a trained JSON file)")
        return FeatureReranker.load(Path(cfg.reranker_weights))
    if kind == "cross_encoder":
        return CrossEncoderReranker(cfg.reranker_model or "cross-encoder/ms-marco-MiniLM-L-6-v2")
    raise ValueError(f"unknown retrieval.reranker {kind!r}")


def idf_from_counts(df: Counter, n_pages: int) -> Callable[[str], float]:
    return lambda s: math.log(1 + (n_pages - df.get(s, 0) + 0.5) / (df.get(s, 0) + 0.5))