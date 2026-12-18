"""Citation parsing/formatting: [doc_id:chunk_id] pattern used across the book's RAG code."""
from __future__ import annotations

import re

_CITE = re.compile(r"\[([A-Za-z0-9_.-]+):([A-Za-z0-9_.-]+)\]")


def format_citation(doc_id: str, chunk_id: str) -> str:
    if not doc_id or not chunk_id:
        raise ValueError("doc_id and chunk_id must be non-empty")
    if any(c in doc_id + chunk_id for c in "[]:"):
        raise ValueError("ids must not contain brackets or colon")
    return f"[{doc_id}:{chunk_id}]"


def parse_citations(text: str) -> list[tuple[str, str]]:
    """Return unique (doc_id, chunk_id) pairs in first-appearance order."""
    seen: set[tuple[str, str]] = set()
    out: list[tuple[str, str]] = []
    for m in _CITE.finditer(text):
        pair = (m.group(1), m.group(2))
        if pair not in seen:
            seen.add(pair)
            out.append(pair)
    return out


def merge_citations(texts: list[str]) -> list[tuple[str, str]]:
    """Merge citations across multiple texts, preserving order, de-duplicated."""
    merged: list[tuple[str, str]] = []
    seen: set[tuple[str, str]] = set()
    for t in texts:
        for pair in parse_citations(t):
            if pair not in seen:
                seen.add(pair)
                merged.append(pair)
    return merged
