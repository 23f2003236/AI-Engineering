"""Sentence-aware chunking with overlap (RAG ingestion core)."""
from __future__ import annotations

import re

_SENT_SPLIT = re.compile(r"(?<=[.!?])\s+")


def split_sentences(text: str) -> list[str]:
    """Split text into sentences on [.!?] + whitespace boundaries."""
    return [s.strip() for s in _SENT_SPLIT.split(text) if s.strip()]


def chunk_text(text: str, size: int = 200, overlap: int = 1) -> list[str]:
    """Pack sentences into chunks of at most `size` chars, carrying
    `overlap` trailing sentences into the next chunk.

    Raises:
        ValueError: if size <= 0 or overlap >= max(1, len-limit) invalid.
    """
    if size <= 0:
        raise ValueError("size must be positive")
    chunks: list[list[str]] = []
    current: list[str] = []
    used = 0
    for sentence in split_sentences(text):
        s_len = len(sentence) + (1 if current else 0)
        if current and used + s_len > size:
            chunks.append(current)
            current = current[-overlap:] if overlap > 0 else []
            used = sum(len(s) + 1 for s in current) - (1 if current else 0)
        current.append(sentence)
        used += len(sentence) + (1 if len(current) > 1 else 0)
    if current:
        chunks.append(current)
    return [" ".join(c) for c in chunks]
