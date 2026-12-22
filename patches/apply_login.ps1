$ErrorActionPreference = "Stop"
function Write-File($p,$c){ $d=Split-Path $p; if($d -and !(Test-Path $d)){New-Item -ItemType Directory -Force $d|Out-Null}; $bom = -not ($p.EndsWith(".toml") -or $p.EndsWith(".json")); [IO.File]::WriteAllText((Join-Path $PWD $p),$c,(New-Object Text.UTF8Encoding $bom)) }
Write-File 'src/atlas/auth.py' @'
"""Accounts, password hashing and server-side sessions.

The server, not the browser, decides who a caller is. A user signs in with a username and password; the server
checks a salted scrypt hash, starts a session and remembers the account's groups. The browser only holds an opaque
random session id in an HttpOnly cookie, so it cannot claim a group. A session ends after idle_minutes without use,
after max_session_minutes in total, or when the user signs out. Repeated wrong passwords lock the account briefly.

Accounts live in a JSON file (data/users.json by default, which git ignores):
    {"dana": {"hash": "scrypt$16384$8$1$<salt>$<hash>", "role": "executive", "groups": ["public", "strategy", "executive"]}}
Create and change accounts with scripts/manage_users.py; passwords are typed at a prompt and never stored in clear.
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import secrets
import threading
import time
from dataclasses import dataclass
from pathlib import Path

SCRYPT_N, SCRYPT_R, SCRYPT_P = 2 ** 14, 8, 1
MIN_PASSWORD_CHARS = 8


def hash_password(password: str, salt: bytes | None = None) -> str:
    salt = salt or os.urandom(16)
    digest = hashlib.scrypt(password.encode("utf-8"), salt=salt, n=SCRYPT_N, r=SCRYPT_R, p=SCRYPT_P, dklen=32)
    return "scrypt$%d$%d$%d$%s$%s" % (SCRYPT_N, SCRYPT_R, SCRYPT_P, base64.b64encode(salt).decode(),
                                       base64.b64encode(digest).decode())


def verify_password(password: str, stored: str) -> bool:
    try:
        scheme, n, r, p, salt_b64, hash_b64 = stored.split("$")
        if scheme != "scrypt":
            return False
        salt, want = base64.b64decode(salt_b64), base64.b64decode(hash_b64)
        got = hashlib.scrypt(password.encode("utf-8"), salt=salt, n=int(n), r=int(r), p=int(p), dklen=len(want))
    except Exception:  # noqa: BLE001 - a malformed record never authenticates
        return False
    return hmac.compare_digest(got, want)


_DUMMY_HASH = hash_password("not-a-real-password")


@dataclass
class User:
    name: str
    role: str
    groups: list[str]
    password_hash: str


class UserStore:
    def __init__(self, path: str | Path):
        self.path = Path(path)

    def load(self) -> dict[str, User]:
        if not self.path.exists():
            return {}
        raw = json.loads(self.path.read_text(encoding="utf-8"))
        users = {}
        for name, rec in raw.items():
            if not (isinstance(rec, dict) and isinstance(rec.get("hash"), str)
                    and isinstance(rec.get("groups"), list) and all(isinstance(g, str) for g in rec["groups"])):
                raise ValueError(f"bad record for user {name!r} in {self.path}")
            users[name.lower()] = User(name.lower(), str(rec.get("role", "")), list(rec["groups"]), rec["hash"])
        return users

    def save(self, users: dict[str, User]) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        data = {u.name: {"hash": u.password_hash, "role": u.role, "groups": u.groups} for u in users.values()}
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(data, indent=1), encoding="utf-8")
        try:
            os.chmod(tmp, 0o600)
        except OSError:
            pass
        tmp.replace(self.path)


@dataclass
class Session:
    user: str
    role: str
    groups: list[str]
    created: float
    last_seen: float


class SessionManager:
    def __init__(self, idle_seconds: float, max_seconds: float, clock=time.monotonic):
        self.idle, self.max, self.clock = idle_seconds, max_seconds, clock
        self.sessions: dict[str, Session] = {}
        self.lock = threading.Lock()

    def create(self, user: User) -> str:
        token = secrets.token_urlsafe(32)
        now = self.clock()
        with self.lock:
            self._sweep(now)
            self.sessions[token] = Session(user.name, user.role, list(user.groups), now, now)
        return token

    def get(self, token: str | None) -> Session | None:
        """The live session for this token (and counts as activity), or None if missing, idle or too old."""
        if not token:
            return None
        now = self.clock()
        with self.lock:
            s = self.sessions.get(token)
            if s is None:
                return None
            if now - s.last_seen > self.idle or now - s.created > self.max:
                del self.sessions[token]
                return None
            s.last_seen = now
            return s

    def destroy(self, token: str | None) -> None:
        with self.lock:
            self.sessions.pop(token or "", None)

    def destroy_user(self, name: str) -> None:
        with self.lock:
            for t in [t for t, s in self.sessions.items() if s.user == name]:
                del self.sessions[t]

    def _sweep(self, now: float) -> None:
        for t in [t for t, s in self.sessions.items() if now - s.last_seen > self.idle or now - s.created > self.max]:
            del self.sessions[t]


class LoginGuard:
    """Locks an account for lockout_seconds after max_failures wrong passwords in a row."""

    def __init__(self, max_failures: int, lockout_seconds: float, clock=time.monotonic):
        self.max_failures, self.lockout, self.clock = max_failures, lockout_seconds, clock
        self.failures: dict[str, int] = {}
        self.locked_until: dict[str, float] = {}
        self.lock = threading.Lock()

    def locked(self, name: str) -> bool:
        with self.lock:
            until = self.locked_until.get(name)
            if until is None:
                return False
            if self.clock() >= until:
                self.locked_until.pop(name, None)
                self.failures.pop(name, None)
                return False
            return True

    def failed(self, name: str) -> None:
        with self.lock:
            self.failures[name] = self.failures.get(name, 0) + 1
            if self.failures[name] >= self.max_failures:
                self.locked_until[name] = self.clock() + self.lockout

    def succeeded(self, name: str) -> None:
        with self.lock:
            self.failures.pop(name, None)
            self.locked_until.pop(name, None)


def check_login(users: dict[str, User], guard: LoginGuard, username: str, password: str) -> User | None:
    """The user if the credentials are right. An unknown user, a wrong password and a locked account are
    indistinguishable to the caller, and an unknown user costs the same hashing time as a known one."""
    name = (username or "").strip().lower()
    user = users.get(name)
    if guard.locked(name):
        verify_password(password or "", _DUMMY_HASH)
        return None
    ok = verify_password(password or "", user.password_hash if user else _DUMMY_HASH)
    if user and ok:
        guard.succeeded(name)
        return user
    guard.failed(name)
    return None

'@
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
class AuthCfg:
    enabled: bool = False                 # True: callers must sign in; the server decides their groups
    users_file: str = "data/users.json"   # accounts (password hashes + groups); create with scripts/manage_users.py
    idle_minutes: int = 15                # a session ends after this long without a request
    max_session_minutes: int = 120        # and after this long in total, however active
    max_failed_logins: int = 5            # wrong passwords in a row before the account locks
    lockout_minutes: int = 5
    secure_cookie: bool = False           # set true behind HTTPS so the cookie is never sent in clear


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
    auth: AuthCfg = field(default_factory=AuthCfg)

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
        auth=_fill(AuthCfg, data.get("auth", {})),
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

- Login mode: set [auth] enabled = true in the config. Users sign in at POST /login with a username and password;
  the server keeps their groups, hands the browser an opaque HttpOnly session cookie, ends the session after
  idle_minutes without use (and after max_session_minutes in all), and ignores X-Atlas-Groups completely.
  Bearer tokens, if also configured, still work for scripts. Deleting documents needs the role "admin".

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

from .auth import LoginGuard, SessionManager, UserStore, check_login
from .config import Config
from .service import Atlas, IndexVersionMismatch

WEB_DIR = Path(__file__).parent / "web"
MAX_QUESTION_CHARS = 2000
MAX_GROUPS = 8
log = logging.getLogger("atlas.api")


COOKIE = "atlas_session"


class LoginRequest(BaseModel):
    username: str = Field(max_length=64)
    password: str = Field(max_length=256)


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
    login_limiter = RateLimiter(20)                        # sign-in attempts per client per minute
    users, sessions, guard = {}, None, None
    if cfg.auth.enabled:
        users = UserStore(cfg.auth.users_file).load()
        if not users:
            raise RuntimeError(f"[auth] enabled but no users in {cfg.auth.users_file}; "
                               "create one with: py scripts\\manage_users.py add <name> --role <role> --groups <g1,g2>")
        sessions = SessionManager(cfg.auth.idle_minutes * 60, cfg.auth.max_session_minutes * 60)
        guard = LoginGuard(cfg.auth.max_failed_logins, cfg.auth.lockout_minutes * 60)

    app.state.sessions, app.state.guard = sessions, guard   # exposed for tests

    def bearer_groups(request: Request) -> list[str] | None:
        auth = request.headers.get("authorization", "")
        presented = auth[7:] if auth.lower().startswith("bearer ") else ""
        match = next((g for t, g in tokens.items() if hmac.compare_digest(t.encode(), presented.encode())), None)
        return None if match is None else list(match)

    def groups_for(request: Request, header: str | None) -> list[str]:
        client = request.client.host if request.client else "unknown"
        if not limiter.allow(client):
            raise HTTPException(429, "rate limit exceeded", headers={"Retry-After": "60"})
        if sessions is not None or tokens:
            s = sessions.get(request.cookies.get(COOKIE)) if sessions is not None else None
            if s is not None:
                return list(s.groups)
            from_token = bearer_groups(request) if tokens else None
            if from_token is not None:
                return from_token
            raise HTTPException(401, "sign in required" if sessions is not None else "missing or invalid token",
                                headers=None if sessions is not None else {"WWW-Authenticate": "Bearer"})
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
                    "index_mismatch": svc.index_mismatch, "auth": "session" if sessions is not None else ("token" if tokens else "dev-header")}

    @app.post("/login")
    def login(req: LoginRequest, request: Request):
        if sessions is None:
            raise HTTPException(404, "not found")
        client = request.client.host if request.client else "unknown"
        if not login_limiter.allow(client):
            raise HTTPException(429, "too many attempts, try again in a minute", headers={"Retry-After": "60"})
        user = check_login(users, guard, req.username, req.password)
        if user is None:
            raise HTTPException(401, "invalid username or password")
        resp = JSONResponse({"user": user.name, "role": user.role})
        resp.set_cookie(COOKIE, sessions.create(user), httponly=True, samesite="strict",
                        secure=cfg.auth.secure_cookie, path="/")
        return resp

    @app.post("/logout")
    def logout(request: Request):
        if sessions is not None:
            sessions.destroy(request.cookies.get(COOKIE))
        resp = JSONResponse({"ok": True})
        resp.delete_cookie(COOKIE, path="/")
        return resp

    @app.get("/me")
    def me(request: Request):
        s = sessions.get(request.cookies.get(COOKIE)) if sessions is not None else None
        if s is None:
            raise HTTPException(401, "sign in required")
        return {"user": s.user, "role": s.role}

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
        if sessions is not None:                            # in login mode only administrators may delete
            s = sessions.get(request.cookies.get(COOKIE))
            if s is None or s.role != "admin":
                if bearer_groups(request) is None:
                    raise HTTPException(403, "not allowed")
        with svc.lock:
            if svc.store.document_group(doc_id) not in groups:
                raise HTTPException(404, "not found")
        return svc.delete_document(doc_id)

    @app.get("/ui-config")
    def ui_config():
        ui = asdict(cfg.ui)
        if sessions is not None:                            # do not list group names to someone who has not signed in
            ui.update(scopes=[], default_scope="")
        return {**ui, "auth": sessions is not None, "idle_minutes": cfg.auth.idle_minutes}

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
  [hidden] { display:none !important; }
  body { margin:0; background:var(--bg); color:var(--fg); font:15px/1.5 system-ui, sans-serif; }
  main { max-width:1100px; margin:0 auto; padding:20px 16px 48px; }
  h1 { font-size:20px; margin:0 0 4px; } .sub { color:var(--muted); margin:0 0 16px; }
  form { display:flex; gap:8px; flex-wrap:wrap; margin-bottom:16px; }
  input[type=text], input[type=password] { flex:1 1 320px; padding:10px 12px; border:1px solid var(--line); border-radius:8px; background:var(--card); color:var(--fg); font:inherit; }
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
  <form id="login" hidden>
    <input type="text" id="user" autocomplete="username" placeholder="Username" required>
    <input type="password" id="pass" autocomplete="current-password" placeholder="Password" required>
    <button class="primary" type="submit">Sign in</button>
    <div id="loginmsg" class="sub" style="flex-basis:100%;margin:0" role="alert"></div>
  </form>
  <div id="who" class="sub" hidden><span id="whotext"></span> <button id="logout" type="button">Sign out</button></div>
  <form id="f">
    <input type="text" id="q" placeholder="Ask about a document, e.g. What is the total amount due on invoice INV-…?" required>
    <select id="groups" title="Caller scope (demonstration only: the browser declares its scope)"></select>
    <button class="primary" type="submit">Ask</button>
  </form>
  <div id="out" hidden>
    <div class="grid">
      <div>
        <div class="card"><h2>Answer</h2><div id="answer"></div><div id="badges" style="margin-top:8px"></div></div>
        <div class="card"><h2 id="evtitle">Evidence (click to show on page)</h2><div id="evidence"></div></div>
        <div class="card"><h2>Trace</h2><div id="trace"></div></div>
      </div>
      <div class="card"><h2 id="pagetitle">Page</h2><div class="stage" id="stage"></div>
        <div class="legend"><span style="color:var(--accent)">■</span> retrieved region &nbsp; <span style="color:var(--ok)">■</span> cited line</div></div>
    </div>
  </div>
</main>
<script>
const $ = id => document.getElementById(id);
let current = null, groups = "demo", authMode = false, idleMs = 0, idleTimer = null;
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
  authMode = !!ui.auth;
  if (authMode) {
    $("groups").hidden = true; idleMs = (ui.idle_minutes || 15) * 60 * 1000;
    try { const r = await fetch("/me"); if (r.ok) { showApp(await r.json()); return; } } catch (e) {}
    showLogin("");
  }
}

function clearScreen() {
  current = null; $("out").hidden = true;
  for (const id of ["answer", "badges", "evidence", "trace", "stage"]) $(id).innerHTML = "";
  $("pagetitle").textContent = "Page"; $("q").value = "";
}
function showLogin(msg) {
  clearScreen(); clearTimeout(idleTimer);
  $("f").hidden = true; $("who").hidden = true; $("login").hidden = false;
  $("loginmsg").textContent = msg || ""; $("pass").value = "";
}
function showApp(me) {
  $("login").hidden = true; $("f").hidden = false; $("who").hidden = false;
  $("whotext").textContent = `Signed in as ${me.user}${me.role ? " (" + me.role + ")" : ""}`;
  bumpIdle();
}
function bumpIdle() {                       // the server enforces the limit; this also wipes the screen on time
  if (!authMode || !idleMs) return;
  clearTimeout(idleTimer);
  idleTimer = setTimeout(() => showLogin("Signed out after inactivity."), idleMs);
}
document.addEventListener("keydown", bumpIdle); document.addEventListener("click", bumpIdle);
$("login").addEventListener("submit", async ev => {
  ev.preventDefault();
  const res = await fetch("/login", {method:"POST", headers:{"Content-Type":"application/json"},
    body: JSON.stringify({username:$("user").value, password:$("pass").value})});
  if (res.ok) { $("loginmsg").textContent = ""; showApp(await res.json()); }
  else { $("pass").value = ""; $("loginmsg").textContent = res.status === 429 ? "Too many attempts. Wait a minute." : "Invalid username or password."; }
});
$("logout").addEventListener("click", async () => {
  try { await fetch("/logout", {method:"POST"}); } catch (e) {}
  showLogin("Signed out.");
});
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
  bumpIdle();
  const res = await fetch("/query", {method:"POST", headers:{"Content-Type":"application/json","X-Atlas-Groups":groups},
    body: JSON.stringify({question:$("q").value, mode:"hybrid", use_cache:false})});
  if (res.status === 401 && authMode) { showLogin("Your session ended. Please sign in again."); return; }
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
  $("evtitle").textContent = r.abstained
    ? "Closest text found (not used: nothing supported an answer)" : "Evidence (click to show on page)";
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
  else if (r.evidence.length && !r.abstained) showPage(r.evidence[0].doc_id, r.evidence[0].page, regionsFor(r.evidence[0].doc_id, r.evidence[0].page));
  else { $("stage").textContent = ""; $("pagetitle").textContent = "Page"; }
});
</script>
</body>
</html>

'@
Write-File 'scripts/manage_users.py' @'
r"""Create and manage Atlas login accounts. Passwords are typed at a prompt; they are never taken from the command line,
never printed and never stored: only a salted scrypt hash goes into the users file (data\finance\users.json).

    py scripts\manage_users.py add dana --role executive --groups public,strategy,executive
    py scripts\manage_users.py add sam  --role analyst   --groups public,strategy
    py scripts\manage_users.py add gia  --role guest     --groups public
    py scripts\manage_users.py list
    py scripts\manage_users.py passwd dana
    py scripts\manage_users.py remove gia

