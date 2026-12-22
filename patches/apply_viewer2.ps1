$ErrorActionPreference = "Stop"
function Write-File($p,$c){ $d=Split-Path $p; if($d -and !(Test-Path $d)){New-Item -ItemType Directory -Force $d|Out-Null}; $bom = -not ($p.EndsWith(".toml") -or $p.EndsWith(".json")); [IO.File]::WriteAllText((Join-Path $PWD $p),$c,(New-Object Text.UTF8Encoding $bom)) }
Write-File 'src/atlas/config.py' @'
from __future__ import annotations

import hashlib
import json
import tomllib
from dataclasses import asdict, dataclass, field, fields
from pathlib import Path
from typing import Any


@dataclass
class Paths:
    corpus_dir: str = "data/corpus"
    state_dir: str = "data/state"
    artifacts_dir: str = "artifacts"


@dataclass
class CorpusCfg:
    seed: int = 7
    n_docs: int = 20
    restricted_fraction: float = 0.2
    profile: str = "slice"            # "slice" or "scale"
    entity_reuse: float = 0.0          # scale profile: fraction of repeated entities
    noise_level: float = 0.0           # 0 = clean scan, 1 = heavy noise/blur/fading
    n_unanswerable: int = 0            # 0 = default rule
    visual_fraction: float = 0.0       # share of invoices with a status badge (pixel-only questions)


@dataclass
class IngestCfg:
    processing_version: str = "slice-v1"
    ocr_source: str = "tesseract"
    ocr_retries: int = 2
    ocr_workers: int = 1               # parallel Tesseract processes; 0 = one per CPU core
    chunking: str = "fixed"            # "fixed" word windows or "layout" (elements: fields, table rows, paragraphs)
    visual_encoder: str = "none"        # none | siglip (page-image embeddings; needs torch + transformers)
    visual_model: str = ""
    layout_context: bool = False        # layout chunking: prefix each element chunk with the page title line
    chunk_words: int = 60
    chunk_overlap_words: int = 0
    embedding_dim: int = 1024          # hashing encoder only; learned encoders define their own
    encoder: str = "hashing"           # "hashing" | "fastembed:<model>" | "sentence-transformers:<model>"
    encoder_query_prefix: str = ""
    encoder_doc_prefix: str = ""
    encoder_batch_size: int = 32


@dataclass
class RetrievalCfg:
    mode: str = "hybrid"
    dense_top_k: int = 120
    lexical_top_k: int = 120
    pages_per_branch: int = 40
    rrf_k: int = 60
    weight_dense: float = 1.0
    weight_lexical: float = 1.0
    evidence_pages: int = 3
    chunks_per_page: int = 2
    max_evidence: int = 6
    parent_expansion: str = "none"      # "none" or "page": add sibling chunks of selected pages as bounded context
    parent_budget_words: int = 150      # extra context words per evidence page
    weight_visual: float = 0.0          # >0 adds the visual branch to hybrid fusion (needs a visual index)
    visual_top_k: int = 40
    reranker: str = "none"             # none | feature | cross_encoder
    reranker_weights: str = ""         # JSON written by train_feature_reranker (feature reranker)
    reranker_model: str = ""           # cross-encoder model name
    rerank_top_pages: int = 10          # fused pages passed to the reranker
    company_routing: bool = False       # a question that names a company searches only that company's documents
    own_company: str = ""               # company key of the organization using Atlas; "our"/"we" questions include its documents


@dataclass
class AnswerCfg:
    backend: str = "extractive"
    min_weighted_coverage: float = 0.5
    abstain_on_future: bool = False     # refuse questions about the future or predictions (documents record the past)
    base_url: str = ""
    model: str = ""
    api_key_env: str = "ATLAS_LLM_API_KEY"
    supports_images: bool = False
    supports_streaming: bool = False
    max_context_tokens: int = 8000
    max_images_per_request: int = 0
    timeout_s: float = 30.0
    max_retries: int = 2
    retry_backoff_s: float = 1.0


@dataclass
class UiCfg:
    title: str = "Atlas slice viewer"
    subtitle: str = ("Synthetic 20-document corpus · hybrid retrieval · extractive baseline reader. Highlighted regions "
                     "are retrieved regions, not verified answer-supporting regions.")
    placeholder: str = "Ask about a document, e.g. What is the total amount due on invoice INV-…?"
    scopes: list[str] = field(default_factory=lambda: ["demo", "demo,restricted"])   # caller scopes the viewer offers
    default_scope: str = "demo"


