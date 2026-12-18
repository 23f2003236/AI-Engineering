"""Embeddings: a deterministic offline embedder and a real NVIDIA embedder.

Interview point: an "embedding" is just a fixed-length float vector such that
texts with similar meaning get vectors with high cosine similarity. In this
project the vector math, storage and retrieval are real; only the *model* is
swappable:

- ``HashingEmbedder``  -> offline, deterministic, no API key (lexical similarity)
- ``NvidiaEmbedder``   -> real semantic embeddings via an OpenAI-compatible
                          ``/embeddings`` endpoint (requires NVIDIA_API_KEY +
                          a catalog-verified embedding model ID)
"""
from __future__ import annotations

import hashlib
import math
import re
from collections import Counter
from typing import Protocol, Sequence

import httpx

from .errors import AuthError, ProviderTimeoutError, RateLimitError, UpstreamError

_TOKEN_RE = re.compile(r"[a-z0-9]+")
_WORD_RE = re.compile(r"[a-z0-9]+")


class Embedder(Protocol):
    """Anything that can turn texts into vectors."""

    name: str

    def embed_documents(self, texts: Sequence[str]) -> list[list[float]]: ...

    def embed_query(self, text: str) -> list[float]: ...


def normalize(vector: Sequence[float]) -> list[float]:
    """L2-normalise a vector. Zero vectors stay zero (cosine with them = 0)."""
    norm = math.sqrt(sum(v * v for v in vector))
    if norm == 0.0:
        return [0.0 for _ in vector]
    return [v / norm for v in vector]


def cosine_similarity(a: Sequence[float], b: Sequence[float]) -> float:
    """Cosine similarity in [-1, 1]; 0.0 if either vector is zero or dims differ."""
    if len(a) != len(b):
        return 0.0
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    if na == 0.0 or nb == 0.0:
        return 0.0
    return dot / (na * nb)


def _features(text: str) -> list[str]:
    """Tokens plus word-boundary 3-grams (helps with plurals/typos a little)."""
    words = _WORD_RE.findall(text.lower())
    feats: list[str] = list(words)
    for word in words:
        if len(word) >= 4:
            padded = f"^{word}$"
            feats.extend(padded[i : i + 3] for i in range(len(padded) - 2))
    return feats


class HashingEmbedder:
    """Signed feature-hashing embedder (a classic hashing vectorizer).

    Honest limits: it captures token overlap, not deep semantics. Synonyms with
    no shared tokens ("cardiac" vs "heart") will NOT match. It exists so the
    whole RAG pipeline can run offline; switch to ``NvidiaEmbedder`` for real
    semantic search.
    """

    def __init__(self, dim: int = 384):
        if dim < 8:
            raise ValueError("dim must be >= 8")
        self.dim = dim
        self.name = f"hashing-{dim}"

    def _embed_one(self, text: str) -> list[float]:
        vec = [0.0] * self.dim
        counts = Counter(_features(text))
        for feature, count in counts.items():
            digest = hashlib.blake2b(feature.encode("utf-8"), digest_size=8).digest()
            number = int.from_bytes(digest, "big")
            bucket = number % self.dim
            sign = 1.0 if (number >> 63) & 1 else -1.0
            vec[bucket] += sign * (1.0 + math.log(count))
        return normalize(vec)

    def embed_documents(self, texts: Sequence[str]) -> list[list[float]]:
        return [self._embed_one(text) for text in texts]

    def embed_query(self, text: str) -> list[float]:
        return self._embed_one(text)


class NvidiaEmbedder:
    """Embeddings from an OpenAI-compatible ``/embeddings`` endpoint (NVIDIA hosted)."""

    def __init__(
        self,
        api_key: str,
        base_url: str,
        model: str,
        *,
        batch_size: int = 32,
        timeout_s: float = 30.0,
        transport: httpx.BaseTransport | None = None,
    ):
        if batch_size <= 0:
            raise ValueError("batch_size must be positive")
        self.name = f"nvidia:{model}"
        self.dim: int | None = None
        self._model = model
        self._base_url = base_url.rstrip("/")
        self._batch_size = batch_size
        self._client = httpx.Client(
            base_url=self._base_url,
            headers={"Authorization": f"Bearer {api_key}"},
            timeout=httpx.Timeout(timeout_s, connect=10.0),
            transport=transport,
        )

    def _request(self, inputs: list[str], *, input_type: str | None = None) -> list[list[float]]:
        payload: dict = {"model": self._model, "input": inputs, "encoding_format": "float"}
        if input_type and ("nvidia" in self._base_url or "nvidia/" in self._model):
            payload["input_type"] = input_type
        try:
            response = self._client.post("/embeddings", json=payload)
        except httpx.TimeoutException as exc:
            raise ProviderTimeoutError(f"embedding request timed out: {exc}") from exc
        except httpx.HTTPError as exc:
            raise ProviderTimeoutError(f"embedding request failed: {exc}") from exc

        if response.status_code in (401, 403):
            raise AuthError(f"embedding auth failed ({response.status_code})")
        if response.status_code == 429:
            retry_after = response.headers.get("Retry-After")
            raise RateLimitError(
                "embedding rate limit (429)",
                float(retry_after) if retry_after and retry_after.isdigit() else None,
            )
        if response.status_code >= 500:
            raise UpstreamError(
                f"embedding upstream error ({response.status_code})",
                status_code=response.status_code,
            )
        if response.status_code >= 400:
            raise UpstreamError(
                f"embedding request rejected ({response.status_code}): {response.text[:200]}",
                status_code=response.status_code,
            )

        try:
            payload = response.json()
            items = sorted(payload["data"], key=lambda item: item["index"])
            vectors = [normalize([float(v) for v in item["embedding"]]) for item in items]
        except (ValueError, KeyError, TypeError) as exc:
            raise UpstreamError(f"unexpected embeddings response shape: {exc}") from exc

        if len(vectors) != len(inputs):
            raise UpstreamError(
                f"expected {len(inputs)} embeddings, received {len(vectors)}"
            )
        if self.dim is None:
            self.dim = len(vectors[0]) if vectors else None
        return vectors

    def embed_documents(self, texts: Sequence[str]) -> list[list[float]]:
        if not texts:
            return []
        vectors: list[list[float]] = []
        for start in range(0, len(texts), self._batch_size):
            vectors.extend(self._request(list(texts[start : start + self._batch_size]), input_type="passage"))
        return vectors

    def embed_query(self, text: str) -> list[float]:
        return self._request([text], input_type="query")[0]
