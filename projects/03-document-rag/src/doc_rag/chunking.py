"""Chunking: recursive, separator-aware splitting with character overlap.

Why this exists
---------------
Embedding models and LLMs have token/context limits, and retrieval quality
depends on chunks being (a) small enough to be specific, (b) large enough to
carry meaning. This module turns one long document into overlapping chunks
along natural boundaries: paragraphs first, then lines, then sentences, then
words, and only as a last resort mid-word.

It is deliberately dependency-free and deterministic so tests and demos do not
need any external service.
"""
from __future__ import annotations

from dataclasses import dataclass, field

DEFAULT_SEPARATORS: tuple[str, ...] = ("\n\n", "\n", ". ", "? ", "! ", "; ", ", ", " ", "")


@dataclass(frozen=True)
class TextChunk:
    """One chunk of a document, with offsets into the original text."""

    seq: int
    text: str
    start: int
    end: int
    metadata: dict = field(default_factory=dict)


def _split_recursive(text: str, chunk_size: int, separators: tuple[str, ...]) -> list[str]:
    """Split ``text`` into pieces that are <= ``chunk_size`` where possible.

    Tries separators in order (paragraph -> line -> sentence -> ... -> chars).
    Separators are kept attached to the preceding piece so joining pieces back
    reproduces the original text.
    """
    if len(text) <= chunk_size:
        return [text] if text else []
    for index, sep in enumerate(separators):
        if sep == "":
            return [text[i : i + chunk_size] for i in range(0, len(text), chunk_size)]
        if sep in text:
            parts = text.split(sep)
            pieces: list[str] = []
            last = len(parts) - 1
            for pos, part in enumerate(parts):
                piece = part + (sep if pos < last else "")
                if not piece:
                    continue
                if len(piece) <= chunk_size:
                    pieces.append(piece)
                else:
                    pieces.extend(_split_recursive(piece, chunk_size, separators[index + 1 :]))
            if pieces:
                return pieces
    return [text]


def _merge_with_overlap(pieces: list[str], chunk_size: int, overlap: int) -> list[str]:
    """Greedily merge pieces into chunks up to ``chunk_size`` with tail overlap."""
    chunks: list[str] = []
    current: list[str] = []
    current_len = 0

    for piece in pieces:
        if current and current_len + len(piece) > chunk_size:
            merged = "".join(current).strip()
            if merged:
                chunks.append(merged)

            # Keep the smallest suffix of `current` that is <= overlap chars.
            while current and sum(len(p) for p in current) > overlap:
                current.pop(0)
            current_len = sum(len(p) for p in current)

            # If the carried overlap leaves no room for this piece, drop it.
            if current and current_len + len(piece) > chunk_size:
                current = []
                current_len = 0

        current.append(piece)
        current_len += len(piece)

    merged = "".join(current).strip()
    if merged:
        chunks.append(merged)
    return chunks


def split_text(
    text: str,
    chunk_size: int = 800,
    overlap: int = 120,
    separators: tuple[str, ...] = DEFAULT_SEPARATORS,
) -> list[TextChunk]:
    """Split ``text`` into overlapping :class:`TextChunk` objects.

    Rules:
    - ``chunk_size`` must be > 0; ``overlap`` must satisfy 0 <= overlap < chunk_size.
    - Empty / whitespace-only text returns ``[]``.
    - Short text returns a single chunk.
    - Chunks never exceed ``chunk_size`` characters (except when a single
      indivisible piece is longer, which the recursive splitter prevents by
      falling back to hard characters).
    """
    if chunk_size <= 0:
        raise ValueError("chunk_size must be positive")
    if overlap < 0 or overlap >= chunk_size:
        raise ValueError("overlap must satisfy 0 <= overlap < chunk_size")
    if not text or not text.strip():
        return []

    pieces = _split_recursive(text, chunk_size, separators)
    merged_chunks = _merge_with_overlap(pieces, chunk_size, overlap)

    chunks: list[TextChunk] = []
    cursor = 0
    for seq, chunk_text in enumerate(merged_chunks):
        start = text.find(chunk_text, cursor)
        if start == -1:  # overlapping text may rewind; fall back to a fresh search
            start = text.find(chunk_text)
        if start == -1:  # defensive: keep chunk, offsets point at cursor
            start = cursor
        end = start + len(chunk_text)
        chunks.append(TextChunk(seq=seq, text=chunk_text, start=start, end=end))
        cursor = max(cursor, end) if start >= cursor else cursor
    return chunks


def estimate_tokens(text: str) -> int:
    """Rough token estimate (~4 characters per token for English text).

    Use the provider's tokenizer for billing; this is for budgeting/UX only.
    """
    return max(1, (len(text) + 3) // 4)
