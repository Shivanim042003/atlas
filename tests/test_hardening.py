import json
import shutil
import threading

import pytest
from fastapi.testclient import TestClient

from atlas.api import RateLimiter, create_app, load_tokens
from atlas.service import Atlas

from conftest import fresh_atlas, make_cfg


@pytest.fixture
def client(tmp_path, corpus_dir):
    a = fresh_atlas(tmp_path, corpus_dir)
    return TestClient(create_app(a.cfg, a, tokens={})), a


def q_for(questions, group="demo"):
    return next(q for q in questions if q["kind"] == "answerable" and q["access_group"] == group)


# ---- API limits and errors
def test_input_validation(client):
    c, _ = client
    assert c.post("/query", json={"question": "x" * 2001}).status_code == 422
    assert c.post("/query", json={"question": "hi", "doc_id": "../../etc/passwd"}).status_code == 422
    assert c.post("/query", json={"question": "  "}).status_code == 422
    assert c.post("/query", json={"question": "hi"}, headers={"X-Atlas-Groups": ",".join(f"g{i}" for i in range(20))}).status_code == 422
    assert c.get("/pages/doc_000/abc.png").status_code == 422


def test_unhandled_error_is_generic(client, monkeypatch):
    c, a = client
    monkeypatch.setattr(a.retriever, "search", lambda *x, **k: (_ for _ in ()).throw(RuntimeError("secret /var/db path")))
    r = TestClient(c.app, raise_server_exceptions=False).post("/query", json={"question": "hello there"})
    assert r.status_code == 500 and r.json() == {"detail": "internal error"} and "secret" not in r.text


def test_security_headers(client):
    c, _ = client
    r = c.get("/health")
    assert r.headers["x-content-type-options"] == "nosniff" and r.headers["cache-control"] == "no-store"
    assert r.json()["auth"] == "dev-header"


# ---- token mode
def test_token_mode(tmp_path, corpus_dir, questions):
    a = fresh_atlas(tmp_path, corpus_dir)
    c = TestClient(create_app(a.cfg, a, tokens={"tok-demo": ["demo"], "tok-all": ["demo", "restricted"]}))
    q = q_for(questions, "restricted")
    assert c.post("/query", json={"question": q["question"]}).status_code == 401
    assert c.post("/query", json={"question": q["question"]}, headers={"Authorization": "Bearer nope"}).status_code == 401
    # the group header cannot elevate a token
    r = c.post("/query", json={"question": q["question"]}, headers={"Authorization": "Bearer tok-demo", "X-Atlas-Groups": "restricted"})
    assert r.status_code == 200 and not any(e["doc_id"] == q["doc_id"] for e in r.json()["evidence"])
    r = c.post("/query", json={"question": q["question"]}, headers={"Authorization": "Bearer tok-all"})
    assert r.status_code == 200 and r.json()["answer"] in q["answers"]
    assert c.get(f"/pages/{q['doc_id']}/1.png", headers={"Authorization": "Bearer tok-demo"}).status_code == 404
    assert c.get(f"/pages/{q['doc_id']}/1.png", headers={"Authorization": "Bearer tok-all"}).status_code == 200
    assert c.get("/health").json()["auth"] == "token"


def test_require_auth_refuses_open_start(tmp_path, corpus_dir, monkeypatch):
    a = fresh_atlas(tmp_path, corpus_dir)
    monkeypatch.setenv("ATLAS_REQUIRE_AUTH", "1")
    with pytest.raises(RuntimeError):
        create_app(a.cfg, a, tokens={})
    assert load_tokens(None) == {}
    with pytest.raises(ValueError):
        load_tokens('["not", "a", "map"]')


def test_rate_limit(tmp_path, corpus_dir):
    a = fresh_atlas(tmp_path, corpus_dir)
    c = TestClient(create_app(a.cfg, a, tokens={}, rate_limit=3))
    codes = [c.get("/documents").status_code for _ in range(5)]
    assert codes == [200, 200, 200, 429, 429]
    t = [0.0]
    lim = RateLimiter(1, clock=lambda: t[0])
    assert lim.allow("a") and not lim.allow("a") and lim.allow("b")
    t[0] = 61
    assert lim.allow("a")


