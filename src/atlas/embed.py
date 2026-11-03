"""A deterministic hashing encoder used as the slice's dense text encoder.

It maps words and character n-grams into a fixed-size vector. It is not a learned
semantic model: it captures surface similarity, including partial matches that survive
OCR noise. The Encoder interface lets a sentence-transformer replace it without touching
the rest of the pipeline.
"""
from __future__ import annotations

import hashlib

import numpy as np

from .textutil import tokenize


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
