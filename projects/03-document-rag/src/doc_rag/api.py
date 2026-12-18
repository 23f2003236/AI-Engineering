"""FastAPI app for the Document RAG Assistant.

Run in mock mode (no key needed):
    uvicorn doc_rag.api:create_app --factory --reload

Endpoints
---------
GET    /healthz                      service + component info
POST   /v1/documents                 ingest JSON text {source, text, title?, metadata?}
POST   /v1/documents/upload          ingest an uploaded file (multipart)
GET    /v1/documents                 list documents for the tenant
DELETE /v1/documents/{doc_id}        delete a document (tenant-scoped)
POST   /v1/ask                       ask a question -> grounded answer + citations

Tenancy: send ``X-Tenant-Id: <tenant>`` (default ``public``). Documents are
tagged with the tenant; retrieval filters on it, so tenants cannot see each
other's chunks. This is a demo-grade isolation mechanism, not a substitute for
row-level security in a real multi-tenant database.
"""
from __future__ import annotations

import os
import re
from typing import Annotated

from fastapi import Depends, FastAPI, File, Header, HTTPException, Request, UploadFile, status
from pydantic import BaseModel, Field

from .config import Settings
from .embeddings import HashingEmbedder, NvidiaEmbedder
from .ingest import MAX_UPLOAD_BYTES, UnsupportedFileType
from .llm import MockLLM, NvidiaChatLLM
from .pipeline import RAGPipeline
from .store import SQLiteVectorStore

TENANT_RE = re.compile(r"^[a-z0-9][a-z0-9_-]{0,39}$")


def build_pipeline(settings: Settings) -> RAGPipeline:
    """Wire the pipeline from settings: mock mode or real NVIDIA mode."""
    store = SQLiteVectorStore(settings.db_path)
    if settings.mock:
        embedder = HashingEmbedder()
        llm = MockLLM()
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
    return RAGPipeline(
        store,
        embedder,
        llm,
        chunk_size=settings.chunk_size,
        overlap=settings.chunk_overlap,
        top_k=settings.top_k,
    )


def tenant_header(x_tenant_id: Annotated[str | None, Header(alias="X-Tenant-Id")] = None) -> str:
    tenant = (x_tenant_id or "public").strip().lower()
    if not TENANT_RE.match(tenant):
        raise HTTPException(
            status_code=400,
            detail="X-Tenant-Id must match ^[a-z0-9][a-z0-9_-]{0,39}$",
        )
    return tenant


Tenant = Annotated[str, Depends(tenant_header)]


def get_pipeline(request: Request) -> RAGPipeline:
    """Fetch the pipeline from app state (set by ``create_app``)."""
    return request.app.state.pipeline


Pipe = Annotated[RAGPipeline, Depends(get_pipeline)]


# --------------------------------------------------------------------- models
class IngestRequest(BaseModel):
    source: str = Field(min_length=1, max_length=300)
    text: str = Field(min_length=1)
    title: str | None = Field(default=None, max_length=200)
    metadata: dict = Field(default_factory=dict)


class IngestResponse(BaseModel):
    doc_id: str
    source: str
    title: str
    status: str
    chunks: int
    version: int


class DocumentInfo(BaseModel):
    doc_id: str
    source: str
    title: str
    version: int
    chunks: int
    updated_at: str


class AskRequest(BaseModel):
    question: str = Field(min_length=1, max_length=2000)
    top_k: int | None = Field(default=None, ge=1, le=20)


class CitationModel(BaseModel):
    index: int
    chunk_id: str
    doc_id: str
    title: str
    source: str
    seq: int
    score: float
    snippet: str


class AnswerResponse(BaseModel):
    question: str
    answer: str
    citations: list[CitationModel]
    model: str
    mocked: bool
    retrieved: int
    grounded: bool
    latency_ms: float
    usage: dict


