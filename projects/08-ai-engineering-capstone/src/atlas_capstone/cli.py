"""CLI for Project 08 — AI Engineering Capstone."""
from __future__ import annotations

import argparse
import json
import sys

from dotenv import load_dotenv

from .api import create_app
from .config import ConfigError, Settings


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="atlas-capstone", description="AI Engineering Capstone CLI")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_serve = sub.add_parser("serve", help="Run FastAPI capstone server")
    p_serve.add_argument("--host", default="127.0.0.1")
    p_serve.add_argument("--port", type=int, default=8000)

    p_demo = sub.add_parser("demo", help="Run offline end-to-end capstone smoke demo")
    p_demo.add_argument("--db", default=":memory:")
    return parser


def main(argv: list[str] | None = None) -> int:
    load_dotenv()
    args = build_parser().parse_args(argv)
    if args.cmd == "serve":
        import uvicorn

        uvicorn.run("atlas_capstone.api:create_app", factory=True, host=args.host, port=args.port)
        return 0
    if args.cmd == "demo":
        try:
            app = create_app(Settings(mock=True, db_path=args.db))
        except ConfigError as exc:
            print(f"[config error] {exc}", file=sys.stderr)
            return 2
        store = app.state.store
        store.ingest("tenant-a", "architecture.md", "Capstone uses FastAPI, Hybrid RAG, LangGraph, and MCP tools.")
        res = app.state.run_ask("tenant-a", "Which tools does Capstone use?")
        print(json.dumps(res, indent=2))
        store.close()
        return 0
    return 1


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
