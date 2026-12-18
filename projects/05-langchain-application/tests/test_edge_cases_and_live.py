import os

import pytest
from langchain_core.messages import HumanMessage
from langchain_core.prompt_values import StringPromptValue
from pydantic import BaseModel, ValidationError

from atlas_langchain.agent import run_support_query, stream_support_query
from atlas_langchain.callbacks import AtlasTraceCallback
from atlas_langchain.chains import triage_ticket
from atlas_langchain.cli import main as cli_main
from atlas_langchain.config import Settings, build_chat_model
from atlas_langchain.mock_model import DeterministicAtlasChatModel, _extract_text
from atlas_langchain.tools import create_support_ticket, search_policy


def test_tool_literal_validation_rejects_bad_enums():
    with pytest.raises(ValidationError):
        search_policy.invoke({"topic": "discounts"})
    with pytest.raises(ValidationError):
        create_support_ticket.invoke({"order_id": "ORD-101", "reason": "broken", "priority": "critical"})


def test_agent_rejects_empty_queries():
    model = DeterministicAtlasChatModel()
    with pytest.raises(ValueError, match="empty"):
        run_support_query("   ", model=model)
    with pytest.raises(ValueError, match="empty"):
        list(stream_support_query("", model=model))


def test_mock_model_direct_reply_and_extract_text_variants():
    model = DeterministicAtlasChatModel()
    res = run_support_query("Tell me a greeting", model=model)
    assert "Direct response" in res.answer
    assert res.trace["tool_calls"] == 0
    assert res.trace["llm_calls"] == 1

    assert _extract_text("plain") == "plain"
    assert _extract_text({"text": "from-dict"}) == "from-dict"
    assert _extract_text({"messages": [HumanMessage(content="msg")]}) == "msg"
    assert _extract_text(StringPromptValue(text="prompt-val")) == "prompt-val"


def test_structured_output_unknown_schema_and_dict_fallback():
    model = DeterministicAtlasChatModel()

    class UnknownSchema(BaseModel):
        foo: int

    runnable = model.with_structured_output(UnknownSchema)
    with pytest.raises(ValueError, match="does not know schema fields"):
        runnable.invoke("Extract foo")

    # Normal triage works via prompt template input too
    res = triage_ticket("Need urgent billing refund for ORD-303", model)
    assert res.category == "refund"
    assert res.urgency == "high"


def test_stream_callback_tokens_and_lookup_order_variants():
    from atlas_langchain.tools import lookup_order

    model = DeterministicAtlasChatModel()
    cb = AtlasTraceCallback()
    chunks = list(model.stream("Hello tokens", config={"callbacks": [cb]}))
    assert "".join(str(c.content) for c in chunks).endswith("Hello tokens")
    assert "not found" in lookup_order.invoke({"order_id": "ORD-404"})
    assert "BlueDart" in lookup_order.invoke({"order_id": "ORD-303", "detail": "full"})


def test_callback_records_tool_errors():
    cb = AtlasTraceCallback()
    cb.on_tool_error(RuntimeError("boom"))
    summary = cb.summary()
    assert summary["errors"] == ["boom"]
    assert "tool_error" in summary["event_types"]


def test_settings_env_parsing_and_cli_config_error(monkeypatch):
    monkeypatch.setenv("ATLAS_MOCK", "false")
    monkeypatch.delenv("NVIDIA_API_KEY", raising=False)
    monkeypatch.delenv("NVIDIA_MODEL", raising=False)
    cfg = Settings.from_env()
    assert cfg.mock is False
    assert cli_main(["ask", "ORD-101"]) == 2


@pytest.mark.live
@pytest.mark.skipif(not os.getenv("NVIDIA_API_KEY"), reason="NVIDIA_API_KEY not set")
def test_live_langchain_nim_smoke():
    cfg = Settings(
        mock=False,
        nvidia_api_key=os.environ["NVIDIA_API_KEY"],
        nvidia_base_url=os.getenv("NVIDIA_BASE_URL", "https://integrate.api.nvidia.com/v1"),
        nvidia_model=os.getenv("NVIDIA_MODEL", "nvidia/nemotron-3.5-bolt-e4b"),
    )
    model = build_chat_model(cfg)
    out = model.invoke("Reply with the single word READY.")
    assert "ready" in str(out.content).lower()
