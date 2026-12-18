from __future__ import annotations

import json

import httpx
import pytest

from doc_rag.llm import MockLLM, NvidiaChatLLM, build_messages
from doc_rag.store import SearchHit

HITS = [
    SearchHit(chunk_id="c1", doc_id="d1", title="HR Policy", source="hr.md", seq=0,
              text="Annual leave: Employees get 24 days of annual leave per year.", score=0.8),
    SearchHit(chunk_id="c2", doc_id="d1", title="HR Policy", source="hr.md", seq=1,
              text="Sick leave: Employees get 12 days of sick leave per year.", score=0.7),
]


def test_build_messages_numbers_context_blocks():
    messages = build_messages("How many sick leave days?", HITS)
    assert messages[0]["role"] == "system"
    user = messages[1]["content"]
    assert "[1] source='hr.md'" in user
    assert "[2] source='hr.md'" in user
    assert "Question: How many sick leave days?" in user


def test_mock_llm_picks_best_matching_sentence_with_citation():
    messages = build_messages("How many days of sick leave do employees get?", HITS)
    response = MockLLM().generate(messages)
    assert response.mocked is True
    assert "12 days of sick leave" in response.text
    assert "[2]" in response.text
    assert response.usage["total_tokens"] >= response.usage["completion_tokens"] > 0


def test_mock_llm_without_lexical_overlap_still_cites_first_block():
    messages = build_messages("zzzz qqqq", HITS)
    response = MockLLM().generate(messages)
    assert "[1]" in response.text
    assert "Annual leave" in response.text


def test_mock_llm_with_no_context_blocks_refuses():
    response = MockLLM().generate([{"role": "user", "content": "Question: hi?\nAnswer:"}])
    assert "could not find" in response.text.lower()
    assert response.mocked is True


def _chat_transport(status: int = 200, headers: dict | None = None, body: dict | None = None):
    def handler(request: httpx.Request) -> httpx.Response:
        if status != 200:
            return httpx.Response(status, headers=headers or {}, json={"error": "fail"})
        return httpx.Response(200, json=body or {
            "model": "demo-model",
            "choices": [{"message": {"role": "assistant", "content": "  24 days [1]  "}}],
            "usage": {"prompt_tokens": 50, "completion_tokens": 5, "total_tokens": 55},
        })

    return httpx.MockTransport(handler)


def test_nvidia_chat_llm_parses_successful_response():
    llm = NvidiaChatLLM("k", "https://example.test/v1", "demo-model", transport=_chat_transport())
    response = llm.generate([{"role": "user", "content": "hi"}])
    assert response.text == "24 days [1]"
    assert response.model == "demo-model"
    assert response.mocked is False
    assert response.usage["total_tokens"] == 55


def test_nvidia_chat_llm_maps_errors():
    from doc_rag.errors import AuthError, ProviderTimeoutError, RateLimitError, UpstreamError

    llm = NvidiaChatLLM("k", "https://example.test/v1", "m", transport=_chat_transport(401))
    with pytest.raises(AuthError):
        llm.generate([{"role": "user", "content": "hi"}])

    llm = NvidiaChatLLM("k", "https://example.test/v1", "m",
                        transport=_chat_transport(429, headers={"Retry-After": "3"}))
    with pytest.raises(RateLimitError) as excinfo:
        llm.generate([{"role": "user", "content": "hi"}])
    assert excinfo.value.retry_after == 3.0

    llm = NvidiaChatLLM("k", "https://example.test/v1", "m", transport=_chat_transport(502))
    with pytest.raises(UpstreamError):
        llm.generate([{"role": "user", "content": "hi"}])

    llm = NvidiaChatLLM("k", "https://example.test/v1", "m", transport=_chat_transport(200, body={"weird": True}))
    with pytest.raises(UpstreamError):
        llm.generate([{"role": "user", "content": "hi"}])

    def raising(request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("slow upstream", request=request)

    llm = NvidiaChatLLM("k", "https://example.test/v1", "m", transport=httpx.MockTransport(raising))
    with pytest.raises(ProviderTimeoutError):
        llm.generate([{"role": "user", "content": "hi"}])
