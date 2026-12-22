import importlib.util
import sys
import types

import numpy as np
import pytest

from atlas import embed
from atlas.embed import HashingEncoder, make_encoder
from atlas.service import Atlas, IndexVersionMismatch
from conftest import make_cfg


class FakeEncoder:
    """Deterministic 32-d encoder that records which method was used."""
    dim = 32

    def __init__(self, name="fake:test"):
        self.name, self.calls = name, []

    def _vec(self, text):
        v = np.zeros(self.dim, dtype=np.float32)
        for tok in text.lower().split():
            v[hash(tok) % self.dim] += 1.0  # hash() is process-stable within one run, which is all tests need
        n = np.linalg.norm(v)
        return v / n if n else v

    def encode_query(self, text):
        self.calls.append("query")
        return self._vec(text)

    def encode_documents(self, texts):
        self.calls.append(("docs", len(texts)))
        return np.vstack([self._vec(t) for t in texts]) if texts else np.zeros((0, self.dim), np.float32)


def test_hashing_encoder_interface():
    enc = make_encoder("hashing", 256)
    assert isinstance(enc, HashingEncoder) and enc.dim == 256
    docs = enc.encode_documents(["total amount due", "signed by"])
    assert docs.shape == (2, 256) and np.allclose(np.linalg.norm(docs, axis=1), 1, atol=1e-5)
    assert np.allclose(enc.encode_query("total amount due"), docs[0])
    assert enc.encode_documents([]).shape == (0, 256)


def test_unknown_encoder_rejected():
    for bad in ("nonsense", "fastembed", "magic:model"):
        with pytest.raises(ValueError):
            make_encoder(bad)


@pytest.mark.skipif(importlib.util.find_spec("fastembed") is not None, reason="fastembed installed")
def test_missing_dependency_has_clear_message():
    with pytest.raises(ImportError, match="pip install fastembed"):
        make_encoder("fastembed:BAAI/bge-small-en-v1.5")


def _install_stub(monkeypatch, module_name):
    seen = {"texts": []}
    if module_name == "fastembed":
        class TextEmbedding:
            def __init__(self, model_name):
                seen["model"] = model_name

            def embed(self, texts, batch_size=32):
                seen["texts"] += list(texts)
                for t in texts:
                    yield np.array([len(t), 1.0, 2.0], dtype=np.float32)
        mod = types.SimpleNamespace(TextEmbedding=TextEmbedding)
    else:
        class SentenceTransformer:
            def __init__(self, model):
                seen["model"] = model

            def get_sentence_embedding_dimension(self):
                return 3

            def encode(self, texts, **kw):
                seen["texts"] += list(texts)
                seen["kw"] = kw
                return np.array([[len(t), 1.0, 2.0] for t in texts], dtype=np.float32)
        mod = types.SimpleNamespace(SentenceTransformer=SentenceTransformer)
    monkeypatch.setitem(sys.modules, module_name, mod)
    return seen


@pytest.mark.parametrize("spec,module", [("fastembed:org/m", "fastembed"),
                                         ("sentence-transformers:org/m", "sentence_transformers")])
def test_learned_wrappers_prefix_normalize_and_name(monkeypatch, spec, module):
    seen = _install_stub(monkeypatch, module)
    enc = make_encoder(spec, query_prefix="query: ", doc_prefix="passage: ")
    assert seen["model"] == "org/m" and enc.dim == 3
    assert enc.name.startswith(spec) and "+p" in enc.name           # prefixes are part of the index identity
    q = enc.encode_query("abc")
    d = enc.encode_documents(["abc", "xy"])
    assert "query: abc" in seen["texts"] and "passage: abc" in seen["texts"] and "passage: xy" in seen["texts"]
    assert np.isclose(np.linalg.norm(q), 1) and np.allclose(np.linalg.norm(d, axis=1), 1)
    assert make_encoder(spec).name == spec                           # no prefixes -> plain name
    assert enc.encode_documents([]).shape == (0, 3)


def test_end_to_end_with_injected_encoder(tmp_path, corpus_dir, questions):
    cfg = make_cfg(tmp_path)
    cfg.paths.corpus_dir = str(corpus_dir)
    fake = FakeEncoder()
    atlas = Atlas(cfg, encoder=fake)
    atlas.ingest_corpus()
    assert any(isinstance(c, tuple) and c[0] == "docs" for c in fake.calls)
    assert {r["index_version"] for r in atlas.store.ready_chunks()} == {"fake:test"}
    q = next(q for q in questions if q["kind"] == "answerable")
    r = atlas.query(q["question"], ["demo", "restricted"], use_cache=False, mode="dense")
    assert "query" in fake.calls and r["pages"]


def test_index_mismatch_blocks_search_but_not_reingest(tmp_path, corpus_dir, questions):
    cfg = make_cfg(tmp_path)
    cfg.paths.corpus_dir = str(corpus_dir)
    Atlas(cfg).ingest_corpus()                                       # hashing index
    atlas = Atlas(cfg, encoder=FakeEncoder())                        # different encoder, same store
    assert atlas.index_mismatch and "re-run ingest" in atlas.index_mismatch
    with pytest.raises(IndexVersionMismatch):
        atlas.query(questions[0]["question"], ["demo"])
    statuses = {r["status"] for r in atlas.ingest_corpus()}          # repair path
    assert statuses == {"ingested"}                                  # every doc re-embedded, none skipped
    assert atlas.index_mismatch is None


def test_job_key_changes_with_encoder(tmp_path, corpus_dir):
    from atlas.ingest import content_hash_for, job_key_for
    cfg = make_cfg(tmp_path)
    doc = next(p for p in sorted(corpus_dir.iterdir()) if (p / "meta.json").exists())
    h = content_hash_for(doc, cfg.ingest.ocr_source)
    base = job_key_for(cfg, h)
    assert job_key_for(cfg, h, "fake:test") != job_key_for(cfg, h, "fake:other")
    assert job_key_for(cfg, h, "fake:test") != base
    cfg.ingest.encoder = "fastembed:org/m"
    assert job_key_for(cfg, h) != base                               # config-derived fallback also changes