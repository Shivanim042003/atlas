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
