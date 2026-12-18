"""Production RAG (AI Engineering Atlas — Project 04)."""
from .bm25 import BM25Hit, BM25Index
from .cache import AnswerCache
from .config import ConfigError, Settings
from .embeddings import Embedder, HashingEmbedder, NvidiaEmbedder, cosine_similarity, normalize
from .errors import AuthError, ProviderError, ProviderTimeoutError, RateLimitError, UpstreamError
from .eval import (
    EvalReport,
    GoldenItem,
    ItemResult,
    hit_at_k,
    load_golden_set,
    ndcg_at_k,
    reciprocal_rank,
    run_evaluation,
    term_coverage,
)
from .llm import LLM, MockLLM, NvidiaChatLLM, build_messages
from .pipeline import Answer, Citation, IngestOutcome, ProductionRAG, SyncReport, build_pipeline
from .retrieval import HybridRetriever, LexicalReranker, RetrievedHit, mmr_select
from .store import ChunkInput, ChunkRecord, DenseHit, DocumentRecord, SQLiteStore
from .text import content_terms, estimate_tokens, split_sentences, split_text, stem

__all__ = [
    "Answer",
    "AnswerCache",
    "AuthError",
    "BM25Hit",
    "BM25Index",
    "ChunkInput",
    "ChunkRecord",
    "Citation",
    "ConfigError",
    "DenseHit",
    "DocumentRecord",
    "Embedder",
    "EvalReport",
    "GoldenItem",
    "HashingEmbedder",
    "HybridRetriever",
    "IngestOutcome",
    "ItemResult",
    "LLM",
    "LexicalReranker",
    "MockLLM",
    "NvidiaChatLLM",
    "NvidiaEmbedder",
    "ProductionRAG",
    "ProviderError",
    "ProviderTimeoutError",
    "RateLimitError",
    "RetrievedHit",
    "SQLiteStore",
    "Settings",
    "SyncReport",
    "UpstreamError",
    "build_messages",
    "build_pipeline",
    "content_terms",
    "cosine_similarity",
    "estimate_tokens",
    "hit_at_k",
    "load_golden_set",
    "mmr_select",
    "ndcg_at_k",
    "normalize",
    "reciprocal_rank",
    "run_evaluation",
    "split_sentences",
    "split_text",
    "stem",
    "term_coverage",
]
__version__ = "0.1.0"
