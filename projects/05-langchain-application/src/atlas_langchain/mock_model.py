"""Deterministic heuristic BaseChatModel for offline LangChain testing.

Supports:
- bind_tools() and realistic tool_calls emission
- _stream() yielding ChatGenerationChunk tokens
- with_structured_output() returning validated Pydantic models
"""
from __future__ import annotations

import re
from typing import Any, Iterator, Sequence

from langchain_core.callbacks import CallbackManagerForLLMRun
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage, AIMessageChunk, BaseMessage, HumanMessage, ToolMessage
from langchain_core.outputs import ChatGeneration, ChatGenerationChunk, ChatResult
from langchain_core.runnables import Runnable, RunnableLambda
from pydantic import BaseModel

ORDER_RE = re.compile(r"\bORD-\d+\b", re.IGNORECASE)


class DeterministicAtlasChatModel(BaseChatModel):
    """Offline deterministic ChatModel implementing LangChain's BaseChatModel contract."""

    model_name: str = "mock-atlas-langchain-v1"
    bound_tools: list[Any] = []

    @property
    def _llm_type(self) -> str:
        return "deterministic-atlas-mock"

    @property
    def _identifying_params(self) -> dict[str, Any]:
        return {"model_name": self.model_name}

    def bind_tools(self, tools: Sequence[Any], **kwargs: Any) -> "DeterministicAtlasChatModel":
        return self.model_copy(update={"bound_tools": list(tools)})

    def with_structured_output(self, schema: type[BaseModel], **kwargs: Any) -> Runnable[Any, Any]:
        """Return a Runnable that deterministically populates a Pydantic schema from text."""

        def _extract(inp: Any) -> BaseModel:
            text = _extract_text(inp)
            lowered = text.lower()
            fields = set(schema.model_fields.keys())
            if {"category", "urgency", "summary"}.issubset(fields):
                category = "refund" if any(w in lowered for w in ("refund", "charge", "double", "billing")) else (
                    "shipping" if any(w in lowered for w in ("ship", "deliver", "eta", "late")) else "general"
                )
                urgency = "high" if any(w in lowered for w in ("urgent", "asap", "immediately", "double")) else (
                    "medium" if "delay" in lowered or "late" in lowered else "low"
                )
                order_match = ORDER_RE.search(text)
                order_note = f" [{order_match.group(0).upper()}]" if order_match else ""
                return schema(
                    category=category,
                    urgency=urgency,
                    summary=f"Triage{order_note}: {text.strip()[:120]}",
                )
            raise ValueError(f"Mock structured output does not know schema fields: {sorted(fields)}")

        return RunnableLambda(_extract)

    def _decide_reply(self, messages: list[BaseMessage]) -> AIMessage:
        last = messages[-1]
        if isinstance(last, ToolMessage):
            tool_outputs = [str(m.content) for m in messages if isinstance(m, ToolMessage)]
            joined = " | ".join(tool_outputs[-2:])
            return AIMessage(
                content=f"[mock-langchain] Verified via tools: {joined}",
                response_metadata={"model_name": self.model_name, "mocked": True},
                usage_metadata={"input_tokens": 42, "output_tokens": 24, "total_tokens": 66},
            )

        user_text = ""
        for msg in reversed(messages):
            if isinstance(msg, HumanMessage):
                user_text = str(msg.content)
                break
        lowered = user_text.lower()
        tool_names = {getattr(t, "name", str(t)) for t in self.bound_tools}

        if self.bound_tools:
            order_match = ORDER_RE.search(user_text)
            if "ticket" in lowered and "create_support_ticket" in tool_names:
                oid = order_match.group(0).upper() if order_match else "ORD-000"
                priority = "high" if "urgent" in lowered or "high" in lowered else "medium"
                return AIMessage(
                    content="",
                    tool_calls=[
                        {
                            "name": "create_support_ticket",
                            "args": {"order_id": oid, "reason": user_text[:80], "priority": priority},
                            "id": "call_ticket_1",
                            "type": "tool_call",
                        }
                    ],
                )
            if order_match and "lookup_order" in tool_names:
                detail = "full" if any(w in lowered for w in ("full", "detail", "everything")) else "brief"
                return AIMessage(
                    content="",
                    tool_calls=[
                        {
                            "name": "lookup_order",
                            "args": {"order_id": order_match.group(0).upper(), "detail": detail},
                            "id": "call_order_1",
                            "type": "tool_call",
                        }
                    ],
                )
            if any(w in lowered for w in ("refund", "shipping", "sla", "warranty", "policy")) and "search_policy" in tool_names:
                topic = "refund"
                for candidate in ("refund", "shipping", "sla", "warranty"):
                    if candidate in lowered:
                        topic = candidate
                        break
                return AIMessage(
                    content="",
                    tool_calls=[
                        {
                            "name": "search_policy",
                            "args": {"topic": topic},
                            "id": "call_policy_1",
                            "type": "tool_call",
                        }
                    ],
                )

        return AIMessage(
            content=f"[mock-langchain] Direct response: {user_text.strip()}",
            response_metadata={"model_name": self.model_name, "mocked": True},
            usage_metadata={"input_tokens": 20, "output_tokens": 12, "total_tokens": 32},
        )

    def _generate(
        self,
        messages: list[BaseMessage],
        stop: list[str] | None = None,
        run_manager: CallbackManagerForLLMRun | None = None,
        **kwargs: Any,
    ) -> ChatResult:
        reply = self._decide_reply(messages)
        return ChatResult(generations=[ChatGeneration(message=reply)])

    def _stream(
        self,
        messages: list[BaseMessage],
        stop: list[str] | None = None,
        run_manager: CallbackManagerForLLMRun | None = None,
        **kwargs: Any,
    ) -> Iterator[ChatGenerationChunk]:
        reply = self._decide_reply(messages)
        if reply.tool_calls:
            chunk = AIMessageChunk(content="", tool_calls=reply.tool_calls)
            yield ChatGenerationChunk(message=chunk)
            return
        words = str(reply.content).split(" ")
        for idx, word in enumerate(words):
            piece = word if idx == len(words) - 1 else word + " "
            chunk = AIMessageChunk(content=piece)
            if run_manager:
                run_manager.on_llm_new_token(piece)
            yield ChatGenerationChunk(message=chunk)


def _extract_text(inp: Any) -> str:
    if isinstance(inp, str):
        return inp
    if isinstance(inp, dict):
        if "text" in inp:
            return str(inp["text"])
        if "messages" in inp and inp["messages"]:
            return str(inp["messages"][-1].content)
    if hasattr(inp, "to_messages"):
        msgs = inp.to_messages()
        return str(msgs[-1].content) if msgs else ""
    return str(inp)
