"""LLM layer: a deterministic extractive mock + an OpenAI-compatible NVIDIA client.

Why a mock LLM that actually reads the context? Because RAG has two halves —
retrieval and generation. With a grounded extractive mock you can test the
whole pipeline (citations, tenant filters, refusals) offline; only the final
wording changes when you plug in a real model.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Protocol, Sequence

import httpx

from .chunking import estimate_tokens
from .errors import AuthError, ProviderTimeoutError, RateLimitError, UpstreamError

SYSTEM_PROMPT = (
    "You are the AI Engineering Atlas RAG assistant. Answer the question using ONLY the "
    "numbered context blocks provided. Cite the blocks you used inline like [1], [2]. "
    "If the context does not contain the answer, say you could not find it in the provided "
    "context and do not invent facts. Keep the answer concise and in the user's language."
)

_STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "by", "can", "do", "does", "for", "from",
    "how", "i", "in", "is", "it", "its", "me", "my", "of", "on", "or", "our", "the", "their",
    "this", "to", "was", "we", "what", "when", "where", "which", "who", "why", "will", "with",
    "you", "your",
}
_WORD_RE = re.compile(r"[a-z0-9]+")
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
    """Build the chat messages. Context blocks are numbered [1], [2], ..."""
    blocks = []
    for index, hit in enumerate(hits, start=1):
        blocks.append(f"[{index}] source={hit.source!r} title={hit.title!r} chunk={hit.seq}\n{hit.text}")
    user_content = (
        "Context:\n"
        + "\n\n".join(blocks)
        + f"\n\nQuestion: {question}\nAnswer (cite blocks like [1]):"
    )
    return [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": user_content},
    ]


_SUFFIXES = ("ements", "ement", "ations", "ation", "ings", "ing", "ies", "ers", "er", "ed", "es", "s")


def _stem(word: str) -> str:
    """Tiny suffix stripper so 'meals'/'reimbursed' match 'meal'/'reimbursement'."""
    for suffix in _SUFFIXES:
        if word.endswith(suffix) and len(word) - len(suffix) >= 3:
            word = word[: -len(suffix)]
            break
    if word.endswith("e") and len(word) > 4:
        word = word[:-1]
    return word


def _content_words(text: str) -> set[str]:
    return {
        _stem(w)
        for w in _WORD_RE.findall(text.lower())
        if w not in _STOPWORDS and len(w) > 1
    }


def _split_sentences(text: str) -> list[str]:
    parts = re.split(r"(?<=[.!?])\s+|\n+", text)
    return [part.strip() for part in parts if part.strip()]


class MockLLM:
    """Grounded extractive answerer — deterministic, offline, zero cost.

    It splits the context blocks, scores each sentence by lexical overlap with
    the question, and returns the best sentence from the best block together
    with its ``[n]`` citation. It is NOT a language model: it cannot paraphrase
    or reason. It exists so the pipeline is testable without an API key.
    """

    name = "mock-extractive"

    def __init__(self, max_sentences: int = 1):
        self.max_sentences = max(1, max_sentences)

    def _parse(self, user_content: str) -> tuple[str, list[tuple[int, str]]]:
        question = ""
        match = re.search(r"\nQuestion:\s*(.+?)\nAnswer", user_content, re.DOTALL)
        if match:
            question = match.group(1).strip()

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
            return LLMResponse(
                text=text,
                model=self.name,
                usage={"prompt_tokens": prompt_tokens, "completion_tokens": estimate_tokens(text),
                       "total_tokens": prompt_tokens + estimate_tokens(text)},
                mocked=True,
            )

        q_words = _content_words(question)
        candidates: list[tuple[float, int, str]] = []
        for number, body in blocks:
            for sentence in _split_sentences(body):
                overlap = len(q_words & _content_words(sentence))
                if overlap:
                    candidates.append((overlap, number, sentence))

        if not candidates:
            # No lexical overlap: still show the top retrieved snippet, with citation.
            first_number, first_body = blocks[0]
            sentence = (_split_sentences(first_body) or [first_body])[0]
            text = f"{sentence} [{first_number}]"
        else:
            candidates.sort(key=lambda item: (-item[0], item[1]))
            chosen = candidates[: self.max_sentences]
            text = " ".join(f"{sentence} [{number}]" for _, number, sentence in chosen)

        completion_tokens = estimate_tokens(text)
        return LLMResponse(
            text=text,
            model=self.name,
            usage={
                "prompt_tokens": prompt_tokens,
                "completion_tokens": completion_tokens,
                "total_tokens": prompt_tokens + completion_tokens,
            },
            mocked=True,
        )


class NvidiaChatLLM:
    """OpenAI-compatible chat completions client for NVIDIA hosted models."""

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
                float(retry_after) if retry_after and retry_after.isdigit() else None,
            )
        if response.status_code >= 500:
            raise UpstreamError(
                f"chat upstream error ({response.status_code})", status_code=response.status_code
            )
        if response.status_code >= 400:
            raise UpstreamError(
                f"chat request rejected ({response.status_code}): {response.text[:200]}",
                status_code=response.status_code,
            )

        try:
            payload_json = response.json()
            text = payload_json["choices"][0]["message"]["content"] or ""
            usage = payload_json.get("usage", {}) or {}
        except (ValueError, KeyError, IndexError, TypeError) as exc:
            raise UpstreamError(f"unexpected chat response shape: {exc}") from exc

        return LLMResponse(text=text.strip(), model=payload_json.get("model", self._model),
                           usage=usage, mocked=False)
