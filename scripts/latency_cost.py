r"""Time every query and count the tokens the hosted model uses, then report latency percentiles and cost.

    py scripts\latency_cost.py --config configs\finance_llm_run.toml --questions eval\finance_heldout4.json

Needs OPENROUTER_API_KEY and ATLAS_ALLOW_EXTERNAL=1 (the same as an evaluation run). Sends PUBLIC filing text to the
hosted model, one call per question that reaches the reader. The answer cache is off, so every query is a real one.
Prices come from OpenRouter's public model list; give --price-in and --price-out (US dollars per million tokens) to
override them or when offline. Results are written to artifacts\latency_cost.json.

Latency is wall-clock time from the user's request to the response, measured inside the service, on this machine and
this network. Repeat runs vary with the hosted model's load; the report states what was run, not a guarantee.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
import time
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

GROUPS = {"executive": ["public", "strategy", "executive"], "analyst": ["public", "strategy"], "guest": ["public"]}


class RecordingTransport(httpx.BaseTransport):
    """Passes every request through and keeps the `usage` block of each chat-completion response."""

    def __init__(self, inner: httpx.BaseTransport | None = None):
        self.inner = inner or httpx.HTTPTransport()
        self.calls: list[dict] = []

    def handle_request(self, request: httpx.Request) -> httpx.Response:
        started = time.perf_counter()
        resp = self.inner.handle_request(request)
        resp.read()
        usage = {}
        try:
            usage = (json.loads(resp.content) or {}).get("usage") or {}
        except (ValueError, TypeError):
            pass
        self.calls.append({"prompt_tokens": int(usage.get("prompt_tokens") or 0),
                           "completion_tokens": int(usage.get("completion_tokens") or 0),
                           "seconds": time.perf_counter() - started, "status": resp.status_code})
        headers = [(k, v) for k, v in resp.headers.items() if k.lower() not in ("content-encoding", "content-length", "transfer-encoding")]
        return httpx.Response(resp.status_code, headers=headers, content=resp.content, request=request)


def percentile(values: list[float], p: float) -> float:
    """Nearest-rank percentile; 0.0 for an empty list."""
    if not values:
        return 0.0
    ordered = sorted(values)
    return ordered[max(0, math.ceil(p / 100 * len(ordered)) - 1)]


def measure(atlas, transport: RecordingTransport, questions: list[dict], groups: list[str], repeat: int = 1) -> list[dict]:
    rows = []
    for _ in range(repeat):
        for q in questions:
            before = len(transport.calls)
            started = time.perf_counter()
            resp = atlas.query(q["question"], groups, use_cache=False)
            wall = (time.perf_counter() - started) * 1000
            calls = transport.calls[before:]
            rows.append({"qid": q.get("qid"), "kind": q.get("kind"), "abstained": resp["abstained"],
                         "total_ms": resp["timings_ms"].get("total", wall), "wall_ms": wall,
                         "model_calls": len(calls),
                         "prompt_tokens": sum(c["prompt_tokens"] for c in calls),
                         "completion_tokens": sum(c["completion_tokens"] for c in calls)})
    return rows


def summarize(rows: list[dict], price_in: float, price_out: float) -> dict:
    """price_in and price_out are US dollars per million tokens."""
    def lat(rs):
        v = [r["wall_ms"] for r in rs]
        return {"n": len(rs), "p50_ms": round(percentile(v, 50)), "p95_ms": round(percentile(v, 95)),
                "mean_ms": round(sum(v) / len(v)) if v else 0}
    def cost(r):
        return (r["prompt_tokens"] * price_in + r["completion_tokens"] * price_out) / 1e6
    called = [r for r in rows if r["model_calls"]]
    local = [r for r in rows if not r["model_calls"]]
    total_cost = sum(cost(r) for r in rows)
    return {"queries": len(rows), "all": lat(rows), "with_model_call": lat(called), "without_model_call": lat(local),
            "model_calls": sum(r["model_calls"] for r in rows),
            "prompt_tokens": sum(r["prompt_tokens"] for r in rows),
            "completion_tokens": sum(r["completion_tokens"] for r in rows),
            "price_in_per_million": price_in, "price_out_per_million": price_out,
            "cost_total_usd": round(total_cost, 6),
            "cost_per_query_usd": round(total_cost / len(rows), 6) if rows else 0.0,
            "cost_per_model_call_usd": round(total_cost / max(1, len(called)), 6),
            "cost_per_1000_queries_usd": round(1000 * total_cost / len(rows), 2) if rows else 0.0}


def report(s: dict, model: str) -> str:
    a, c, n = s["all"], s["with_model_call"], s["without_model_call"]
    return "\n".join([
        f"Model: {model}. {s['queries']} queries, {s['model_calls']} model calls, "
        f"{s['prompt_tokens']} prompt and {s['completion_tokens']} completion tokens.", "",
        "| Queries | n | p50 | p95 | mean |", "|---|---|---|---|---|",
        f"| all | {a['n']} | {a['p50_ms']} ms | {a['p95_ms']} ms | {a['mean_ms']} ms |",
        f"| reached the model | {c['n']} | {c['p50_ms']} ms | {c['p95_ms']} ms | {c['mean_ms']} ms |",
        f"| answered or refused without the model | {n['n']} | {n['p50_ms']} ms | {n['p95_ms']} ms | {n['mean_ms']} ms |", "",
        f"Price used: ${s['price_in_per_million']} per million prompt tokens, ${s['price_out_per_million']} per million completion tokens.",
        f"Cost: ${s['cost_per_query_usd']} per query on average, ${s['cost_per_model_call_usd']} per model call, "
        f"about ${s['cost_per_1000_queries_usd']} per 1,000 queries."])


def fetch_prices(model: str) -> tuple[float, float] | None:
    try:
        data = httpx.get("https://openrouter.ai/api/v1/models", timeout=30).json().get("data", [])
        for m in data:
            if m.get("id") == model:
                p = m.get("pricing") or {}
                return float(p["prompt"]) * 1e6, float(p["completion"]) * 1e6
    except Exception:
        return None
    return None


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", default="configs/finance_llm_run.toml")
    ap.add_argument("--questions", default=str(ROOT / "eval" / "finance_heldout4.json"))
    ap.add_argument("--role", default="guest", choices=list(GROUPS))
    ap.add_argument("--repeat", type=int, default=1)
    ap.add_argument("--price-in", type=float, default=None)
    ap.add_argument("--price-out", type=float, default=None)
    ap.add_argument("--out", default="artifacts/latency_cost.json")
    args = ap.parse_args(argv)

    from atlas.answer import make_answerer
    from atlas.config import load_config
    from atlas.service import Atlas

    cfg = load_config(args.config)
    transport = RecordingTransport()
    atlas = Atlas(cfg, answerer=make_answerer(cfg.answer, transport))
    questions = json.loads(Path(args.questions).read_text(encoding="utf-8"))
    price_in, price_out = args.price_in, args.price_out
    if price_in is None or price_out is None:
        found = fetch_prices(cfg.answer.model)
        if not found:
            raise SystemExit(f"could not read the price of {cfg.answer.model}; pass --price-in and --price-out (USD per million tokens)")
        price_in, price_out = found
    print(f"{len(questions)} questions x {args.repeat} as {args.role}; this sends public filing text to {cfg.answer.base_url}")
    rows = measure(atlas, transport, questions, GROUPS[args.role], args.repeat)
    s = summarize(rows, price_in, price_out)
    print()
    print(report(s, cfg.answer.model))
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({"summary": s, "rows": rows}, indent=1), encoding="utf-8")
    print(f"\nwrote {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
