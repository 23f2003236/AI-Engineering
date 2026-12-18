"""ProductionRAG orchestrator: incremental ingest -> hybrid search -> grounded, cached answers.

Flow:

    ingest/sync ──► SQLiteStore (docs + chunks + vectors)  ──► revision++
                         │
    ask(question) ─► AnswerCache ──(hit)──────────────────────────────► cached Answer
                         │ (miss)
                         ▼
               HybridRetriever (BM25 + dense, RRF) ─► LexicalReranker ─► relevance gate
                         │ (confident)
                         ▼
                  MockLLM / NvidiaChatLLM ─► citation check ─► Answer (cached)
"""
from __future__ import annotations

import time
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Iterable, Sequence

from .cache import AnswerCache
from .embeddings import Embedder, HashingEmbedder
from .ingest import (
    SUPPORTED_EXTENSIONS,
    UnsupportedFileType,
    clean_text,
    content_hash,
    make_doc_id,
    markdown_title,
    parse_bytes,
)
from .llm import LLM, MockLLM, build_messages
from .retrieval import HybridRetriever, LexicalReranker, RetrievedHit, mmr_select
from .store import ChunkInput, DocumentRecord, SQLiteStore
from .text import CITATION_RE, estimate_tokens, split_text


@dataclass
class IngestOutcome:
    doc_id: str
    source: str
    title: str
    status: str  # created | updated | unchanged
    chunks: int
    version: int


@dataclass
class SyncReport:
    added: list[str] = field(default_factory=list)
    updated: list[str] = field(default_factory=list)
    unchanged: list[str] = field(default_factory=list)
    deleted: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "added": list(self.added),
            "updated": list(self.updated),
            "unchanged": list(self.unchanged),
            "deleted": list(self.deleted),
            "counts": {
                "added": len(self.added),
                "updated": len(self.updated),
                "unchanged": len(self.unchanged),
                "deleted": len(self.deleted),
            },
        }


@dataclass
class Citation:
    index: int
    chunk_id: str
    doc_id: str
    title: str
    source: str
    seq: int
    score: float
    dense_score: float | None = None
    bm25_score: float | None = None
    rerank_score: float | None = None
    snippet: str = ""


@dataclass
class Answer:
    question: str
    answer: str
    citations: list[Citation] = field(default_factory=list)
    retrieved: int = 0
    retrieved_sources: list[str] = field(default_factory=list)
    grounded: bool = False
    refused_reason: str | None = None
    top_relevance: float = 0.0
    model: str = ""
    mocked: bool = True
    cached: bool = False
    latency_ms: float = 0.0
    retrieval_ms: float = 0.0
    generation_ms: float = 0.0
    usage: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        data = {
            "question": self.question,
            "answer": self.answer,
            "citations": [
                {
                    "index": c.index,
                    "chunk_id": c.chunk_id,
                    "doc_id": c.doc_id,
                    "title": c.title,
                    "source": c.source,
                    "seq": c.seq,
                    "score": c.score,
                    "dense_score": c.dense_score,
                    "bm25_score": c.bm25_score,
                    "rerank_score": c.rerank_score,
                    "snippet": c.snippet,
                }
                for c in self.citations
            ],
            "retrieved": self.retrieved,
            "retrieved_sources": list(self.retrieved_sources),
            "grounded": self.grounded,
            "refused_reason": self.refused_reason,
            "top_relevance": self.top_relevance,
            "model": self.model,
            "mocked": self.mocked,
            "cached": self.cached,
            "latency_ms": self.latency_ms,
            "retrieval_ms": self.retrieval_ms,
            "generation_ms": self.generation_ms,
            "usage": dict(self.usage),
        }
        return data


