import json

import httpx
import pytest

from atlas.answer import OpenAICompatibleAnswerer
from atlas.config import AnswerCfg
from atlas.embed import HostedEmbeddingEncoder, make_encoder
from atlas.external import ExternalCallError, post_json, require_opt_in
from atlas.service import Atlas

from conftest import make_cfg

OK = httpx.Response(200, json={"choices": [{"message": {"content": "{}"}}]})


def seq(*responses, seen=None):
    it = iter(responses)

    def handler(request):
        if seen is not None:
            seen.append(request)
        r = next(it)
        if isinstance(r, Exception):
            raise r
        return r
    return httpx.MockTransport(handler)


def test_opt_in_required(monkeypatch):
    monkeypatch.delenv("ATLAS_ALLOW_EXTERNAL", raising=False)
    with pytest.raises(PermissionError):
        require_opt_in("x")
    with pytest.raises(PermissionError):
        OpenAICompatibleAnswerer(AnswerCfg(backend="openai_compatible", base_url="http://x", model="m"))
    with pytest.raises(PermissionError):
        make_encoder("openai:text-embedding-3-small")


def test_retries_then_succeeds(allow_external):
    sleeps = []
    t = seq(httpx.Response(429, headers={"retry-after": "3"}), httpx.ConnectError("boom"), httpx.Response(200, json={"ok": 1}))
    assert post_json("http://x", {}, {}, t, retries=2, backoff=1.0, sleep=sleeps.append) == {"ok": 1}
    assert sleeps == [3.0, 2.0]                     # honours Retry-After, then exponential backoff


def test_gives_up_with_safe_message(allow_external):
    t = seq(*[httpx.Response(503, text="secret-key-sk-123 leaked in body")] * 3)
    with pytest.raises(ExternalCallError) as e:
        post_json("http://x", {}, {}, t, retries=2, sleep=lambda s: None)
    assert str(e.value) == "HTTP 503" and "sk-123" not in str(e.value)


def test_client_error_not_retried_and_bad_json(allow_external):
    seen = []
    with pytest.raises(ExternalCallError):
        post_json("http://x", {}, {}, seq(httpx.Response(401), seen=seen), retries=3, sleep=lambda s: None)
    assert len(seen) == 1
    with pytest.raises(ExternalCallError):
        post_json("http://x", {}, {}, seq(httpx.Response(200, text="<html>")), sleep=lambda s: None)


def test_answerer_outage_degrades_to_uncached_abstention(tmp_path, corpus_dir, questions, allow_external):
    cfg = make_cfg(tmp_path); cfg.paths.corpus_dir = str(corpus_dir)
    a = Atlas(cfg); a.ingest_corpus()
    down = OpenAICompatibleAnswerer(AnswerCfg(backend="openai_compatible", base_url="http://x", model="m", max_retries=1),
                                    seq(*[httpx.Response(500)] * 4))
    down.sleep = lambda s: None
    a.answerer = down
    q = next(q for q in questions if q["kind"] == "answerable" and q["access_group"] == "demo")
    r = a.query(q["question"], ["demo"])
    assert r["abstained"] and r["abstain_reason"] == "answerer_unavailable"
    a.answerer = a.__class__(cfg).answerer                  # back to the extractive reader
    r2 = a.query(q["question"], ["demo"])
    assert not r2["cache_hit"] and not r2["abstained"]      # the outage was not cached


def test_hosted_embedder(monkeypatch, allow_external):
    monkeypatch.setenv("ATLAS_EMBED_BASE_URL", "http://embed/v1")
    monkeypatch.setenv("ATLAS_EMBED_API_KEY", "k")
    seen = []

    def handler(request):
        body = json.loads(request.content)
        seen.append((request, body))
        data = [{"index": i, "embedding": [float(len(t)), 1.0, 0.0]} for i, t in enumerate(body["input"])][::-1]
        return httpx.Response(200, json={"data": data})                # out of order on purpose
    monkeypatch.setattr(HostedEmbeddingEncoder, "transport", httpx.MockTransport(handler))
    enc = make_encoder("openai:m", 8, "q: ", "d: ", 2)
    assert enc.dim == 3 and "openai:m" in enc.name
    out = enc.encode_documents(["a", "bb", "ccc"])                      # 2 batches of <=2
    assert out.shape == (3, 3) and out[0, 0] < out[1, 0] < out[2, 0]    # order restored, vectors normalized
    assert seen[-1][0].headers["authorization"] == "Bearer k"
    assert seen[-1][1]["input"] == ["d: ccc"]
    monkeypatch.delenv("ATLAS_EMBED_BASE_URL")
    with pytest.raises(ValueError):
        make_encoder("openai:m")