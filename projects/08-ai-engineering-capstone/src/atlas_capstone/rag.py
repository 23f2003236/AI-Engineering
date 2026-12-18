"""Tenant-isolated Hybrid RAG engine (SQLite + BM25 + dense hashing + RRF + LRU cache)."""
from __future__ import annotations

import hashlib
import json
import math
import re
import sqlite3
import struct
import threading
import time
from collections import Counter, OrderedDict
from dataclasses import dataclass

TOKEN_RE = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
STOPWORDS = {"the", "is", "a", "an", "of", "to", "in", "for", "and", "or", "on", "what", "how", "which"}


def _terms(text: str) -> list[str]:
    return [t for t in TOKEN_RE.findall(text.lower()) if t not in STOPWORDS]


def hash_embed(text: str, dims: int = 128) -> list[float]:
    vec = [0.0] * dims
    for tok in _terms(text):
        digest = hashlib.blake2b(tok.encode("utf-8"), digest_size=8).digest()
        bucket = int.from_bytes(digest[:4], "big") % dims
        sign = 1.0 if (digest[4] & 1) == 0 else -1.0
        vec[bucket] += sign
    norm = math.sqrt(sum(v * v for v in vec)) or 1.0
    return [v / norm for v in vec]


def cosine(a: list[float], b: list[float]) -> float:
    return sum(x * y for x, y in zip(a, b))


def chunk_text(text: str, size: int = 500, overlap: int = 80) -> list[str]:
    clean = " ".join(text.split())
    if not clean:
        return []
    if len(clean) <= size:
        return [clean]
    chunks: list[str] = []
    start = 0
    while start < len(clean):
        end = min(len(clean), start + size)
        chunks.append(clean[start:end].strip())
        if end == len(clean):
            break
        start = max(0, end - overlap)
    return chunks


@dataclass(frozen=True)
class RetrievedChunk:
    chunk_id: str
    source: str
    text: str
    fused_score: float
    relevance: float


