import pytest

from atlas_textkit.citations import format_citation, merge_citations, parse_citations


def test_format_roundtrip():
    c = format_citation("d1", "c12")
    assert parse_citations(f"answer here {c} done") == [("d1", "c12")]


def test_parse_dedupes_and_orders():
    text = "[a:1] [b:2] [a:1]"
    assert parse_citations(text) == [("a", "1"), ("b", "2")]


def test_parse_ignores_malformed():
    assert parse_citations("[a1] [b:2:3] [c:]") == []


def test_format_rejects_bad_ids():
    with pytest.raises(ValueError):
        format_citation("", "c1")
    with pytest.raises(ValueError):
        format_citation("d[1", "c1")


def test_merge_multiple_texts():
    merged = merge_citations(["[a:1] ok", "[b:2] + [a:1]"])
    assert merged == [("a", "1"), ("b", "2")]
