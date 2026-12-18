from pathlib import Path

from prod_rag.cache import AnswerCache
from prod_rag.embeddings import HashingEmbedder
from prod_rag.llm import MockLLM
from prod_rag.pipeline import ProductionRAG
from prod_rag.retrieval import LexicalReranker, mmr_select
from prod_rag.store import SQLiteStore


def _make_pipeline(tmp_path: Path, **kwargs) -> ProductionRAG:
    store = SQLiteStore(tmp_path / "rag.db")
    embedder = HashingEmbedder()
    llm = MockLLM()
    cache = AnswerCache(ttl_s=60.0, max_entries=32)
    return ProductionRAG(store, embedder, llm, cache=cache, **kwargs)


def test_incremental_sync_adds_updates_skips_and_deletes(tmp_path: Path):
    pipe = _make_pipeline(tmp_path)
    r1 = pipe.sync(
        [
            {"source": "a.md", "text": "# Alpha\nCircuit breaker opens after 5 failures.", "metadata": {"team": "core"}},
            {"source": "b.md", "text": "# Beta\nMonthly tenant budget is 500 USD.", "metadata": {"team": "fin"}},
        ]
    )
    assert sorted(r1.added) == ["a.md", "b.md"]
    assert r1.updated == []
    assert r1.deleted == []

    # Second sync: a unchanged, b updated, c added, and a kept; third removes a
    r2 = pipe.sync(
        [
            {"source": "a.md", "text": "# Alpha\nCircuit breaker opens after 5 failures.", "metadata": {"team": "core"}},
            {"source": "b.md", "text": "# Beta\nMonthly tenant budget is 750 USD.", "metadata": {"team": "fin"}},
            ("c.md", "# Gamma\nAPI keys rotate every 90 days."),
        ]
    )
    assert r2.unchanged == ["a.md"]
    assert r2.updated == ["b.md"]
    assert r2.added == ["c.md"]

    # Prime cache before deletion so we verify invalidation
    ans = pipe.ask("When does the circuit breaker open?")
    assert ans.grounded is True
    assert pipe.ask("When does the circuit breaker open?").cached is True

    r3 = pipe.sync(
        [
            {"source": "b.md", "text": "# Beta\nMonthly tenant budget is 750 USD.", "metadata": {"team": "fin"}},
            ("c.md", "# Gamma\nAPI keys rotate every 90 days."),
        ]
    )
    assert r3.deleted == ["a.md"]
    assert pipe.store.count_documents() == 2
    # Cache should have been invalidated on sync delete
    stats = pipe.stats()["cache"]
    assert stats["size"] == 0


def test_hybrid_bm25_dense_metadata_filter_and_mmr(tmp_path: Path):
    pipe = _make_pipeline(tmp_path, top_k=2, candidate_k=6)
    pipe.ingest_text("doc1.md", "Hybrid retrieval uses RRF with k=60 for fusion.", metadata={"env": "prod"})
    pipe.ingest_text("doc2.md", "Hybrid retrieval uses RRF with k=60 for fusion and MMR.", metadata={"env": "prod"})
    pipe.ingest_text("doc3.md", "Staging retrieval uses different settings.", metadata={"env": "staging"})

    for mode in ("hybrid", "bm25", "dense"):
        hits = pipe.search("RRF fusion", k=2, mode=mode, metadata_filter={"env": "prod"})
        assert hits
        assert all(h.metadata.get("env") == "prod" for h in hits)

    mmr_hits = pipe.search("RRF fusion", k=2, mode="hybrid", mmr=True)
    assert len(mmr_hits) == 2

    # Direct mmr_select sanity check
    hits = pipe.search("RRF fusion", k=2, rerank=False)
    vecs = pipe.store.get_vectors([h.chunk_id for h in hits])
    qvec = pipe.retriever.query_vector("RRF fusion")
    selected = mmr_select(qvec, hits, vecs, k=1, lambda_=0.5)
    assert len(selected) == 1


def test_ask_caching_citations_and_refusal(tmp_path: Path):
    pipe = _make_pipeline(tmp_path, min_relevance=0.25)
    pipe.ingest_text("gateway.md", "# Gateway\nThe gateway circuit breaker opens after 5 consecutive failures for 60 seconds.")

    first = pipe.ask("When does the gateway circuit breaker open?")
    assert first.grounded is True
    assert first.cached is False
    assert first.citations

    second = pipe.ask("When does the gateway circuit breaker open?")
    assert second.cached is True
    assert second.answer == first.answer

    uncached = pipe.ask("When does the gateway circuit breaker open?", use_cache=False)
    assert uncached.cached is False

    refused = pipe.ask("What is the Berlin office holiday schedule?")
    assert refused.grounded is False
    assert refused.refused_reason == "low_relevance"

    reranker = LexicalReranker()
    assert reranker.rerank("circuit", []) == []
