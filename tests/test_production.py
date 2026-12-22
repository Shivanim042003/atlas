"""Production hardening: refuses weak start-up, minimal /health, security headers, bounded limiter memory."""
import pytest
from fastapi.testclient import TestClient

from atlas.api import RateLimiter, create_app
from conftest import fresh_atlas


def test_production_refuses_dev_header_mode(tmp_path, corpus_dir, monkeypatch):
    a = fresh_atlas(tmp_path, corpus_dir)
    monkeypatch.setenv("ATLAS_PRODUCTION", "1")
    with pytest.raises(RuntimeError, match="dev-header"):
        create_app(a.cfg, a, tokens={})


def test_production_with_tokens_has_minimal_health(tmp_path, corpus_dir, monkeypatch):
    a = fresh_atlas(tmp_path, corpus_dir)
    monkeypatch.setenv("ATLAS_PRODUCTION", "1")
    c = TestClient(create_app(a.cfg, a, tokens={"t": ["demo"]}))
    assert c.get("/health").json() == {"status": "ok"}


def test_not_production_health_unchanged(tmp_path, corpus_dir, monkeypatch):
    a = fresh_atlas(tmp_path, corpus_dir)
    monkeypatch.delenv("ATLAS_PRODUCTION", raising=False)
    c = TestClient(create_app(a.cfg, a, tokens={"t": ["demo"]}))
    assert "chunks" in c.get("/health").json()


def test_security_headers_present(tmp_path, corpus_dir):
    a = fresh_atlas(tmp_path, corpus_dir)
    r = TestClient(create_app(a.cfg, a, tokens={})).get("/health")
    assert "frame-ancestors 'none'" in r.headers["content-security-policy"]
    assert r.headers["x-frame-options"] == "DENY" and r.headers["referrer-policy"] == "no-referrer"


def test_rate_limiter_forgets_idle_clients():
    now = [0.0]
    lim = RateLimiter(5, clock=lambda: now[0])
    for i in range(10001):
        lim.allow(f"c{i}")
    now[0] = 120.0
    lim.allow("fresh")
    assert len(lim.hits) < 10
