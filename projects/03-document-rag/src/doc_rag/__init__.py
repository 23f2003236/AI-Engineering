"""Document RAG Assistant (AI Engineering Atlas — Project 03)."""
from .chunking import TextChunk, estimate_tokens, split_text
from .config import ConfigError, Settings
from .embeddings import Embedder, HashingEmbedder, NvidiaEmbedder, cosine_similarity, normalize
from .ingest import (
    ALL_EXTENSIONS,
    ParsedDocument,
    UnsupportedFileType,
    clean_text,
    make_doc_id,
    parse_bytes,
    parse_file,
    parse_text,
)
from .llm import LLM, MockLLM, NvidiaChatLLM, build_messages
from .pipeline import Answer, Citation, IngestResult, RAGPipeline
from .store import ChunkInput, SearchHit, SQLiteVectorStore

__all__ = [
    "ALL_EXTENSIONS",
    "Answer",
    "ChunkInput",
    "Citation",
    "ConfigError",
    "Embedder",
    "HashingEmbedder",
    "IngestResult",
    "LLM",
    "MockLLM",
    "NvidiaChatLLM",
    "NvidiaEmbedder",
    "ParsedDocument",
    "RAGPipeline",
    "SQLiteVectorStore",
    "SearchHit",
    "Settings",
    "TextChunk",
    "UnsupportedFileType",
    "build_messages",
    "clean_text",
    "cosine_similarity",
    "estimate_tokens",
    "make_doc_id",
    "normalize",
    "parse_bytes",
    "parse_file",
    "parse_text",
    "split_text",
]
__version__ = "0.1.0"