@dataclass
class EvalCfg:
    k_values: list[int] = field(default_factory=lambda: [1, 3, 5])
    anls_threshold: float = 0.5
    region_iou_threshold: float = 0.5


@dataclass
class Config:
    paths: Paths = field(default_factory=Paths)
    corpus: CorpusCfg = field(default_factory=CorpusCfg)
    ingest: IngestCfg = field(default_factory=IngestCfg)
    retrieval: RetrievalCfg = field(default_factory=RetrievalCfg)
    answer: AnswerCfg = field(default_factory=AnswerCfg)
    eval: EvalCfg = field(default_factory=EvalCfg)
    ui: UiCfg = field(default_factory=UiCfg)

    @property
    def corpus_dir(self) -> Path:
        return Path(self.paths.corpus_dir)

    @property
    def state_dir(self) -> Path:
        return Path(self.paths.state_dir)

    @property
    def db_path(self) -> Path:
        return self.state_dir / "store.db"

    @property
    def objects_dir(self) -> Path:
        return self.state_dir / "objects"

    @property
    def artifacts_dir(self) -> Path:
        return Path(self.paths.artifacts_dir)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    def fingerprint(self) -> str:
        blob = json.dumps(self.to_dict(), sort_keys=True).encode()
        return hashlib.sha256(blob).hexdigest()[:12]


def _fill(cls, data: dict[str, Any]):
    known = {f.name for f in fields(cls)}
    unknown = set(data) - known
    if unknown:
        raise ValueError(f"unknown keys for {cls.__name__}: {sorted(unknown)}")
    return cls(**data)


def from_dict(data: dict[str, Any]) -> Config:
    return Config(
        paths=_fill(Paths, data.get("paths", {})),
        corpus=_fill(CorpusCfg, data.get("corpus", {})),
        ingest=_fill(IngestCfg, data.get("ingest", {})),
        retrieval=_fill(RetrievalCfg, data.get("retrieval", {})),
        answer=_fill(AnswerCfg, data.get("answer", {})),
        ui=_fill(UiCfg, data.get("ui", {})),
        eval=_fill(EvalCfg, data.get("eval", {})),
    )


def load_config(path: str | Path | None = None) -> Config:
    if path is None:
        return Config()
    with open(path, "rb") as fh:
        return from_dict(tomllib.load(fh))

'@
Write-File 'src/atlas/api.py' @'
"""FastAPI app: query, documents, page images, deletion, and the static viewer.

Authorization has two modes.
- Token mode: set ATLAS_API_TOKENS='{"<token>": ["demo"], "<other>": ["demo", "restricted"]}'. Callers send
  `Authorization: Bearer <token>`; their groups come from the server-side map and the X-Atlas-Groups header is
  ignored. Set ATLAS_REQUIRE_AUTH=1 to refuse to start without tokens.
- Dev mode (no tokens): callers declare groups with X-Atlas-Groups. That is a synthetic stand-in for local
  experiments and anyone can claim any group; do not expose it.

Other limits: question length, groups header size, per-client rate limit (ATLAS_RATE_LIMIT_PER_MIN, 0 = off),
one lock around the shared index and SQLite connection, and generic 500s that never echo exception text.
"""
from __future__ import annotations

from dataclasses import asdict

import hmac
import json
import logging
import os
import threading
import time
from collections import defaultdict, deque
from pathlib import Path

from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse, Response
from pydantic import BaseModel, Field

from .config import Config
from .service import Atlas, IndexVersionMismatch

WEB_DIR = Path(__file__).parent / "web"
MAX_QUESTION_CHARS = 2000
MAX_GROUPS = 8
log = logging.getLogger("atlas.api")


class QueryRequest(BaseModel):
    question: str = Field(max_length=MAX_QUESTION_CHARS)
    doc_id: str | None = Field(default=None, max_length=128, pattern=r"^[A-Za-z0-9_.-]+$")
    mode: str | None = Field(default=None, max_length=16)
    use_cache: bool = True


def load_tokens(raw: str | None) -> dict[str, list[str]]:
    if not raw:
        return {}
    data = json.loads(raw)
    if not isinstance(data, dict) or not all(isinstance(v, list) and all(isinstance(g, str) for g in v)
                                             for v in data.values()):
        raise ValueError("ATLAS_API_TOKENS must be a JSON object mapping token -> list of group names")
    return {str(k): list(v) for k, v in data.items()}


