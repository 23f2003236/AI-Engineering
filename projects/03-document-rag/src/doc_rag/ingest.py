"""Document loading: turn files/bytes into clean text + metadata.

Supported out of the box (stdlib only): .txt, .md, .csv, .json, .html/.htm.
PDF is supported when the optional ``pypdf`` package is installed
(``pip install -e ".[pdf]"``) — we import it lazily so the core stays light.
"""
from __future__ import annotations

import csv
import hashlib
import io
import json
import re
from dataclasses import dataclass, field
from html.parser import HTMLParser
from pathlib import Path

TEXT_EXTENSIONS = {".txt", ".md", ".csv", ".json", ".html", ".htm"}
ALL_EXTENSIONS = TEXT_EXTENSIONS | {".pdf"}
MAX_UPLOAD_BYTES = 5 * 1024 * 1024  # 5 MB safety cap for the demo API


class UnsupportedFileType(ValueError):
    """Raised for a file extension we have no parser for."""


@dataclass(frozen=True)
class ParsedDocument:
    doc_id: str
    source: str
    title: str
    text: str
    metadata: dict = field(default_factory=dict)
    content_hash: str = ""


def clean_text(text: str) -> str:
    """Normalise newlines, strip trailing spaces, collapse 3+ blank lines."""
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    lines = [line.rstrip() for line in text.split("\n")]
    text = "\n".join(lines)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def make_doc_id(source: str, namespace: str = "") -> str:
    """Stable document id derived from ``namespace:source`` (same source -> same id)."""
    key = f"{namespace}:{source}".encode("utf-8")
    return "doc_" + hashlib.sha256(key).hexdigest()[:12]


def content_hash(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _md_title(text: str) -> str | None:
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("# "):
            return stripped[2:].strip() or None
    return None


class _HTMLTextExtractor(HTMLParser):
    """Minimal HTML -> text. Skips script/style, captures <title>."""

    _SKIP = {"script", "style", "noscript"}

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []
        self.title: str | None = None
        self._skip_depth = 0
        self._in_title = False

    def handle_starttag(self, tag: str, attrs) -> None:
        tag = tag.lower()
        if tag in self._SKIP:
            self._skip_depth += 1
        elif tag == "title":
            self._in_title = True
        elif tag in {"p", "div", "br", "li", "h1", "h2", "h3", "h4", "tr", "section", "article"}:
            self.parts.append("\n")

    def handle_endtag(self, tag: str) -> None:
        tag = tag.lower()
        if tag in self._SKIP and self._skip_depth:
            self._skip_depth -= 1
        elif tag == "title":
            self._in_title = False

    def handle_data(self, data: str) -> None:
        if self._skip_depth:
            return
        if self._in_title:
            self.title = (self.title or "") + data
            return
        self.parts.append(data)

    def get_text(self) -> str:
        return "".join(self.parts)


def _parse_csv(data: str) -> str:
    """Each CSV row becomes a readable 'column: value' block (header-aware)."""
    reader = csv.reader(io.StringIO(data))
    rows = [row for row in reader if any(cell.strip() for cell in row)]
    if not rows:
        return ""
    header, *records = rows
    blocks: list[str] = []
    for record in records:
        pairs = []
        for index, value in enumerate(record):
            key = header[index].strip() if index < len(header) and header[index].strip() else f"col_{index + 1}"
            pairs.append(f"{key}: {value.strip()}")
        blocks.append("\n".join(pairs))
    return "\n\n".join(blocks) if blocks else ", ".join(header)


def _parse_json(data: str) -> str:
    payload = json.loads(data)
    if isinstance(payload, list) and payload and all(isinstance(item, dict) for item in payload):
        return "\n\n".join(json.dumps(item, ensure_ascii=False, indent=2) for item in payload)
    return json.dumps(payload, ensure_ascii=False, indent=2)


def _parse_pdf(raw: bytes) -> str:
    try:
        from pypdf import PdfReader  # type: ignore[import-not-found]
    except ImportError as exc:  # pragma: no cover - depends on optional extra
        raise UnsupportedFileType(
            "PDF support needs the optional dependency: pip install -e \".[pdf]\""
        ) from exc
    reader = PdfReader(io.BytesIO(raw))
    return "\n\n".join((page.extract_text() or "") for page in reader.pages)


def parse_bytes(filename: str, raw: bytes) -> tuple[str, str, dict]:
    """Parse raw file bytes. Returns ``(title, text, extra_metadata)``."""
    suffix = Path(filename).suffix.lower()
    if suffix not in ALL_EXTENSIONS:
        raise UnsupportedFileType(
            f"Unsupported file type {suffix!r}. Supported: {', '.join(sorted(ALL_EXTENSIONS))}"
        )
    extra: dict = {"extension": suffix}

    if suffix == ".pdf":
        return Path(filename).stem, clean_text(_parse_pdf(raw)), extra

    try:
        data = raw.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise ValueError(f"{filename}: file is not valid UTF-8 text") from exc

    if suffix == ".md":
        return _md_title(data) or Path(filename).stem, clean_text(data), extra
    if suffix in {".html", ".htm"}:
        parser = _HTMLTextExtractor()
        parser.feed(data)
        parser.close()
        title = (parser.title or "").strip() or Path(filename).stem
        return title, clean_text(parser.get_text()), extra
    if suffix == ".csv":
        return Path(filename).stem, clean_text(_parse_csv(data)), extra
    if suffix == ".json":
        return Path(filename).stem, clean_text(_parse_json(data)), extra
    return Path(filename).stem, clean_text(data), extra


def parse_text(source: str, text: str, title: str | None = None, metadata: dict | None = None) -> ParsedDocument:
    """Build a ParsedDocument from already-extracted text."""
    cleaned = clean_text(text)
    if title is None and source.lower().endswith((".md", ".markdown")):
        title = _md_title(cleaned)
    return ParsedDocument(
        doc_id=make_doc_id(source),
        source=source,
        title=(title or Path(source).stem or source).strip(),
        text=cleaned,
        metadata=dict(metadata or {}),
        content_hash=content_hash(cleaned),
    )


def parse_file(path: str | Path, namespace: str = "") -> ParsedDocument:
    """Read and parse a file from disk."""
    file_path = Path(path)
    if not file_path.is_file():
        raise FileNotFoundError(f"No such file: {file_path}")
    raw = file_path.read_bytes()
    title, text, extra = parse_bytes(file_path.name, raw)
    parsed = parse_text(file_path.name, text, title=title, metadata=extra)
    # Re-key the doc_id with namespace + relative source so same-named files differ.
    return ParsedDocument(
        doc_id=make_doc_id(file_path.name, namespace),
        source=file_path.name,
        title=parsed.title,
        text=parsed.text,
        metadata=parsed.metadata,
        content_hash=parsed.content_hash,
    )
