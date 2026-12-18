"""Thread-safe in-process answer cache: LRU eviction + TTL expiry.

Production note: every index mutation (ingest/delete) must invalidate the cache,
otherwise users get stale answers citing deleted documents. The pipeline calls
``cache.invalidate()`` on writes. In a multi-instance deployment this becomes
Redis with the same TTL/LRU semantics (or a cache keyed by index version).
"""
from __future__ import annotations

import hashlib
import json
import threading
import time
from collections import OrderedDict
from dataclasses import dataclass
from typing import Any, Callable


@dataclass(frozen=True)
class _Entry:
    value: Any
    expires_at: float


class AnswerCache:
    def __init__(
        self,
        ttl_s: float = 300.0,
        max_entries: int = 512,
        clock: Callable[[], float] = time.monotonic,
    ):
        if ttl_s <= 0:
            raise ValueError("ttl_s must be positive")
        if max_entries <= 0:
            raise ValueError("max_entries must be positive")
        self.ttl_s = ttl_s
        self.max_entries = max_entries
        self._clock = clock
        self._lock = threading.RLock()
        self._data: OrderedDict[str, _Entry] = OrderedDict()
        self._hits = 0
        self._misses = 0
        self._expired = 0
        self._evictions = 0

    @staticmethod
    def make_key(question: str, *, top_k: int, rerank: bool = True, namespace: str = "") -> str:
        """Normalise casing/whitespace so near-identical questions share a cache entry."""
        normalized = " ".join((question or "").lower().split())
        payload = json.dumps(
            {"q": normalized, "top_k": top_k, "rerank": rerank, "ns": namespace},
            sort_keys=True,
        )
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:32]

    def get(self, key: str) -> Any | None:
        with self._lock:
            entry = self._data.get(key)
            if entry is None:
                self._misses += 1
                return None
            if entry.expires_at <= self._clock():
                del self._data[key]
                self._expired += 1
                self._misses += 1
                return None
            self._data.move_to_end(key)
            self._hits += 1
            return entry.value

    def set(self, key: str, value: Any) -> None:
        with self._lock:
            now = self._clock()
            self._data[key] = _Entry(value=value, expires_at=now + self.ttl_s)
            self._data.move_to_end(key)
            while len(self._data) > self.max_entries:
                self._data.popitem(last=False)
                self._evictions += 1

    def invalidate(self) -> int:
        """Drop every entry (called when the index changes). Returns entries removed."""
        with self._lock:
            removed = len(self._data)
            self._data.clear()
            return removed

    def __len__(self) -> int:
        with self._lock:
            return len(self._data)

    def stats(self) -> dict:
        with self._lock:
            lookups = self._hits + self._misses
            return {
                "size": len(self._data),
                "max_entries": self.max_entries,
                "ttl_s": self.ttl_s,
                "hits": self._hits,
                "misses": self._misses,
                "expired": self._expired,
                "evictions": self._evictions,
                "hit_rate": round(self._hits / lookups, 4) if lookups else 0.0,
            }
