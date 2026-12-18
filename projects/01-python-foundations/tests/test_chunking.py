import pytest

from atlas_textkit.chunking import chunk_text, split_sentences


def test_split_sentences_basic():
    assert split_sentences("A. B! C?") == ["A.", "B!", "C?"]


def test_single_chunk_when_small():
    assert chunk_text("hi there", size=200) == ["hi there"]


def test_overlap_crosses_boundary():
    text = " ".join(f"sentence{i}." for i in range(30))  # ~300 chars
    chunks = chunk_text(text, size=100, overlap=1)
    assert len(chunks) > 1
    # last sentence of chunk i reappears as first sentence of chunk i+1
    for prev, nxt in zip(chunks, chunks[1:]):
        assert prev.split()[-1] == nxt.split()[0]


def test_no_sentence_lost():
    text = " ".join(f"word{i}." for i in range(50))
    joined = " ".join(chunk_text(text, size=50, overlap=0))
    for i in range(50):
        assert f"word{i}." in joined


@pytest.mark.parametrize("size", [10, 25, 60, 120])
def test_chunk_sizes_respected(size):
    # short sentences (~5 chars) so every size can still pack them
    text = " ".join(f"s{i}." for i in range(20))
    for c in chunk_text(text, size=size, overlap=0):
        assert len(c) <= size


def test_invalid_params():
    with pytest.raises(ValueError):
        chunk_text("abc", size=0)
