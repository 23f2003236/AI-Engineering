"""Text analysis + chunking utilities shared by retrieval, reranking and the mock LLM.

Everything here is deterministic and dependency-free so BM25, the hashing embedder,
the extractive mock LLM and the lexical reranker all agree on what a "term" is.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

_WORD_RE = re.compile(r"[a-z0-9]+")

STOPWORDS: frozenset[str] = frozenset(
    {
        "a", "about", "after", "again", "all", "also", "am", "an", "and", "any", "are", "as", "at",
        "be", "because", "been", "before", "being", "between", "both", "but", "by", "can", "could",
        "did", "do", "does", "doing", "during", "each", "few", "for", "from", "further", "had", "has",
        "have", "having", "he", "her", "here", "hers", "him", "his", "how", "i", "if", "in", "into",
        "is", "it", "its", "just", "many", "me", "might", "more", "most", "much", "must", "my", "no",
        "now", "of", "on", "once", "only", "or", "other", "our", "ours", "out", "over", "own", "per",
        "same", "she", "should", "so", "some", "such", "than", "that", "the", "their", "theirs", "them",
        "then", "there", "these", "they", "this", "those", "through", "to", "too", "under", "until",
        "up", "us", "very", "was", "we", "were", "what", "when", "where", "which", "while", "who",
        "whom", "why", "will", "with", "would", "you", "your", "yours",
    }
)

_SUFFIXES = ("ements", "ement", "ations", "ation", "ings", "ing", "ies", "ers", "er", "ed", "es", "s")
_SENTENCE_SPLIT_RE = re.compile(r"(?<=[.!?])\s+|\n+")
CITATION_RE = re.compile(r"\[(\d+)\]")


def stem(word: str) -> str:
    """Tiny suffix stripper so 'meals'/'reimbursed' match 'meal'/'reimbursement'."""
    for suffix in _SUFFIXES:
        if word.endswith(suffix) and len(word) - len(suffix) >= 3:
            word = word[: -len(suffix)]
            break
    if word.endswith("e") and len(word) > 4:
        word = word[:-1]
    return word


def content_terms(text: str) -> list[str]:
    """Lowercased, stopword-filtered, stemmed terms in document order (with repeats)."""
    return [stem(w) for w in _WORD_RE.findall(text.lower()) if w not in STOPWORDS and len(w) > 1]


def term_set(text: str) -> set[str]:
    return set(content_terms(text))


def words(text: str) -> list[str]:
    """Raw lowercase words (no stemming) — used for feature hashing / snippets."""
    return _WORD_RE.findall(text.lower())


def split_sentences(text: str) -> list[str]:
    return [part.strip() for part in _SENTENCE_SPLIT_RE.split(text) if part.strip()]


def estimate_tokens(text: str) -> int:
    """Rough ~4 chars/token estimate — for budgeting/UX only, never for billing."""
    return max(1, (len(text) + 3) // 4)


# --------------------------------------------------------------------- chunking
DEFAULT_SEPARATORS: tuple[str, ...] = ("\n\n", "\n", ". ", "? ", "! ", "; ", ", ", " ", "")


@dataclass(frozen=True)
class TextChunk:
    seq: int
    text: str
    start: int
    end: int


def _split_recursive(text: str, chunk_size: int, separators: tuple[str, ...]) -> list[str]:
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
    chunks: list[str] = []
    current: list[str] = []
    current_len = 0
    for piece in pieces:
        if current and current_len + len(piece) > chunk_size:
            merged = "".join(current).strip()
            if merged:
                chunks.append(merged)
            while current and sum(len(p) for p in current) > overlap:
                current.pop(0)
            current_len = sum(len(p) for p in current)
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
    chunk_size: int = 700,
    overlap: int = 100,
    separators: tuple[str, ...] = DEFAULT_SEPARATORS,
) -> list[TextChunk]:
    """Recursive separator-aware chunking with character overlap and exact offsets."""
    if chunk_size <= 0:
        raise ValueError("chunk_size must be positive")
    if overlap < 0 or overlap >= chunk_size:
        raise ValueError("overlap must satisfy 0 <= overlap < chunk_size")
    if not text or not text.strip():
        return []
    pieces = _split_recursive(text, chunk_size, separators)
    merged = _merge_with_overlap(pieces, chunk_size, overlap)
    chunks: list[TextChunk] = []
    cursor = 0
    for seq, chunk_text in enumerate(merged):
        start = text.find(chunk_text, cursor)
        if start == -1:
            start = text.find(chunk_text)
        if start == -1:
            start = cursor
        end = start + len(chunk_text)
        chunks.append(TextChunk(seq=seq, text=chunk_text, start=start, end=end))
        cursor = max(cursor, end) if start >= cursor else cursor
    return chunks
