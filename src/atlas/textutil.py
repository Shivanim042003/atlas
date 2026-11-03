"""Tokenization, light stemming, and the ANLS metric."""
from __future__ import annotations

import re

TOKEN_RE = re.compile(r"[A-Za-z0-9]+(?:[-.,'][A-Za-z0-9]+)*")

STOPWORDS = frozenset(
    """a an and are as at be been by did do does for from had has have how i in is it its of on or
    that the their there this to was were what when where which who whom whose why will with would
    about regarding please tell me""".split()
)


def tokenize(text: str) -> list[str]:
    return [m.group(0).lower() for m in TOKEN_RE.finditer(text)]


def raw_tokens(text: str) -> list[str]:
    """Tokens with original casing, used to spot entity-like tokens."""
    return [m.group(0) for m in TOKEN_RE.finditer(text)]


def stem(token: str) -> str:
    """Crude suffix stripping, enough to align 'approved' with 'approve'."""
    t = token.lower()
    for suffix in ("ing", "ed", "es", "s", "e"):
        if t.endswith(suffix) and len(t) - len(suffix) >= 4:
            return t[: -len(suffix)]
    return t


def content_stems(text: str) -> list[str]:
    return [stem(t) for t in tokenize(text) if t not in STOPWORDS]


def is_numeric_like(token: str) -> bool:
    stripped = token.replace("$", "").replace(",", "").replace(".", "").replace("%", "")
    return bool(stripped) and stripped.isdigit()


def levenshtein(a: str, b: str) -> int:
    if a == b:
        return 0
    if not a:
        return len(b)
    if not b:
        return len(a)
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        prev = cur
    return prev[-1]


def normalize_answer(text: str) -> str:
    return " ".join(text.lower().strip().split())


def anls(prediction: str | None, golds: list[str], threshold: float = 0.5) -> float:
    """Average Normalized Levenshtein Similarity for one question (max over gold answers)."""
    if prediction is None:
        return 0.0
    pred = normalize_answer(prediction)
    best = 0.0
    for gold in golds:
        g = normalize_answer(gold)
        denom = max(len(pred), len(g))
        if denom == 0:
            sim = 1.0
        else:
            nl = levenshtein(pred, g) / denom
            sim = 1.0 - nl if nl < threshold else 0.0
        best = max(best, sim)
    return best


def exact_match(prediction: str | None, golds: list[str]) -> bool:
    if prediction is None:
        return False
    return normalize_answer(prediction) in {normalize_answer(g) for g in golds}


def iou(a: tuple[float, float, float, float], b: tuple[float, float, float, float]) -> float:
    ix0, iy0 = max(a[0], b[0]), max(a[1], b[1])
    ix1, iy1 = min(a[2], b[2]), min(a[3], b[3])
    inter = max(0.0, ix1 - ix0) * max(0.0, iy1 - iy0)
    area_a = max(0.0, a[2] - a[0]) * max(0.0, a[3] - a[1])
    area_b = max(0.0, b[2] - b[0]) * max(0.0, b[3] - b[1])
    union = area_a + area_b - inter
    return inter / union if union > 0 else 0.0
