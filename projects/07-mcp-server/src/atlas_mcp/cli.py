"""CLI for Project 07 — MCP Server & Client Demo."""
from __future__ import annotations

import argparse
import asyncio
import json
import os
from pathlib import Path

from dotenv import load_dotenv

from .client import run_assistant_with_mcp, run_protocol_smoke_test
from .server import create_mcp_server


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="atlas-mcp", description="MCP 2.x server and client demo")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_serve = sub.add_parser("serve", help="Run the MCPServer on stdio or streamable-http")
    p_serve.add_argument("--transport", choices=["stdio", "streamable-http"], default="stdio")
    p_serve.add_argument("--workspace", default=".atlas_mcp_workspace")

    p_demo = sub.add_parser("demo", help="Run in-memory MCP Client <-> MCPServer smoke test")
    p_demo.add_argument("--workspace", default=".atlas_mcp_workspace")

    p_ask = sub.add_parser("ask", help="Run assistant over MCP tools")
    p_ask.add_argument("question")
    p_ask.add_argument("--workspace", default=".atlas_mcp_workspace")
    return parser


def main(argv: list[str] | None = None) -> int:
    load_dotenv()
    args = build_parser().parse_args(argv)
    workspace = Path(args.workspace)

    if args.cmd == "serve":
        server, _ = create_mcp_server(workspace_root=workspace)
        transport = args.transport or os.getenv("ATLAS_MCP_TRANSPORT", "stdio")
        server.run(transport=transport)
        return 0
    if args.cmd == "demo":
        out = asyncio.run(run_protocol_smoke_test(workspace_root=workspace))
        print(json.dumps(out, indent=2))
        return 0
    if args.cmd == "ask":
        out = asyncio.run(run_assistant_with_mcp(args.question, workspace_root=workspace))
        print(json.dumps(out, indent=2))
        return 0
    return 1


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
