"""Embedders: deterministic offline hashing embedder + real OpenAI-compatible HTTP client.

Interface: ``embed_documents(texts) -> list[vec]`` and ``embed_query(text) -> vec``.
Vectors are L2-normalised, so cosine similarity == dot product (and inner-product
indexes like FAISS ``IndexFlatIP`` work directly).
"""
from __future__ import annotations

import hashlib
import math
from collections import Counter
from typing import Protocol, Sequence

import httpx

from .errors import AuthError, ProviderTimeoutError, RateLimitError, UpstreamError
from .text import words


class Embedder(Protocol):
    name: str

    def embed_documents(self, texts: Sequence[str]) -> list[list[float]]: ...

    def embed_query(self, text: str) -> list[float]: ...


def normalize(vector: Sequence[float]) -> list[float]:
    norm = math.sqrt(sum(v * v for v in vector))
    if norm == 0.0:
        return [0.0 for _ in vector]
    return [v / norm for v in vector]


def cosine_similarity(a: Sequence[float], b: Sequence[float]) -> float:
    if len(a) != len(b):
        return 0.0
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    if na == 0.0 or nb == 0.0:
        return 0.0
    return dot / (na * nb)


def _features(text: str) -> list[str]:
    feats: list[str] = list(words(text))
    for word in feats:
        if len(word) >= 4:
            padded = f"^{word}$"
            feats.extend(padded[i : i + 3] for i in range(len(padded) - 2))
    return feats


class HashingEmbedder:
    """Signed feature-hashing vectorizer (offline, deterministic).

    Honest limit: captures lexical overlap (tokens + word 3-grams), NOT deep
    semantics. "cardiac" vs "heart" won't match. Real semantic recall needs a
    trained embedding model (``NvidiaEmbedder`` or any OpenAI-compatible one).
    """

    def __init__(self, dim: int = 384):
        if dim < 8:
            raise ValueError("dim must be >= 8")
        self.dim = dim
        self.name = f"hashing-{dim}"

    def _embed(self, text: str) -> list[float]:
        vec = [0.0] * self.dim
        for feature, count in Counter(_features(text)).items():
            digest = hashlib.blake2b(feature.encode("utf-8"), digest_size=8).digest()
            number = int.from_bytes(digest, "big")
            bucket = number % self.dim
            sign = 1.0 if (number >> 63) & 1 else -1.0
            vec[bucket] += sign * (1.0 + math.log(count))
        return normalize(vec)

    def embed_documents(self, texts: Sequence[str]) -> list[list[float]]:
        return [self._embed(text) for text in texts]

    def embed_query(self, text: str) -> list[float]:
        return self._embed(text)


class NvidiaEmbedder:
    """OpenAI-compatible ``/embeddings`` client with batching + typed errors."""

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
                float(retry_after) if retry_after and retry_after.replace(".", "", 1).isdigit() else None,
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
            raise UpstreamError(f"expected {len(inputs)} embeddings, received {len(vectors)}")
        if self.dim is None and vectors:
            self.dim = len(vectors[0])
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
