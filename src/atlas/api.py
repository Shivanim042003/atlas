"""FastAPI app: query, documents, page images, deletion, and the static viewer.

Authorization is a stand-in: callers declare groups via the X-Atlas-Groups header (default "demo").
That is a synthetic access model for the slice, not authentication.
"""
from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, Header, HTTPException
from fastapi.responses import FileResponse, Response
from pydantic import BaseModel

from .config import Config
from .service import Atlas

WEB_DIR = Path(__file__).parent / "web"


class QueryRequest(BaseModel):
    question: str
    doc_id: str | None = None
    mode: str | None = None
    use_cache: bool = True


def _groups(header: str | None) -> list[str]:
    return [g.strip() for g in (header or "demo").split(",") if g.strip()]


def create_app(cfg: Config, atlas: Atlas | None = None) -> FastAPI:
    app = FastAPI(title="Atlas slice", version="0.1.0")
    svc = atlas or Atlas(cfg, trace_path=cfg.artifacts_dir / "traces" / "api.jsonl")

    @app.get("/health")
    def health():
        return {"status": "ok", "chunks": len(svc.index), "corpus_version": svc.corpus_version,
                "answerer": svc.answerer.name, "encoder": svc.encoder.name}

    @app.post("/query")
    def query(req: QueryRequest, x_atlas_groups: str | None = Header(default=None)):
        if not req.question.strip():
            raise HTTPException(422, "question is empty")
        if req.mode not in (None, "dense", "lexical", "hybrid"):
            raise HTTPException(422, "mode must be dense, lexical or hybrid")
        return svc.query(req.question, _groups(x_atlas_groups), req.doc_id, req.mode, req.use_cache)

    @app.get("/documents")
    def documents(x_atlas_groups: str | None = Header(default=None)):
        groups = _groups(x_atlas_groups)
        return [{"doc_id": d["doc_id"], "state": d["state"], "n_pages": d.get("n_pages")}
                for d in svc.store.list_documents(groups)]

    @app.get("/pages/{doc_id}/{page}.png")
    def page_image(doc_id: str, page: int, x_atlas_groups: str | None = Header(default=None)):
        # Unauthorized and nonexistent look identical: 404, never 403.
        if svc.store.document_group(doc_id) not in _groups(x_atlas_groups):
            raise HTTPException(404, "not found")
        row = svc.store.page_row(doc_id, page)
        if not row:
            raise HTTPException(404, "not found")
        return Response(svc.store.objects.read(row["object_key"]), media_type="image/png")

    @app.delete("/documents/{doc_id}")
    def delete(doc_id: str, x_atlas_groups: str | None = Header(default=None)):
        if svc.store.document_group(doc_id) not in _groups(x_atlas_groups):
            raise HTTPException(404, "not found")
        return svc.delete_document(doc_id)

    @app.get("/")
    def viewer():
        return FileResponse(WEB_DIR / "index.html")

    return app