class RateLimiter:
    def __init__(self, per_minute: int, clock=time.monotonic):
        self.per_minute, self.clock = per_minute, clock
        self.hits: dict[str, deque] = defaultdict(deque)
        self.lock = threading.Lock()

    def allow(self, client: str) -> bool:
        if self.per_minute <= 0:
            return True
        now = self.clock()
        with self.lock:
            q = self.hits[client]
            while q and now - q[0] > 60:
                q.popleft()
            if len(q) >= self.per_minute:
                return False
            q.append(now)
            return True


def create_app(cfg: Config, atlas: Atlas | None = None, tokens: dict[str, list[str]] | None = None,
               rate_limit: int | None = None) -> FastAPI:
    app = FastAPI(title="Atlas", version="0.5.0")
    svc = atlas or Atlas(cfg, trace_path=cfg.artifacts_dir / "traces" / "api.jsonl")
    tokens = load_tokens(os.environ.get("ATLAS_API_TOKENS")) if tokens is None else tokens
    if os.environ.get("ATLAS_REQUIRE_AUTH") == "1" and not tokens:
        raise RuntimeError("ATLAS_REQUIRE_AUTH=1 but ATLAS_API_TOKENS is not set")
    limiter = RateLimiter(int(os.environ.get("ATLAS_RATE_LIMIT_PER_MIN", "0")) if rate_limit is None else rate_limit)

    def groups_for(request: Request, header: str | None) -> list[str]:
        client = request.client.host if request.client else "unknown"
        if not limiter.allow(client):
            raise HTTPException(429, "rate limit exceeded", headers={"Retry-After": "60"})
        if tokens:
            auth = request.headers.get("authorization", "")
            presented = auth[7:] if auth.lower().startswith("bearer ") else ""
            match = next((g for t, g in tokens.items() if hmac.compare_digest(t.encode(), presented.encode())), None)
            if match is None:
                raise HTTPException(401, "missing or invalid token", headers={"WWW-Authenticate": "Bearer"})
            return list(match)
        groups = [g.strip() for g in (header or "demo").split(",") if g.strip()]
        if len(groups) > MAX_GROUPS or any(len(g) > 64 for g in groups):
            raise HTTPException(422, "too many or too long groups")
        return groups

    @app.middleware("http")
    async def harden(request: Request, call_next):
        try:
            response = await call_next(request)
        except Exception:                                  # noqa: BLE001 - never echo internals
            log.exception("unhandled error on %s", request.url.path)
            response = JSONResponse({"detail": "internal error"}, status_code=500)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Cache-Control"] = "no-store"
        return response

    @app.get("/health")
    def health():
        with svc.lock:
            return {"status": "ok" if not svc.index_mismatch else "degraded", "chunks": len(svc.index),
                    "corpus_version": svc.corpus_version, "answerer": svc.answerer.name, "encoder": svc.encoder.name,
                    "index_mismatch": svc.index_mismatch, "auth": "token" if tokens else "dev-header"}

    @app.post("/query")
    def query(req: QueryRequest, request: Request, x_atlas_groups: str | None = Header(default=None)):
        groups = groups_for(request, x_atlas_groups)
        if not req.question.strip():
            raise HTTPException(422, "question is empty")
        if req.mode not in (None, "dense", "lexical", "hybrid", "visual"):
            raise HTTPException(422, "mode must be dense, lexical, hybrid or visual")
        try:
            return svc.query(req.question, groups, req.doc_id, req.mode, req.use_cache)
        except IndexVersionMismatch as exc:
            raise HTTPException(409, str(exc)) from exc
        except ValueError as exc:                          # e.g. mode 'visual' without a visual index
            raise HTTPException(422, str(exc)) from exc

    @app.get("/documents")
    def documents(request: Request, x_atlas_groups: str | None = Header(default=None)):
        groups = groups_for(request, x_atlas_groups)
        with svc.lock:
            return [{"doc_id": d["doc_id"], "state": d["state"], "n_pages": d.get("n_pages")}
                    for d in svc.store.list_documents(groups)]

    @app.get("/pages/{doc_id}/{page}.png")
    def page_image(doc_id: str, page: int, request: Request, x_atlas_groups: str | None = Header(default=None)):
        groups = groups_for(request, x_atlas_groups)
        with svc.lock:
            # Unauthorized and nonexistent look identical: 404, never 403.
            if svc.store.document_group(doc_id) not in groups:
                raise HTTPException(404, "not found")
            row = svc.store.page_row(doc_id, page)
            if not row:
                raise HTTPException(404, "not found")
            data = svc.store.objects.read(row["object_key"])
        return Response(data, media_type="image/png")

    @app.delete("/documents/{doc_id}")
    def delete(doc_id: str, request: Request, x_atlas_groups: str | None = Header(default=None)):
        groups = groups_for(request, x_atlas_groups)
        with svc.lock:
            if svc.store.document_group(doc_id) not in groups:
                raise HTTPException(404, "not found")
        return svc.delete_document(doc_id)

    @app.get("/ui-config")
    def ui_config():
        return asdict(cfg.ui)

    @app.get("/")
    def viewer():
        return FileResponse(WEB_DIR / "index.html")

    return app

