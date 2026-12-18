"""SQLite persistence: documents, chunks and float32 embeddings.

Single-node, zero-ops, transactional. For larger corpora swap this class for
pgvector / FAISS / a managed vector DB — the methods used by the retriever are
``all_chunks()``, ``dense_search()`` and ``get_vectors()``.
"""
from __future__ import annotations

import json
import math
import sqlite3
import threading
from array import array
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Sequence

SCHEMA = """
CREATE TABLE IF NOT EXISTS documents (
    doc_id        TEXT PRIMARY KEY,
    source        TEXT NOT NULL,
    title         TEXT NOT NULL,
    content_hash  TEXT NOT NULL,
    metadata_json TEXT NOT NULL DEFAULT '{}',
    version       INTEGER NOT NULL DEFAULT 1,
    updated_at    TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS chunks (
    chunk_id      TEXT PRIMARY KEY,
    doc_id        TEXT NOT NULL REFERENCES documents(doc_id) ON DELETE CASCADE,
    seq           INTEGER NOT NULL,
    text          TEXT NOT NULL,
    start_char    INTEGER NOT NULL DEFAULT 0,
    end_char      INTEGER NOT NULL DEFAULT 0,
    metadata_json TEXT NOT NULL DEFAULT '{}',
    embedding     BLOB NOT NULL,
    dim           INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_chunks_doc ON chunks(doc_id);
"""


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def pack_vector(vec: Sequence[float]) -> bytes:
    return array("f", (float(v) for v in vec)).tobytes()


def unpack_vector(blob: bytes) -> list[float]:
    arr = array("f")
    arr.frombytes(blob)
    return list(arr)


def _cosine(a: Sequence[float], b: Sequence[float]) -> float:
    if len(a) != len(b):
        return 0.0
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    if na == 0.0 or nb == 0.0:
        return 0.0
    return dot / (na * nb)


@dataclass(frozen=True)
class DocumentRecord:
    doc_id: str
    source: str
    title: str
    content_hash: str
    metadata: dict
    version: int
    updated_at: str
    chunk_count: int = 0


@dataclass(frozen=True)
class ChunkInput:
    chunk_id: str
    seq: int
    text: str
    start: int
    end: int
    metadata: dict
    embedding: list[float]


@dataclass(frozen=True)
class ChunkRecord:
    chunk_id: str
    doc_id: str
    seq: int
    text: str
    title: str
    source: str
    metadata: dict = field(default_factory=dict)


@dataclass(frozen=True)
class DenseHit:
    chunk_id: str
    doc_id: str
    seq: int
    text: str
    title: str
    source: str
    metadata: dict
    score: float


