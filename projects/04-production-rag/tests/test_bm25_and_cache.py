import pytest

from prod_rag.bm25 import BM25Index
from prod_rag.cache import AnswerCache


def test_bm25_prefers_exact_identifiers_and_rare_terms():
    index = BM25Index.from_chunks(
        [
            ("c1", "The ingestion worker reads from ingest-jobs queue and retries 3 times."),
            ("c2", "The gateway opens a circuit breaker after 5 consecutive failures."),
            ("c3", "General system overview without queue identifiers."),
        ]
    )
    hits = index.search("ingest-jobs queue", k=2)
    assert hits
    assert hits[0].chunk_id == "c1"
    assert hits[0].score > 0


def test_bm25_edge_cases_and_validation():
    index = BM25Index()
    assert index.search("anything") == []
    index.add("c1", "hello world")
    assert index.search("hello", k=0) == []
    assert index.search("unseen_token") == []
    info = index.explain_term("hello")
    assert info["df"] == 1
    assert info["idf"] > 0

    with pytest.raises(ValueError):
        index.add("c1", "duplicate")
    with pytest.raises(ValueError):
        BM25Index(k1=-1.0)
    with pytest.raises(ValueError):
        BM25Index(b=1.5)


def test_answer_cache_ttl_lru_and_invalidation():
    now = [100.0]
    cache = AnswerCache(ttl_s=10.0, max_entries=2, clock=lambda: now[0])

    k1 = AnswerCache.make_key("What is RRF?", top_k=4)
    k1_norm = AnswerCache.make_key("  what is   RRF? ", top_k=4)
    assert k1 == k1_norm

    cache.set(k1, "ans-1")
    assert cache.get(k1) == "ans-1"

    k2 = AnswerCache.make_key("Q2", top_k=4)
    k3 = AnswerCache.make_key("Q3", top_k=4)
    cache.set(k2, "ans-2")
    # Touch k1 so k2 becomes least-recently-used
    assert cache.get(k1) == "ans-1"
    cache.set(k3, "ans-3")
    assert cache.get(k2) is None
    assert cache.get(k1) == "ans-1"
    assert cache.get(k3) == "ans-3"

    # Expire entries after TTL
    now[0] += 11.0
    assert cache.get(k1) is None
    assert cache.get(k3) is None

    cache.set("fresh", "val")
    assert cache.invalidate() == 1
    assert len(cache) == 0
    stats = cache.stats()
    assert stats["hits"] >= 3
    assert stats["expired"] >= 1
