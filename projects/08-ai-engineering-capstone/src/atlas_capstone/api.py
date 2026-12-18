"""FastAPI service for the AI Engineering Capstone."""
from __future__ import annotations

import time
import uuid
from typing import Annotated

from fastapi import Depends, FastAPI, Header, HTTPException, Request, Response
from pydantic import BaseModel, Field

from .config import Settings
from .eval import EvalCase, evaluate_assistant
from .llm import ChatLLM, MockLLM, NvidiaChatLLM
from .rag import TenantRAGStore
from .security import (
    ApiKeyAuthenticator,
    AuthContext,
    RateLimitExceededError,
    ServiceMetrics,
    SlidingWindowRateLimiter,
    UnauthorizedError,
)
from .workflow import build_capstone_graph


class IngestItem(BaseModel):
    source: str = Field(min_length=1, max_length=200)
    text: str = Field(min_length=1)


class IngestRequest(BaseModel):
    documents: list[IngestItem] = Field(min_length=1, max_length=100)


class AskRequest(BaseModel):
    question: str = Field(min_length=1, max_length=2000)
    use_cache: bool = True


class EvalCaseModel(BaseModel):
    question: str = Field(min_length=1)
    expected_source: str | None = None
    expected_term: str | None = None
    expect_refusal: bool = False


class EvalRequest(BaseModel):
    cases: list[EvalCaseModel] = Field(min_length=1, max_length=50)


def _get_auth_ctx(request: Request, x_api_key: str | None = Header(default=None)) -> AuthContext:
    auth: ApiKeyAuthenticator = request.app.state.auth
    limiter: SlidingWindowRateLimiter = request.app.state.limiter
    try:
        ctx = auth.authenticate(x_api_key)
    except UnauthorizedError as exc:
        raise HTTPException(status_code=401, detail=str(exc)) from exc
    try:
        limiter.check(ctx.tenant_id)
    except RateLimitExceededError as exc:
        raise HTTPException(status_code=429, detail=str(exc)) from exc
    return ctx


AuthDep = Annotated[AuthContext, Depends(_get_auth_ctx)]


def create_app(
    settings: Settings | None = None,
    *,
    llm: ChatLLM | None = None,
    limiter: SlidingWindowRateLimiter | None = None,
) -> FastAPI:
    cfg = settings or Settings.from_env()
    if llm is None:
        if cfg.mock:
            resolved_llm: ChatLLM = MockLLM()
        else:
            cfg.require_real_mode()
            resolved_llm = NvidiaChatLLM(
                api_key=cfg.nvidia_api_key or "",
                base_url=cfg.nvidia_base_url,
                model=cfg.nvidia_model or "",
            )
    else:
        resolved_llm = llm

    store = TenantRAGStore(cfg.db_path)
    metrics = ServiceMetrics()
    graph = build_capstone_graph(store, resolved_llm, metrics, min_relevance=cfg.min_relevance)

    app = FastAPI(title="Atlas AI Engineering Capstone", version="0.1.0")
    app.state.settings = cfg
    app.state.store = store
    app.state.metrics = metrics
    app.state.graph = graph
    app.state.auth = ApiKeyAuthenticator(cfg.api_keys)
    app.state.limiter = limiter or SlidingWindowRateLimiter(max_requests=cfg.rate_limit_per_min)

    @app.middleware("http")
    async def request_id_middleware(request: Request, call_next):
        req_id = request.headers.get("X-Request-ID") or uuid.uuid4().hex[:12]
        started = time.perf_counter()
        response: Response = await call_next(request)
        elapsed_ms = (time.perf_counter() - started) * 1000
        metrics.requests_total += 1
        metrics.record_latency(elapsed_ms)
        response.headers["X-Request-ID"] = req_id
        return response

    def run_ask(tenant_id: str, question: str, use_cache: bool = True) -> dict:
        if use_cache:
            cached = store.cache_get(tenant_id, question)
            if cached is not None:
                metrics.cache_hits += 1
                cached["cached"] = True
                return cached
        state = graph.invoke({"tenant_id": tenant_id, "question": question})
        result = {
            "tenant_id": tenant_id,
            "question": question,
            "answer": state["answer"],
            "citations": state.get("citations", []),
            "grounded": state["grounded"],
            "refused_reason": state.get("refused_reason"),
            "top_relevance": state.get("top_relevance", 0.0),
            "steps": state.get("steps", []),
            "model": state.get("model", resolved_llm.name),
            "mocked": state.get("mocked", True),
            "cached": False,
        }
        store.cache_set(tenant_id, question, result)
        return result

    app.state.run_ask = run_ask

    @app.get("/healthz")
    def healthz() -> dict:
        return {"status": "ok", "chunks": store.count_chunks(), "llm": resolved_llm.name}

    @app.get("/v1/metrics")
    def get_metrics(ctx: AuthDep) -> dict:
        snap = metrics.snapshot()
        snap["tenant_chunks"] = store.count_chunks(ctx.tenant_id)
        return snap

    @app.post("/v1/ingest")
    def ingest(payload: IngestRequest, ctx: AuthDep) -> dict:
        total_chunks = 0
        for doc in payload.documents:
            total_chunks += store.ingest(ctx.tenant_id, doc.source, doc.text)
        return {"tenant_id": ctx.tenant_id, "documents": len(payload.documents), "chunks": total_chunks}

    @app.post("/v1/ask")
    def ask(payload: AskRequest, ctx: AuthDep) -> dict:
        return run_ask(ctx.tenant_id, payload.question, use_cache=payload.use_cache)

    @app.post("/v1/eval")
    def eval_endpoint(payload: EvalRequest, ctx: AuthDep) -> dict:
        cases = [EvalCase(**c.model_dump()) for c in payload.cases]
        return evaluate_assistant(run_ask, cases, tenant_id=ctx.tenant_id)

    return app