class ProductionRAG:
    def __init__(
        self,
        store: SQLiteStore,
        embedder: Embedder,
        llm: LLM,
        *,
        reranker: LexicalReranker | None = None,
        cache: AnswerCache | None = None,
        chunk_size: int = 700,
        overlap: int = 100,
        top_k: int = 4,
        candidate_k: int = 12,
        rrf_k: int = 60,
        min_relevance: float = 0.2,
        use_rerank: bool = True,
        mmr_lambda: float = 0.7,
    ):
        if top_k <= 0:
            raise ValueError("top_k must be positive")
        if candidate_k < top_k:
            raise ValueError("candidate_k must be >= top_k")
        if not 0.0 <= min_relevance <= 1.0:
            raise ValueError("min_relevance must be within [0, 1]")
        self.store = store
        self.embedder = embedder
        self.llm = llm
        self.reranker = reranker or LexicalReranker()
        self.cache = cache
        self.chunk_size = chunk_size
        self.overlap = overlap
        self.top_k = top_k
        self.candidate_k = candidate_k
        self.min_relevance = min_relevance
        self.use_rerank = use_rerank
        self.mmr_lambda = mmr_lambda
        self.retriever = HybridRetriever(store, embedder, rrf_k=rrf_k)

    # ------------------------------------------------------------------ ingest
    def ingest_text(
        self,
        source: str,
        text: str,
        *,
        title: str | None = None,
        metadata: dict | None = None,
        doc_id: str | None = None,
    ) -> IngestOutcome:
        cleaned = clean_text(text)
        if not cleaned:
            raise ValueError(f"Document {source!r} has no extractable text")
        source = source.strip()
        if not source:
            raise ValueError("source must not be empty")
        resolved_title = (title or "").strip() or markdown_title(cleaned) or Path(source).stem or source
        meta = dict(metadata or {})
        doc_id = doc_id or make_doc_id(source)
        digest = content_hash(cleaned)

        existing = self.store.get_document(doc_id)
        if existing is not None and existing.content_hash == digest:
            return IngestOutcome(
                doc_id=doc_id, source=source, title=existing.title, status="unchanged",
                chunks=existing.chunk_count, version=existing.version,
            )

        text_chunks = split_text(cleaned, chunk_size=self.chunk_size, overlap=self.overlap)
        vectors = self.embedder.embed_documents([chunk.text for chunk in text_chunks])
        if len(vectors) != len(text_chunks):
            raise RuntimeError("embedder returned a different number of vectors than chunks")
        chunk_inputs = [
            ChunkInput(
                chunk_id=f"{doc_id}:c{chunk.seq:04d}",
                seq=chunk.seq,
                text=chunk.text,
                start=chunk.start,
                end=chunk.end,
                metadata={**meta, "seq": chunk.seq},
                embedding=vector,
            )
            for chunk, vector in zip(text_chunks, vectors)
        ]
        status, version = self.store.save_document(
            doc_id=doc_id, source=source, title=resolved_title, content_hash=digest,
            metadata=meta, chunks=chunk_inputs,
        )
        if self.cache is not None:
            self.cache.invalidate()
        return IngestOutcome(
            doc_id=doc_id, source=source, title=resolved_title, status=status,
            chunks=len(chunk_inputs), version=version,
        )

    def ingest_bytes(self, filename: str, raw: bytes, *, title: str | None = None, metadata: dict | None = None) -> IngestOutcome:
        parsed_title, text, extra = parse_bytes(filename, raw)
        meta = {**extra, **(metadata or {})}
        source = Path(filename).name
        return self.ingest_text(
            source, text, title=(title.strip()[:200] if title and title.strip() else parsed_title),
            metadata=meta, doc_id=make_doc_id(source),
        )

    def ingest_file(self, path: str | Path, *, metadata: dict | None = None) -> IngestOutcome:
        file_path = Path(path)
        if not file_path.is_file():
            raise FileNotFoundError(f"No such file: {file_path}")
        return self.ingest_bytes(file_path.name, file_path.read_bytes(), metadata=metadata)

    def ingest_directory(self, directory: str | Path) -> list[IngestOutcome]:
        root = Path(directory)
        if not root.is_dir():
            raise NotADirectoryError(f"Not a directory: {root}")
        outcomes = []
        for path in sorted(root.iterdir()):
            if path.is_file() and path.suffix.lower() in SUPPORTED_EXTENSIONS:
                outcomes.append(self.ingest_file(path))
        return outcomes

    def sync(self, documents: Iterable[dict | tuple]) -> SyncReport:
        """Make the index mirror ``documents`` (source-of-truth snapshot).

        Each item: dict ``{source, text, title?, metadata?}`` or tuple ``(source, text)``.
        New sources are added, changed ones updated, unchanged skipped (no
        re-embedding!) and anything in the store that is missing from the
        snapshot is deleted. That "unchanged = no embed cost" property is the
        whole point of incremental indexing.
        """
        normalized: dict[str, dict] = {}
        for item in documents:
            if isinstance(item, tuple):
                if len(item) != 2:
                    raise ValueError("tuple documents must be (source, text)")
                record = {"source": item[0], "text": item[1]}
            elif isinstance(item, dict):
                record = dict(item)
                if "source" not in record or "text" not in record:
                    raise ValueError("document dict needs 'source' and 'text'")
            else:
                raise TypeError("documents must be dicts or (source, text) tuples")
            source = str(record["source"]).strip()
            if not source:
                raise ValueError("source must not be empty")
            if source in normalized:
                raise ValueError(f"duplicate source in snapshot: {source!r}")
            normalized[source] = record

        incoming_ids = {make_doc_id(source) for source in normalized}
        report = SyncReport()

        for existing in self.store.list_documents():
            if existing.doc_id not in incoming_ids:
                self.store.delete_document(existing.doc_id)
                report.deleted.append(existing.source)
        if report.deleted and self.cache is not None:
            self.cache.invalidate()

        for source, record in normalized.items():
            outcome = self.ingest_text(
                source, record["text"], title=record.get("title"), metadata=record.get("metadata")
            )
            {"created": report.added, "updated": report.updated, "unchanged": report.unchanged}[
                outcome.status
            ].append(source)
        return report

    def delete_document(self, doc_id: str) -> bool:
        deleted = self.store.delete_document(doc_id)
        if deleted and self.cache is not None:
            self.cache.invalidate()
        return deleted

    def list_documents(self) -> list[DocumentRecord]:
        return self.store.list_documents()

    # ------------------------------------------------------------------ search
    def search(
        self,
        query: str,
        *,
        k: int | None = None,
        mode: str = "hybrid",
        rerank: bool | None = None,
        mmr: bool = False,
        metadata_filter: dict | None = None,
    ) -> list[RetrievedHit]:
        """Retrieve top-k chunks. ``rerank``/``mmr`` default from instance config."""
        query = (query or "").strip()
        if not query:
            raise ValueError("query must not be empty")
        k = k or self.top_k
        if k <= 0:
            return []
        rerank_flag = self.use_rerank if rerank is None else rerank
        pool = max(self.candidate_k, k)
        hits = self.retriever.search(
            query,
            k=pool,
            mode=mode,
            candidates=max(self.candidate_k, pool),
            metadata_filter=metadata_filter,
        )
        if rerank_flag:
            hits = self.reranker.rerank(query, hits, top_n=k)
        else:
            hits = hits[:k]
        if mmr and hits:
            vectors = self.store.get_vectors([hit.chunk_id for hit in hits])
            query_vector = self.retriever.query_vector(query)
            hits = mmr_select(query_vector, hits, vectors, k=min(k, len(hits)), lambda_=self.mmr_lambda)
        return hits

    # --------------------------------------------------------------------- ask
    def _refusal(self, question: str, reason: str, *, latency_ms: float, retrieved: int = 0) -> Answer:
        return Answer(
            question=question,
            answer="I could not find this in the provided context. "
            "Try rephrasing the question or ingest the relevant document.",
            citations=[],
            retrieved=retrieved,
            retrieved_sources=[],
            grounded=False,
            refused_reason=reason,
            top_relevance=0.0,
            model=self.llm.name,
            mocked=self.llm.name.startswith("mock"),
            cached=False,
            latency_ms=round(latency_ms, 3),
        )

    def ask(
        self,
        question: str,
        *,
        top_k: int | None = None,
        use_cache: bool = True,
        rerank: bool | None = None,
    ) -> Answer:
        question = (question or "").strip()
        if not question:
            raise ValueError("question must not be empty")
        k = top_k or self.top_k
        rerank_flag = self.use_rerank if rerank is None else rerank
        cache_key = None
        if self.cache is not None:
            cache_key = AnswerCache.make_key(
                question, top_k=k, rerank=rerank_flag,
                namespace=f"{self.embedder.name}|{self.llm.name}|{self.min_relevance}",
            )
            if use_cache:
                cached = self.cache.get(cache_key)
                if cached is not None:
                    return replace(cached, cached=True)

        started = time.perf_counter()
        retrieval_started = time.perf_counter()
        hits = self.search(question, k=k, mode="hybrid", rerank=rerank_flag)
        retrieval_ms = (time.perf_counter() - retrieval_started) * 1000

        top_relevance = hits[0].rerank_score if hits and hits[0].rerank_score is not None else 0.0
        if not hits:
            answer = self._refusal(question, "no_context", latency_ms=(time.perf_counter() - started) * 1000)
            if self.cache is not None and cache_key is not None:
                self.cache.set(cache_key, answer)
            return answer
        if rerank_flag and hits[0].rerank_score is not None and hits[0].rerank_score < self.min_relevance:
            answer = self._refusal(
                question, "low_relevance", latency_ms=(time.perf_counter() - started) * 1000, retrieved=len(hits)
            )
            answer.retrieved_sources = [hit.source for hit in hits]
            if self.cache is not None and cache_key is not None:
                self.cache.set(cache_key, answer)
            return answer

        generation_started = time.perf_counter()
        response = self.llm.generate(build_messages(question, hits))
        generation_ms = (time.perf_counter() - generation_started) * 1000

        # Only cite blocks the model actually referenced; if it referenced none
        # (formatting slip), expose every supplied source so the user can audit.
        referenced = {
            int(number)
            for number in CITATION_RE.findall(response.text)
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
                score=round(hit.rerank_score if hit.rerank_score is not None else hit.fused_score, 6),
                dense_score=hit.dense_score,
                bm25_score=hit.bm25_score,
                rerank_score=hit.rerank_score,
                snippet=hit.text[:240],
            )
            for index, hit in chosen
        ]
        answer = Answer(
            question=question,
            answer=response.text,
            citations=citations,
            retrieved=len(hits),
            retrieved_sources=[hit.source for hit in hits],
            grounded=True,
            refused_reason=None,
            top_relevance=round(top_relevance, 6),
            model=response.model,
            mocked=response.mocked,
            cached=False,
            latency_ms=round((time.perf_counter() - started) * 1000, 3),
            retrieval_ms=round(retrieval_ms, 3),
            generation_ms=round(generation_ms, 3),
            usage=dict(response.usage),
        )
        if self.cache is not None and cache_key is not None:
            self.cache.set(cache_key, answer)
        return answer

    # ------------------------------------------------------------------- stats
    def stats(self) -> dict:
        data = {
            "documents": self.store.count_documents(),
            "chunks": self.store.count_chunks(),
            "revision": self.store.revision,
            "embedder": self.embedder.name,
            "llm": self.llm.name,
            "reranker": self.reranker.name,
            "top_k": self.top_k,
            "candidate_k": self.candidate_k,
            "min_relevance": self.min_relevance,
            "use_rerank": self.use_rerank,
        }
        if self.cache is not None:
            data["cache"] = self.cache.stats()
        return data


def build_pipeline(settings) -> ProductionRAG:
    """Wire ProductionRAG from Settings: offline mock components or real NVIDIA clients."""
    from .embeddings import NvidiaEmbedder
    from .llm import NvidiaChatLLM

    store = SQLiteStore(settings.db_path)
    if settings.mock:
        embedder: Embedder = HashingEmbedder()
        llm: LLM = MockLLM()
    else:
        settings.require_real_mode_settings()
        embedder = NvidiaEmbedder(
            api_key=settings.nvidia_api_key or "",
            base_url=settings.nvidia_base_url,
            model=settings.nvidia_embed_model or "",
        )
        llm = NvidiaChatLLM(
            api_key=settings.nvidia_api_key or "",
            base_url=settings.nvidia_base_url,
            model=settings.nvidia_model or "",
        )
    cache = AnswerCache(ttl_s=settings.cache_ttl_s, max_entries=settings.cache_max_entries)
    return ProductionRAG(
        store,
        embedder,
        llm,
        cache=cache,
        chunk_size=settings.chunk_size,
        overlap=settings.chunk_overlap,
        top_k=settings.top_k,
        candidate_k=settings.candidates,
        min_relevance=settings.min_relevance,
    )
