"""LLM layer: deterministic extractive mock + real OpenAI-compatible chat client."""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Protocol, Sequence

import httpx

from .errors import AuthError, ProviderTimeoutError, RateLimitError, UpstreamError
from .text import content_terms, estimate_tokens, split_sentences

SYSTEM_PROMPT = (
    "You are the Atlas Production RAG assistant. Answer ONLY from the numbered context "
    "blocks. Cite used blocks inline like [1], [2]. If the context is insufficient, say "
    "you could not find the answer in the provided context and do not invent facts."
)

_BLOCK_RE = re.compile(r"^\[(\d+)\][^\n]*\n", re.MULTILINE)


@dataclass
class LLMResponse:
    text: str
    model: str
    usage: dict = field(default_factory=dict)
    mocked: bool = False


class LLM(Protocol):
    name: str

    def generate(self, messages: Sequence[dict]) -> LLMResponse: ...


def build_messages(question: str, hits: Sequence) -> list[dict]:
    """Numbered context blocks ``[1]``..``[k]`` so the model can cite them."""
    blocks = [
        f"[{index}] source={hit.source!r} title={hit.title!r} chunk={hit.seq}\n{hit.text}"
        for index, hit in enumerate(hits, start=1)
    ]
    user_content = (
        "Context:\n"
        + "\n\n".join(blocks)
        + f"\n\nQuestion: {question}\nAnswer (cite blocks like [1]):"
    )
    return [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": user_content},
    ]


class MockLLM:
    """Grounded extractive answerer: picks the sentence with the highest stemmed overlap.

    NOT a language model: cannot paraphrase or reason. Exists so retrieval,
    citations, refusal gating and caching can be tested offline.
    """

    name = "mock-extractive"

    def __init__(self, max_sentences: int = 1):
        self.max_sentences = max(1, max_sentences)

    def _parse(self, user_content: str) -> tuple[str, list[tuple[int, str]]]:
        match = re.search(r"\nQuestion:\s*(.+?)\nAnswer", user_content, re.DOTALL)
        question = match.group(1).strip() if match else ""
        blocks: list[tuple[int, str]] = []
        markers = list(_BLOCK_RE.finditer(user_content))
        for position, marker in enumerate(markers):
            end = markers[position + 1].start() if position + 1 < len(markers) else len(user_content)
            body = user_content[marker.end() : end]
            cut = body.find("\nQuestion:")
            if cut != -1:
                body = body[:cut]
            blocks.append((int(marker.group(1)), body.strip()))
        return question, blocks

    def generate(self, messages: Sequence[dict]) -> LLMResponse:
        user_content = next((m["content"] for m in reversed(messages) if m["role"] == "user"), "")
        question, blocks = self._parse(user_content)
        prompt_tokens = sum(estimate_tokens(str(m.get("content", ""))) for m in messages)

        if not blocks:
            text = "I could not find this in the provided context."
            return self._response(text, prompt_tokens, mocked=True)

        q_terms = set(content_terms(question))
        candidates: list[tuple[int, int, str]] = []
        for number, body in blocks:
            for sentence in split_sentences(body):
                overlap = len(q_terms & set(content_terms(sentence)))
                if overlap:
                    candidates.append((overlap, number, sentence))

        if not candidates:
            first_number, first_body = blocks[0]
            sentence = (split_sentences(first_body) or [first_body])[0]
            text = f"{sentence} [{first_number}]"
        else:
            candidates.sort(key=lambda item: (-item[0], item[1]))
            chosen = candidates[: self.max_sentences]
            text = " ".join(f"{sentence} [{number}]" for _, number, sentence in chosen)
        return self._response(text, prompt_tokens, mocked=True)

    def _response(self, text: str, prompt_tokens: int, *, mocked: bool) -> LLMResponse:
        completion = estimate_tokens(text)
        return LLMResponse(
            text=text,
            model=self.name,
            usage={
                "prompt_tokens": prompt_tokens,
                "completion_tokens": completion,
                "total_tokens": prompt_tokens + completion,
            },
            mocked=mocked,
        )


class NvidiaChatLLM:
    """OpenAI-compatible ``/chat/completions`` client (NVIDIA hosted endpoint)."""

    def __init__(
        self,
        api_key: str,
        base_url: str,
        model: str,
        *,
        temperature: float = 0.2,
        max_tokens: int = 512,
        timeout_s: float = 60.0,
        transport: httpx.BaseTransport | None = None,
    ):
        self.name = f"nvidia:{model}"
        self._model = model
        self._temperature = temperature
        self._max_tokens = max_tokens
        self._client = httpx.Client(
            base_url=base_url.rstrip("/"),
            headers={"Authorization": f"Bearer {api_key}"},
            timeout=httpx.Timeout(timeout_s, connect=10.0),
            transport=transport,
        )

    def generate(self, messages: Sequence[dict]) -> LLMResponse:
        payload = {
            "model": self._model,
            "messages": list(messages),
            "temperature": self._temperature,
            "max_tokens": self._max_tokens,
        }
        try:
            response = self._client.post("/chat/completions", json=payload)
        except httpx.TimeoutException as exc:
            raise ProviderTimeoutError(f"chat request timed out: {exc}") from exc
        except httpx.HTTPError as exc:
            raise ProviderTimeoutError(f"chat request failed: {exc}") from exc

        if response.status_code in (401, 403):
            raise AuthError(f"chat auth failed ({response.status_code})")
        if response.status_code == 429:
            retry_after = response.headers.get("Retry-After")
            raise RateLimitError(
                "chat rate limit (429)",
                float(retry_after) if retry_after and retry_after.replace(".", "", 1).isdigit() else None,
            )
        if response.status_code >= 400:
            raise UpstreamError(
                f"chat request rejected ({response.status_code}): {response.text[:200]}",
                status_code=response.status_code,
            )
        try:
            body = response.json()
            text = body["choices"][0]["message"]["content"] or ""
            usage = body.get("usage", {}) or {}
            model = body.get("model", self._model)
        except (ValueError, KeyError, IndexError, TypeError) as exc:
            raise UpstreamError(f"unexpected chat response shape: {exc}") from exc
        return LLMResponse(text=text.strip(), model=model, usage=usage, mocked=False)
