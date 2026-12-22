import json

from fastapi.testclient import TestClient

from atlas.api import create_app
from atlas.evaluate import render_report, run_eval


def test_eval_end_to_end(atlas, tmp_path):
    out = tmp_path / "run"
    m = run_eval(atlas.cfg, out)
    for name in ("metrics.json", "per_question.jsonl", "access_per_question.jsonl", "config_snapshot.json", "env.json"):
        assert (out / name).exists(), name
    assert m["access"]["access_leakage_count"] == 0
    assert m["answers"]["overall"]["unsupported_answer_rate"] == 0.0
    assert set(m["retrieval"]["all"]) == {"dense", "lexical", "hybrid"}
    report = render_report(out)
    assert "Response leakage count: 0" in report and "not comparable to official MP-DocVQA" in report
    assert json.loads((out / "config_snapshot.json").read_text(encoding="utf-8"))["ingest"]["ocr_source"] == "provided"


def _strip_timing(obj):
    """Drop wall-clock fields (anything with 'latency' or '_ms' in its key) so only metrics are compared."""
    if isinstance(obj, dict):
        return {k: _strip_timing(v) for k, v in obj.items() if "latency" not in k and "_ms" not in k}
    return obj


def test_eval_is_reproducible(atlas, tmp_path):
    a = run_eval(atlas.cfg, tmp_path / "a")
    b = run_eval(atlas.cfg, tmp_path / "b")
    for key in ("retrieval", "retrieval_breakdown", "access", "answers", "corpus"):
        assert _strip_timing(a[key]) == _strip_timing(b[key]), key


def test_api(atlas, questions):
    client = TestClient(create_app(atlas.cfg, atlas))
    assert client.get("/health").json()["status"] == "ok"
    assert "Atlas slice viewer" in client.get("/").text
    q = next(q for q in questions if q["access_group"] == "demo" and q["kind"] == "answerable")
    r = client.post("/query", json={"question": q["question"], "use_cache": False})
    assert r.status_code == 200 and r.json()["answer"] in q["answers"]
    assert client.post("/query", json={"question": "  "}).status_code == 422
    assert client.post("/query", json={"question": "x", "mode": "visual"}).status_code == 422
    docs = client.get("/documents").json()
    assert docs and all(d["state"] == "ready" for d in docs)


def test_api_page_access_is_404_not_403(atlas):
    client = TestClient(create_app(atlas.cfg, atlas))
    restricted = atlas.store.list_documents(["restricted"])[0]["doc_id"]
    assert client.get(f"/pages/{restricted}/1.png").status_code == 404
    assert client.get("/pages/doc_nonexistent/1.png").status_code == 404
    ok = client.get(f"/pages/{restricted}/1.png", headers={"X-Atlas-Groups": "restricted"})
    assert ok.status_code == 200 and ok.headers["content-type"] == "image/png"
    assert client.delete(f"/documents/{restricted}").status_code == 404