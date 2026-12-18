"""LCEL Runnable chains and Pydantic structured output helpers."""
from __future__ import annotations

from typing import Literal

from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables import Runnable
from pydantic import BaseModel, Field


class TicketTriage(BaseModel):
    """Structured triage classification for incoming customer requests."""

    category: Literal["refund", "shipping", "general"] = Field(description="Primary ticket category")
    urgency: Literal["low", "medium", "high"] = Field(description="Operational urgency level")
    summary: str = Field(min_length=3, description="Short one-line summary")


def build_summary_chain(model: BaseChatModel) -> Runnable[dict, str]:
    """Compose a standard LCEL chain: ChatPromptTemplate | model | StrOutputParser."""
    prompt = ChatPromptTemplate.from_messages(
        [
            ("system", "You are an AI support engineer. Summarize the issue clearly in two sentences."),
            ("human", "{text}"),
        ]
    )
    return prompt | model | StrOutputParser()


def triage_ticket(text: str, model: BaseChatModel) -> TicketTriage:
    """Classify a ticket into a validated TicketTriage Pydantic model."""
    structured = model.with_structured_output(TicketTriage)
    result = structured.invoke(text)
    if isinstance(result, TicketTriage):
        return result
    return TicketTriage.model_validate(result)