# ---- concurrency
def test_concurrent_queries_and_deletes_are_safe(tmp_path, corpus_dir, questions):
    a = fresh_atlas(tmp_path, corpus_dir)
    c = TestClient(create_app(a.cfg, a, tokens={}))
    qs = [q for q in questions if q["kind"] == "answerable" and q["access_group"] == "demo"][:6]
    victim = next(d["doc_id"] for d in a.store.list_documents(["demo"]) if d["doc_id"] not in {q["doc_id"] for q in qs})
    errors = []

    def worker(i):
        try:
            for q in qs:
                r = c.post("/query", json={"question": q["question"], "use_cache": i % 2 == 0})
                assert r.status_code == 200
        except Exception as exc:  # noqa: BLE001
            errors.append(repr(exc))

    def deleter():
        try:
            assert c.delete(f"/documents/{victim}").status_code == 200
        except Exception as exc:  # noqa: BLE001
            errors.append(repr(exc))

    threads = [threading.Thread(target=worker, args=(i,)) for i in range(6)] + [threading.Thread(target=deleter)]
    [t.start() for t in threads]; [t.join() for t in threads]
    assert not errors
    assert a.store.residuals(victim) == {k: 0 for k in a.store.residuals(victim)}


# ---- ingest failure injection
def corpus_copy(tmp_path, corpus_dir, n=6):
    dst = tmp_path / "c"
    dst.mkdir()
    docs = sorted(d for d in corpus_dir.iterdir() if (d / "meta.json").exists())[:n]
    for d in docs:
        shutil.copytree(d, dst / d.name)
    return dst, [d.name for d in docs]


def test_corrupt_page_fails_that_document_only(tmp_path, corpus_dir):
    dst, names = corpus_copy(tmp_path, corpus_dir)
    (dst / names[1] / "pages" / "001.png").write_bytes(b"this is not a png")
    cfg = make_cfg(tmp_path); cfg.paths.corpus_dir = str(dst)
    a = Atlas(cfg)
    res = {r["doc_id"]: r for r in a.ingest_corpus()}
    assert res[names[1]]["status"] == "failed"
    assert all(res[n]["status"] != "failed" for n in names if n != names[1])
    assert a.store.residuals(names[1])["chunks"] == 0                    # no partial data left behind
    (dst / names[1] / "pages" / "001.png").write_bytes((corpus_dir / names[1] / "pages" / "001.png").read_bytes())
    again = {r["doc_id"]: r for r in a.ingest_corpus()}
    assert again[names[1]]["status"] == "ingested"                       # repairs on re-run


def test_crash_mid_ingest_resumes(tmp_path, corpus_dir, monkeypatch):
    dst, names = corpus_copy(tmp_path, corpus_dir, 4)
    cfg = make_cfg(tmp_path); cfg.paths.corpus_dir = str(dst)
    a = Atlas(cfg)
    real = a.store.replace_document_data
    calls = {"n": 0}

    def flaky(*args, **kw):
        calls["n"] += 1
        if calls["n"] == 3:
            raise KeyboardInterrupt("simulated crash")              # not an Exception: bypasses the failed-state handler
        return real(*args, **kw)
    monkeypatch.setattr(a.store, "replace_document_data", flaky)
    with pytest.raises(KeyboardInterrupt):
        a.ingest_corpus()
    monkeypatch.setattr(a.store, "replace_document_data", real)
    states = {d["doc_id"]: d["state"] for d in a.store.list_documents(["demo", "restricted"])}
    assert "ready" not in {states.get(names[2])}                         # the interrupted document is not served
    a2 = Atlas(cfg)
    a2.ingest_corpus()
    assert {d["doc_id"]: d["state"] for d in a2.store.list_documents(["demo", "restricted"])} == {n: "ready" for n in names}


def test_empty_page_does_not_break_document(tmp_path, corpus_dir):
    from PIL import Image
    dst, names = corpus_copy(tmp_path, corpus_dir, 3)
    page = dst / names[0] / "pages" / "001.png"
    Image.new("L", Image.open(page).size, 255).save(page)               # blank page
    ocr = dst / names[0] / "ocr"
    if ocr.exists():
        for f in ocr.glob("*001*"):
            f.write_text(json.dumps({"lines": []}), encoding="utf-8")
    cfg = make_cfg(tmp_path, "tesseract"); cfg.paths.corpus_dir = str(dst)
    import shutil as sh
    if sh.which("tesseract") is None:
        pytest.skip("tesseract not installed")
    res = {r["doc_id"]: r for r in Atlas(cfg).ingest_corpus()}
    assert res[names[0]]["status"] in ("ingested", "failed") and res[names[1]]["status"] == "ingested"