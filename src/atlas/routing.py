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


_FIRST_PERSON = {"our", "ours", "we", "us"}
# Company names that are also everyday words ("a three-year revenue target"). They count as a company only when
# the question capitalises them ("Target's net sales").
_AMBIGUOUS = {"target"}


def route_documents(question: str, doc_ids: list[str], max_words: int = 3, own: str = "") -> list[str] | None:
    """Documents (from doc_ids) whose company the question names, or None when it names none.

    own: the company that owns this Atlas (e.g. "northbridge"). A question that says "our", "we" or "us" also
    searches the own company's documents the caller is allowed to see. If it says "our" and the caller can see
    none of them, only the other named companies are searched, or nothing at all (the answer is then "not found",
    exactly as for any question without evidence)."""
    keys: dict[str, list[str]] = {}
    for d in doc_ids:
        k = company_key(d)
        if len(k) >= 3:
            keys.setdefault(k, []).append(d)
    words = _WORD.findall(question.lower())
    original = re.findall(r"[A-Za-z0-9]+", question)
    named: set[str] = set()
    for i in range(len(words)):
        for n in range(1, max_words + 1):
            gram = "".join(words[i:i + n])
            if len(words[i:i + n]) == n and gram in keys:
                if n == 1 and gram in _AMBIGUOUS and not (len(original) == len(words) and original[i][:1].isupper()):
                    continue
                named.add(gram)
    own_key = re.sub(r"[^a-z0-9]", "", own.lower())
    if own_key and _FIRST_PERSON & set(words):
        named.add(own_key)
        if own_key not in keys:
            keys[own_key] = []
    if not named:
        return None
    return sorted(d for k in named for d in keys.get(k, []))


def company_tokens(question: str, routed: list[str] | None, max_words: int = 3) -> set[str]:
    """Words of the question that spell a company the search was routed to ("Home", "Depot"). The search was limited to
    that company's own documents, so such a word need not also appear in the retrieved pages' text: a financial
    statement page says "Net sales", not "Home Depot"."""
    if not routed:
        return set()
    keys = {company_key(d) for d in routed}
    words = _WORD.findall(question.lower())
    out: set[str] = set()
    for i in range(len(words)):
        for n in range(1, max_words + 1):
            if len(words[i:i + n]) == n and "".join(words[i:i + n]) in keys:
                out.update(words[i:i + n])
    return out


_COMPARISON_WORDS = {"higher", "lower", "more", "less", "than", "versus", "vs", "compared", "compare", "comparison",
                     "bigger", "larger", "smaller", "greater", "fewer", "which", "whose", "or",
                     "highest", "lowest", "most", "least", "largest", "smallest", "earned", "had", "has", "have", "did", "does"}


def focused_query(question: str, own_docs: list[str], all_routed: list[str]) -> str:
    """The question as one company's search should see it: without the other companies' names or comparison words,
    so that "Which had higher net sales, Target or Home Depot?" searches Home Depot's documents for "net sales"."""
    own = {company_key(d) for d in own_docs}
    others = [d for d in all_routed if company_key(d) not in own]
    drop = company_tokens(question, others) - company_tokens(question, own_docs)
    words = re.findall(r"[A-Za-z0-9]+(?:['\u2019][A-Za-z]+)?", question)
    kept = [w for w in words if re.sub(r"['\u2019].*$", "", w).lower() not in drop
            and w.lower() not in _COMPARISON_WORDS]
    out = " ".join(kept)
    return out if len(kept) >= 2 else question