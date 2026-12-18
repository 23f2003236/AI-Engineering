from __future__ import annotations

import json
import math

import httpx
import pytest

from doc_rag.embeddings import (
    HashingEmbedder,
    NvidiaEmbedder,
    cosine_similarity,
    normalize,
)
from doc_rag.errors import AuthError, RateLimitError, UpstreamError


def test_normalize_and_cosine_basics():
    assert normalize([0.0, 0.0]) == [0.0, 0.0]
    unit = normalize([3.0, 4.0])
    assert unit == pytest.approx([0.6, 0.8])
    assert cosine_similarity(unit, unit) == pytest.approx(1.0)
    assert cosine_similarity([1.0, 0.0], [0.0, 1.0]) == pytest.approx(0.0)
    assert cosine_similarity([0.0, 0.0], [1.0, 0.0]) == 0.0
    assert cosine_similarity([1.0], [1.0, 2.0]) == 0.0


def test_hashing_embedder_is_deterministic_and_normalised():
    embedder = HashingEmbedder(dim=64)
    first = embedder.embed_query("How many days of sick leave?")
    second = embedder.embed_query("How many days of sick leave?")
    assert first == second
    assert len(first) == 64
    assert math.sqrt(sum(v * v for v in first)) == pytest.approx(1.0, abs=1e-6)


def test_hashing_embedder_prefers_related_text():
    embedder = HashingEmbedder(dim=256)
    query = embedder.embed_query("sick leave days")
    related = embedder.embed_query("Employees get 12 days of sick leave per year")
    unrelated = embedder.embed_query("Flights must be booked in economy class")
    assert cosine_similarity(query, related) > 0.3
    assert cosine_similarity(query, related) > cosine_similarity(query, unrelated)
    # Hash buckets can collide slightly, so unrelated is only "near zero", not exactly 0.
    assert abs(cosine_similarity(query, unrelated)) < 0.15


def test_hashing_embedder_punctuation_only_is_zero_vector():
    embedder = HashingEmbedder(dim=32)
    vector = embedder.embed_query("!!! ...")
    assert vector == [0.0] * 32
    assert embedder.embed_documents([]) == []


def _mock_embedding_transport(status: int = 200, headers: dict | None = None, count_scale: int | None = None):
    calls: list[dict] = []

    def handler(request: httpx.Request) -> httpx.Response:
        payload = json.loads(request.content)
        calls.append(payload)
        if status != 200:
            return httpx.Response(status, headers=headers or {}, json={"error": "nope"})
        data = [
            {"index": i, "embedding": [float(len(text)), 1.0, 0.0]}
            for i, text in enumerate(payload["input"])
        ]
        if count_scale is not None:
            data = data[:count_scale]
        return httpx.Response(200, json={"data": list(reversed(data))})

    return httpx.MockTransport(handler), calls


def test_nvidia_embedder_batches_and_normalises():
    transport, calls = _mock_embedding_transport()
    embedder = NvidiaEmbedder(
        api_key="test-key", base_url="https://example.test/v1", model="demo-embed",
        batch_size=2, transport=transport,
    )
    vectors = embedder.embed_documents(["a", "bb", "ccc"])
    assert len(vectors) == 3
    assert len(calls) == 2  # 2 + 1 batched
    assert calls[0]["model"] == "demo-embed"
    assert embedder.dim == 3
    # "bb" -> raw [2, 1, 0] -> normalised
    assert vectors[1] == pytest.approx(normalize([2.0, 1.0, 0.0]))


def test_nvidia_embedder_error_mapping():
    transport, _ = _mock_embedding_transport(status=401)
    embedder = NvidiaEmbedder("k", "https://example.test/v1", "m", transport=transport)
    with pytest.raises(AuthError):
        embedder.embed_query("hello")

    transport, _ = _mock_embedding_transport(status=429, headers={"Retry-After": "7"})
    embedder = NvidiaEmbedder("k", "https://example.test/v1", "m", transport=transport)
    with pytest.raises(RateLimitError) as excinfo:
        embedder.embed_query("hello")
    assert excinfo.value.retry_after == 7.0

    transport, _ = _mock_embedding_transport(status=503)
    embedder = NvidiaEmbedder("k", "https://example.test/v1", "m", transport=transport)
    with pytest.raises(UpstreamError):
        embedder.embed_query("hello")


def test_nvidia_embedder_rejects_wrong_embedding_count():
    transport, _ = _mock_embedding_transport(count_scale=1)
    embedder = NvidiaEmbedder("k", "https://example.test/v1", "m", transport=transport)
    with pytest.raises(UpstreamError):
        embedder.embed_documents(["one", "two", "three"])