The users file comes from [auth] users_file in the config (default configs\finance.toml). Restart the server after changes.
A user with role "admin" may also delete documents through the API.
"""
from __future__ import annotations

import argparse
import getpass
import sys
from pathlib import Path

from atlas.auth import MIN_PASSWORD_CHARS, User, UserStore, hash_password
from atlas.config import load_config


def ask_password() -> str | None:
    pw = getpass.getpass("Password: ")
    if len(pw) < MIN_PASSWORD_CHARS:
        print(f"Password must be at least {MIN_PASSWORD_CHARS} characters.")
        return None
    if getpass.getpass("Repeat password: ") != pw:
        print("The two passwords differ.")
        return None
    return pw


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", default="configs/finance.toml")
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("add"); a.add_argument("name"); a.add_argument("--role", required=True); a.add_argument("--groups", required=True)
    sub.add_parser("list")
    sub.add_parser("passwd").add_argument("name")
    sub.add_parser("remove").add_argument("name")
    args = ap.parse_args(argv)

    store = UserStore(load_config(args.config).auth.users_file)
    users = store.load()
    if args.cmd == "list":
        for u in users.values():
            print(f"{u.name:12} role={u.role:10} groups={','.join(u.groups)}")
        print(f"{len(users)} user(s) in {store.path}")
        return 0
    name = args.name.strip().lower()
    if args.cmd == "remove":
        if users.pop(name, None) is None:
            print(f"no such user: {name}"); return 1
    else:
        if args.cmd == "add" and name in users:
            print(f"{name} already exists; use passwd to change the password"); return 1
        if args.cmd == "passwd" and name not in users:
            print(f"no such user: {name}"); return 1
        pw = ask_password()
        if pw is None:
            return 1
        if args.cmd == "add":
            groups = [g.strip() for g in args.groups.split(",") if g.strip()]
            users[name] = User(name, args.role, groups, hash_password(pw))
        else:
            users[name].password_hash = hash_password(pw)
    store.save(users)
    print(f"saved {name} to {store.path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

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

[auth]
enabled = true                          # users sign in; the server decides their groups (create users with scripts\manage_users.py)
users_file = "data/finance/users.json"
idle_minutes = 15                       # a session ends after 15 minutes without use
max_session_minutes = 120               # and after 2 hours in all
max_failed_logins = 5
lockout_minutes = 5
secure_cookie = false                   # set true when served over HTTPS

'@
Write-File 'tests/test_auth.py' @'
import pytest
from fastapi.testclient import TestClient

from atlas.api import COOKIE, create_app
from atlas.auth import (LoginGuard, SessionManager, User, UserStore, check_login, hash_password, verify_password)
from atlas.config import AuthCfg

from conftest import fresh_atlas


class Clock:
    def __init__(self):
        self.t = 1000.0

    def __call__(self):
        return self.t


# ---- passwords
def test_hash_roundtrip_and_salting():
    a, b = hash_password("correct horse"), hash_password("correct horse")
    assert a != b                                   # random salt
    assert verify_password("correct horse", a) and verify_password("correct horse", b)
    assert not verify_password("wrong", a)
    assert not verify_password("x", "garbage") and not verify_password("x", "scrypt$1$2$3$a$b")


def test_users_file_roundtrip_and_validation(tmp_path):
    store = UserStore(tmp_path / "u.json")
    store.save({"dana": User("dana", "executive", ["public", "executive"], hash_password("pw-12345"))})
    users = store.load()
    assert users["dana"].role == "executive" and users["dana"].groups == ["public", "executive"]
    assert "pw-12345" not in (tmp_path / "u.json").read_text()      # only a hash is stored
    (tmp_path / "bad.json").write_text('{"x": {"hash": 1, "groups": "nope"}}')
    with pytest.raises(ValueError):
        UserStore(tmp_path / "bad.json").load()


# ---- sessions
def test_session_expires_when_idle_and_when_too_old():
    clock = Clock()
    sm = SessionManager(idle_seconds=900, max_seconds=7200, clock=clock)
    tok = sm.create(User("a", "r", ["public"], "h"))
    clock.t += 899
    assert sm.get(tok) is not None                  # activity extends the session
    clock.t += 899
    assert sm.get(tok) is not None
    clock.t += 901
    assert sm.get(tok) is None                      # 15 minutes without use
    tok2 = sm.create(User("a", "r", ["public"], "h"))
    for _ in range(9):                              # active every 14 minutes, but past the 2 hour cap
        clock.t += 840
        got = sm.get(tok2)
    assert got is None


def test_destroy_and_unknown_tokens():
    sm = SessionManager(900, 7200, clock=Clock())
    tok = sm.create(User("a", "r", ["public"], "h"))
    sm.destroy(tok)
    assert sm.get(tok) is None and sm.get("nope") is None and sm.get(None) is None


# ---- lockout
def test_lockout_after_failures_and_unlock_after_time():
    clock = Clock()
    guard = LoginGuard(max_failures=3, lockout_seconds=300, clock=clock)
    users = {"dana": User("dana", "executive", ["public"], hash_password("right-password"))}
    for _ in range(3):
        assert check_login(users, guard, "dana", "wrong") is None
    assert check_login(users, guard, "dana", "right-password") is None      # locked, even with the right password
    clock.t += 301
    assert check_login(users, guard, "DANA", "right-password").name == "dana"
    assert check_login(users, guard, "nobody", "x") is None


# ---- through the API
@pytest.fixture
def secured(tmp_path, corpus_dir):
    a = fresh_atlas(tmp_path, corpus_dir)
    users_file = tmp_path / "users.json"
    UserStore(users_file).save({
        "gia": User("gia", "guest", ["demo"], hash_password("guest-password")),
        "dana": User("dana", "executive", ["demo", "restricted"], hash_password("exec-password")),
        "root": User("root", "admin", ["demo", "restricted"], hash_password("admin-password"))})
    a.cfg.auth = AuthCfg(enabled=True, users_file=str(users_file), max_failed_logins=3)
    app = create_app(a.cfg, a, tokens={})
    return app, TestClient(app), a


def login(client, name, password):
    return client.post("/login", json={"username": name, "password": password})


def test_login_is_required(secured, questions):
    _, c, _ = secured
    q = next(q for q in questions if q["kind"] == "answerable" and q["access_group"] == "demo")
    assert c.post("/query", json={"question": q["question"]}).status_code == 401
    assert c.get("/documents").status_code == 401
    assert c.get("/me").status_code == 401
    assert c.get("/health").json()["auth"] == "session"


def test_wrong_credentials_are_indistinguishable(secured):
    _, c, _ = secured
    a, b = login(c, "gia", "wrong"), login(c, "nobody", "wrong")
    assert a.status_code == b.status_code == 401 and a.json() == b.json()
    assert COOKIE not in c.cookies


def test_groups_come_from_the_account_not_the_browser(secured, questions):
    _, c, _ = secured
    q = next(q for q in questions if q["kind"] == "answerable" and q["access_group"] == "restricted")
    r = login(c, "gia", "guest-password")
    assert r.status_code == 200 and r.json() == {"user": "gia", "role": "guest"}
    cookie = r.headers["set-cookie"].lower()
    assert "httponly" in cookie and "samesite=strict" in cookie
    # the guest cannot claim the restricted group, by header or by asking for the restricted page
    r = c.post("/query", json={"question": q["question"]}, headers={"X-Atlas-Groups": "demo,restricted"})
    assert r.status_code == 200 and not any(e["doc_id"] == q["doc_id"] for e in r.json()["evidence"])
    assert c.get(f"/pages/{q['doc_id']}/1.png", headers={"X-Atlas-Groups": "restricted"}).status_code == 404
    c.post("/logout")
    assert login(c, "dana", "exec-password").status_code == 200
    r = c.post("/query", json={"question": q["question"]})
    assert r.status_code == 200 and r.json()["answer"] in q["answers"]
    assert c.get(f"/pages/{q['doc_id']}/1.png").status_code == 200


def test_logout_ends_the_session(secured):
    _, c, _ = secured
    login(c, "gia", "guest-password")
    assert c.get("/me").json()["user"] == "gia"
    c.post("/logout")
    assert c.get("/me").status_code == 401


def test_idle_session_is_refused(secured):
    app, c, _ = secured
    login(c, "gia", "guest-password")
    assert c.get("/me").status_code == 200
    for s in app.state.sessions.sessions.values():
        s.last_seen -= 16 * 60                      # 16 minutes without use
    assert c.get("/me").status_code == 401
    assert c.post("/query", json={"question": "hello there"}).status_code == 401


def test_lockout_through_the_api(secured):
    app, c, _ = secured
    for _ in range(3):
        assert login(c, "gia", "wrong").status_code == 401
    assert login(c, "gia", "guest-password").status_code == 401           # locked
    app.state.guard.locked_until.clear()
    assert login(c, "gia", "guest-password").status_code == 200


def test_only_admin_can_delete(secured, questions):
    _, c, a = secured
    q = next(q for q in questions if q["kind"] == "answerable" and q["access_group"] == "demo")
    login(c, "dana", "exec-password")
    assert c.delete(f"/documents/{q['doc_id']}").status_code == 403
    c.post("/logout")
    login(c, "root", "admin-password")
    assert c.delete(f"/documents/{q['doc_id']}").status_code == 200


def test_ui_config_hides_group_names_before_login(secured):
    _, c, _ = secured
    ui = c.get("/ui-config").json()
    assert ui["auth"] is True and ui["scopes"] == [] and ui["idle_minutes"] == 15


def test_auth_enabled_without_users_refuses_to_start(tmp_path, corpus_dir):
    a = fresh_atlas(tmp_path, corpus_dir)
    a.cfg.auth = AuthCfg(enabled=True, users_file=str(tmp_path / "missing.json"))
    with pytest.raises(RuntimeError):
        create_app(a.cfg, a, tokens={})

'@
Write-File 'docs/DEPLOY.md' @'
# Deployment notes

**Status: the container files are written but the image has not been built or run** (no Docker daemon was available while
building). What was verified: a clean `pip install .` into a fresh virtual environment, then the same steps as
`docker/entrypoint.sh` (generate corpus, ingest, serve), `/health`, token auth (401 without a token) and the viewer.

## Hugging Face Spaces (free CPU, Docker)

```powershell
py -m pip install huggingface_hub
py -c "from huggingface_hub import login; login()"     # paste a WRITE token from huggingface.co/settings/tokens
py scripts\deploy_hf.py --dry-run                      # check what will be uploaded
py scripts\deploy_hf.py                                # creates a PRIVATE Space <you>/atlas-demo and uploads
```

The Space builds the Dockerfile, creates the synthetic corpus on first start and serves the viewer on port 7860. The
script makes the Space private by default; `--public` or the Space settings change that. The demo runs in dev-header
mode (the viewer's scope selector sends the group), so anyone who can open it can claim the `restricted` group: it holds
only synthetic documents, and nothing real should be uploaded. The rate limit (120 per minute) is shared by all visitors
because the host proxy hides client addresses. Free Spaces sleep when idle and rebuild the index on restart.

## Your own documents (local only)

```powershell
py -m pip install pymupdf pillow
py scripts\import_docs.py C:\path\to\my_docs            # PDFs and images -> data\real\corpus
py -m atlas --config configs\real.toml ingest
py -m atlas --config configs\real.toml serve              # http://127.0.0.1:8000
```

Web pages: add `--urls urls.txt` (one URL per line) or drop saved `.html` files in the folder; this needs
`py -m pip install playwright` and `py -m playwright install chromium` once.

Keep real documents off the public Space: its access control is a demonstration (the browser declares its group).
To host real documents, run the container privately with `ATLAS_REQUIRE_AUTH=1` and `ATLAS_API_TOKENS` set.

## Login (accounts, not a dropdown)

With `[auth] enabled = true` (set in `configs/finance.toml`) users sign in with a username and password. The server looks up
their account and fixes their groups; the browser holds only an opaque session cookie (HttpOnly, SameSite=Strict) and cannot
claim a group. Sessions end after 15 minutes without use and after 2 hours in all; five wrong passwords lock an account for
five minutes. Deleting documents through the API needs the role `admin`.

```powershell
py scripts\manage_users.py add dana --role executive --groups public,strategy,executive   # prompts for a password
py scripts\manage_users.py add sam  --role analyst   --groups public,strategy
py scripts\manage_users.py add gia  --role guest     --groups public
py scripts\manage_users.py list
py -m atlas --config configs\finance.toml serve
```

Accounts are stored in `data\finance\users.json` (password hashes only; git ignores `data\`). Serve over HTTPS and set
`secure_cookie = true` before exposing it beyond your own machine. Not included: sign-up, password reset, two-factor login,
single sign-on, per-page permissions.

## Container

```bash
docker build -t atlas .
docker run -p 7860:7860 \
  -e ATLAS_API_TOKENS='{"change-me-demo": ["demo"], "change-me-admin": ["demo", "restricted"]}' \
  -e ATLAS_REQUIRE_AUTH=1 atlas
```

First start builds the synthetic demo corpus and index (about a minute), then serves on `$PORT`.

## Before exposing it to anyone

- **Authorization.** Without `ATLAS_API_TOKENS` the server trusts the `X-Atlas-Groups` header, so anyone can claim any
  group. Always set tokens (and `ATLAS_REQUIRE_AUTH=1`, which refuses to start without them). Tokens map to groups on
  the server; the header is ignored in token mode. Tokens live in the environment, never in config files.
- **Rate limit.** `ATLAS_RATE_LIMIT_PER_MIN=60` (per client address; behind a proxy, configure it to pass the real address).
- **External calls.** Hosted LLM or embedding calls send document text to a third party, including restricted documents
  at ingest. They stay disabled unless `ATLAS_ALLOW_EXTERNAL=1`. Keys come from `ATLAS_LLM_API_KEY` and
  `ATLAS_EMBED_API_KEY`; embeddings also need `ATLAS_EMBED_BASE_URL`.
- **Concurrency.** One lock serializes queries, ingests and deletes over a single SQLite connection. Fine for a demo,
  not a design for many concurrent users.
- **Storage.** SQLite and a local directory. On free hosts with ephemeral disks, the index rebuilds on every restart.

## Free-tier hosting

Not tried. Any container host with a persistent disk and roughly 1 GB of memory should run the extractive/hashing build.
The learned-encoder and SigLIP options need several hundred MB to 1 GB more and a model download, which free tiers
often cannot hold. The earlier plan's Qdrant / Neon / R2 stack is not implemented; `Store` and `LocalObjectStore` are the
seams where it would go.

'@
Write-Host "Login installed. Next: create users with scripts\manage_users.py, then serve. Done."
