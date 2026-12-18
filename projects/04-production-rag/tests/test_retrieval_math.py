import math
import threading

import pytest

from prod_rag.bm25 import BM25Index
from prod_rag.cache import AnswerCache
from prod_rag.embeddings import HashingEmbedder, cosine_similarity, normalize
from prod_rag.eval import GoldenItem, hit_at_k, load_golden_set, ndcg_at_k, reciprocal_rank, term_coverage
from prod_rag.retrieval import HybridRetriever, LexicalReranker, mmr_select
from prod_rag.store import ChunkInput, SQLiteStore


def test_rrf_fusion_exact_score_math():
    store = SQLiteStore(":memory:")
    emb = HashingEmbedder(dim=32)
    docs = [
        ("d1", "doc1.md", "Alpha gateway circuit breaker error ERR-429."),
        ("d2", "doc2.md", "Alpha gateway rate limit queue."),
        ("d3", "doc3.md", "Completely unrelated kitchen recipe."),
    ]
    for did, src, txt in docs:
        vec = emb.embed_query(txt)
        store.save_document(
            doc_id=did,
            source=src,
            title=src,
            content_hash=did,
            metadata={},
            chunks=[ChunkInput(chunk_id=f"{did}:c0", seq=0, text=txt, start=0, end=len(txt), metadata={}, embedding=vec)],
        )
    retriever = HybridRetriever(store, emb, rrf_k=60)
    hits = retriever.search("Alpha gateway circuit breaker ERR-429", k=3, mode="hybrid")
    assert hits[0].doc_id == "d1"
    # Rank 1 in both dense and BM25 yields 2 * 1/(60+1) = 0.032787
    assert math.isclose(hits[0].fused_score, round(2.0 / 61.0, 6), abs_tol=1e-6)
    store.close()


def test_retriever_validation_and_empty_index():
    store = SQLiteStore(":memory:")
    emb = HashingEmbedder(dim=16)
    with pytest.raises(ValueError):
        HybridRetriever(store, emb, rrf_k=0)
    ret = HybridRetriever(store, emb)
    assert ret.search("   ", k=3) == []
    assert ret.search("anything", k=0) == []
    assert ret.search("anything", k=3, mode="hybrid") == []
    assert ret.search("anything", k=3, mode="bm25") == []
    assert ret.search("anything", k=3, mode="dense") == []
    with pytest.raises(ValueError):
        ret.search("anything", mode="invalid")
    store.close()


def test_mmr_diversity_vs_pure_relevance():
    from prod_rag.retrieval import RetrievedHit

    q = [1.0, 0.0, 0.0]
    h1 = RetrievedHit("c1", "d1", 0, "first", "t", "s1", {})
    h2 = RetrievedHit("c2", "d2", 0, "dup", "t", "s2", {})
    h3 = RetrievedHit("c3", "d3", 0, "div", "t", "s3", {})
    vecs = {
        "c1": [1.0, 0.0, 0.0],
        "c2": [0.99, 0.14, 0.0],  # almost identical to c1
        "c3": [0.7, 0.0, 0.71],   # somewhat relevant and orthogonal to c1
    }
    pure = mmr_select(q, [h1, h2, h3], vecs, k=2, lambda_=1.0)
    assert [h.chunk_id for h in pure] == ["c1", "c2"]

    diverse = mmr_select(q, [h1, h2, h3], vecs, k=2, lambda_=0.3)
    assert [h.chunk_id for h in diverse] == ["c1", "c3"]

    assert mmr_select(q, [h1], vecs, k=0) == []
    with pytest.raises(ValueError):
        mmr_select(q, [h1], vecs, k=1, lambda_=1.5)


