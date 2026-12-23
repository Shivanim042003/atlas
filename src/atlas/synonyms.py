"""Query synonyms for retrieval. Filings use their own words ("team members", "net earnings"); a question uses the
common ones ("employees", "net income"). Appending the filing's wording lets both the lexical and the dense search
reach the right page. Only the search sees the expanded text: the reader and the checks still get the question."""
from __future__ import annotations

import re

# (pattern found in the question, words appended to the search)
GROUPS: list[tuple[re.Pattern, str]] = [
    (re.compile(r"\b(?:employees?|employs?|employed|employ|headcount|workforce|associates?|team members?)\b", re.I),
     "employees associates team members"),
    (re.compile(r"\bnet (?:income|earnings|profit)\b|\bprofit\b", re.I), "net income net earnings"),
    (re.compile(r"\bcapital expenditures?\b|\bcapex\b|\bcapital spending\b", re.I),
     "additions to property and equipment purchases of property and equipment"),
]


def expand_query(query: str) -> str:
    extra = [words for pattern, words in GROUPS if pattern.search(query)]
    if not extra:
        return query
    present = {w.lower() for w in re.findall(r"[A-Za-z]+", query)}
    add = [w for w in " ".join(extra).split() if w.lower() not in present]
    return query if not add else query + " " + " ".join(add)