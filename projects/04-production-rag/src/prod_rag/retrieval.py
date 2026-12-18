"""Retrieval building blocks: hybrid BM25 + dense with RRF fusion, reranking, MMR.

Pipeline shape:

    query ──► BM25 (lexical)   ──► rank list A ─┐
          └─► dense (semantic) ──► rank list B ─┴─► RRF fuse ─► rerank ─► MMR? ─► top-k

Why RRF? BM25 scores and cosine scores live on different scales, so adding them
directly is fragile. Reciprocal Rank Fusion only looks at *ranks*:

    RRF(d) = Σ over rankers   weight_i / (rrf_k + rank_i(d))

It is parameter-light and robust across corpora — a solid default before you
reach for learned fusion.
"""
from __future__ import annotations

from collections import OrderedDict
from dataclasses import dataclass, replace
from typing import Sequence

from .bm25 import BM25Index
from .embeddings import Embedder, cosine_similarity
from .store import ChunkRecord, SQLiteStore
from .text import content_terms


@dataclass(frozen=True)
class RetrievedHit:
    chunk_id: str
    doc_id: str
    seq: int
    text: str
    title: str
    source: str
    metadata: dict
    dense_score: float | None = None
    bm25_score: float | None = None
    fused_score: float = 0.0
    rerank_score: float | None = None

    def to_dict(self) -> dict:
        return {
            "chunk_id": self.chunk_id,
            "doc_id": self.doc_id,
            "source": self.source,
            "title": self.title,
            "seq": self.seq,
            "dense_score": self.dense_score,
            "bm25_score": self.bm25_score,
            "fused_score": self.fused_score,
            "rerank_score": self.rerank_score,
            "text": self.text,
            "metadata": self.metadata,
        }


class HybridRetriever:
    """Combines a cached BM25 index with dense vector search from the store."""

    def __init__(
        self,
        store: SQLiteStore,
        embedder: Embedder,
        *,
        rrf_k: int = 60,
        bm25_weight: float = 1.0,
        dense_weight: float = 1.0,
        query_cache_size: int = 256,
    ):
        if rrf_k <= 0:
            raise ValueError("rrf_k must be positive")
        self.store = store
        self.embedder = embedder
        self.rrf_k = rrf_k
        self.bm25_weight = bm25_weight
        self.dense_weight = dense_weight
        self._query_vec_cache: OrderedDict[str, list[float]] = OrderedDict()
        self._query_cache_size = query_cache_size
        self._bm25: BM25Index | None = None
        self._bm25_revision: int = -1
        self._chunks: dict[str, ChunkRecord] = {}

    # ------------------------------------------------------------- BM25 index
    def _ensure_bm25(self) -> BM25Index:
        if self._bm25 is None or self._bm25_revision != self.store.revision:
            chunks = self.store.all_chunks()
            self._chunks = {chunk.chunk_id: chunk for chunk in chunks}
            self._bm25 = BM25Index.from_chunks([(c.chunk_id, c.text) for c in chunks])
            self._bm25_revision = self.store.revision
        return self._bm25

    def query_vector(self, query: str) -> list[float]:
        cached = self._query_vec_cache.get(query)
        if cached is not None:
            self._query_vec_cache.move_to_end(query)
            return cached
        vector = self.embedder.embed_query(query)
        self._query_vec_cache[query] = vector
        if len(self._query_vec_cache) > self._query_cache_size:
            self._query_vec_cache.popitem(last=False)
        return vector

    @staticmethod
    def _matches(record: ChunkRecord, metadata_filter: dict | None) -> bool:
        if not metadata_filter:
            return True
        return all(record.metadata.get(key) == value for key, value in metadata_filter.items())

    # ----------------------------------------------------------------- search
    def search(
        self,
        query: str,
        *,
        k: int = 10,
        mode: str = "hybrid",
        candidates: int | None = None,
        metadata_filter: dict | None = None,
    ) -> list[RetrievedHit]:
        """Search in ``hybrid``, ``bm25`` or ``dense`` mode.

        ``candidates`` is how many results per retriever feed the RRF fusion
        (default ``max(3 * k, 20)``). In single-mode searches it is ignored.
        """
        if mode not in {"hybrid", "bm25", "dense"}:
            raise ValueError("mode must be 'hybrid', 'bm25' or 'dense'")
        if k <= 0:
            return []
        pool = candidates or max(3 * k, 20)
        query = (query or "").strip()
        if not query:
            return []

        if mode == "dense":
            dense = self.store.dense_search(self.query_vector(query), k=k, metadata_filter=metadata_filter)
            return [self._from_dense(hit, fused=hit.score) for hit in dense]

        bm25_index = self._ensure_bm25()
        if mode == "bm25":
            bm25_hits = bm25_index.search(query, k=None if metadata_filter else k)
            out: list[RetrievedHit] = []
            for hit in bm25_hits:
                record = self._chunks[hit.chunk_id]
                if not self._matches(record, metadata_filter):
                    continue
                out.append(self._from_chunk(record, bm25_score=hit.score, fused=hit.score))
                if len(out) == k:
                    break
            return out

        # ---- hybrid: both lists + RRF ------------------------------------
        dense_raw = self.store.dense_search(self.query_vector(query), k=pool, metadata_filter=metadata_filter)
        bm25_raw = bm25_index.search(query, k=None if metadata_filter else pool * 2)

        fused_scores: dict[str, float] = {}
        dense_by_id: dict[str, float] = {}
        bm25_by_id: dict[str, float] = {}

        for rank, hit in enumerate(dense_raw, start=1):
            dense_by_id[hit.chunk_id] = hit.score
            fused_scores[hit.chunk_id] = fused_scores.get(hit.chunk_id, 0.0) + self.dense_weight / (
                self.rrf_k + rank
            )

        bm25_rank = 0
        for hit in bm25_raw:
            record = self._chunks[hit.chunk_id]
            if not self._matches(record, metadata_filter):
                continue
            bm25_rank += 1
            bm25_by_id[hit.chunk_id] = hit.score
            fused_scores[hit.chunk_id] = fused_scores.get(hit.chunk_id, 0.0) + self.bm25_weight / (
                self.rrf_k + bm25_rank
            )
            if bm25_rank >= pool:
                break

        ordered = sorted(fused_scores.items(), key=lambda kv: (-kv[1], kv[0]))[:k]
        results: list[RetrievedHit] = []
        for chunk_id, score in ordered:
            record = self._chunks[chunk_id]
            results.append(
                RetrievedHit(
                    chunk_id=chunk_id,
                    doc_id=record.doc_id,
                    seq=record.seq,
                    text=record.text,
                    title=record.title,
                    source=record.source,
                    metadata=record.metadata,
                    dense_score=dense_by_id.get(chunk_id),
                    bm25_score=bm25_by_id.get(chunk_id),
                    fused_score=round(score, 6),
                )
            )
        return results

    @staticmethod
    def _from_dense(hit, fused: float) -> RetrievedHit:
        return RetrievedHit(
            chunk_id=hit.chunk_id,
            doc_id=hit.doc_id,
            seq=hit.seq,
            text=hit.text,
            title=hit.title,
            source=hit.source,
            metadata=hit.metadata,
            dense_score=hit.score,
            fused_score=round(fused, 6),
        )

    @staticmethod
    def _from_chunk(record: ChunkRecord, *, bm25_score: float, fused: float) -> RetrievedHit:
        return RetrievedHit(
            chunk_id=record.chunk_id,
            doc_id=record.doc_id,
            seq=record.seq,
            text=record.text,
            title=record.title,
            source=record.source,
            metadata=record.metadata,
            bm25_score=bm25_score,
            fused_score=round(fused, 6),
        )