'@
Write-File 'src/atlas/web/index.html' @'
<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Atlas slice viewer</title>
<style>
  :root { --bg:#fafaf7; --fg:#1d1d1b; --muted:#6b6b66; --card:#fff; --line:#dedcd4; --accent:#1f5eff; --ok:#1a7f4b; --warn:#b45309; --bad:#b42318; }
  @media (prefers-color-scheme: dark) { :root { --bg:#161614; --fg:#ecebe6; --muted:#9a9a93; --card:#1f1f1c; --line:#33332f; --accent:#7aa2ff; --ok:#4cc38a; --warn:#f0a35b; --bad:#ff7b72; } }
  * { box-sizing: border-box; }
  body { margin:0; background:var(--bg); color:var(--fg); font:15px/1.5 system-ui, sans-serif; }
  main { max-width:1100px; margin:0 auto; padding:20px 16px 48px; }
  h1 { font-size:20px; margin:0 0 4px; } .sub { color:var(--muted); margin:0 0 16px; }
  form { display:flex; gap:8px; flex-wrap:wrap; margin-bottom:16px; }
  input[type=text] { flex:1 1 320px; padding:10px 12px; border:1px solid var(--line); border-radius:8px; background:var(--card); color:var(--fg); font:inherit; }
  select, button { padding:10px 12px; border:1px solid var(--line); border-radius:8px; background:var(--card); color:var(--fg); font:inherit; }
  button.primary { background:var(--accent); color:#fff; border-color:var(--accent); cursor:pointer; }
  .grid { display:grid; grid-template-columns: minmax(0,1fr) minmax(0,1fr); gap:16px; }
  @media (max-width:800px) { .grid { grid-template-columns:1fr; } }
  .card { background:var(--card); border:1px solid var(--line); border-radius:10px; padding:14px 16px; margin-bottom:16px; }
  .card h2 { font-size:13px; text-transform:uppercase; letter-spacing:.05em; color:var(--muted); margin:0 0 8px; }
  .answer { font-size:22px; font-weight:600; } .abstain { color:var(--warn); }
  .badge { display:inline-block; padding:2px 8px; border-radius:99px; font-size:12px; border:1px solid var(--line); margin-right:6px; }
  .ok { color:var(--ok); border-color:var(--ok); } .bad { color:var(--bad); border-color:var(--bad); }
  .stage { position:relative; display:inline-block; max-width:100%; }
  .stage img { max-width:100%; height:auto; display:block; border:1px solid var(--line); border-radius:6px; }
  .box { position:absolute; border:2px solid var(--accent); background:rgba(31,94,255,.14); pointer-events:none; }
  .box.cite { border-color:var(--ok); background:rgba(26,127,75,.18); }
  .ev { border-top:1px solid var(--line); padding:8px 0; cursor:pointer; } .ev:first-of-type { border-top:0; }
  .ev small { color:var(--muted); display:block; } .ev:hover { background:rgba(127,127,127,.08); }
  table { border-collapse:collapse; width:100%; font-size:13px; } td, th { text-align:left; padding:3px 6px; border-bottom:1px solid var(--line); }
  .legend { font-size:12px; color:var(--muted); margin-top:6px; }
</style>
</head>
<body>
<main>
  <h1 id="title">Atlas</h1>
  <p class="sub" id="subtitle"></p>
  <form id="f">
    <input type="text" id="q" placeholder="Ask about a document, e.g. What is the total amount due on invoice INV-…?" required>
    <select id="groups" title="Caller scope (demonstration only: the browser declares its scope)"></select>
    <button class="primary" type="submit">Ask</button>
  </form>
  <div id="out" hidden>
    <div class="grid">
      <div>
        <div class="card"><h2>Answer</h2><div id="answer"></div><div id="badges" style="margin-top:8px"></div></div>
        <div class="card"><h2>Evidence (click to show on page)</h2><div id="evidence"></div></div>
        <div class="card"><h2>Trace</h2><div id="trace"></div></div>
      </div>
      <div class="card"><h2 id="pagetitle">Page</h2><div class="stage" id="stage"></div>
        <div class="legend"><span style="color:var(--accent)">■</span> retrieved region &nbsp; <span style="color:var(--ok)">■</span> cited line</div></div>
    </div>
  </div>
</main>
<script>
const $ = id => document.getElementById(id);
let current = null, groups = "demo";
const FALLBACK = {title:"Atlas slice viewer", subtitle:"", placeholder:"Ask a question", scopes:["demo","demo,restricted"], default_scope:"demo"};
async function initUi() {
  let ui = FALLBACK;
  try { const r = await fetch("/ui-config"); if (r.ok) ui = await r.json(); } catch (e) {}
  $("title").textContent = ui.title; document.title = ui.title; $("subtitle").textContent = ui.subtitle;
  $("q").placeholder = ui.placeholder;
  $("groups").innerHTML = ui.scopes.map(s => `<option value="${esc(s)}">scope: ${esc(s.split(",").join(" + "))}</option>`).join("");
  let pick = ui.default_scope;
  try { const s = new URLSearchParams(location.search).get("scope"); if (s && ui.scopes.includes(s.replace(/ /g, "+"))) pick = s.replace(/ /g, "+"); } catch (e) {}
  $("groups").value = pick; groups = pick;
}
initUi();

function esc(s){ return String(s).replace(/[&<>"]/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c])); }

function showPage(doc, page, regions) {
  $("pagetitle").textContent = `${doc} · page ${page}`;
  const stage = $("stage");
  stage.innerHTML = "";
  const img = new Image();
  img.alt = `Page ${page} of ${doc}`;
  img.onerror = () => { stage.textContent = "Page image unavailable for this scope."; };
  img.onload = () => {
    for (const r of regions) {
      const d = document.createElement("div");
      d.className = "box" + (r.cite ? " cite" : "");
      d.style.left = r.bbox[0]*100 + "%"; d.style.top = r.bbox[1]*100 + "%";
      d.style.width = (r.bbox[2]-r.bbox[0])*100 + "%"; d.style.height = (r.bbox[3]-r.bbox[1])*100 + "%";
      stage.appendChild(d);
    }
  };
  stage.appendChild(img);
  fetch(`/pages/${doc}/${page}.png`, {headers:{"X-Atlas-Groups":groups}})
    .then(r => { if (!r.ok) throw 0; return r.blob(); })
    .then(b => { img.src = URL.createObjectURL(b); })
    .catch(() => { stage.textContent = "Page image unavailable for this scope."; });
}

function regionsFor(doc, page) {
  const out = current.evidence.filter(e => e.doc_id === doc && e.page === page && e.role !== "parent").map(e => ({bbox:e.bbox}));
  for (const c of current.citations) if (c.doc_id === doc && c.page === page) out.push({bbox:c.bbox, cite:true});
  return out;
}

$("f").addEventListener("submit", async ev => {
  ev.preventDefault();
  groups = $("groups").value;
  const res = await fetch("/query", {method:"POST", headers:{"Content-Type":"application/json","X-Atlas-Groups":groups},
    body: JSON.stringify({question:$("q").value, mode:"hybrid", use_cache:false})});
  if (!res.ok) { alert("Request failed: " + res.status); return; }
  const r = current = await res.json();
  $("out").hidden = false;
  $("answer").innerHTML = r.abstained
    ? `<span class="abstain">No answer</span> <small>(${esc(r.abstain_reason)})</small>`
    : `<span class="answer">${esc(r.answer)}</span>`;
  const v = r.validation;
  $("badges").innerHTML =
    `<span class="badge ${v.structural_ok?'ok':'bad'}">citation structure ${v.structural_ok?'ok':'—'}</span>` +
    `<span class="badge ${v.semantic_ok?'ok':'bad'}">citation supports answer ${v.semantic_ok?'ok':'—'}</span>` +
    `<span class="badge">${esc(r.mode)}</span><span class="badge">${esc(r.answerer)}</span>`;
  const shown = r.evidence.map((e,i) => [e,i]).filter(([e]) => e.role !== "parent");
  const extra = r.evidence.length - shown.length;
  $("evidence").innerHTML = shown.length ? shown.map(([e,i]) =>
    `<div class="ev" data-i="${i}"><b>${esc(e.doc_id)} · p${e.page}</b> · page rank ${e.page_rank}
     <small>${esc(Object.entries(e.branch_ranks).map(([k,v]) => k+' #'+v).join(' · '))}</small>${esc(e.text.slice(0,160))}…</div>`).join("") + (extra ? `<small>+ ${extra} neighbouring text chunks read for context</small>` : "")
    : "<small>No authorized evidence retrieved.</small>";
  document.querySelectorAll(".ev").forEach(el => el.addEventListener("click", () => {
    const e = r.evidence[+el.dataset.i]; showPage(e.doc_id, e.page, regionsFor(e.doc_id, e.page));
  }));
  const t = r.timings_ms;
  $("trace").innerHTML = "<table>" + Object.entries(t).map(([k,v]) => `<tr><td>${esc(k)}</td><td>${v} ms</td></tr>`).join("") +
    `<tr><td>support coverage</td><td>${r.support_coverage}</td></tr><tr><td>corpus version</td><td>${esc(r.corpus_version.slice(0,12))}</td></tr></table>`;
  if (r.citations.length) showPage(r.citations[0].doc_id, r.citations[0].page, regionsFor(r.citations[0].doc_id, r.citations[0].page));
  else if (r.evidence.length) showPage(r.evidence[0].doc_id, r.evidence[0].page, regionsFor(r.evidence[0].doc_id, r.evidence[0].page));
  else { $("stage").textContent = ""; $("pagetitle").textContent = "Page"; }
});
</script>
</body>
</html>

'@
Write-File 'configs/finance.toml' @'
# Competitor-analysis Atlas: real 10-K filings read from their PDF text layer (no OCR). Import with: py scripts\import_docs.py <folder> --text-layer --out data\finance\corpus --group public

[paths]
corpus_dir = "data/finance/corpus"
state_dir = "data/finance/state"
artifacts_dir = "artifacts/finance"

[corpus]
seed = 7
n_docs = 0
restricted_fraction = 0.0

[ingest]
processing_version = "slice-v1"
ocr_source = "provided"        # tesseract | provided
ocr_retries = 2
chunk_words = 60                # fixed-size baseline window
chunk_overlap_words = 0
embedding_dim = 1024

[retrieval]
parent_expansion = "page"        # also read the neighbouring chunks of each evidence page (table rows sit beside the text)
parent_budget_words = 1200
own_company = "northbridge"        # 'our' / 'we' questions also search Northbridge's own documents
company_routing = true          # a question that names a company searches only that company's filings
mode = "hybrid"                 # dense | lexical | hybrid
dense_top_k = 120               # chunks
lexical_top_k = 120             # chunks
pages_per_branch = 40           # unique pages kept per branch
rrf_k = 60
weight_dense = 1.0
weight_lexical = 1.0
evidence_pages = 3
chunks_per_page = 2
max_evidence = 6

[answer]
backend = "extractive_sentence"   # extractive | extractive_sentence | openai_compatible
min_weighted_coverage = 0.5
abstain_on_future = true       # filings record the past: predictions get 'not found'
# openai_compatible settings (unused by default)
base_url = ""
model = ""
api_key_env = "ATLAS_LLM_API_KEY"
supports_images = false
supports_streaming = false
max_context_tokens = 8000
max_images_per_request = 0

[eval]
k_values = [1, 3, 5]
anls_threshold = 0.5
region_iou_threshold = 0.5

[ui]
title = "Atlas: competitor analysis"
subtitle = "Northbridge Retail strategy team. Hybrid search over competitor 10-K filings and internal documents. The green line marks the cited text; blue boxes show where matching text was retrieved."
placeholder = "Ask about a competitor or about Northbridge, e.g. What is our operating margin?"
scopes = ["public", "public,strategy", "public,strategy,executive"]
default_scope = "public,strategy,executive"

'@
Write-Host "Viewer: finance title, scopes, default scope, tidy evidence and shading. Done."
