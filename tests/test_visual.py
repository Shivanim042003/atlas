import hashlib
import json

import numpy as np
import pytest

from atlas.config import load_config
from atlas.service import Atlas
from atlas.synth import generate_corpus
from atlas.textutil import iou
from atlas.visual import read_badge

from conftest import ROOT


class StubVisual:
    """Deterministic stand-in: a page vector is a hash of its bytes; the query vector is set by the test."""
    name, dim = "stub-visual", 16

    def __init__(self):
        self.target = None

    @staticmethod
    def _vec(b: bytes):
        v = np.random.default_rng(int(hashlib.sha256(b).hexdigest()[:8], 16)).normal(size=16)
        return (v / np.linalg.norm(v)).astype(np.float32)

    def encode_images(self, images):
        return np.vstack([self._vec(b) for b in images])

    def encode_query(self, text):
        return self._vec(self.target if self.target is not None else text.encode())


@pytest.fixture(scope="module")
def vcorpus(tmp_path_factory):
    d = tmp_path_factory.mktemp("vc") / "corpus"
    generate_corpus(d, 5, 12, 0.25, visual_fraction=1.0)
    return d


def vqs(corpus):
    return [json.loads(l) for l in (corpus / "questions.jsonl").read_text(encoding="utf-8").splitlines() if l]


def vcfg(tmp, corpus, backend="extractive+pixel", visual=False):
    cfg = load_config(ROOT / "configs" / "slice.toml")
    cfg.paths.corpus_dir, cfg.paths.state_dir, cfg.paths.artifacts_dir = str(corpus), str(tmp / "s"), str(tmp / "a")
    cfg.ingest.ocr_source = "provided"
    cfg.answer.backend = backend
    return cfg


def test_default_corpus_has_no_visual_questions(corpus_dir, questions):
    assert not any(q["evidence_type"] == "visual" for q in questions)


def test_visual_questions_labelled(vcorpus):
    vis = [q for q in vqs(vcorpus) if q["evidence_type"] == "visual"]
    assert vis and all(q["visual_dependency"] == "visual_required" and q["answers"][0] in
                       {"green", "red", "amber", "blue"} for q in vis)


@pytest.mark.parametrize("noise", [0.0, 0.6])
def test_read_badge_matches_labels(tmp_path, noise):
    d = tmp_path / "c"
    generate_corpus(d, 5, 8, 0.0, visual_fraction=1.0, noise_level=noise)
    for q in [q for q in vqs(d) if q["evidence_type"] == "visual"]:
        png = (d / q["doc_id"] / "pages" / f"{q['answer_page']:03d}.png").read_bytes()
        color, bbox = read_badge(png)
        assert color == q["answers"][0] and iou(bbox, q["gold_bbox"]) >= 0.5


def test_non_badge_page_returns_none(vcorpus):
    q = next(q for q in vqs(vcorpus) if q["evidence_type"] == "visual")
    assert read_badge((vcorpus / q["doc_id"] / "pages" / "001.png").read_bytes()) is None


def test_end_to_end_pixel_answer_and_text_only_abstains(tmp_path, vcorpus):
    q = next(q for q in vqs(vcorpus) if q["evidence_type"] == "visual" and q["access_group"] == "demo")
    a = Atlas(vcfg(tmp_path / "p", vcorpus)); a.ingest_corpus()
    r = a.query(q["question"], ["demo"], use_cache=False)
    assert r["answer"] == q["answers"][0] and r["answer_method"] == "pixel:badge_color"
    assert r["validation"] == {"structural_ok": True, "semantic_ok": True}
    assert r["citations"][0]["page"] == q["answer_page"] and iou(r["citations"][0]["bbox"], q["gold_bbox"]) >= 0.5
    t = Atlas(vcfg(tmp_path / "t", vcorpus, backend="extractive")); t.ingest_corpus()
    rt = t.query(q["question"], ["demo"], use_cache=False)
    assert rt["answer"] != q["answers"][0]       # text-only cannot read the badge (it may abstain or guess)