class LexicalReranker:
    """Deterministic stand-in for a cross-encoder reranker.

    Real systems use a cross-encoder (query+passage jointly scored). Offline we
    score with query-term coverage in the passage plus a small title bonus:

        score = min(1.0, coverage(text) + 0.10 * coverage(title))

    The *interface* is what matters: it takes the candidate list and reorders /
    truncates it, so you can swap in a real model without touching the pipeline.
    """

    name = "lexical-coverage"

    def __init__(self, title_bonus: float = 0.10):
        self.title_bonus = title_bonus

    def score(self, query_terms: set[str], hit: RetrievedHit) -> float:
        if not query_terms:
            return 0.0
        text_terms = set(content_terms(hit.text))
        title_terms = set(content_terms(hit.title))
        coverage = len(query_terms & text_terms) / len(query_terms)
        title_cov = len(query_terms & title_terms) / len(query_terms)
        return round(min(1.0, coverage + self.title_bonus * title_cov), 6)

    def rerank(
        self, query: str, hits: Sequence[RetrievedHit], top_n: int | None = None
    ) -> list[RetrievedHit]:
        query_terms = set(content_terms(query))
        scored = [replace(hit, rerank_score=self.score(query_terms, hit)) for hit in hits]
        scored.sort(key=lambda h: (-(h.rerank_score or 0.0), -h.fused_score, h.chunk_id))
        return scored[:top_n] if top_n is not None else scored


def mmr_select(
    query_vector: Sequence[float],
    hits: Sequence[RetrievedHit],
    vectors: dict[str, Sequence[float]],
    *,
    k: int,
    lambda_: float = 0.7,
) -> list[RetrievedHit]:
    """Maximal Marginal Relevance selection for diverse top-k results.

        MMR = argmax_d [ λ · sim(q, d) − (1 − λ) · max_{s ∈ selected} sim(d, s) ]

    ``lambda_ = 1.0`` is pure relevance; lower values trade relevance for diversity
    (useful when many near-duplicate chunks would otherwise fill the context).
    """
    if not 0.0 <= lambda_ <= 1.0:
        raise ValueError("lambda_ must be within [0, 1]")
    if k <= 0:
        return []
    remaining = [hit for hit in hits if hit.chunk_id in vectors]
    selected: list[RetrievedHit] = []
    while remaining and len(selected) < k:
        best_index = 0
        best_value = float("-inf")
        for index, hit in enumerate(remaining):
            relevance = cosine_similarity(query_vector, vectors[hit.chunk_id])
            redundancy = max(
                (cosine_similarity(vectors[hit.chunk_id], vectors[s.chunk_id]) for s in selected),
                default=0.0,
            )
            value = lambda_ * relevance - (1.0 - lambda_) * redundancy
            if value > best_value:
                best_value, best_index = value, index
        selected.append(remaining.pop(best_index))
    return selected
