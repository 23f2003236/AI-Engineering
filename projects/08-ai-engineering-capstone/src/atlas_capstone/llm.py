"""LLM client layer: MockLLM (offline) and NvidiaChatLLM (OpenAI-compatible + retries)."""
from __future__ import annotations

import re
import time
from dataclasses import dataclass
from typing import Protocol

import httpx


@dataclass(frozen=True)
class LLMReply:
    text: str
    model: str
    mocked: bool
    usage: dict[str, int]


class ChatLLM(Protocol):
    name: str

    def generate(self, question: str, context_blocks: list[str]) -> LLMReply: ...


class MockLLM:
    """Extractive grounded mock LLM returning deterministic answers with [1] citations."""

    name = "mock-capstone-llm"

    def generate(self, question: str, context_blocks: list[str]) -> LLMReply:
        if not context_blocks:
            return LLMReply(
                text="I could not find supporting context.",
                model=self.name,
                mocked=True,
                usage={"prompt_tokens": 12, "completion_tokens": 8},
            )
        q_terms = {w.lower().strip("?.,") for w in question.split() if len(w) >= 3}
        best_line = context_blocks[0]
        best_idx = 1
        best_score = -1
        for idx, block in enumerate(context_blocks, start=1):
            for sentence in re.split(r"(?<=[.!?])\s+", block.strip()):
                score = sum(1 for t in q_terms if t in sentence.lower())
                if score > best_score and sentence.strip():
                    best_score = score
                    best_line = sentence.strip()
                    best_idx = idx
        return LLMReply(
            text=f"{best_line} [{best_idx}]",
            model=self.name,
            mocked=True,
            usage={"prompt_tokens": 45, "completion_tokens": 18},
        )


class NvidiaChatLLM:
    """OpenAI-compatible NVIDIA NIM chat client with bounded exponential backoff."""

    def __init__(self, *, api_key: str, base_url: str, model: str, timeout_s: float = 30.0) -> None:
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")
        self.name = model
        self.timeout_s = timeout_s

    def generate(self, question: str, context_blocks: list[str]) -> LLMReply:
        numbered = "\n".join(f"[{i}] {blk}" for i, blk in enumerate(context_blocks, start=1))
        payload = {
            "model": self.name,
            "temperature": 0.1,
            "messages": [
                {
                    "role": "system",
                    "content": "Answer strictly using the numbered context blocks and cite sources as [1], [2].",
                },
                {"role": "user", "content": f"Context:\n{numbered}\n\nQuestion: {question}"},
            ],
        }
        headers = {"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"}
        last_exc: Exception | None = None
        for attempt in range(3):
            try:
                with httpx.Client(timeout=self.timeout_s) as client:
                    resp = client.post(f"{self.base_url}/chat/completions", json=payload, headers=headers)
                    if resp.status_code in {429, 500, 502, 503, 504} and attempt < 2:
                        time.sleep(0.25 * (2**attempt))
                        continue
                    resp.raise_for_status()
                    data = resp.json()
                    content = data["choices"][0]["message"]["content"]
                    return LLMReply(
                        text=content,
                        model=self.name,
                        mocked=False,
                        usage=data.get("usage", {}),
                    )
            except httpx.HTTPError as exc:
                last_exc = exc
                if attempt < 2:
                    time.sleep(0.25 * (2**attempt))
        raise RuntimeError(f"NVIDIA API call failed after retries: {last_exc}")
