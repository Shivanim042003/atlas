"""SQLite metadata store and a local object store (S3-compatible interface in spirit).

The slice keeps everything on disk so it runs offline. Production would swap in PostgreSQL,
Qdrant and S3-compatible storage behind the same method surface.
"""
from __future__ import annotations

import hashlib
import json
import shutil
import sqlite3
import time
from pathlib import Path
from typing import Any

SCHEMA = """
CREATE TABLE IF NOT EXISTS documents (
    doc_id TEXT PRIMARY KEY, content_hash TEXT NOT NULL, job_key TEXT NOT NULL,
    processing_version TEXT NOT NULL, ocr_source TEXT NOT NULL, state TEXT NOT NULL,
    access_group TEXT NOT NULL, n_pages INTEGER NOT NULL DEFAULT 0, error TEXT, attempts INTEGER NOT NULL DEFAULT 0,
    updated_at REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS pages (
    doc_id TEXT NOT NULL, page_number INTEGER NOT NULL, object_key TEXT NOT NULL,
    width INTEGER NOT NULL, height INTEGER NOT NULL, n_words INTEGER NOT NULL,
    PRIMARY KEY (doc_id, page_number)
);
CREATE TABLE IF NOT EXISTS lines (
    doc_id TEXT NOT NULL, page_number INTEGER NOT NULL, line_idx INTEGER NOT NULL, text TEXT NOT NULL,
    x0 REAL NOT NULL, y0 REAL NOT NULL, x1 REAL NOT NULL, y1 REAL NOT NULL,
    first_word INTEGER NOT NULL, last_word INTEGER NOT NULL,
    PRIMARY KEY (doc_id, page_number, line_idx)
);
CREATE TABLE IF NOT EXISTS chunks (
    chunk_id TEXT PRIMARY KEY, doc_id TEXT NOT NULL, page_number INTEGER NOT NULL, chunk_idx INTEGER NOT NULL,
    element_type TEXT NOT NULL, text TEXT NOT NULL,
    x0 REAL NOT NULL, y0 REAL NOT NULL, x1 REAL NOT NULL, y1 REAL NOT NULL,
    first_word INTEGER NOT NULL, last_word INTEGER NOT NULL,
    source_object_key TEXT NOT NULL, extraction_method TEXT NOT NULL, content_hash TEXT NOT NULL,
    parser_version TEXT NOT NULL, index_version TEXT NOT NULL, access_group TEXT NOT NULL,
    bbox_coordinate_system TEXT NOT NULL DEFAULT 'normalized_top_left', vec BLOB NOT NULL
);
CREATE INDEX IF NOT EXISTS chunks_doc ON chunks(doc_id);
CREATE TABLE IF NOT EXISTS page_vectors (
    doc_id TEXT NOT NULL, page_number INTEGER NOT NULL, encoder TEXT NOT NULL, access_group TEXT NOT NULL,
    vec BLOB NOT NULL, PRIMARY KEY (doc_id, page_number)
);
CREATE TABLE IF NOT EXISTS answer_cache (
    cache_key TEXT PRIMARY KEY, response_json TEXT NOT NULL, doc_ids TEXT NOT NULL, created_at REAL NOT NULL
);
"""

STATES = ("queued", "parsing", "indexing", "ready", "failed")


class LocalObjectStore:
    def __init__(self, root: Path):
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)

    def path(self, key: str) -> Path:
        resolved = (self.root / key).resolve()
        if self.root.resolve() not in resolved.parents:
            raise ValueError("object key escapes the store root")
        return resolved

    def put_file(self, key: str, src: Path) -> None:
        dest = self.path(key)
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, dest)

    def exists(self, key: str) -> bool:
        return self.path(key).is_file()

    def read(self, key: str) -> bytes:
        return self.path(key).read_bytes()

    def delete_prefix(self, prefix: str) -> int:
        target = self.path(prefix)
        if not target.exists():
            return 0
        count = sum(1 for p in target.rglob("*") if p.is_file())
        shutil.rmtree(target)
        return count

    def list_prefix(self, prefix: str) -> list[str]:
        target = self.path(prefix)
        if not target.exists():
            return []
        return sorted(str(p.relative_to(self.root.resolve())) for p in target.rglob("*") if p.is_file())


