import numpy as np

from atlas.rerank import CrossEncoderReranker, FeatureReranker, fit_logistic, train_feature_reranker, FEATURES
from atlas.retrieve import Retriever
from atlas.service import Atlas

from conftest import make_cfg


def test_fit_logistic_separates():
    rng = np.random.default_rng(0)
    x = np.vstack([rng.normal(1, 0.5, (100, 3)), rng.normal(-1, 0.5, (100, 3))])
    y = np.array([1] * 100 + [0] * 100, dtype=float)
    w, b = fit_logistic(x, y)
    assert ((x @ w + b > 0) == (y > 0)).mean() > 0.97


def test_feature_reranker_roundtrip(tmp_path):
    rng = np.random.default_rng(1)
    groups = [(rng.random((5, len(FEATURES))), np.array([1, 0, 0, 0, 0.0])) for _ in range(30)]
    r = train_feature_reranker(groups, meta={"trained_on": "dev"})
    r.save(tmp_path / "w.json")
    r2 = FeatureReranker.load(tmp_path / "w.json")
    assert r2.meta == {"trained_on": "dev"} and np.allclose(r.w, r2.w)


def test_cross_encoder_wrapper_with_stub():
    seen = []
    ce = CrossEncoderReranker(scorer=lambda pairs: seen.extend(pairs) or [float(len(t)) for _, t in pairs], max_words=3)
    pages = [{"doc_id": "a", "page": 1}, {"doc_id": "b", "page": 1}]
    texts = {"a": ["one two three four five"], "b": ["x"]}
    out = ce.score("q", pages, lambda p: texts[p["doc_id"]], lambda s: 1.0)
    assert out == [len("one two three"), 1.0] and seen[0][1] == "one two three"


def test_missing_cross_encoder_dependency_message():
    ce = CrossEncoderReranker(model_name="nope")
    try:
        import sentence_transformers  # noqa: F401
    except ImportError:
        try:
            ce.score("q", [{"doc_id": "a", "page": 1}], lambda p: ["t"], lambda s: 1.0)
        except RuntimeError as e:
            assert "sentence-transformers" in str(e)
        else:
            raise AssertionError("expected RuntimeError")


class Flip:
    name = "flip"
    def score(self, query, pages, page_text, idf):
        return [float(i) for i in range(len(pages))]   # reverses the head


def test_rerank_reorders_head_only_and_respects_authorization(tmp_path, corpus_dir, questions):
    cfg = make_cfg(tmp_path); cfg.paths.corpus_dir = str(corpus_dir); cfg.retrieval.rerank_top_pages = 4
    a = Atlas(cfg); a.ingest_corpus()
    base = a.retriever.search(questions[0]["question"], ["demo"])
    flip = Retriever(a.index, cfg.retrieval, a.encoder, reranker=Flip()).search(questions[0]["question"], ["demo"])
    n = min(4, len(base.pages))
    assert [(p["doc_id"], p["page"]) for p in flip.pages[:n]] == [(p["doc_id"], p["page"]) for p in reversed(base.pages[:n])]
    assert [p["rank"] for p in flip.pages] == list(range(1, len(flip.pages) + 1))
    restricted = {d["doc_id"] for d in a.store.list_documents(["restricted"]) if d["access_group"] == "restricted"}
    assert not any(p["doc_id"] in restricted for p in flip.pages)