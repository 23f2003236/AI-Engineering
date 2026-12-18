"""Command-line interface for the Document RAG Assistant.

Examples:
    python -m doc_rag ingest sample_docs
    python -m doc_rag ask "How many days of annual leave do employees get?"
    python -m doc_rag list
    python -m doc_rag stats
    python -m doc_rag delete doc_xxxxxxxxxxxx
    python -m doc_rag serve --port 8000
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from dotenv import load_dotenv

from .config import Settings, ConfigError
from .pipeline import RAGPipeline


def _build_pipeline() -> RAGPipeline:
    from .api import build_pipeline

    return build_pipeline(Settings.from_env())


def _cmd_ingest(pipeline: RAGPipeline, args: argparse.Namespace) -> int:
    paths: list[Path] = []
    for raw in args.paths:
        path = Path(raw)
        if not path.exists():
            print(f"[skip] not found: {path}", file=sys.stderr)
            continue
        paths.extend(sorted(p for p in path.iterdir() if p.is_file()) if path.is_dir() else [path])
    if not paths:
        print("Nothing to ingest.", file=sys.stderr)
        return 1
    for path in paths:
        try:
            result = pipeline.ingest_file(path, tenant_id=args.tenant)
        except Exception as exc:  # noqa: BLE001 - CLI should report and continue
            print(f"[error] {path.name}: {exc}", file=sys.stderr)
            continue
        print(
            f"[{result.status:9}] {result.source} -> {result.doc_id} "
            f"({result.chunks} chunks, v{result.version})"
        )
    return 0


def _cmd_ask(pipeline: RAGPipeline, args: argparse.Namespace) -> int:
    answer = pipeline.ask(args.question, tenant_id=args.tenant, top_k=args.top_k)
    print(f"Q: {answer.question}")
    print(f"A: {answer.answer}")
    print(f"\nmodel={answer.model} mocked={answer.mocked} grounded={answer.grounded} "
          f"latency_ms={answer.latency_ms} usage={answer.usage}")
    if answer.citations:
        print("Sources:")
        for citation in answer.citations:
            print(f"  [{citation.index}] {citation.title} ({citation.source}, chunk {citation.seq}, "
                  f"score {citation.score})")
            print(f"      {citation.snippet[:160]}...")
    return 0


def _cmd_list(pipeline: RAGPipeline, args: argparse.Namespace) -> int:
    docs = pipeline.list_documents(tenant_id=args.tenant)
    if not docs:
        print("No documents ingested yet.")
        return 0
    print(f"{'doc_id':18} {'chunks':>6} {'v':>2}  {'source':28} title")
    for doc in docs:
        print(f"{doc.doc_id:18} {doc.chunk_count:6} {doc.version:2}  {doc.source[:28]:28} {doc.title}")
    return 0


def _cmd_delete(pipeline: RAGPipeline, args: argparse.Namespace) -> int:
    doc = pipeline.store.get_document(args.doc_id)
    if doc is None or (args.tenant and doc.metadata.get("tenant_id") != args.tenant):
        print(f"Document not found: {args.doc_id}", file=sys.stderr)
        return 1
    pipeline.delete_document(args.doc_id)
    print(f"Deleted {args.doc_id}")
    return 0


def _cmd_stats(pipeline: RAGPipeline, args: argparse.Namespace) -> int:
    stats = pipeline.stats()
    for key, value in stats.items():
        print(f"{key}: {value}")
    return 0


def _cmd_serve(args: argparse.Namespace) -> int:
    import uvicorn

    uvicorn.run("doc_rag.api:create_app", factory=True, host=args.host, port=args.port)
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="doc-rag",
        description="Document RAG Assistant — ingest, retrieve, ask with citations.",
    )
    sub = parser.add_subparsers(dest="cmd", required=True)

    ingest = sub.add_parser("ingest", help="Ingest one or more files/directories")
    ingest.add_argument("paths", nargs="+")
    ingest.add_argument("--tenant", default=None)
    ingest.set_defaults(func=_cmd_ingest)

    ask = sub.add_parser("ask", help="Ask a question against ingested documents")
    ask.add_argument("question")
    ask.add_argument("--tenant", default=None)
    ask.add_argument("--top-k", type=int, default=None)
    ask.set_defaults(func=_cmd_ask)

    ls = sub.add_parser("list", help="List ingested documents")
    ls.add_argument("--tenant", default=None)
    ls.set_defaults(func=_cmd_list)

    delete = sub.add_parser("delete", help="Delete a document by id")
    delete.add_argument("doc_id")
    delete.add_argument("--tenant", default=None)
    delete.set_defaults(func=_cmd_delete)

    stats = sub.add_parser("stats", help="Show store/embedder/LLM stats")
    stats.set_defaults(func=_cmd_stats)

    serve = sub.add_parser("serve", help="Run the FastAPI server (mock mode by default)")
    serve.add_argument("--host", default="127.0.0.1")
    serve.add_argument("--port", type=int, default=8000)
    serve.set_defaults(func=lambda _args: None, serve=True)

    return parser


def main(argv: list[str] | None = None) -> int:
    load_dotenv()
    parser = build_parser()
    args = parser.parse_args(argv)
    if getattr(args, "serve", False):
        return _cmd_serve(args)
    try:
        pipeline = _build_pipeline()
    except ConfigError as exc:
        print(f"[config error] {exc}", file=sys.stderr)
        return 2
    return int(args.func(pipeline, args) or 0)


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
