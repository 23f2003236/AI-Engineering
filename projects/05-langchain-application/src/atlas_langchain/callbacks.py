"""Callback handler capturing LLM and tool lifecycle telemetry."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from langchain_core.callbacks import BaseCallbackHandler
from langchain_core.outputs import LLMResult


@dataclass(frozen=True)
class TraceEvent:
    kind: str
    name: str
    detail: str = ""


class AtlasTraceCallback(BaseCallbackHandler):
    """Collects structured execution events from LangChain chains and agents."""

    def __init__(self) -> None:
        super().__init__()
        self.events: list[TraceEvent] = []
        self.llm_calls: int = 0
        self.tool_calls: int = 0
        self.errors: list[str] = []

    def on_llm_start(self, serialized: dict[str, Any], prompts: list[str], **kwargs: Any) -> None:
        self.llm_calls += 1
        name = (serialized or {}).get("name") or "chat_model"
        self.events.append(TraceEvent(kind="llm_start", name=str(name), detail=f"prompts={len(prompts)}"))

    def on_llm_end(self, response: LLMResult, **kwargs: Any) -> None:
        self.events.append(TraceEvent(kind="llm_end", name="chat_model", detail=f"gens={len(response.generations)}"))

    def on_tool_start(self, serialized: dict[str, Any], input_str: str, **kwargs: Any) -> None:
        self.tool_calls += 1
        name = (serialized or {}).get("name") or "tool"
        self.events.append(TraceEvent(kind="tool_start", name=str(name), detail=input_str[:120]))

    def on_tool_end(self, output: Any, **kwargs: Any) -> None:
        self.events.append(TraceEvent(kind="tool_end", name="tool", detail=str(output)[:120]))

    def on_tool_error(self, error: BaseException, **kwargs: Any) -> None:
        self.errors.append(str(error))
        self.events.append(TraceEvent(kind="tool_error", name="tool", detail=str(error)))

    def summary(self) -> dict[str, Any]:
        return {
            "llm_calls": self.llm_calls,
            "tool_calls": self.tool_calls,
            "errors": list(self.errors),
            "event_types": [e.kind for e in self.events],
        }
