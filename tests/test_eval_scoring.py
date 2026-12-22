import importlib.util
from pathlib import Path

import pytest

SPEC = importlib.util.spec_from_file_location("eval_finance", Path(__file__).resolve().parents[1] / "scripts" / "eval_finance.py")
ev = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(ev)


@pytest.mark.parametrize("answer,gold,expected", [
    ("Kroger's total sales were $147.642 billion", "147,642", True),       # exact rescale of a long figure
    ("sales were 147,642 million", "147,642", True),
    ("sales were $147.6 billion", "147,642", True),                        # faithful rounding
    ("sales were $147.7 billion", "147,642", False),
    ("total 1,476,420", "147,642", False),                                 # a figure must match as a whole number
    ("sales 21,893.5 million", "21,893", False),
    ("revenue 13.95%", "3.9", False),
    ("revenue 3.9% vs 4.9%", "3.9", True),
    ("January 31, 2026", "January 31, 2026", True),
    ("Walmart earned more", "Walmart", True),
])
def test_contains(answer, gold, expected):
    assert ev.contains(answer, gold) is expected


def test_comparison_scores_the_first_named_company():
    q = {"kind": "comparison", "gold": ["Walmart"], "lose": "Costco", "need": "any"}
    assert ev.correct(q, "Walmart ($713B) is higher than Costco ($275B).")
    assert not ev.correct(q, "Costco is higher than Walmart")
    assert not ev.correct(q, None)