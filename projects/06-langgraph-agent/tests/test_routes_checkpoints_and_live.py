import os

import pytest
from langgraph.checkpoint.memory import InMemorySaver

from atlas_langgraph.cli import main as cli_main
from atlas_langgraph.config import ConfigError, MockSynthesizer, Settings, build_synthesizer
from atlas_langgraph.graph import build_research_graph, resume_research, start_research
from atlas_langgraph.state import ResearchReport
from atlas_langgraph.tools import LocalResearchToolbox


def test_empty_topic_raises_value_error():
    graph = build_research_graph()
    with pytest.raises(ValueError, match="topic must not be empty"):
        start_research(graph, "   ", thread_id="empty-topic")


def test_multi_query_route_executes_both_sub_queries():
    graph = build_research_graph()
    paused = start_research(graph, "LangGraph durability", thread_id="route-multi")
    assert len(paused["sub_queries"]) == 2
    assert paused["query_index"] == 2
    assert len(paused["findings"]) >= 2


def test_checkpoint_restore_across_rebuilt_graph_instances():
    saver = InMemorySaver()
    tid = "persist-thread-1"
    g1 = build_research_graph(checkpointer=saver)
    paused = start_research(g1, "MCP security", thread_id=tid)
    assert "__interrupt__" in paused

    # Simulate new app instance reattaching to the same checkpointer
    g2 = build_research_graph(checkpointer=saver)
    snap = g2.get_state({"configurable": {"thread_id": tid}})
    assert "human_approval" in snap.next
    resumed = resume_research(g2, thread_id=tid, approved=True, feedback="Ship it")
    report = ResearchReport.model_validate(resumed["final_report"])
    assert report.approved is True
    assert "Ship it" in str(resumed.get("reviewer_feedback"))


def test_boolean_non_dict_interrupt_resume_approve():
    graph = build_research_graph()
    tid = "bool-resume-1"
    start_research(graph, "Hybrid retrieval", thread_id=tid)
    from langgraph.types import Command

    done = graph.invoke(Command(resume=True), config={"configurable": {"thread_id": tid}})
    assert done["final_report"]["approved"] is True


def test_boolean_non_dict_interrupt_resume_reject():
    graph = build_research_graph()
    tid = "bool-resume-false"
    start_research(graph, "Hybrid retrieval", thread_id=tid)
    from langgraph.types import Command

    done = graph.invoke(Command(resume=False), config={"configurable": {"thread_id": tid}})
    assert done["final_report"]["approved"] is False


def test_cli_reject_decision_and_feedback(monkeypatch):
    monkeypatch.setenv("ATLAS_MOCK", "1")
    assert cli_main(["LangGraph Checkpoints", "--decision", "reject", "--feedback", "Needs more data"]) == 0


def test_revision_loop_preserves_findings_without_re_researching():
    toolbox = LocalResearchToolbox()
    graph = build_research_graph(toolbox=toolbox)
    tid = "revise-preserve-1"
    start_research(graph, "Hybrid RAG", thread_id=tid)
    calls_before = toolbox.calls
    assert calls_before == 2

    paused2 = resume_research(graph, thread_id=tid, approved=False, action="revise", feedback="Add latency note")
    assert "__interrupt__" in paused2
    # Toolbox should NOT have been re-called on revision
    assert toolbox.calls == calls_before


def test_retry_exhaustion_routes_to_fallback_and_synthesizes_empty_note():
    synth = MockSynthesizer()
    empty_report = synth.synthesize("Obscure topic", findings=[], sources=[])
    assert "low (fallback mode)" in empty_report.confidence_note

    toolbox = LocalResearchToolbox(fail_first_n_calls=99)
    graph = build_research_graph(toolbox=toolbox, settings=Settings(mock=True, max_retries=1))
    paused = start_research(graph, "Test topic", thread_id="exhaust-1")
    assert any("fallback_draft" in log for log in paused["audit_log"])
    assert paused["attempts"] == 2  # 0 -> 1 -> 2 (> max_retries=1)


def test_toolbox_generic_query_fallback_and_cli_config_error(monkeypatch):
    tb = LocalResearchToolbox()
    hits = tb.search_corpus("zzzzqqqqnonexistent")
    assert len(hits) == 1 and hits[0].score == 0

    monkeypatch.setenv("ATLAS_MOCK", "0")
    monkeypatch.delenv("NVIDIA_API_KEY", raising=False)
    with pytest.raises(ConfigError):
        Settings.from_env().require_real_mode()
    assert cli_main(["Hybrid RAG", "--decision", "reject"]) == 2


@pytest.mark.live
@pytest.mark.skipif(not os.getenv("NVIDIA_API_KEY"), reason="NVIDIA_API_KEY not set")
def test_live_langgraph_nvidia_smoke():
    cfg = Settings(
        mock=False,
        nvidia_api_key=os.environ["NVIDIA_API_KEY"],
        nvidia_base_url=os.getenv("NVIDIA_BASE_URL", "https://integrate.api.nvidia.com/v1"),
        nvidia_model=os.getenv("NVIDIA_MODEL", "nvidia/nemotron-3.5-bolt-e4b"),
    )
    synth = build_synthesizer(cfg)
    graph = build_research_graph(synthesizer=synth, settings=cfg)
    paused = start_research(graph, "Hybrid RAG with RRF", thread_id="live-lg-1")
    assert "__interrupt__" in paused
    done = resume_research(graph, thread_id="live-lg-1", approved=True)
    assert done["final_report"]["approved"] is True
    assert done["final_report"]["topic"] == "Hybrid RAG with RRF"
