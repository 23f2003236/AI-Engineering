"""FastAPI surface for Production RAG.

Endpoints
---------
GET    /healthz
POST   /v1/ingest                 {documents: [{source,text,title?,metadata?}], prune?: bool}
POST   /v1/documents/upload       multipart file (+ optional title)
GET    /v1/documents              list documents
DELETE /v1/documents/{doc_id}
POST   /v1/search                 {query, k?, mode?, rerank?, mmr?, metadata_filter?}
POST   /v1/ask                    {question, top_k?, use_cache?}
POST   /v1/eval                   {k?} -> golden-set metrics (bypasses cache)
GET    /v1/stats
"""
from __future__ import annotations

import os
import time
from pathlib import Path
from typing import Annotated, Literal

from fastapi import Depends, FastAPI, File, HTTPException, Request, UploadFile
from pydantic import BaseModel, Field

from .config import Settings
from .eval import load_golden_set, run_evaluation
from .ingest import UnsupportedFileType
from .pipeline import ProductionRAG, build_pipeline

MAX_UPLOAD_BYTES = 5 * 1024 * 1024


def get_pipeline(request: Request) -> ProductionRAG:
    return request.app.state.pipeline


Pipe = Annotated[ProductionRAG, Depends(get_pipeline)]


# --------------------------------------------------------------------- schemas
class IngestDoc(BaseModel):
    source: str = Field(min_length=1, max_length=300)
    text: str = Field(min_length=1)
    title: str | None = Field(default=None, max_length=200)
    metadata: dict = Field(default_factory=dict)


class IngestRequest(BaseModel):
    documents: list[IngestDoc] = Field(min_length=1, max_length=200)
    prune: bool = False


class IngestOutcomeModel(BaseModel):
    doc_id: str
    source: str
    title: str
    status: str
    chunks: int
    version: int


class IngestResponse(BaseModel):
    results: list[IngestOutcomeModel]
    counts: dict
    deleted: list[str] = Field(default_factory=list)


class DocumentInfo(BaseModel):
    doc_id: str
    source: str
    title: str
    version: int
    chunks: int
    updated_at: str


class SearchRequest(BaseModel):
    query: str = Field(min_length=1, max_length=2000)
    k: int = Field(default=6, ge=1, le=50)
    mode: Literal["hybrid", "bm25", "dense"] = "hybrid"
    rerank: bool | None = None
    mmr: bool = False
    metadata_filter: dict | None = None


class HitModel(BaseModel):
    chunk_id: str
    doc_id: str
    seq: int
    text: str
    title: str
    source: str
    dense_score: float | None
    bm25_score: float | None
    fused_score: float
    rerank_score: float | None
    metadata: dict


class SearchResponse(BaseModel):
    query: str
    mode: str
    rerank: bool
    mmr: bool
    latency_ms: float
    results: list[HitModel]


class AskRequest(BaseModel):
    question: str = Field(min_length=1, max_length=2000)
    top_k: int | None = Field(default=None, ge=1, le=20)
    use_cache: bool = True


class CitationModel(BaseModel):
    index: int
    chunk_id: str
    doc_id: str
    title: str
    source: str
    seq: int
    score: float
    dense_score: float | None
    bm25_score: float | None
    rerank_score: float | None
    snippet: str


class AnswerResponse(BaseModel):
    question: str
    answer: str
    citations: list[CitationModel]
    retrieved: int
    retrieved_sources: list[str]
    grounded: bool
    refused_reason: str | None
    top_relevance: float
    model: str
    mocked: bool
    cached: bool
    latency_ms: float
    retrieval_ms: float
    generation_ms: float
    usage: dict


class EvalRequest(BaseModel):
    k: int | None = Field(default=None, ge=1, le=20)


