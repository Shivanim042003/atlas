"""Segment pages.

A filing reports every figure twice: once for the whole company and once per segment (Walmart U.S., Walmart
International, a Costco country). A question that names no segment is about the whole company, so a segment figure is
the wrong answer even when it sits on a cited line. A segment page is recognised by a short heading line such as
"Walmart International Segment" or "Note 11—Segment Reporting". (Counting the lines that mention segments does not
work: the consolidated results page discusses them too. A continuation page has no heading, so it is recognised by
its first lines instead.)
"""
from __future__ import annotations

import re

_HEADING = re.compile(r"^.{0,45}\bSegment\b.{0,20}$")
_NAMES_SEGMENT = re.compile(
    r"(?<!\w)(?:segments?|divisions?|international|domestic|regions?|regional|geograph\w*|u\.s\.|canada|mexico|"
    r"sam'?s club|primary|hd supply|srs|e-?commerce|online|country|countries)(?!\w)", re.I)


def is_segment_page(lines: list[str]) -> bool:
    texts = [" ".join(t.split()) for t in lines]
    # a heading line, or a segment table continuing from the page before (its first lines already talk about segments)
    return any(_HEADING.match(t) for t in texts) or sum("segment" in t.lower() for t in texts[:3]) >= 2


def names_segment(question: str) -> bool:
    return bool(_NAMES_SEGMENT.search(question))