def test_pixel_answerer_cannot_cross_authorization(tmp_path, vcorpus):
    q = next(q for q in vqs(vcorpus) if q["evidence_type"] == "visual" and q["access_group"] == "restricted")
    a = Atlas(vcfg(tmp_path, vcorpus)); a.ingest_corpus()
    r = a.query(q["question"], ["demo"], use_cache=False)
    assert not r["answer"] or r["citations"][0]["doc_id"] != q["doc_id"]


def test_visual_index_modes_and_deletion(tmp_path, vcorpus):
    stub = StubVisual()
    cfg = vcfg(tmp_path, vcorpus)
    cfg.ingest.visual_encoder = "stub"
    a = Atlas(cfg, visual_encoder=stub); a.ingest_corpus()
    assert len(a.visual_index) == len(a.store.ready_page_vectors())
    q = next(q for q in vqs(vcorpus) if q["evidence_type"] == "visual" and q["access_group"] == "demo")
    stub.target = (vcorpus / q["doc_id"] / "pages" / "002.png").read_bytes()
    res = a.retriever.search("anything", ["demo"], None, "visual")
    assert (res.pages[0]["doc_id"], res.pages[0]["page"]) == (q["doc_id"], 2) and res.evidence
    restricted = {d["doc_id"] for d in a.store.list_documents(["restricted"]) if d["access_group"] == "restricted"}
    assert not any(p["doc_id"] in restricted for p in a.retriever.search("x", ["demo"], None, "visual").pages)
    cfg.retrieval.weight_visual = 1.0                       # visual branch joins hybrid fusion
    h = a.retriever.search(q["question"], ["demo"], None, "hybrid")
    assert any("visual" in p["branches"] for p in h.pages)
    counts = a.delete_document(q["doc_id"])
    assert counts["page_vectors"] > 0 and a.store.residuals(q["doc_id"])["page_vectors"] == 0


def test_visual_mode_without_index_is_an_error(tmp_path, vcorpus):
    a = Atlas(vcfg(tmp_path, vcorpus)); a.ingest_corpus()
    with pytest.raises(ValueError):
        a.retriever.search("x", ["demo"], None, "visual")


def test_visual_encoder_mismatch_detected(tmp_path, vcorpus):
    cfg = vcfg(tmp_path, vcorpus)
    cfg.ingest.visual_encoder = "stub"
    a = Atlas(cfg, visual_encoder=StubVisual()); a.ingest_corpus()
    other = StubVisual(); other.name = "other"
    assert Atlas(cfg, visual_encoder=other).index_mismatch


def test_matrix_runner(tmp_path, vcorpus):
    from atlas.matrix import run_matrix
    cfg = vcfg(tmp_path, vcorpus, backend="extractive")
    cfg.paths.state_dir = str(tmp_path / "data" / "state")
    p = run_matrix(cfg, tmp_path / "m", visual_encoder=StubVisual())
    a, b, c = (p["variants"][k] for k in "ABC")
    assert b["visual_required_anls"] == 1.0 and a["visual_required_anls"] < 1.0
    assert b["text_sufficient_anls"] >= a["text_sufficient_anls"] - 1e-9
    assert a["leaks"] == b["leaks"] == c["leaks"] == 0
    assert "visual_questions_visual_only_page_r1" in c
    sweep = c["visual_weight_sweep"]
    assert [r["weight_visual"] for r in sweep][0] == 0.0 and "heldout" in sweep[0]
    assert "Visual branch weight" in (tmp_path / "m" / "matrix.md").read_text(encoding="utf-8")
    skipped = run_matrix(cfg, tmp_path / "m2", try_real=False)
    assert skipped["variants"]["C"]["skipped"] == "not requested"
    assert "| C | skipped" in (tmp_path / "m2" / "matrix.md").read_text(encoding="utf-8")


def test_as_tensor_accepts_tensor_or_output_object():
    from types import SimpleNamespace
    from atlas.visual import as_tensor
    arr = np.ones(3)
    assert as_tensor(arr) is arr
    assert as_tensor(SimpleNamespace(pooler_output=arr)) is arr