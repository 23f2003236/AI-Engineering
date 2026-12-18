"""LangChain @tool definitions with Literal argument validation."""
from __future__ import annotations

from typing import Literal

from langchain_core.tools import tool

ORDERS_DB: dict[str, dict[str, str]] = {
    "ORD-101": {"status": "shipped", "eta": "2 days", "carrier": "AtlasExpress", "amount": "INR 2499"},
    "ORD-202": {"status": "processing", "eta": "4 days", "carrier": "Pending", "amount": "INR 899"},
    "ORD-303": {"status": "delivered", "eta": "0 days", "carrier": "BlueDart", "amount": "INR 4999"},
}

POLICIES_DB: dict[str, str] = {
    "refund": "Refunds are processed within 5 business days for unused items returned within 14 days.",
    "shipping": "Standard shipping takes 3-5 business days; express orders dispatch within 24 hours.",
    "sla": "Support SLA: P1 billing/outage tickets receive a response within 4 hours.",
    "warranty": "Hardware carries a 12-month manufacturer warranty covering defects.",
}

CREATED_TICKETS: list[dict[str, str]] = []


@tool
def lookup_order(order_id: str, detail: Literal["brief", "full"] = "brief") -> str:
    """Look up an order status by order ID (e.g. 'ORD-101')."""
    normalized = order_id.strip().upper()
    record = ORDERS_DB.get(normalized)
    if record is None:
        return f"Order {normalized}: not found in order store."
    if detail == "brief":
        return f"Order {normalized}: status={record['status']}, eta={record['eta']}"
    return (
        f"Order {normalized}: status={record['status']}, eta={record['eta']}, "
        f"carrier={record['carrier']}, amount={record['amount']}"
    )


@tool
def search_policy(topic: Literal["refund", "shipping", "sla", "warranty"]) -> str:
    """Search official company policy for refund, shipping, sla, or warranty."""
    return f"Policy[{topic}]: {POLICIES_DB[topic]}"


@tool
def create_support_ticket(
    order_id: str,
    reason: str,
    priority: Literal["low", "medium", "high"] = "medium",
) -> str:
    """Create a support ticket for an order with validated priority."""
    ticket_id = f"TKT-{1000 + len(CREATED_TICKETS) + 1}"
    entry = {
        "ticket_id": ticket_id,
        "order_id": order_id.strip().upper(),
        "reason": reason.strip(),
        "priority": priority,
    }
    CREATED_TICKETS.append(entry)
    return f"Ticket {ticket_id} created for {entry['order_id']} (priority={priority})."
