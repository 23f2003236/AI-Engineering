import pytest
from pydantic import ValidationError

from atlas_langchain.chains import TicketTriage, build_summary_chain, triage_ticket
from atlas_langchain.config import ConfigError, Settings, build_chat_model
from atlas_langchain.mock_model import DeterministicAtlasChatModel


def test_lcel_summary_chain_and_streaming():
    model = DeterministicAtlasChatModel()
    chain = build_summary_chain(model)
    out = chain.invoke({"text": "Customer billed twice for ORD-101"})
    assert "ORD-101" in out

    chunks = list(model.stream("Hello LangChain"))
    assert len(chunks) >= 2
    joined = "".join(str(c.content) for c in chunks)
    assert "Hello LangChain" in joined


def test_structured_output_triage():
    model = DeterministicAtlasChatModel()
    triage = triage_ticket("Double refund needed urgently for ORD-202!", model)
    assert isinstance(triage, TicketTriage)
    assert triage.category == "refund"
    assert triage.urgency == "high"
    assert "ORD-202" in triage.summary

    shipping = triage_ticket("My delivery is late", model)
    assert shipping.category == "shipping"
    assert shipping.urgency == "medium"


def test_config_requires_real_credentials_when_not_mock():
    cfg = Settings(mock=False, nvidia_api_key="nvapi-REPLACE_WITH_YOUR_KEY", nvidia_model=None)
    with pytest.raises(ConfigError):
        build_chat_model(cfg)

    with pytest.raises(ValidationError):
        TicketTriage(category="invalid", urgency="high", summary="bad")
