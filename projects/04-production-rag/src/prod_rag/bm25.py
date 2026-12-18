"""Okapi BM25 (lexical / keyword retrieval) — pure Python, no dependencies.

Formula (per query term q):
                   idf(q) * tf(q, d) * (k1 + 1)
    score(d) = Σ   --------------------------------------------------
               q   tf(q, d) + k1 * (1 - b + b * |d| / avgdl)

    idf(q) = ln( (N - df(q) + 0.5) / (df(q) + 0.5) + 1 )    # smoothed, always > 0

Why BM25 at all when we have embeddings? Because embeddings fuzzy-match meaning
but are weak on exact identifiers ("RRF", "ingest-jobs", error codes, SKUs,
names). BM25 nails exact terms. Hybrid = both.
"""
from __future__ import annotations

import math
from collections import Counter
from dataclasses import dataclass

from .text import content_terms


@dataclass(frozen=True)
class BM25Hit:
    chunk_id: str
    score: float


class BM25Index:
    """In-memory inverted index. Rebuild from scratch when the corpus changes."""

    def __init__(self, k1: float = 1.5, b: float = 0.75):
        if k1 < 0:
            raise ValueError("k1 must be >= 0")
        if not 0.0 <= b <= 1.0:
            raise ValueError("b must be within [0, 1]")
        self.k1 = k1
        self.b = b
        self._postings: dict[str, dict[str, int]] = {}  # term -> {chunk_id: tf}
        self._doc_len: dict[str, int] = {}
        self._doc_terms: dict[str, Counter[str]] = {}
        self._avgdl: float = 0.0
        self._size: int = 0

    def __len__(self) -> int:
        return self._size

    def add(self, chunk_id: str, text: str) -> None:
        if chunk_id in self._doc_terms:
            raise ValueError(f"chunk_id already indexed: {chunk_id}")
        terms = content_terms(text)
        counts = Counter(terms)
        self._doc_terms[chunk_id] = counts
        self._doc_len[chunk_id] = len(terms)
        for term, tf in counts.items():
            self._postings.setdefault(term, {})[chunk_id] = tf
        self._size += 1
        total = sum(self._doc_len.values())
        self._avgdl = total / self._size if self._size else 0.0

    @classmethod
    def from_chunks(cls, chunks: list[tuple[str, str]], **kwargs) -> "BM25Index":
        index = cls(**kwargs)
        for chunk_id, text in chunks:
            index.add(chunk_id, text)
        return index

    def _idf(self, term: str) -> float:
        df = len(self._postings.get(term, {}))
        if df == 0:
            return 0.0
        return math.log((self._size - df + 0.5) / (df + 0.5) + 1.0)

    def search(self, query: str, k: int | None = None) -> list[BM25Hit]:
        """Score documents containing at least one query term, best first."""
        if self._size == 0 or k == 0:
            return []
        query_terms = list(dict.fromkeys(content_terms(query)))  # unique, order preserved
        scores: dict[str, float] = {}
        avgdl = self._avgdl or 1.0
        for term in query_terms:
            postings = self._postings.get(term)
            if not postings:
                continue
            idf = self._idf(term)
            for chunk_id, tf in postings.items():
                dl = self._doc_len[chunk_id]
                denom = tf + self.k1 * (1.0 - self.b + self.b * dl / avgdl)
                scores[chunk_id] = scores.get(chunk_id, 0.0) + idf * (tf * (self.k1 + 1.0)) / denom
        ranked = sorted(scores.items(), key=lambda kv: (-kv[1], kv[0]))
        if k is not None:
            ranked = ranked[:k]
        return [BM25Hit(chunk_id=cid, score=round(score, 6)) for cid, score in ranked]

    def explain_term(self, term: str) -> dict:
        """Debug helper: df + idf for a (raw) term."""
        stems = content_terms(term)
        if not stems:
            return {"term": term, "stem": None, "df": 0, "idf": 0.0}
        t = stems[0]
        return {"term": term, "stem": t, "df": len(self._postings.get(t, {})), "idf": round(self._idf(t), 6)}
