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
CSP = ("default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; "
       "img-src 'self' data: blob:; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'")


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
            if len(self.hits) > 10000:                     # drop clients with no recent hits so memory stays bounded
                for k in [k for k, v in self.hits.items() if k != client and (not v or now - v[-1] > 60)]:
                    del self.hits[k]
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

    production = os.environ.get("ATLAS_PRODUCTION") == "1"
    if production:                                         # refuse to start in a weak configuration
        if sessions is None and not tokens:
            raise RuntimeError("ATLAS_PRODUCTION=1 but neither login mode nor API tokens is configured "
                               "(dev-header mode lets anyone claim any group)")
        if sessions is not None and not cfg.auth.secure_cookie:
            raise RuntimeError("ATLAS_PRODUCTION=1 requires [auth] secure_cookie = true (serve over HTTPS)")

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
        response.headers["Content-Security-Policy"] = CSP
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "no-referrer"
        return response

    @app.get("/health")
    def health():
        if production:                                     # nothing about the corpus for unauthenticated callers
            return {"status": "ok" if not svc.index_mismatch else "degraded"}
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
