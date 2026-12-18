"""LangGraph 1.x workflow combining Hybrid RAG retrieval, MCP tool calls, and grounded LLM generation."""
from __future__ import annotations

import operator
from typing import Annotated, Any

from langgraph.graph import END, START, StateGraph
from typing_extensions import TypedDict

from .llm import ChatLLM
from .mcp_tools import call_mcp_tool_sync, create_capstone_mcp
from .rag import TenantRAGStore
from .security import ServiceMetrics


class CapstoneState(TypedDict, total=False):
    tenant_id: str
    question: str
    use_mcp: bool
    hits: list[dict[str, Any]]
    mcp_note: str
    top_relevance: float
    grounded: bool
    refused_reason: str | None
    answer: str
    citations: list[dict[str, Any]]
    model: str
    mocked: bool
    usage: dict[str, int]
    steps: Annotated[list[str], operator.add]


def build_capstone_graph(
    store: TenantRAGStore,
    llm: ChatLLM,
    metrics: ServiceMetrics,
    *,
    min_relevance: float = 0.30,
):
    mcp_server = create_capstone_mcp(store)

    def retrieve_node(state: CapstoneState) -> dict[str, Any]:
        hits = store.hybrid_search(state["tenant_id"], state["question"], k=4)
        top_rel = hits[0].relevance if hits else 0.0
        serialized = [
            {
                "chunk_id": h.chunk_id,
                "source": h.source,
                "text": h.text,
                "fused_score": h.fused_score,
                "relevance": h.relevance,
            }
            for h in hits
        ]
        q_lower = state["question"].lower()
        needs_mcp = any(w in q_lower for w in ("runbook", "outage", "stats", "how many chunks"))
        return {
            "hits": serialized,
            "top_relevance": top_rel,
            "use_mcp": needs_mcp,
            "steps": ["retrieve"],
        }

    def route_after_retrieve(state: CapstoneState) -> str:
        if state.get("use_mcp"):
            return "mcp_tool"
        if not state.get("hits") or state.get("top_relevance", 0.0) < min_relevance:
            return "refuse"
        return "generate"

    def mcp_node(state: CapstoneState) -> dict[str, Any]:
        q_lower = state["question"].lower()
        if "stats" in q_lower or "chunks" in q_lower:
            note = call_mcp_tool_sync(mcp_server, "kb_stats", {"tenant_id": state["tenant_id"]})
        else:
            topic = "outage" if "outage" in q_lower else ("latency" if "latency" in q_lower else "security")
            note = call_mcp_tool_sync(mcp_server, "lookup_runbook", {"topic": topic})
        metrics.tool_calls += 1
        return {"mcp_note": note, "steps": ["mcp_tool"]}

    def generate_node(state: CapstoneState) -> dict[str, Any]:
        hits = state.get("hits", [])
        blocks = [h["text"] for h in hits]
        if state.get("mcp_note"):
            blocks.append(state["mcp_note"])
        reply = llm.generate(state["question"], blocks)
        citations = [
            {"index": i, "source": h["source"], "chunk_id": h["chunk_id"], "score": h["relevance"]}
            for i, h in enumerate(hits, start=1)
        ]
        return {
            "answer": reply.text,
            "citations": citations,
            "grounded": True,
            "refused_reason": None,
            "model": reply.model,
            "mocked": reply.mocked,
            "usage": reply.usage,
            "steps": ["generate"],
        }

    def refuse_node(state: CapstoneState) -> dict[str, Any]:
        metrics.refusals += 1
        reason = "no_context" if not state.get("hits") else "low_relevance"
        return {
            "answer": "I could not find reliable context in this tenant's knowledge base.",
            "citations": [],
            "grounded": False,
            "refused_reason": reason,
            "model": llm.name,
            "mocked": llm.name.startswith("mock"),
            "usage": {},
            "steps": ["refuse"],
        }

    builder = StateGraph(CapstoneState)
    builder.add_node("retrieve", retrieve_node)
    builder.add_node("mcp_tool", mcp_node)
    builder.add_node("generate", generate_node)
    builder.add_node("refuse", refuse_node)

    builder.add_edge(START, "retrieve")
    builder.add_conditional_edges("retrieve", route_after_retrieve, ["mcp_tool", "generate", "refuse"])
    builder.add_edge("mcp_tool", "generate")
    builder.add_edge("generate", END)
    builder.add_edge("refuse", END)
    return builder.compile()