class SQLiteStore:
    def __init__(self, db_path: str = ":memory:"):
        self.db_path = db_path
        self._lock = threading.RLock()
        self._conn = sqlite3.connect(db_path, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        # Bumped on every write; retrievers use it to know when to rebuild caches.
        self.revision = 0
        with self._lock:
            self._conn.execute("PRAGMA foreign_keys = ON")
            self._conn.executescript(SCHEMA)
            self._conn.commit()

    def close(self) -> None:
        with self._lock:
            self._conn.close()

    # --------------------------------------------------------------- documents
    @staticmethod
    def _row_to_doc(row: sqlite3.Row) -> DocumentRecord:
        return DocumentRecord(
            doc_id=row["doc_id"],
            source=row["source"],
            title=row["title"],
            content_hash=row["content_hash"],
            metadata=json.loads(row["metadata_json"]),
            version=row["version"],
            updated_at=row["updated_at"],
            chunk_count=row["chunk_count"],
        )

    def get_document(self, doc_id: str) -> DocumentRecord | None:
        with self._lock:
            row = self._conn.execute(
                """SELECT d.*, (SELECT COUNT(*) FROM chunks c WHERE c.doc_id = d.doc_id) AS chunk_count
                   FROM documents d WHERE d.doc_id = ?""",
                (doc_id,),
            ).fetchone()
        return self._row_to_doc(row) if row else None

    def list_documents(self) -> list[DocumentRecord]:
        with self._lock:
            rows = self._conn.execute(
                """SELECT d.*, (SELECT COUNT(*) FROM chunks c WHERE c.doc_id = d.doc_id) AS chunk_count
                   FROM documents d ORDER BY d.source, d.doc_id"""
            ).fetchall()
        return [self._row_to_doc(row) for row in rows]

    def save_document(
        self,
        *,
        doc_id: str,
        source: str,
        title: str,
        content_hash: str,
        metadata: dict,
        chunks: Sequence[ChunkInput],
    ) -> tuple[str, int]:
        """Atomically insert/replace a document and all of its chunks.

        Returns ``("created" | "updated", version)``.
        """
        now = _utc_now()
        with self._lock, self._conn:
            existing = self._conn.execute(
                "SELECT version FROM documents WHERE doc_id = ?", (doc_id,)
            ).fetchone()
            if existing is None:
                version, status = 1, "created"
                self._conn.execute(
                    "INSERT INTO documents (doc_id, source, title, content_hash, metadata_json, version, updated_at)"
                    " VALUES (?, ?, ?, ?, ?, ?, ?)",
                    (doc_id, source, title, content_hash, json.dumps(metadata), version, now),
                )
            else:
                version, status = int(existing["version"]) + 1, "updated"
                self._conn.execute(
                    "UPDATE documents SET source = ?, title = ?, content_hash = ?, metadata_json = ?,"
                    " version = ?, updated_at = ? WHERE doc_id = ?",
                    (source, title, content_hash, json.dumps(metadata), version, now, doc_id),
                )
                self._conn.execute("DELETE FROM chunks WHERE doc_id = ?", (doc_id,))
            self._conn.executemany(
                """INSERT INTO chunks (chunk_id, doc_id, seq, text, start_char, end_char, metadata_json, embedding, dim)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                [
                    (
                        c.chunk_id,
                        doc_id,
                        c.seq,
                        c.text,
                        c.start,
                        c.end,
                        json.dumps(c.metadata),
                        pack_vector(c.embedding),
                        len(c.embedding),
                    )
                    for c in chunks
                ],
            )
            self.revision += 1
        return status, version

    def delete_document(self, doc_id: str) -> bool:
        with self._lock, self._conn:
            self._conn.execute("DELETE FROM chunks WHERE doc_id = ?", (doc_id,))
            cursor = self._conn.execute("DELETE FROM documents WHERE doc_id = ?", (doc_id,))
            if cursor.rowcount > 0:
                self.revision += 1
                return True
            return False

    # ------------------------------------------------------------------ chunks
    def get_chunk_texts(self, doc_id: str) -> list[tuple[int, str]]:
        with self._lock:
            rows = self._conn.execute(
                "SELECT seq, text FROM chunks WHERE doc_id = ? ORDER BY seq", (doc_id,)
            ).fetchall()
        return [(row["seq"], row["text"]) for row in rows]

    def all_chunks(self) -> list[ChunkRecord]:
        """Every chunk with its document title/source — used to build the BM25 index."""
        with self._lock:
            rows = self._conn.execute(
                """SELECT c.chunk_id, c.doc_id, c.seq, c.text, c.metadata_json AS chunk_meta,
                          d.title, d.source, d.metadata_json AS doc_meta
                   FROM chunks c JOIN documents d ON d.doc_id = c.doc_id
                   ORDER BY c.doc_id, c.seq"""
            ).fetchall()
        records: list[ChunkRecord] = []
        for row in rows:
            merged = {**json.loads(row["doc_meta"]), **json.loads(row["chunk_meta"])}
            records.append(
                ChunkRecord(
                    chunk_id=row["chunk_id"],
                    doc_id=row["doc_id"],
                    seq=row["seq"],
                    text=row["text"],
                    title=row["title"],
                    source=row["source"],
                    metadata=merged,
                )
            )
        return records

    def get_vectors(self, chunk_ids: Sequence[str]) -> dict[str, list[float]]:
        if not chunk_ids:
            return {}
        placeholders = ",".join("?" for _ in chunk_ids)
        with self._lock:
            rows = self._conn.execute(
                f"SELECT chunk_id, embedding FROM chunks WHERE chunk_id IN ({placeholders})",
                list(chunk_ids),
            ).fetchall()
        return {row["chunk_id"]: unpack_vector(row["embedding"]) for row in rows}

    # ------------------------------------------------------------------ search
    def dense_search(
        self,
        query_embedding: Sequence[float],
        k: int = 10,
        metadata_filter: dict | None = None,
    ) -> list[DenseHit]:
        """Brute-force cosine top-k (optionally filtered by metadata)."""
        if k <= 0:
            return []
        with self._lock:
            rows = self._conn.execute(
                """SELECT c.chunk_id, c.doc_id, c.seq, c.text, c.metadata_json AS chunk_meta,
                          c.embedding, d.title, d.source, d.metadata_json AS doc_meta
                   FROM chunks c JOIN documents d ON d.doc_id = c.doc_id"""
            ).fetchall()
        hits: list[DenseHit] = []
        for row in rows:
            doc_meta = json.loads(row["doc_meta"])
            chunk_meta = json.loads(row["chunk_meta"])
            merged = {**doc_meta, **chunk_meta}
            if metadata_filter and any(merged.get(key) != value for key, value in metadata_filter.items()):
                continue
            score = _cosine(query_embedding, unpack_vector(row["embedding"]))
            hits.append(
                DenseHit(
                    chunk_id=row["chunk_id"],
                    doc_id=row["doc_id"],
                    seq=row["seq"],
                    text=row["text"],
                    title=row["title"],
                    source=row["source"],
                    metadata=merged,
                    score=round(score, 6),
                )
            )
        hits.sort(key=lambda hit: (-hit.score, hit.chunk_id))
        return hits[:k]

    # ------------------------------------------------------------------- stats
    def count_documents(self) -> int:
        with self._lock:
            return int(self._conn.execute("SELECT COUNT(*) FROM documents").fetchone()[0])

    def count_chunks(self) -> int:
        with self._lock:
            return int(self._conn.execute("SELECT COUNT(*) FROM chunks").fetchone()[0])
