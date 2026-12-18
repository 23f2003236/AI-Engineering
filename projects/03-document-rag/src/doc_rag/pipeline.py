"""RAG pipeline: ingest -> chunk -> embed -> store -> retrieve -> generate.

This is the orchestration layer. Everything else (embedder, store, LLM) is
injected, so tests can swap in offline components and production can swap in
real ones without touching this file.
"""
from __future__ import annotations

import re
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path

from .chunking import split_text
from .embeddings import Embedder
from .ingest import (
    ALL_EXTENSIONS,
    ParsedDocument,
    make_doc_id,
    parse_bytes,
    parse_file,
    parse_text,
)
from .llm import LLM, build_messages
from .store import ChunkInput, DocumentRecord, SearchHit, SQLiteVectorStore

_CITATION_RE = re.compile(r"\[(\d+)\]")


@dataclass
class IngestResult:
    doc_id: str
    source: str
    title: str
    status: str  # created | updated | unchanged
    chunks: int
    version: int


@dataclass
class Citation:
    index: int
    chunk_id: str
    doc_id: str
    title: str
    source: str
    seq: int
    score: float
    snippet: str


@dataclass
class Answer:
    question: str
    answer: str
    citations: list[Citation] = field(default_factory=list)
    model: str = ""
    mocked: bool = True
    retrieved: int = 0
    grounded: bool = False
    latency_ms: float = 0.0
    usage: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        return asdict(self)


