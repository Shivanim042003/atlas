from atlas.config import load_config
from pathlib import Path


def test_segment_pages_lose_their_evidence_slot(atlas):
    r = atlas.retriever.search("total amount due", ["demo"], None, "hybrid")
    top = (r.pages[0]["doc_id"], r.pages[0]["page"])
    assert top in {(e["doc_id"], e["page"]) for e in r.evidence}
    atlas.retriever.page_is_segment = lambda d, p: (d, p) == top
    try:
        kept = atlas.retriever.search("total amount due", ["demo"], None, "hybrid", skip_segments=True)
        assert top not in {(e["doc_id"], e["page"]) for e in kept.evidence}
        assert kept.evidence                                            # the next pages filled the slots
        assert top in {(p["doc_id"], p["page"]) for p in kept.pages}    # the ranking itself is unchanged
        off = atlas.retriever.search("total amount due", ["demo"], None, "hybrid")
        assert top in {(e["doc_id"], e["page"]) for e in off.evidence}  # off unless asked
    finally:
        atlas.retriever.page_is_segment = None


def test_all_segment_pages_still_answer(atlas):
    atlas.retriever.page_is_segment = lambda d, p: True
    try:
        r = atlas.retriever.search("total amount due", ["demo"], None, "hybrid", skip_segments=True)
        assert r.evidence                                               # never an empty result because of the filter
    finally:
        atlas.retriever.page_is_segment = None


def test_finance_llm_config_skips_segment_pages():
    root = Path(__file__).resolve().parents[1]
    assert load_config(root / "configs" / "finance_llm.toml").retrieval.skip_segment_pages
    assert not load_config(root / "configs" / "finance.toml").retrieval.skip_segment_pages