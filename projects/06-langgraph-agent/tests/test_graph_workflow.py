import pytest

from atlas_langgraph.cli import main
from atlas_langgraph.config import ConfigError, Settings, build_synthesizer
from atlas_langgraph.graph import build_research_graph, resume_research, start_research
from atlas_langgraph.state import ResearchReport
from atlas_langgraph.tools import LocalResearchToolbox


def test_hitl_interrupt_checkpoint_and_approval():
    graph = build_research_graph()
    tid = "thread-approve-1"
    paused = start_research(graph, "Hybrid RAG evaluation", thread_id=tid)
    assert "__interrupt__" in paused
    assert paused["draft_report"]["topic"] == "Hybrid RAG evaluation"

    # Checkpoint state is inspectable while paused
    snapshot = graph.get_state({"configurable": {"thread_id": tid}})
    assert "human_approval" in snapshot.next

    resumed = resume_research(graph, thread_id=tid, approved=True, feedback="Looks solid")
    report = ResearchReport.model_validate(resumed["final_report"])
    assert report.approved is True
    assert report.sources
    assert "human_approval: approved" in resumed["audit_log"]


def test_revision_loop_and_rejection():
    graph = build_research_graph()
    tid = "thread-revise-1"
    paused1 = start_research(graph, "NVIDIA NIM streaming", thread_id=tid)
    assert "__interrupt__" in paused1

    # Ask for a revision -> graph loops back to draft and pauses again at human_approval
    paused2 = resume_research(graph, thread_id=tid, approved=False, action="revise", feedback="Highlight SSE")
    assert "__interrupt__" in paused2
    assert "Highlight SSE" in paused2["draft_report"]["executive_summary"]

    # Then reject cleanly
    finished = resume_research(graph, thread_id=tid, approved=False, action="reject")
    assert finished["final_report"]["approved"] is False
    assert "human_approval: rejected" in finished["audit_log"]


def test_transient_error_retry_recovery_and_fallback():
    # Fails once, succeeds on retry within max_retries=2
    toolbox_ok = LocalResearchToolbox(fail_first_n_calls=1)
    g_ok = build_research_graph(toolbox=toolbox_ok, settings=Settings(mock=True, max_retries=2))
    paused = start_research(g_ok, "LangGraph durability", thread_id="retry-ok")
    assert "__interrupt__" in paused
    assert any("transient error" in log for log in paused["audit_log"])
    done = resume_research(g_ok, thread_id="retry-ok", approved=True)
    assert done["final_report"]["approved"] is True
    assert done["final_report"]["sources"]

    # Fails persistently -> exhausts retries and uses fallback_draft gracefully
    toolbox_fail = LocalResearchToolbox(fail_first_n_calls=99)
    g_fail = build_research_graph(toolbox=toolbox_fail, settings=Settings(mock=True, max_retries=1))
    paused_fb = start_research(g_fail, "Security guardrails", thread_id="retry-fb")
    assert "__interrupt__" in paused_fb
    assert any("fallback_draft" in log for log in paused_fb["audit_log"])
    done_fb = resume_research(g_fail, thread_id="retry-fb", approved=True)
    assert "fallback" in done_fb["final_report"]["confidence_note"]


def test_real_mode_config_guard_and_cli():
    with pytest.raises(ConfigError):
        build_synthesizer(Settings(mock=False, nvidia_api_key="nvapi-REPLACE_WITH_YOUR_KEY"))

    assert main(["Hybrid RAG", "--decision", "approve"]) == 0
