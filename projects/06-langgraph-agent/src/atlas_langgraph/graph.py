"""LangGraph research agent with conditional loops, retries, checkpoints, and HITL interrupt."""
from __future__ import annotations

from typing import Any

from langchain_core.messages import AIMessage, HumanMessage
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, interrupt

from .config import ReportSynthesizer, Settings, build_synthesizer
from .state import ResearchReport, ResearchState
from .tools import LocalResearchToolbox, TransientSearchError


def build_research_graph(
    *,
    checkpointer: Any | None = None,
    toolbox: LocalResearchToolbox | None = None,
    synthesizer: ReportSynthesizer | None = None,
    settings: Settings | None = None,
):
    """Compile the stateful LangGraph research workflow."""
    cfg = settings or Settings.from_env()
    tools = toolbox or LocalResearchToolbox()
    synth = synthesizer or build_synthesizer(cfg)
    saver = checkpointer if checkpointer is not None else InMemorySaver()

    def plan_node(state: ResearchState) -> dict[str, Any]:
        topic = (state.get("topic") or "").strip()
        if not topic:
            raise ValueError("topic must not be empty")
        queries = [topic, f"{topic} evaluation security"]
        return {
            "sub_queries": queries,
            "query_index": 0,
            "attempts": 0,
            "max_retries": state.get("max_retries", cfg.max_retries),
            "last_error": None,
            "approval_status": "pending",
            "messages": [HumanMessage(content=f"Research topic: {topic}")],
            "audit_log": [f"plan: generated {len(queries)} sub-queries"],
        }

    def research_node(state: ResearchState) -> dict[str, Any]:
        queries = state.get("sub_queries", [])
        idx = state.get("query_index", 0)
        query = queries[idx]
        attempts = state.get("attempts", 0)
        try:
            hits = tools.search_corpus(query, max_results=2)
            new_findings = [f"[{h.source}] {h.snippet}" for h in hits]
            new_sources = [h.source for h in hits]
            return {
                "query_index": idx + 1,
                "attempts": 0,
                "last_error": None,
                "findings": new_findings,
                "sources": new_sources,
                "messages": [AIMessage(content=f"Collected {len(hits)} hit(s) for '{query}'.")],
                "audit_log": [f"research[{idx}]: {len(hits)} hit(s)"],
            }
        except TransientSearchError as exc:
            next_attempt = attempts + 1
            return {
                "attempts": next_attempt,
                "last_error": str(exc),
                "audit_log": [f"research[{idx}] transient error (attempt {next_attempt}): {exc}"],
            }

    def route_after_research(state: ResearchState) -> str:
        if state.get("last_error"):
            if state.get("attempts", 0) <= state.get("max_retries", cfg.max_retries):
                return "research"
            return "fallback_draft"
        if state.get("query_index", 0) < len(state.get("sub_queries", [])):
            return "research"
        return "draft"

    def draft_node(state: ResearchState) -> dict[str, Any]:
        report = synth.synthesize(
            state["topic"],
            state.get("findings", []),
            state.get("sources", []),
            feedback=state.get("reviewer_feedback", ""),
        )
        return {
            "draft_report": report.model_dump(),
            "messages": [AIMessage(content=f"Draft ready: {report.executive_summary}")],
            "audit_log": ["draft: synthesized structured report"],
        }

    def fallback_draft_node(state: ResearchState) -> dict[str, Any]:
        report = synth.synthesize(
            state["topic"],
            state.get("findings", []),
            state.get("sources", []),
            feedback="Fallback used after transient search failures.",
        )
        return {
            "draft_report": report.model_dump(),
            "messages": [AIMessage(content=f"Fallback draft ready: {report.executive_summary}")],
            "audit_log": [f"fallback_draft: degraded after error ({state.get('last_error')})"],
        }

    def human_approval_node(state: ResearchState) -> dict[str, Any]:
        decision = interrupt(
            {
                "prompt": "Review draft report and approve or request revision.",
                "topic": state["topic"],
                "draft_report": state.get("draft_report", {}),
            }
        )
        if isinstance(decision, dict):
            approved = bool(decision.get("approved", False))
            action = str(decision.get("action", "approve" if approved else "reject")).lower()
            feedback = str(decision.get("feedback", ""))
        else:
            approved = bool(decision)
            action = "approve" if approved else "reject"
            feedback = ""

        if approved or action == "approve":
            return {
                "approval_status": "approved",
                "reviewer_feedback": feedback,
                "audit_log": ["human_approval: approved"],
            }
        if action == "revise":
            return {
                "approval_status": "revise",
                "reviewer_feedback": feedback or "Please refine summary.",
                "audit_log": [f"human_approval: revise requested ({feedback})"],
            }
        return {
            "approval_status": "rejected",
            "reviewer_feedback": feedback,
            "audit_log": ["human_approval: rejected"],
        }

    def route_after_approval(state: ResearchState) -> str:
        if state.get("approval_status") == "revise":
            return "draft"
        return "finalize"

    def finalize_node(state: ResearchState) -> dict[str, Any]:
        draft = ResearchReport.model_validate(state["draft_report"])
        final = draft.model_copy(update={"approved": state.get("approval_status") == "approved"})
        return {
            "final_report": final.model_dump(),
            "audit_log": [f"finalize: approved={final.approved}"],
        }

    builder = StateGraph(ResearchState)
    builder.add_node("plan", plan_node)
    builder.add_node("research", research_node)
    builder.add_node("draft", draft_node)
    builder.add_node("fallback_draft", fallback_draft_node)
    builder.add_node("human_approval", human_approval_node)
    builder.add_node("finalize", finalize_node)

    builder.add_edge(START, "plan")
    builder.add_edge("plan", "research")
    builder.add_conditional_edges(
        "research",
        route_after_research,
        ["research", "draft", "fallback_draft"],
    )
    builder.add_edge("draft", "human_approval")
    builder.add_edge("fallback_draft", "human_approval")
    builder.add_conditional_edges(
        "human_approval",
        route_after_approval,
        ["draft", "finalize"],
    )
    builder.add_edge("finalize", END)

    return builder.compile(checkpointer=saver)


def start_research(graph, topic: str, *, thread_id: str, max_retries: int | None = None) -> dict[str, Any]:
    """Start a research run until it pauses at the HITL approval interrupt."""
    payload: dict[str, Any] = {"topic": topic}
    if max_retries is not None:
        payload["max_retries"] = max_retries
    return graph.invoke(payload, config={"configurable": {"thread_id": thread_id}})


def resume_research(
    graph,
    *,
    thread_id: str,
    approved: bool,
    action: str | None = None,
    feedback: str = "",
) -> dict[str, Any]:
    """Resume a paused graph thread from its checkpoint."""
    decision = {"approved": approved, "feedback": feedback}
    if action is not None:
        decision["action"] = action
    return graph.invoke(Command(resume=decision), config={"configurable": {"thread_id": thread_id}})
