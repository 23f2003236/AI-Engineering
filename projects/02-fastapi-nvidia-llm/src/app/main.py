"""FastAPI gateway: /health, /v1/chat, /v1/chat/stream — mock or real transport."""
from __future__ import annotations

import json
from collections import defaultdict
from contextlib import asynccontextmanager
from time import monotonic

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from app.config import GatewayConfig
from app.resilience import chat_with_retry
from app.transport import (
    LLMAuthError,
    LLMRateLimitError,
    LLMServerError,
    MockTransport,
    RealTransport,
)

_RATE_LIMIT = 20          # requests per window (demo-grade in-process limiter)
_WINDOW_S = 60.0
_hits: dict[str, list[float]] = defaultdict(list)


class ChatIn(BaseModel):
    message: str = Field(min_length=1, max_length=8000)
    temperature: float = Field(default=0.2, ge=0, le=2)
    max_tokens: int = Field(default=512, ge=1, le=4096)


class ChatOut(BaseModel):
    reply: str
    model: str
    finish_reason: str
    prompt_tokens: int
    completion_tokens: int


def create_app(config: GatewayConfig | None = None) -> FastAPI:
    config = config or GatewayConfig.from_env()
    transport = MockTransport() if config.mock else RealTransport(
        api_key=config.api_key, base_url=config.base_url,
        model=config.model, timeout_s=config.timeout_s,
    )

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        yield
        if hasattr(transport, "_client"):     # real transport cleanup
            transport._client.close()

    app = FastAPI(title="NVIDIA LLM Gateway (Atlas Project 02)", version="0.1.0",
                  lifespan=lifespan)

    def _check_rate(key: str) -> None:
        now = monotonic()
        window = [t for t in _hits[key] if now - t < _WINDOW_S]
        if len(window) >= _RATE_LIMIT:
            raise HTTPException(429, "rate limit exceeded — thodi der baad try karo")
        window.append(now)
        _hits[key] = window

    @app.get("/health")
    async def health() -> dict:
        return {"status": "ok", "mock": config.mock, "model": config.model}

    @app.post("/v1/chat", response_model=ChatOut)
    async def chat(req: ChatIn, request: Request) -> ChatOut:
        _check_rate(req.message[:32])
        payload = {"messages": [{"role": "user", "content": req.message}],
                   "temperature": req.temperature, "max_tokens": req.max_tokens}
        try:
            result = chat_with_retry(
                lambda: transport.chat(payload), max_attempts=config.max_retries
            )
        except LLMAuthError as exc:
            # client ko raw provider error nahi — sanitised upstream failure
            raise HTTPException(502, f"upstream auth problem: {exc}") from exc
        except LLMRateLimitError as exc:
            raise HTTPException(
                429, f"provider rate limited — retry after {exc.retry_after or 30}s"
            ) from exc
        except (LLMServerError, TimeoutError) as exc:
            raise HTTPException(502, "upstream unavailable") from exc
        choice = result["choices"][0]
        usage = result.get("usage", {})
        return ChatOut(
            reply=choice["message"]["content"], model=config.model,
            finish_reason=choice.get("finish_reason", "stop"),
            prompt_tokens=usage.get("prompt_tokens", 0),
            completion_tokens=usage.get("completion_tokens", 0),
        )

    @app.post("/v1/chat/stream")
    async def chat_stream(req: ChatIn, request: Request):
        _check_rate(req.message[:32])
        payload = {"messages": [{"role": "user", "content": req.message}],
                   "temperature": req.temperature, "max_tokens": req.max_tokens}

        async def event_gen():
            try:
                for piece in transport.stream(payload):
                    if piece:
                        yield f"data: {json.dumps({'delta': piece})}\n\n"
                yield f"data: {json.dumps({'done': True})}\n\n"
            except LLMRateLimitError:
                yield f"data: {json.dumps({'error': 'rate limited — try again shortly'})}\n\n"
            except LLMAuthError:
                yield f"data: {json.dumps({'error': 'upstream auth problem'})}\n\n"
            except Exception:
                yield f"data: {json.dumps({'error': 'internal error'})}\n\n"

        return StreamingResponse(
            event_gen(), media_type="text/event-stream",
            headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
        )

    return app


def _default_app() -> FastAPI | None:
    """`uvicorn app.main:app` ke liye default instance — env galat ho to None
    (config error message stderr me dikhta hai, import-time crash nahi hota).
    Tests `create_app()` ko directly env-set karke call karte hain."""
    try:
        return create_app()
    except RuntimeError as exc:
        import sys

        print(f"[gateway] config error: {exc}", file=sys.stderr)
        return None


app = _default_app()
