"""CLI for Project 06 — LangGraph Research Agent."""
from __future__ import annotations

import argparse
import json
import sys

from dotenv import load_dotenv

from .config import ConfigError, Settings, build_synthesizer
from .graph import build_research_graph, resume_research, start_research


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="atlas-research", description="LangGraph stateful research agent")
    parser.add_argument("topic", help="Research topic to investigate")
    parser.add_argument("--thread-id", default="cli-thread-1")
    parser.add_argument("--decision", choices=["approve", "reject"], default="approve")
    parser.add_argument("--feedback", default="")
    return parser


def main(argv: list[str] | None = None) -> int:
    load_dotenv()
    args = build_parser().parse_args(argv)
    try:
        settings = Settings.from_env()
        synth = build_synthesizer(settings)
    except ConfigError as exc:
        print(f"[config error] {exc}", file=sys.stderr)
        return 2

    graph = build_research_graph(settings=settings, synthesizer=synth)
    paused = start_research(graph, args.topic, thread_id=args.thread_id)
    print(f"Paused at HITL interrupt: {'__interrupt__' in paused}")

    approved = args.decision == "approve"
    final_state = resume_research(
        graph,
        thread_id=args.thread_id,
        approved=approved,
        feedback=args.feedback,
    )
    print(json.dumps(final_state["final_report"], indent=2))
    print("Audit trail:", " -> ".join(final_state.get("audit_log", [])))
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
