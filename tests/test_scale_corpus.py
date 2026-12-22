import hashlib
import json
from pathlib import Path

import pytest

from atlas import synth
from atlas.synth import generate_corpus


def _questions(root: Path):
    return [json.loads(l) for l in (root / "questions.jsonl").read_text(encoding="utf-8").splitlines() if l]


@pytest.fixture(scope="module")
def scale(tmp_path_factory):
    root = tmp_path_factory.mktemp("scale") / "c"
    manifest = generate_corpus(root, 3, 60, 0.2, profile="scale", entity_reuse=0.5, n_unanswerable=8)
    return root, manifest


def test_filter_leaves_no_ambiguous_questions(scale):
    root, manifest = scale
    texts = [q["question"] for q in _questions(root) if q["kind"] == "answerable"]
    assert len(texts) == len(set(texts))
    f = manifest["question_filter"]
    assert f["n_kept"] + f["n_excluded"] == f["n_candidates"]
    assert f["n_kept"] == len(texts)


def test_filter_actually_fires_with_entity_reuse(scale, tmp_path):
    """Negative control: reuse creates ambiguity that the filter removes; no reuse creates none."""
    _, manifest = scale
    assert manifest["question_filter"]["n_excluded"] > 0
    assert all(e["n_documents"] > 1 for e in manifest["question_filter"]["excluded"])
    unique = generate_corpus(tmp_path / "u", 3, 60, 0.2, profile="scale", entity_reuse=0.0, n_unanswerable=8)
    assert unique["question_filter"]["n_excluded"] == 0


def test_excluded_documents_remain_as_distractors(scale):
    root, manifest = scale
    ids = {p.name for p in root.glob("doc_*")}
    assert {e["doc_id"] for e in manifest["question_filter"]["excluded"]} <= ids
    assert len(ids) == 60


def test_unanswerable_entities_absent_from_corpus(scale):
    root, _ = scale
    words = set()
    for p in root.glob("doc_*/ocr/*.json"):
        for line in json.loads(p.read_text(encoding="utf-8"))["lines"]:
            words.update(w["text"].strip(".,:;") for w in line["words"])
    distinctive = [v.split()[0] for v in synth.RESERVED_PLACES + synth.RESERVED_PROJECTS] + \
        synth.RESERVED_FIRST + synth.RESERVED_LAST
    assert not [t for t in distinctive if t in words]
    unans = [q for q in _questions(root) if q["kind"] == "unanswerable"]
    assert len(unans) == 8 and all(q["answers"] == [] for q in unans)


def test_deterministic_and_seed_sensitive(tmp_path):
    a = generate_corpus(tmp_path / "a", 5, 24, 0.2, profile="scale", entity_reuse=0.3)
    b = generate_corpus(tmp_path / "b", 5, 24, 0.2, profile="scale", entity_reuse=0.3)
    c = generate_corpus(tmp_path / "c", 6, 24, 0.2, profile="scale", entity_reuse=0.3)
    assert a["content_sha256"] == b["content_sha256"] != c["content_sha256"]


def test_noise_changes_images_not_labels(tmp_path):
    clean = generate_corpus(tmp_path / "x", 5, 12, 0.2, profile="scale", entity_reuse=0.3, noise_level=0.0)
    noisy = generate_corpus(tmp_path / "y", 5, 12, 0.2, profile="scale", entity_reuse=0.3, noise_level=0.9)
    img = lambda r: hashlib.sha256((r / "doc_000" / "pages" / "001.png").read_bytes()).hexdigest()
    assert img(tmp_path / "x") != img(tmp_path / "y")
    assert (tmp_path / "x" / "questions.jsonl").read_text() == (tmp_path / "y" / "questions.jsonl").read_text()
    assert clean["noise_level"] == 0.0 and noisy["noise_level"] == 0.9


def test_slice_profile_has_no_exclusions_and_fixed_unanswerable(tmp_path):
    m = generate_corpus(tmp_path / "s", 7, 20, 0.2)
    assert m["profile"] == "slice" and m["question_filter"]["n_excluded"] == 0
    assert sum(q["kind"] == "unanswerable" for q in _questions(tmp_path / "s")) == 8


def test_bad_arguments_rejected(tmp_path):
    with pytest.raises(ValueError):
        generate_corpus(tmp_path / "e", 1, 10, 0.2, profile="huge")
    with pytest.raises(ValueError):
        generate_corpus(tmp_path / "e", 1, 10, 0.2, profile="scale", entity_reuse=1.0)
    with pytest.raises(ValueError):
        generate_corpus(tmp_path / "e", 1, 10, 0.2, profile="scale", n_unanswerable=500)