def test_cache_validation_namespace_and_concurrency():
    with pytest.raises(ValueError):
        AnswerCache(ttl_s=0)
    with pytest.raises(ValueError):
        AnswerCache(max_entries=0)

    k_a = AnswerCache.make_key("What is RRF?", top_k=4, namespace="v1")
    k_b = AnswerCache.make_key("What is RRF?", top_k=4, namespace="v2")
    assert k_a != k_b

    cache = AnswerCache(ttl_s=60, max_entries=50)
    errors: list[Exception] = []

    def worker(idx: int):
        try:
            for j in range(20):
                key = f"k-{idx}-{j}"
                cache.set(key, j)
                cache.get(key)
        except Exception as exc:  # pragma: no cover
            errors.append(exc)

    threads = [threading.Thread(target=worker, args=(i,)) for i in range(4)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert not errors


def test_eval_metrics_edge_cases(tmp_path):
    assert hit_at_k(["a.md"], ["b.md"], 1) is False
    assert reciprocal_rank(["a.md"], ["b.md", "c.md"], 2) == 0.0
    assert ndcg_at_k([], ["a.md"], 2) == 0.0
    assert ndcg_at_k(["a.md"], ["a.md"], 0) == 0.0
    # Ideal = 1.0 + 1/log2(3) = 1.63093; retrieved has match at rank 2 only -> (1/log2(3))/1.63093
    score = ndcg_at_k(["a.md", "b.md"], ["x.md", "b.md"], 2)
    assert 0.3 < score < 0.45
    assert term_coverage([], "anything") is None
    assert term_coverage(["alpha", "beta"], "gamma") == 0.0

    with pytest.raises(ValueError):
        GoldenItem.from_dict({"question": "   "})

    bad_golden = tmp_path / "empty.json"
    bad_golden.write_text("[]", encoding="utf-8")
    with pytest.raises(ValueError):
        load_golden_set(bad_golden)


def test_embeddings_and_bm25_edge_cases():
    assert normalize([0.0, 0.0]) == [0.0, 0.0]
    assert cosine_similarity([1.0], [1.0, 2.0]) == 0.0
    assert cosine_similarity([0.0, 0.0], [1.0, 0.0]) == 0.0
    with pytest.raises(ValueError):
        HashingEmbedder(dim=4)
    bm = BM25Index()
    assert len(bm) == 0
    assert bm.explain_term("the")["df"] == 0
    assert LexicalReranker().score(set(), None) == 0.0


def test_text_stemming_and_chunking_validation():
    from prod_rag.text import content_terms, split_text, stem

    assert stem("reimbursed") == "reimburs"
    assert stem("measurements") == "measur"
    assert "rrf" in content_terms("The RRF fusion!")
    assert split_text("   ", chunk_size=100, overlap=10) == []
    with pytest.raises(ValueError):
        split_text("abc", chunk_size=0)
    with pytest.raises(ValueError):
        split_text("abc", chunk_size=50, overlap=50)


def test_store_binary_helpers_and_delete_missing():
    from prod_rag.store import pack_vector, unpack_vector

    blob = pack_vector([0.5, -0.25, 1.0])
    assert unpack_vector(blob) == pytest.approx([0.5, -0.25, 1.0])
    store = SQLiteStore(":memory:")
    assert store.delete_document("does-not-exist") is False
    assert store.get_vectors([]) == {}
    assert store.dense_search([1.0, 0.0], k=0) == []
    store.close()


def test_pipeline_ingest_file_dir_missing_errors(tmp_path):
    from prod_rag.llm import MockLLM
    from prod_rag.pipeline import ProductionRAG

    pipe = ProductionRAG(SQLiteStore(":memory:"), HashingEmbedder(), MockLLM())
    with pytest.raises(FileNotFoundError):
        pipe.ingest_file(tmp_path / "missing.txt")
    with pytest.raises(NotADirectoryError):
        pipe.ingest_directory(tmp_path / "not_a_dir")
    pipe.store.close()


@pytest.mark.parametrize("mode", ["hybrid", "bm25", "dense"])
def test_search_modes_on_indexed_corpus(mode):
    from prod_rag.llm import MockLLM
    from prod_rag.pipeline import ProductionRAG

    pipe = ProductionRAG(SQLiteStore(":memory:"), HashingEmbedder(), MockLLM())
    pipe.ingest_text("ops.md", "Hybrid retrieval uses BM25 and dense vectors with RRF.")
    hits = pipe.search("BM25 dense vectors", k=1, mode=mode)
    assert len(hits) == 1
    assert hits[0].source == "ops.md"
    pipe.store.close()


def test_eval_report_empty_and_refusal_formatting():
    from prod_rag.eval import EvalReport, ItemResult

    r = EvalReport(
        k=3,
        results=[
            ItemResult(
                question="Unanswerable?",
                expected_sources=[],
                retrieved_sources=[],
                hit=None,
                reciprocal_rank=None,
                ndcg=None,
                term_coverage=None,
                grounded=False,
                refused=True,
                refusal_correct=True,
                answer="Refused.",
            )
        ],
    )
    agg = r.aggregate()
    assert agg["refusal_accuracy"] == 1.0
    assert "refusal_accuracy=1.0" in r.format_table()


def test_nvidia_embedder_batching_and_validation():
    import httpx
    from prod_rag.embeddings import NvidiaEmbedder
    from prod_rag.errors import UpstreamError

    with pytest.raises(ValueError):
        NvidiaEmbedder("k", "https://mock.local/v1", "m", batch_size=0)

    calls = {"n": 0}

    def handler(req: httpx.Request) -> httpx.Response:
        calls["n"] += 1
        return httpx.Response(200, json={"data": [{"index": 0, "embedding": [1.0, 0.0]}]})

    emb = NvidiaEmbedder("k", "https://mock.local/v1", "m", batch_size=1, transport=httpx.MockTransport(handler))
    vecs = emb.embed_documents(["a", "b"])
    assert len(vecs) == 2 and calls["n"] == 2

    bad = NvidiaEmbedder("k", "https://mock.local/v1", "m", transport=httpx.MockTransport(lambda _r: httpx.Response(500)))
    with pytest.raises(UpstreamError):
        bad.embed_query("q")
