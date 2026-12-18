"""CLI for Project 05 — LangChain 1.x Application."""
from __future__ import annotations

import argparse
import json
import sys

from dotenv import load_dotenv

from .agent import run_support_query, stream_support_query
from .chains import build_summary_chain, triage_ticket
from .config import ConfigError, Settings, build_chat_model


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="atlas-langchain", description="LangChain 1.x support assistant")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_ask = sub.add_parser("ask", help="Run create_agent tool-calling query")
    p_ask.add_argument("query")

    p_triage = sub.add_parser("triage", help="Run structured output triage")
    p_triage.add_argument("text")

    p_sum = sub.add_parser("summarize", help="Run LCEL summary chain")
    p_sum.add_argument("text")

    p_stream = sub.add_parser("stream", help="Stream agent graph updates")
    p_stream.add_argument("query")
    return parser


def main(argv: list[str] | None = None) -> int:
    load_dotenv()
    args = build_parser().parse_args(argv)
    try:
        settings = Settings.from_env()
        model = build_chat_model(settings)
    except ConfigError as exc:
        print(f"[config error] {exc}", file=sys.stderr)
        return 2

    if args.cmd == "ask":
        res = run_support_query(args.query, model=model)
        print(res.answer)
        print(f"trace={json.dumps(res.trace)}")
        return 0
    if args.cmd == "triage":
        print(triage_ticket(args.text, model).model_dump_json(indent=2))
        return 0
    if args.cmd == "summarize":
        chain = build_summary_chain(model)
        print(chain.invoke({"text": args.text}))
        return 0
    if args.cmd == "stream":
        for line in stream_support_query(args.query, model=model):
            print(line)
        return 0
    return 1


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
