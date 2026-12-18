"""Transport abstraction: real NVIDIA HTTP client + deterministic mock (testable)."""
from __future__ import annotations

import json
from collections.abc import Iterator
from typing import Protocol

import httpx


class LLMAuthError(Exception):
    """401/403 — config problem; retry nahi karna."""


class LLMRateLimitError(Exception):
    """429 — transient; retry with backoff."""

    def __init__(self, message: str, retry_after: float | None = None):
        super().__init__(message)
        self.retry_after = retry_after


class LLMServerError(Exception):
    """5xx — transient."""


class ChatTransport(Protocol):
    def chat(self, payload: dict) -> dict: ...

    def stream(self, payload: dict) -> Iterator[str]: ...


class RealTransport:
    """OpenAI-compatible client for NVIDIA hosted NIM (integrate.api.nvidia.com/v1)."""

    def __init__(self, api_key: str, base_url: str, model: str, timeout_s: float = 60.0):
        self._model = model
        self._headers = {"Authorization": f"Bearer {api_key}"}
        self._client = httpx.Client(
            base_url=base_url.rstrip("/"), headers=self._headers,
            timeout=httpx.Timeout(timeout_s, connect=10.0),
        )

    def chat(self, payload: dict) -> dict:
        payload = {**payload, "model": self._model}
        resp = self._client.post("/chat/completions", json=payload)
        if resp.status_code in (401, 403):
            raise LLMAuthError(f"auth failed ({resp.status_code})")
        if resp.status_code == 429:
            retry_after = resp.headers.get("Retry-After")
            raise LLMRateLimitError(
                "rate limited (429)", float(retry_after) if retry_after else None
            )
        if resp.status_code >= 500:
            raise LLMServerError(f"upstream error ({resp.status_code})")
        resp.raise_for_status()
        return resp.json()

    def stream(self, payload: dict) -> Iterator[str]:
        """SSE stream: yields raw delta content pieces."""
        payload = {**payload, "model": self._model, "stream": True}
        with self._client.stream("POST", "/chat/completions", json=payload) as resp:
            if resp.status_code in (401, 403):
                raise LLMAuthError(f"auth failed ({resp.status_code})")
            if resp.status_code == 429:
                raise LLMRateLimitError("rate limited (429)")
            if resp.status_code >= 500:
                raise LLMServerError(f"upstream error ({resp.status_code})")
            resp.raise_for_status()
            buffer = ""
            for chunk in resp.iter_text():
                buffer += chunk
                while "\n" in buffer:
                    line, buffer = buffer.split("\n", 1)
                    line = line.strip()
                    if not line.startswith("data: "):
                        continue
                    data = line[len("data: "):]
                    if data == "[DONE]":
                        return
                    try:
                        event = json.loads(data)
                    except json.JSONDecodeError:
                        continue
                    delta = (
                        event.get("choices", [{}])[0]
                        .get("delta", {})
                        .get("content", "")
                    )
                    if delta:
                        yield delta


class MockTransport:
    """Deterministic fake provider — CI-safe, no network, no key."""

    def __init__(self, fail_first_n: int = 0):
        self._fail_first_n = fail_first_n
        self.calls = 0

    def chat(self, payload: dict) -> dict:
        self.calls += 1
        if self.calls <= self._fail_first_n:
            raise LLMRateLimitError("rate limited (429)", retry_after=0.01)
        text = payload["messages"][-1]["content"]
        return {
            "choices": [{
                "message": {"role": "assistant", "content": f"MOCK-ANSWER: {text}"},
                "finish_reason": "stop",
            }],
            "usage": {"prompt_tokens": 12, "completion_tokens": 9, "total_tokens": 21},
        }

    def stream(self, payload: dict) -> Iterator[str]:
        text = self.chat(payload)["choices"][0]["message"]["content"]
        for i in range(0, len(text), 5):
            yield text[i:i + 5]
