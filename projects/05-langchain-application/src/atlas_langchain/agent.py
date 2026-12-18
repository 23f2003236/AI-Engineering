"""LangChain 1.x agent built with langchain.agents.create_agent."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Iterator

from langchain.agents import create_agent
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage, HumanMessage

from .callbacks import AtlasTraceCallback
from .config import Settings, build_chat_model
from .tools import create_support_ticket, lookup_order, search_policy

DEFAULT_SYSTEM_PROMPT = (
    "You are an Atlas AI support assistant. Use lookup_order, search_policy, and "
    "create_support_ticket tools whenever facts from orders or policies are needed. "
    "Never invent order statuses."
)


@dataclass
class AgentRunResult:
    answer: str
    messages: list[Any] = field(default_factory=list)
    trace: dict[str, Any] = field(default_factory=dict)


def build_support_agent(
    model: BaseChatModel | None = None,
    *,
    settings: Settings | None = None,
    system_prompt: str = DEFAULT_SYSTEM_PROMPT,
):
    """Create a LangChain 1.x tool-calling agent via create_agent."""
    resolved_model = model or build_chat_model(settings)
    return create_agent(
        model=resolved_model,
        tools=[lookup_order, search_policy, create_support_ticket],
        system_prompt=system_prompt,
    )


def run_support_query(
    query: str,
    *,
    model: BaseChatModel | None = None,
    settings: Settings | None = None,
) -> AgentRunResult:
    """Invoke the agent synchronously with AtlasTraceCallback attached."""
    clean = (query or "").strip()
    if not clean:
        raise ValueError("query must not be empty")
    agent = build_support_agent(model=model, settings=settings)
    cb = AtlasTraceCallback()
    result = agent.invoke({"messages": [HumanMessage(content=clean)]}, config={"callbacks": [cb]})
    messages = result.get("messages", [])
    final_text = ""
    for msg in reversed(messages):
        if isinstance(msg, AIMessage) and msg.content:
            final_text = str(msg.content)
            break
    return AgentRunResult(answer=final_text, messages=messages, trace=cb.summary())


def stream_support_query(
    query: str,
    *,
    model: BaseChatModel | None = None,
    settings: Settings | None = None,
) -> Iterator[str]:
    """Stream updates from the agent step-by-step."""
    clean = (query or "").strip()
    if not clean:
        raise ValueError("query must not be empty")
    agent = build_support_agent(model=model, settings=settings)
    for chunk in agent.stream({"messages": [HumanMessage(content=clean)]}, stream_mode="updates"):
        for node_name, payload in chunk.items():
            yield f"[{node_name}] {len(payload.get('messages', []))} message(s)"
