import pytest
from pydantic import ValidationError

from atlas_langchain.agent import run_support_query, stream_support_query
from atlas_langchain.cli import main
from atlas_langchain.mock_model import DeterministicAtlasChatModel
from atlas_langchain.tools import CREATED_TICKETS, create_support_ticket, lookup_order, search_policy


def test_literal_tool_validation_and_execution():
    assert "shipped" in lookup_order.invoke({"order_id": "ORD-101", "detail": "brief"})
    assert "AtlasExpress" in lookup_order.invoke({"order_id": "ord-101", "detail": "full"})
    assert "5 business days" in search_policy.invoke({"topic": "refund"})

    with pytest.raises(ValidationError):
        lookup_order.invoke({"order_id": "ORD-101", "detail": "invalid-mode"})


def test_create_agent_tool_calling_and_callbacks():
    CREATED_TICKETS.clear()
    model = DeterministicAtlasChatModel()

    res_order = run_support_query("Please check full details for ORD-101", model=model)
    assert "ORD-101" in res_order.answer
    assert "AtlasExpress" in res_order.answer
    assert res_order.trace["tool_calls"] == 1
    assert res_order.trace["llm_calls"] == 2
    assert "tool_start" in res_order.trace["event_types"]

    res_policy = run_support_query("What is the refund policy?", model=model)
    assert "14 days" in res_policy.answer
    assert res_policy.trace["tool_calls"] == 1

    res_ticket = run_support_query("Create an urgent ticket for ORD-202 delayed delivery", model=model)
    assert "TKT-" in res_ticket.answer
    assert len(CREATED_TICKETS) == 1
    assert CREATED_TICKETS[0]["priority"] == "high"

    updates = list(stream_support_query("Check ORD-303", model=model))
    assert any("[tools]" in u or "[model]" in u for u in updates)


def test_cli_commands_and_direct_tool_call():
    assert "not found" in lookup_order.invoke({"order_id": "ORD-999"})
    assert "Ticket" in create_support_ticket.invoke({"order_id": "ORD-101", "reason": "test", "priority": "low"})
    assert main(["ask", "Check ORD-101"]) == 0
    assert main(["triage", "Urgent refund for ORD-101"]) == 0
    assert main(["summarize", "Short summary test"]) == 0
    assert main(["stream", "Check ORD-101"]) == 0
