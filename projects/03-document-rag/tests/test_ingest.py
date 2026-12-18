from __future__ import annotations

import json

import pytest

from doc_rag.ingest import (
    UnsupportedFileType,
    content_hash,
    make_doc_id,
    parse_bytes,
    parse_file,
    parse_text,
)


def test_clean_text_normalises_newlines_and_blank_lines():
    parsed = parse_text("notes.txt", "  Line one  \r\nLine two\r\n\r\n\r\n\r\nLine three\t")
    assert parsed.text == "Line one\nLine two\n\nLine three"
    assert parsed.title == "notes"
    assert parsed.content_hash == content_hash(parsed.text)
    assert parsed.doc_id == make_doc_id("notes.txt")


def test_doc_id_is_stable_and_namespaced():
    assert make_doc_id("a.md") == make_doc_id("a.md")
    assert make_doc_id("a.md") != make_doc_id("b.md")
    assert make_doc_id("a.md", "acme") != make_doc_id("a.md", "beta")


def test_markdown_title_comes_from_first_heading():
    parsed = parse_text("doc.md", "intro text\n\n# Leave Policy\n\n24 days annual leave")
    assert parsed.title == "Leave Policy"


def test_parse_bytes_txt_md():
    title, text, extra = parse_bytes("faq.txt", b"Question: leave?\nAnswer: 24 days")
    assert title == "faq"
    assert "24 days" in text
    assert extra["extension"] == ".txt"

    title, text, _ = parse_bytes("policy.md", b"# Sick Leave\n\n12 days per year.")
    assert title == "Sick Leave"
    assert "12 days" in text


def test_parse_bytes_csv_becomes_labelled_rows():
    raw = b"service,owner,sla\nGateway,Platform,4\nIngestion,Knowledge,8\n"
    title, text, _ = parse_bytes("services.csv", raw)
    assert title == "services"
    assert "service: Gateway" in text
    assert "owner: Knowledge" in text
    assert "sla: 8" in text


def test_parse_bytes_json_list_of_objects():
    raw = json.dumps([{"id": 1, "name": "alpha"}, {"id": 2, "name": "beta"}]).encode()
    _, text, _ = parse_bytes("items.json", raw)
    assert '"name": "alpha"' in text
    assert '"name": "beta"' in text
    assert text.index("alpha") < text.index("beta")


def test_parse_bytes_html_strips_tags_and_scripts():
    raw = b"<html><head><title>Help Centre</title><style>p{color:red}</style></head><body><h1>Refunds</h1><p>Refunds take 5 days.</p><script>alert('x')</script></body></html>"
    title, text, _ = parse_bytes("help.html", raw)
    assert title == "Help Centre"
    assert "Refunds take 5 days." in text
    assert "alert" not in text
    assert "color:red" not in text


def test_unsupported_extension_raises():
    with pytest.raises(UnsupportedFileType):
        parse_bytes("archive.zip", b"PK\x03\x04")


def test_invalid_utf8_raises_value_error():
    with pytest.raises(ValueError):
        parse_bytes("broken.txt", b"\xff\xfe\x00")


def test_parse_file_uses_namespace_for_doc_id(tmp_path):
    path = tmp_path / "note.md"
    path.write_text("# Title\n\nHello world", encoding="utf-8")
    first = parse_file(path, namespace="acme")
    second = parse_file(path, namespace="beta")
    assert first.text == second.text
    assert first.doc_id != second.doc_id
    with pytest.raises(FileNotFoundError):
        parse_file(tmp_path / "missing.txt")