class TenantRAGStore:
    """SQLite-backed tenant-scoped hybrid index with in-memory answer cache."""

    def __init__(self, db_path: str = "capstone.db", *, cache_ttl_s: float = 120.0) -> None:
        self.db_path = db_path
        self._lock = threading.RLock()
        self._conn = sqlite3.connect(db_path, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS chunks (
                chunk_id TEXT PRIMARY KEY,
                tenant_id TEXT NOT NULL,
                source TEXT NOT NULL,
                text TEXT NOT NULL,
                vec BLOB NOT NULL
            );
            CREATE INDEX IF NOT EXISTS idx_chunks_tenant ON chunks(tenant_id);
            """
        )
        self._cache: OrderedDict[str, tuple[float, dict]] = OrderedDict()
        self._cache_ttl_s = cache_ttl_s

    def close(self) -> None:
        with self._lock:
            self._conn.close()

    def _invalidate_tenant_cache(self, tenant_id: str) -> None:
        prefix = f"{tenant_id}:"
        for k in [k for k in self._cache if k.startswith(prefix)]:
            del self._cache[k]

    def cache_get(self, tenant_id: str, question: str) -> dict | None:
        key = f"{tenant_id}:{' '.join(question.lower().split())}"
        with self._lock:
            item = self._cache.get(key)
            if not item:
                return None
            exp, val = item
            if exp <= time.monotonic():
                del self._cache[key]
                return None
            self._cache.move_to_end(key)
            return dict(val)

    def cache_set(self, tenant_id: str, question: str, value: dict) -> None:
        key = f"{tenant_id}:{' '.join(question.lower().split())}"
        with self._lock:
            self._cache[key] = (time.monotonic() + self._cache_ttl_s, dict(value))
            if len(self._cache) > 256:
                self._cache.popitem(last=False)

    def ingest(self, tenant_id: str, source: str, text: str) -> int:
        pieces = chunk_text(text)
        if not pieces:
            raise ValueError("Document text must not be empty.")
        with self._lock:
            self._conn.execute(
                "DELETE FROM chunks WHERE tenant_id = ? AND source = ?",
                (tenant_id, source),
            )
            for idx, piece in enumerate(pieces):
                cid = f"{tenant_id}:{source}#c{idx}"
                vec = hash_embed(piece)
                blob = struct.pack(f"{len(vec)}f", *vec)
                self._conn.execute(
                    "INSERT INTO chunks (chunk_id, tenant_id, source, text, vec) VALUES (?, ?, ?, ?, ?)",
                    (cid, tenant_id, source, piece, blob),
                )
            self._conn.commit()
            self._invalidate_tenant_cache(tenant_id)
        return len(pieces)

    def count_chunks(self, tenant_id: str | None = None) -> int:
        with self._lock:
            if tenant_id is None:
                return int(self._conn.execute("SELECT COUNT(*) FROM chunks").fetchone()[0])
            return int(
                self._conn.execute("SELECT COUNT(*) FROM chunks WHERE tenant_id = ?", (tenant_id,)).fetchone()[0]
            )

    def hybrid_search(self, tenant_id: str, query: str, *, k: int = 4, rrf_k: int = 60) -> list[RetrievedChunk]:
        with self._lock:
            rows = self._conn.execute(
                "SELECT chunk_id, source, text, vec FROM chunks WHERE tenant_id = ?",
                (tenant_id,),
            ).fetchall()
        if not rows:
            return []

        q_vec = hash_embed(query)
        q_terms = list(dict.fromkeys(_terms(query)))

        # Dense ranking
        dense_ranked: list[tuple[str, float]] = []
        by_id: dict[str, tuple[str, str]] = {}
        doc_terms: dict[str, Counter[str]] = {}
        for r in rows:
            cid = r["chunk_id"]
            by_id[cid] = (r["source"], r["text"])
            vec = list(struct.unpack("128f", r["vec"]))
            dense_ranked.append((cid, cosine(q_vec, vec)))
            doc_terms[cid] = Counter(_terms(r["text"]))
        dense_ranked.sort(key=lambda x: (-x[1], x[0]))

        # BM25 ranking
        n_docs = len(rows)
        avgdl = sum(sum(c.values()) for c in doc_terms.values()) / max(1, n_docs)
        bm25_scores: dict[str, float] = {}
        for term in q_terms:
            df = sum(1 for c in doc_terms.values() if c[term] > 0)
            if df == 0:
                continue
            idf = math.log((n_docs - df + 0.5) / (df + 0.5) + 1.0)
            for cid, counts in doc_terms.items():
                tf = counts[term]
                if tf == 0:
                    continue
                dl = sum(counts.values())
                denom = tf + 1.5 * (1.0 - 0.75 + 0.75 * dl / max(1.0, avgdl))
                bm25_scores[cid] = bm25_scores.get(cid, 0.0) + idf * (tf * 2.5) / denom
        bm25_ranked = sorted(bm25_scores.items(), key=lambda x: (-x[1], x[0]))

        fused: dict[str, float] = {}
        for rank, (cid, _) in enumerate(dense_ranked[: max(k * 3, 12)], start=1):
            fused[cid] = fused.get(cid, 0.0) + 1.0 / (rrf_k + rank)
        for rank, (cid, _) in enumerate(bm25_ranked[: max(k * 3, 12)], start=1):
            fused[cid] = fused.get(cid, 0.0) + 1.0 / (rrf_k + rank)

        q_set = set(q_terms)
        results: list[RetrievedChunk] = []
        for cid, f_score in sorted(fused.items(), key=lambda x: (-x[1], x[0]))[:k]:
            source, text = by_id[cid]
            t_set = set(_terms(text))
            rel = round(len(q_set & t_set) / max(1, len(q_set)), 4)
            results.append(RetrievedChunk(chunk_id=cid, source=source, text=text, fused_score=round(f_score, 6), relevance=rel))
        results.sort(key=lambda h: (-h.relevance, -h.fused_score, h.chunk_id))
        return results
