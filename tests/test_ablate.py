import json

import atlas.ablate as ab

from conftest import make_cfg


def test_ablation_runner_smoke(tmp_path, corpus_dir, monkeypatch):
    monkeypatch.setattr(ab, "RRF_GRID", [{"weight_dense": 1.0, "rrf_k": 60}, {"weight_dense": 2.0, "rrf_k": 60}])
    cfg = make_cfg(tmp_path)
    cfg.paths.corpus_dir = str(corpus_dir)
    cfg.paths.state_dir = str(tmp_path / "data" / "state")
    out = tmp_path / "abl"
    p = ab.run_ablations(cfg, out)
    assert set(p["variants"]) == {"baseline", "layout", "layout+context", "parent", "layout+parent", "rrf_tuned", "reranker", "combined"}
    assert all(v["leaks"] == 0 for v in p["variants"].values())
    assert p["variants"]["baseline"]["heldout_top1_vs_baseline"] == {"fixed": 0, "broken": 0}
    meta = json.loads((out / "rerankers" / "reranker.json").read_text(encoding="utf-8"))["meta"]
    assert meta["trained_on"] == "dev"
    assert (out / "ablations.md").exists() and "| baseline |" in (out / "ablations.md").read_text(encoding="utf-8")