# ------------------------------------------------------------------------- app
def create_app(
    pipeline: ProductionRAG | None = None,
    *,
    settings: Settings | None = None,
    golden_items: list | None = None,
) -> FastAPI:
    app = FastAPI(
        title="Atlas Production RAG",
        version="0.1.0",
        description="Hybrid retrieval (BM25 + dense + RRF), reranking, caching and offline evaluation.",
    )
    resolved_settings = settings or Settings.from_env()
    app.state.pipeline = pipeline or build_pipeline(resolved_settings)
    app.state.golden_items = golden_items
    app.state.golden_path = resolved_settings.golden_path

    @app.get("/healthz")
    def healthz(pipe: Pipe) -> dict:
        stats = pipe.stats()
        return {"status": "ok", "documents": stats["documents"], "chunks": stats["chunks"],
                "embedder": stats["embedder"], "llm": stats["llm"]}

    @app.post("/v1/ingest", response_model=IngestResponse)
    def ingest(payload: IngestRequest, pipe: Pipe) -> IngestResponse:
        try:
            if payload.prune:
                report = pipe.sync([doc.model_dump() for doc in payload.documents])
                return IngestResponse(
                    results=[],
                    counts=report.to_dict()["counts"],
                    deleted=report.deleted,
                )
            results = []
            for doc in payload.documents:
                outcome = pipe.ingest_text(doc.source, doc.text, title=doc.title, metadata=doc.metadata)
                results.append(IngestOutcomeModel(**vars(outcome)))
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        counts = {"created": 0, "updated": 0, "unchanged": 0}
        for item in results:
            counts[item.status] = counts.get(item.status, 0) + 1
        return IngestResponse(results=results, counts=counts)

    @app.post("/v1/documents/upload", response_model=IngestOutcomeModel)
    async def upload(pipe: Pipe, file: UploadFile = File(...), title: str | None = None):
        filename = os.path.basename(file.filename or "upload.txt")
        raw = await file.read(MAX_UPLOAD_BYTES + 1)
        if len(raw) > MAX_UPLOAD_BYTES:
            raise HTTPException(status_code=413, detail=f"File exceeds {MAX_UPLOAD_BYTES} bytes")
        if not raw:
            raise HTTPException(status_code=422, detail="Empty file")
        try:
            outcome = pipe.ingest_bytes(filename, raw, title=title)
        except UnsupportedFileType as exc:
            raise HTTPException(status_code=415, detail=str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        return IngestOutcomeModel(**vars(outcome))

    @app.get("/v1/documents", response_model=list[DocumentInfo])
    def list_documents(pipe: Pipe) -> list[DocumentInfo]:
        return [
            DocumentInfo(
                doc_id=doc.doc_id, source=doc.source, title=doc.title, version=doc.version,
                chunks=doc.chunk_count, updated_at=doc.updated_at,
            )
            for doc in pipe.list_documents()
        ]

    @app.delete("/v1/documents/{doc_id}", status_code=204)
    def delete_document(doc_id: str, pipe: Pipe):
        if not pipe.delete_document(doc_id):
            raise HTTPException(status_code=404, detail="Document not found")
        return None

    @app.post("/v1/search", response_model=SearchResponse)
    def search(payload: SearchRequest, pipe: Pipe) -> SearchResponse:
        started = time.perf_counter()
        try:
            hits = pipe.search(
                payload.query, k=payload.k, mode=payload.mode, rerank=payload.rerank,
                mmr=payload.mmr, metadata_filter=payload.metadata_filter,
            )
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        rerank_used = pipe.use_rerank if payload.rerank is None else payload.rerank
        return SearchResponse(
            query=payload.query, mode=payload.mode, rerank=rerank_used, mmr=payload.mmr,
            latency_ms=round((time.perf_counter() - started) * 1000, 3),
            results=[HitModel(**hit.to_dict()) for hit in hits],
        )

    @app.post("/v1/ask", response_model=AnswerResponse)
    def ask(payload: AskRequest, pipe: Pipe) -> AnswerResponse:
        try:
            answer = pipe.ask(payload.question, top_k=payload.top_k, use_cache=payload.use_cache)
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        return AnswerResponse(**answer.to_dict())

    @app.post("/v1/eval")
    def evaluate(payload: EvalRequest, request: Request, pipe: Pipe) -> dict:
        items = request.app.state.golden_items
        if items is None:
            path = Path(request.app.state.golden_path)
            if not path.is_file():
                raise HTTPException(status_code=404, detail=f"Golden set not found: {path}")
            items = load_golden_set(path)
        report = run_evaluation(pipe, items, k=payload.k)
        return report.to_dict()

    @app.get("/v1/stats")
    def stats(pipe: Pipe) -> dict:
        return pipe.stats()

    return app