class HealthResponse(BaseModel):
    status: str
    documents: int
    chunks: int
    embedder: str
    llm: str


# ------------------------------------------------------------------------ app
def create_app(pipeline: RAGPipeline | None = None, settings: Settings | None = None) -> FastAPI:
    """Application factory. Tests inject their own pipeline (tmp DB, mock LLM)."""
    app = FastAPI(
        title="Atlas Document RAG Assistant",
        version="0.1.0",
        description="Ingest documents, retrieve grounded context, answer with citations.",
    )
    app.state.pipeline = pipeline or build_pipeline(settings or Settings.from_env())

    @app.get("/healthz", response_model=HealthResponse)
    def healthz(pipe: Pipe) -> HealthResponse:
        stats = pipe.stats()
        return HealthResponse(status="ok", **stats)

    @app.post("/v1/documents", response_model=IngestResponse)
    def ingest_document(
        payload: IngestRequest, pipe: Pipe, tenant: Tenant
    ) -> IngestResponse:
        try:
            result = pipe.ingest_text(
                payload.source,
                payload.text,
                title=payload.title,
                metadata=payload.metadata,
                tenant_id=tenant,
            )
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        return IngestResponse(
            doc_id=result.doc_id,
            source=result.source,
            title=result.title,
            status=result.status,
            chunks=result.chunks,
            version=result.version,
        )

    @app.post("/v1/documents/upload", response_model=IngestResponse)
    async def upload_document(
        pipe: Pipe,
        tenant: Tenant,
        file: Annotated[UploadFile, File()],
        title: str | None = None,
    ) -> IngestResponse:
        filename = os.path.basename(file.filename or "upload.txt")
        raw = await file.read(MAX_UPLOAD_BYTES + 1)
        if len(raw) > MAX_UPLOAD_BYTES:
            raise HTTPException(
                status_code=413,
                detail=f"File exceeds {MAX_UPLOAD_BYTES} bytes",
            )
        if not raw:
            raise HTTPException(status_code=422, detail="Empty file")
        try:
            result = pipe.ingest_bytes(filename, raw, tenant_id=tenant, title=title)
        except UnsupportedFileType as exc:
            raise HTTPException(status_code=415, detail=str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        return IngestResponse(
            doc_id=result.doc_id,
            source=result.source,
            title=result.title,
            status=result.status,
            chunks=result.chunks,
            version=result.version,
        )

    @app.get("/v1/documents", response_model=list[DocumentInfo])
    def list_documents(pipe: Pipe, tenant: Tenant) -> list[DocumentInfo]:
        return [
            DocumentInfo(
                doc_id=doc.doc_id,
                source=doc.source,
                title=doc.title,
                version=doc.version,
                chunks=doc.chunk_count,
                updated_at=doc.updated_at,
            )
            for doc in pipe.list_documents(tenant_id=tenant)
        ]

    @app.delete("/v1/documents/{doc_id}", status_code=status.HTTP_204_NO_CONTENT)
    def delete_document(doc_id: str, pipe: Pipe, tenant: Tenant):
        doc = pipe.store.get_document(doc_id)
        if doc is None or doc.metadata.get("tenant_id") != tenant:
            raise HTTPException(status_code=404, detail="Document not found")
        pipe.delete_document(doc_id)
        return None

    @app.post("/v1/ask", response_model=AnswerResponse)
    def ask(payload: AskRequest, pipe: Pipe, tenant: Tenant) -> AnswerResponse:
        try:
            answer = pipe.ask(payload.question, top_k=payload.top_k, tenant_id=tenant)
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        return AnswerResponse(
            question=answer.question,
            answer=answer.answer,
            citations=[CitationModel(**vars(citation)) for citation in answer.citations],
            model=answer.model,
            mocked=answer.mocked,
            retrieved=answer.retrieved,
            grounded=answer.grounded,
            latency_ms=answer.latency_ms,
            usage=answer.usage,
        )

    return app
