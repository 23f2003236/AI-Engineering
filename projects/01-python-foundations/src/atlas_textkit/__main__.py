"""CLI: python -m atlas_textkit chunk --size 200 --overlap 1 "text..."""
from __future__ import annotations

import argparse

from atlas_textkit.chunking import chunk_text
from atlas_textkit.tokens import context_budget


def main() -> None:
    parser = argparse.ArgumentParser(prog="atlas_textkit", description="Text utilities for RAG engineering")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_chunk = sub.add_parser("chunk", help="sentence-aware chunking")
    p_chunk.add_argument("text")
    p_chunk.add_argument("--size", type=int, default=200)
    p_chunk.add_argument("--overlap", type=int, default=1)

    p_budget = sub.add_parser("budget", help="context budget check")
    p_budget.add_argument("--system", default="")
    p_budget.add_argument("--question", default="")
    p_budget.add_argument("--max-context", type=int, default=8000)
    p_budget.add_argument("chunks", nargs="*", help="chunks as separate args")

    args = parser.parse_args()
    if args.cmd == "chunk":
        chunks = chunk_text(args.text, size=args.size, overlap=args.overlap)
        for i, c in enumerate(chunks):
            print(f"[{i}] {c}")
        print(f"{len(chunks)} chunk(s)")
    elif args.cmd == "budget":
        report = context_budget(args.system, args.chunks, args.question,
                                max_context_tokens=args.max_context)
        for k, v in report.items():
            print(f"{k}: {v}")


if __name__ == "__main__":
    main()
