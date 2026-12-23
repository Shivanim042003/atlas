import copy
import json
import shutil
from pathlib import Path

import pytest

from atlas.config import load_config
from atlas.service import Atlas
from atlas.synth import generate_corpus

ROOT = Path(__file__).resolve().parents[1]


def make_cfg(tmp: Path, ocr_source: str = "provided"):
    cfg = load_config(ROOT / "configs" / "slice.toml")
    cfg.paths.corpus_dir = str(tmp / "corpus")
    cfg.paths.state_dir = str(tmp / "state")
    cfg.paths.artifacts_dir = str(tmp / "artifacts")
    cfg.ingest.ocr_source = ocr_source
    return cfg


@pytest.fixture(scope="session")
def corpus_dir(tmp_path_factory):
    d = tmp_path_factory.mktemp("corpus_root") / "corpus"
    generate_corpus(d, 7, 20, 0.2)
    return d


def fresh_atlas(tmp: Path, corpus_dir: Path, ocr_source: str = "provided", only_group: str | None = None):
    cfg = make_cfg(tmp, ocr_source)
    cfg.paths.corpus_dir = str(corpus_dir)
    atlas = Atlas(cfg)
    if only_group is None:
        atlas.ingest_corpus()
    else:
        for d in sorted(corpus_dir.iterdir()):
            if (d / "meta.json").exists() and json.loads((d / "meta.json").read_text(encoding="utf-8"))["access_group"] == only_group:
                atlas.ingest_document(d)
    return atlas


@pytest.fixture(scope="session")
def atlas(tmp_path_factory, corpus_dir):
    return fresh_atlas(tmp_path_factory.mktemp("full"), corpus_dir)


@pytest.fixture(scope="session")
def questions(corpus_dir):
    return [json.loads(l) for l in (corpus_dir / "questions.jsonl").read_text(encoding="utf-8").splitlines() if l]


@pytest.fixture
def mutable_atlas(tmp_path, corpus_dir):
    return fresh_atlas(tmp_path, corpus_dir)


@pytest.fixture
def allow_external(monkeypatch):
    monkeypatch.setenv("ATLAS_ALLOW_EXTERNAL", "1")

@pytest.fixture(autouse=True)
def _clean_atlas_env(monkeypatch):
    """A setting left in the shell (ATLAS_PRODUCTION=1 from running the server) must not change test outcomes."""
    for name in ("ATLAS_PRODUCTION", "ATLAS_REQUIRE_AUTH", "ATLAS_RATE_LIMIT_PER_MIN", "ATLAS_API_TOKENS"):
        monkeypatch.delenv(name, raising=False)