class RAGPipeline:
    """End-to-end Retrieval Augmented Generation over a SQLite vector store."""

    def __init__(
        self,
        store: SQLiteVectorStore,
        embedder: Embedder,
        llm: LLM,
        *,
        chunk_size: int = 800,
        overlap: int = 120,
        top_k: int = 4,
        min_score: float = 0.0,
    ):
        if top_k <= 0:
            raise ValueError("top_k must be positive")
        self.store = store
        self.embedder = embedder
        self.llm = llm
        self.chunk_size = chunk_size
        self.overlap = overlap
        self.top_k = top_k
        self.min_score = min_score

    # --------------------------------------------------------------- ingest
    def ingest_text(
        self,
        source: str,
        text: str,
        *,
        title: str | None = None,
        metadata: dict | None = None,
        tenant_id: str | None = None,
        doc_id: str | None = None,
    ) -> IngestResult:
        meta = dict(metadata or {})
        if tenant_id:
            meta["tenant_id"] = tenant_id
        parsed = parse_text(source, text, title=title, metadata=meta)
        if doc_id:
            parsed = ParsedDocument(
                doc_id=doc_id,
                source=parsed.source,
                title=parsed.title,
                text=parsed.text,
                metadata=parsed.metadata,
                content_hash=parsed.content_hash,
            )
        return self._ingest_parsed(parsed)

    def ingest_bytes(
        self,
        filename: str,
        raw: bytes,
        *,
        tenant_id: str | None = None,
        metadata: dict | None = None,
        title: str | None = None,
    ) -> IngestResult:
        parsed_title, text, extra = parse_bytes(filename, raw)
        meta = {**extra, **(metadata or {})}
        if tenant_id:
            meta["tenant_id"] = tenant_id
            doc_id = make_doc_id(filename, tenant_id)
        else:
            doc_id = make_doc_id(filename)
        return self.ingest_text(
            filename,
            text,
            title=(title.strip()[:200] if title and title.strip() else parsed_title),
            metadata=meta,
            doc_id=doc_id,
        )

    def ingest_file(
        self, path: str | Path, *, tenant_id: str | None = None, metadata: dict | None = None
    ) -> IngestResult:
        parsed = parse_file(path, namespace=tenant_id or "")
        if tenant_id:
            parsed = ParsedDocument(
                doc_id=parsed.doc_id,
                source=parsed.source,
                title=parsed.title,
                text=parsed.text,
                metadata={**parsed.metadata, **(metadata or {}), "tenant_id": tenant_id},
                content_hash=parsed.content_hash,
            )
        elif metadata:
            parsed = ParsedDocument(
                doc_id=parsed.doc_id,
                source=parsed.source,
                title=parsed.title,
                text=parsed.text,
                metadata={**parsed.metadata, **metadata},
                content_hash=parsed.content_hash,
            )
        return self._ingest_parsed(parsed)

    def ingest_directory(
        self, directory: str | Path, *, pattern: str = "*", tenant_id: str | None = None
    ) -> list[IngestResult]:
        root = Path(directory)
        if not root.is_dir():
            raise NotADirectoryError(f"Not a directory: {root}")
        results: list[IngestResult] = []
        for path in sorted(root.glob(pattern)):
            if path.is_file() and path.suffix.lower() in ALL_EXTENSIONS:
                results.append(self.ingest_file(path, tenant_id=tenant_id))
        return results

    def _ingest_parsed(self, parsed: ParsedDocument) -> IngestResult:
        existing = self.store.get_document(parsed.doc_id)
        if existing is not None and existing.content_hash == parsed.content_hash:
            return IngestResult(
                doc_id=parsed.doc_id,
                source=parsed.source,
                title=parsed.title,
                status="unchanged",
                chunks=existing.chunk_count,
                version=existing.version,
            )

        text_chunks = split_text(parsed.text, chunk_size=self.chunk_size, overlap=self.overlap)
        if not text_chunks:
            raise ValueError(f"Document {parsed.source!r} has no extractable text")

        vectors = self.embedder.embed_documents([chunk.text for chunk in text_chunks])
        if len(vectors) != len(text_chunks):
            raise RuntimeError("embedder returned a different number of vectors than chunks")

        chunk_inputs = [
            ChunkInput(
                chunk_id=f"{parsed.doc_id}:c{chunk.seq:04d}",
                seq=chunk.seq,
                text=chunk.text,
                start=chunk.start,
                end=chunk.end,
                metadata={**parsed.metadata, "seq": chunk.seq},
                embedding=vector,
            )
            for chunk, vector in zip(text_chunks, vectors)
        ]
        status, version = self.store.save_document(
            doc_id=parsed.doc_id,
            source=parsed.source,
            title=parsed.title,
            content_hash=parsed.content_hash,
            metadata=parsed.metadata,
            chunks=chunk_inputs,
        )
        return IngestResult(
            doc_id=parsed.doc_id,
            source=parsed.source,
            title=parsed.title,
            status=status,
            chunks=len(chunk_inputs),
            version=version,
        )

    # --------------------------------------------------------------- manage
    def delete_document(self, doc_id: str) -> bool:
        return self.store.delete_document(doc_id)

    def list_documents(self, tenant_id: str | None = None) -> list[DocumentRecord]:
        docs = self.store.list_documents()
        if tenant_id is None:
            return docs
        return [doc for doc in docs if doc.metadata.get("tenant_id") == tenant_id]

    def stats(self) -> dict:
        return {
            "documents": self.store.count_documents(),
            "chunks": self.store.count_chunks(),
            "embedder": self.embedder.name,
            "llm": self.llm.name,
        }

    # ------------------------------------------------------------------ ask
    def retrieve(
        self,
        question: str,
        *,
        top_k: int | None = None,
        tenant_id: str | None = None,
        metadata_filter: dict | None = None,
    ) -> list[SearchHit]:
        k = top_k or self.top_k
        filters = dict(metadata_filter or {})
        if tenant_id is not None:
            filters["tenant_id"] = tenant_id
        query_vector = self.embedder.embed_query(question)
        hits = self.store.search(query_vector, k=k, metadata_filter=filters or None)
        return [hit for hit in hits if hit.score > self.min_score]

    def ask(
        self,
        question: str,
        *,
        top_k: int | None = None,
        tenant_id: str | None = None,
        metadata_filter: dict | None = None,
    ) -> Answer:
        question = (question or "").strip()
        if not question:
            raise ValueError("question must not be empty")

        started = time.perf_counter()
        hits = self.retrieve(
            question, top_k=top_k, tenant_id=tenant_id, metadata_filter=metadata_filter
        )
        if not hits:
            return Answer(
                question=question,
                answer="I could not find this in the provided context. "
                "Try ingesting the relevant document or rephrasing the question.",
                citations=[],
                model=self.llm.name,
                mocked=getattr(self.llm, "name", "").startswith("mock"),
                retrieved=0,
                grounded=False,
                latency_ms=round((time.perf_counter() - started) * 1000, 2),
                usage={},
            )

        messages = build_messages(question, hits)
        response = self.llm.generate(messages)

        # Citations the model actually referenced; fall back to all retrieved
        # context so the reader can always audit the sources shown to the model.
        referenced = {
            int(number)
            for number in _CITATION_RE.findall(response.text)
            if 1 <= int(number) <= len(hits)
        }
        chosen = [
            (index, hit)
            for index, hit in enumerate(hits, start=1)
            if not referenced or index in referenced
        ]
        citations = [
            Citation(
                index=index,
                chunk_id=hit.chunk_id,
                doc_id=hit.doc_id,
                title=hit.title,
                source=hit.source,
                seq=hit.seq,
                score=hit.score,
                snippet=hit.text[:240],
            )
            for index, hit in chosen
        ]
        return Answer(
            question=question,
            answer=response.text,
            citations=citations,
            model=response.model,
            mocked=response.mocked,
            retrieved=len(hits),
            grounded=True,
            latency_ms=round((time.perf_counter() - started) * 1000, 2),
            usage=response.usage,
        )
