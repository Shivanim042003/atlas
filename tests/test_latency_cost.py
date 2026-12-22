import json

import httpx

from atlas.answer import make_answerer
from atlas.config import AnswerCfg
from atlas.service import Atlas
from conftest import fresh_atlas

import importlib.util
from pathlib import Path

_spec = importlib.util.spec_from_file_location("latency_cost", Path(__file__).resolve().parents[1] / "scripts" / "latency_cost.py")
lc = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(lc)


def test_percentile_is_nearest_rank():
    assert lc.percentile([], 50) == 0.0
    assert lc.percentile([5], 95) == 5
    assert lc.percentile([1, 2, 3, 4], 50) == 2
    assert lc.percentile([1, 2, 3, 4, 5, 6, 7, 8, 9, 10], 95) == 10


def test_summary_costs_tokens_at_the_given_prices():
    rows = [{"wall_ms": 100, "model_calls": 1, "prompt_tokens": 1000, "completion_tokens": 100},
            {"wall_ms": 10, "model_calls": 0, "prompt_tokens": 0, "completion_tokens": 0}]
    s = lc.summarize(rows, price_in=0.4, price_out=0.8)
    assert s["model_calls"] == 1 and s["prompt_tokens"] == 1000
    assert abs(s["cost_total_usd"] - (1000 * 0.4 + 100 * 0.8) / 1e6) < 1e-9
    assert s["with_model_call"]["n"] == 1 and s["without_model_call"]["n"] == 1
    assert "per 1,000 queries" in lc.report(s, "m")


def test_measure_records_usage_for_every_model_call(tmp_path, corpus_dir, questions):
    def handler(request):
        body = {"choices": [{"message": {"content": json.dumps({"answer": None, "lines": []})}}],
                "usage": {"prompt_tokens": 120, "completion_tokens": 7}}
        return httpx.Response(200, json=body)
    base = fresh_atlas(tmp_path, corpus_dir)
    cfg = base.cfg
    cfg.answer = AnswerCfg(backend="llm_grounded", base_url="http://localhost:11434/v1", model="m",
                           llm_groups=["demo"], fallback_on_error=True, max_retries=0)
    transport = lc.RecordingTransport(httpx.MockTransport(handler))
    atlas = Atlas(cfg, answerer=make_answerer(cfg.answer, transport))
    qs = [q for q in questions if q["access_group"] == "demo"][:4]
    rows = lc.measure(atlas, transport, [{"qid": i, "kind": "x", "question": q["question"]} for i, q in enumerate(qs)], ["demo"])
    assert len(rows) == 4
    assert sum(r["model_calls"] for r in rows) == len(transport.calls) > 0
    assert all(r["prompt_tokens"] == 120 * r["model_calls"] for r in rows)
    assert all(r["wall_ms"] > 0 for r in rows)
