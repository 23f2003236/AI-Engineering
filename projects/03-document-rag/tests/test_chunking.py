from __future__ import annotations

import pytest

from doc_rag.chunking import estimate_tokens, split_text

LONG_TEXT = "\n\n".join(
    f"Paragraph {i}. " + ("Employees receive paid leave and other benefits. " * 4) for i in range(1, 12)
)


def test_empty_and_whitespace_return_no_chunks():
    assert split_text("") == []
    assert split_text("   \n\n  \t ") == []


def test_short_text_is_one_chunk_with_exact_offsets():
    text = "Annual leave is 24 days per year."
    chunks = split_text(text, chunk_size=200, overlap=20)
    assert len(chunks) == 1
    chunk = chunks[0]
    assert chunk.text == text
    assert (chunk.start, chunk.end) == (0, len(text))
    assert text[chunk.start : chunk.end] == chunk.text


def test_long_text_respects_chunk_size_and_offsets():
    chunks = split_text(LONG_TEXT, chunk_size=200, overlap=40)
    assert len(chunks) > 5
    for index, chunk in enumerate(chunks):
        assert chunk.seq == index
        assert 0 < len(chunk.text) <= 200
        assert chunk.text == LONG_TEXT[chunk.start : chunk.end]
        assert chunk.start < chunk.end <= len(LONG_TEXT)


def test_overlap_carries_context_between_neighbours():
    text = "\n\n".join(f"Rule {i}: " + ("word " * 30).strip() + "." for i in range(1, 9))
    chunks = split_text(text, chunk_size=160, overlap=40)
    assert len(chunks) > 2
    # Consecutive chunks should share some trailing/leading text (the overlap).
    shared = False
    for left, right in zip(chunks, chunks[1:]):
        left_tail = left.text.split()[-3:]
        if left_tail and " ".join(left_tail) in right.text:
            shared = True
            break
    assert shared


def test_text_without_separators_is_hard_split():
    text = "x" * 450
    chunks = split_text(text, chunk_size=100, overlap=10)
    assert all(len(chunk.text) <= 100 for chunk in chunks)
    assert "".join(chunk.text for chunk in chunks).count("x") >= len(text)


def test_invalid_arguments_raise_value_error():
    with pytest.raises(ValueError):
        split_text("hello", chunk_size=0)
    with pytest.raises(ValueError):
        split_text("hello", chunk_size=100, overlap=-1)
    with pytest.raises(ValueError):
        split_text("hello", chunk_size=100, overlap=100)


def test_estimate_tokens_is_positive_and_monotonic():
    assert estimate_tokens("") == 1
    assert estimate_tokens("a" * 40) > estimate_tokens("a" * 4)