class Store:
    def __init__(self, db_path: Path, objects_dir: Path):
        db_path = Path(db_path)
        db_path.parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(db_path, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self.conn.executescript(SCHEMA)
        self.objects = LocalObjectStore(objects_dir)

    # ---- documents and jobs
    def get_document(self, doc_id: str) -> dict | None:
        row = self.conn.execute("SELECT * FROM documents WHERE doc_id = ?", (doc_id,)).fetchone()
        return dict(row) if row else None

    def set_state(self, doc_id: str, state: str, error: str | None = None, **fields: Any) -> None:
        assert state in STATES, state
        sets = ["state = ?", "error = ?", "updated_at = ?"]
        vals: list[Any] = [state, error, time.time()]
        for key, value in fields.items():
            sets.append(f"{key} = ?")
            vals.append(value)
        vals.append(doc_id)
        self.conn.execute(f"UPDATE documents SET {', '.join(sets)} WHERE doc_id = ?", vals)
        self.conn.commit()

    def upsert_document(self, doc_id: str, content_hash: str, job_key: str, processing_version: str,
                        ocr_source: str, access_group: str) -> None:
        self.conn.execute(
            """INSERT INTO documents(doc_id, content_hash, job_key, processing_version, ocr_source, state,
                                      access_group, updated_at, attempts)
               VALUES(?,?,?,?,?, 'queued', ?, ?, 0)
               ON CONFLICT(doc_id) DO UPDATE SET content_hash=excluded.content_hash, job_key=excluded.job_key,
                 processing_version=excluded.processing_version, ocr_source=excluded.ocr_source,
                 state='queued', access_group=excluded.access_group, error=NULL, updated_at=excluded.updated_at""",
            (doc_id, content_hash, job_key, processing_version, ocr_source, access_group, time.time()),
        )
        self.conn.commit()

    def list_documents(self, groups: list[str] | None = None) -> list[dict]:
        rows = self.conn.execute("SELECT * FROM documents ORDER BY doc_id").fetchall()
        docs = [dict(r) for r in rows]
        if groups is not None:
            docs = [d for d in docs if d["access_group"] in groups]
        return docs

    def document_group(self, doc_id: str) -> str | None:
        row = self.conn.execute("SELECT access_group FROM documents WHERE doc_id = ? AND state = 'ready'",
                                (doc_id,)).fetchone()
        return row["access_group"] if row else None

    # ---- bulk replace of one document's derived data (single transaction)
    def replace_document_data(self, doc_id: str, pages: list[dict], lines: list[dict], chunks: list[dict],
                              page_vectors: list[dict] | None = None) -> None:
        with self.conn:
            for table in ("chunks", "lines", "pages", "page_vectors"):
                self.conn.execute(f"DELETE FROM {table} WHERE doc_id = ?", (doc_id,))
            self.conn.executemany(
                "INSERT INTO pages VALUES(:doc_id,:page_number,:object_key,:width,:height,:n_words)", pages)
            self.conn.executemany(
                "INSERT INTO lines VALUES(:doc_id,:page_number,:line_idx,:text,:x0,:y0,:x1,:y1,:first_word,:last_word)",
                lines)
            self.conn.executemany(
                """INSERT INTO chunks(chunk_id,doc_id,page_number,chunk_idx,element_type,text,x0,y0,x1,y1,first_word,
                   last_word,source_object_key,extraction_method,content_hash,parser_version,index_version,
                   access_group,bbox_coordinate_system,vec)
                   VALUES(:chunk_id,:doc_id,:page_number,:chunk_idx,:element_type,:text,:x0,:y0,:x1,:y1,:first_word,
                   :last_word,:source_object_key,:extraction_method,:content_hash,:parser_version,:index_version,
                   :access_group,:bbox_coordinate_system,:vec)""", chunks)
            if page_vectors:
                self.conn.executemany(
                    "INSERT INTO page_vectors VALUES(:doc_id,:page_number,:encoder,:access_group,:vec)", page_vectors)

    def ready_page_vectors(self) -> list[sqlite3.Row]:
        return self.conn.execute(
            """SELECT v.* FROM page_vectors v JOIN documents d ON d.doc_id = v.doc_id WHERE d.state = 'ready'
               ORDER BY v.doc_id, v.page_number""").fetchall()

    def ready_chunks(self) -> list[sqlite3.Row]:
        return self.conn.execute(
            """SELECT c.* FROM chunks c JOIN documents d ON d.doc_id = c.doc_id WHERE d.state = 'ready'
               ORDER BY c.doc_id, c.page_number, c.chunk_idx""").fetchall()

    def lines_for_page(self, doc_id: str, page: int) -> list[dict]:
        rows = self.conn.execute(
            "SELECT * FROM lines WHERE doc_id = ? AND page_number = ? ORDER BY line_idx", (doc_id, page)).fetchall()
        return [dict(r) for r in rows]

    def page_row(self, doc_id: str, page: int) -> dict | None:
        row = self.conn.execute("SELECT * FROM pages WHERE doc_id = ? AND page_number = ?", (doc_id, page)).fetchone()
        return dict(row) if row else None

    def corpus_version(self) -> str:
        rows = self.conn.execute(
            "SELECT doc_id, content_hash, job_key FROM documents WHERE state = 'ready' ORDER BY doc_id").fetchall()
        digest = hashlib.sha256(json.dumps([tuple(r) for r in rows]).encode()).hexdigest()
        return digest[:12]

    # ---- cache
    def cache_get(self, key: str) -> dict | None:
        row = self.conn.execute("SELECT response_json FROM answer_cache WHERE cache_key = ?", (key,)).fetchone()
        return json.loads(row["response_json"]) if row else None

    def cache_put(self, key: str, response: dict, doc_ids: list[str]) -> None:
        with self.conn:
            self.conn.execute(
                "INSERT OR REPLACE INTO answer_cache VALUES(?,?,?,?)",
                (key, json.dumps(response), json.dumps(sorted(set(doc_ids))), time.time()))

    def cache_delete_for_doc(self, doc_id: str) -> int:
        rows = self.conn.execute("SELECT cache_key, doc_ids FROM answer_cache").fetchall()
        stale = [r["cache_key"] for r in rows if doc_id in json.loads(r["doc_ids"])]
        with self.conn:
            self.conn.executemany("DELETE FROM answer_cache WHERE cache_key = ?", [(k,) for k in stale])
        return len(stale)

    # ---- deletion
    def delete_document(self, doc_id: str) -> dict:
        counts = {}
        with self.conn:
            for table in ("chunks", "lines", "pages", "page_vectors", "documents"):
                cur = self.conn.execute(f"DELETE FROM {table} WHERE doc_id = ?", (doc_id,))
                counts[table] = cur.rowcount
        counts["cache_entries"] = self.cache_delete_for_doc(doc_id)
        counts["objects"] = self.objects.delete_prefix(f"documents/{doc_id}")
        return counts

    def residuals(self, doc_id: str) -> dict:
        out = {}
        for table in ("chunks", "lines", "pages", "page_vectors", "documents"):
            out[table] = self.conn.execute(f"SELECT COUNT(*) FROM {table} WHERE doc_id = ?", (doc_id,)).fetchone()[0]
        out["cache_entries"] = sum(
            1 for r in self.conn.execute("SELECT doc_ids FROM answer_cache").fetchall()
            if doc_id in json.loads(r["doc_ids"]))
        out["objects"] = len(self.objects.list_prefix(f"documents/{doc_id}"))
        return out