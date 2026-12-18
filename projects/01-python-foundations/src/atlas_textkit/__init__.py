"""atlas_textkit — text utilities for AI/RAG engineering (Project 01)."""

from atlas_textkit.chunking import chunk_text, split_sentences
from atlas_textkit.citations import format_citation, parse_citations, merge_citations
from atlas_textkit.tokens import estimate_tokens, context_budget, trim_to_budget

__all__ = [
    "chunk_text",
    "split_sentences",
    "format_citation",
    "parse_citations",
    "merge_citations",
    "estimate_tokens",
    "context_budget",
    "trim_to_budget",
]
__version__ = "0.1.0"
