"""Minimal document parsing + cleaning helpers for Production RAG."""
from __future__ import annotations

import csv
import hashlib
import io
import json
import re
from html.parser import HTMLParser
from pathlib import Path

SUPPORTED_EXTENSIONS = {".txt", ".md", ".csv", ".json", ".html", ".htm"}
_SUPPORTED_TEXT_EXT = SUPPORTED_EXTENSIONS


class UnsupportedFileType(ValueError):
    """Extension we have no parser for."""


def clean_text(text: str) -> str:
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = "\n".join(line.rstrip() for line in text.split("\n"))
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def content_hash(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def make_doc_id(source: str, namespace: str = "") -> str:
    key = f"{namespace}:{source}".encode("utf-8")
    return "doc_" + hashlib.sha256(key).hexdigest()[:12]


def markdown_title(text: str) -> str | None:
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("# "):
            return stripped[2:].strip() or None
    return None


class _HTMLText(HTMLParser):
    _SKIP = {"script", "style", "noscript"}

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []
        self.title: str | None = None
        self._skip = 0
        self._in_title = False

    def handle_starttag(self, tag, attrs):
        tag = tag.lower()
        if tag in self._SKIP:
            self._skip += 1
        elif tag == "title":
            self._in_title = True
        elif tag in {"p", "div", "br", "li", "h1", "h2", "h3", "h4", "tr", "section", "article"}:
            self.parts.append("\n")

    def handle_endtag(self, tag):
        tag = tag.lower()
        if tag in self._SKIP and self._skip:
            self._skip -= 1
        elif tag == "title":
            self._in_title = False

    def handle_data(self, data):
        if self._skip:
            return
        if self._in_title:
            self.title = (self.title or "") + data
            return
        self.parts.append(data)


def _csv_to_text(data: str) -> str:
    rows = [row for row in csv.reader(io.StringIO(data)) if any(cell.strip() for cell in row)]
    if not rows:
        return ""
    header, *records = rows
    blocks = []
    for record in records:
        pairs = []
        for index, value in enumerate(record):
            key = header[index].strip() if index < len(header) and header[index].strip() else f"col_{index + 1}"
            pairs.append(f"{key}: {value.strip()}")
        blocks.append("\n".join(pairs))
    return "\n\n".join(blocks) if blocks else ", ".join(header)


def parse_bytes(filename: str, raw: bytes) -> tuple[str, str, dict]:
    """Return ``(title, cleaned_text, metadata)`` for supported file types."""
    suffix = Path(filename).suffix.lower()
    if suffix not in SUPPORTED_EXTENSIONS:
        raise UnsupportedFileType(
            f"Unsupported file type {suffix!r}. Supported: {', '.join(sorted(SUPPORTED_EXTENSIONS))}"
        )
    try:
        data = raw.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise ValueError(f"{filename}: file is not valid UTF-8 text") from exc
    extra = {"extension": suffix}
    stem = Path(filename).stem
    if suffix == ".md":
        return markdown_title(data) or stem, clean_text(data), extra
    if suffix in {".html", ".htm"}:
        parser = _HTMLText()
        parser.feed(data)
        parser.close()
        return (parser.title or "").strip() or stem, clean_text("".join(parser.parts)), extra
    if suffix == ".csv":
        return stem, clean_text(_csv_to_text(data)), extra
    if suffix == ".json":
        payload = json.loads(data)
        if isinstance(payload, list) and payload and all(isinstance(item, dict) for item in payload):
            text = "\n\n".join(json.dumps(item, ensure_ascii=False, indent=2) for item in payload)
        else:
            text = json.dumps(payload, ensure_ascii=False, indent=2)
        return stem, clean_text(text), extra
    return stem, clean_text(data), extra
