"""Graph state schema, reducers, and structured ResearchReport contract."""
from __future__ import annotations

import operator
from typing import Annotated, Any

from langchain_core.messages import AnyMessage
from langgraph.graph.message import add_messages
from pydantic import BaseModel, Field
from typing_extensions import TypedDict


class ResearchReport(BaseModel):
    """Structured final output produced by the LangGraph research agent."""

    topic: str
    executive_summary: str
    key_findings: list[str] = Field(default_factory=list)
    sources: list[str] = Field(default_factory=list)
    approved: bool = False
    confidence_note: str = "verified"


class ResearchState(TypedDict, total=False):
    topic: str
    sub_queries: list[str]
    query_index: int
    messages: Annotated[list[AnyMessage], add_messages]
    findings: Annotated[list[str], operator.add]
    sources: Annotated[list[str], operator.add]
    audit_log: Annotated[list[str], operator.add]
    attempts: int
    max_retries: int
    last_error: str | None
    draft_report: dict[str, Any]
    final_report: dict[str, Any]
    approval_status: str  # pending | approved | revise | rejected
    reviewer_feedback: str
