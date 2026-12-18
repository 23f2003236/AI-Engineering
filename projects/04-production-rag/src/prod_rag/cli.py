"""CLI for Production RAG.

    python -m prod_rag ingest sample_docs
    python -m prod_rag search "circuit breaker" --mode hybrid --k 5
    python -m prod_rag ask "When does the gateway circuit breaker open?"
    python -m prod_rag eval
    python -m prod_rag stats
    python -m prod_rag serve --port 8000
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from dotenv import load_dotenv

from .config import ConfigError, Settings
from .eval import load_golden_set, run_evaluation
from .pipeline import build_pipeline


def _cmd_ingest(pipeline, args) -> int:
    outcomes = []
    for raw in args.paths:
        path = Path(raw)
        if not path.exists():
            print(f"[skip] not found: {path}", file=sys.stderr)
            continue
        try:
            outcomes.extend(pipeline.ingest_directory(path) if path.is_dir() else [pipeline.ingest_file(path)])
        except Exception as exc:  # noqa: BLE001
            print(f"[error] {path}: {exc}", file=sys.stderr)
    for outcome in outcomes:
        print(f"[{outcome.status:9}] {outcome.source} -> {outcome.doc_id} ({outcome.chunks} chunks, v{outcome.version})")
    return 0 if outcomes else 1


def _cmd_search(pipeline, args) -> int:
    hits = pipeline.search(
        args.query, k=args.k, mode=args.mode, rerank=not args.no_rerank, mmr=args.mmr,
    )
    print(f"query={args.query!r} mode={args.mode} k={args.k} mmr={args.mmr}")
    for rank, hit in enumerate(hits, start=1):
        print(
            f"{rank}. {hit.source}#chunk{hit.seq} [{hit.title}] "
            f"fused={hit.fused_score:.4f} dense={hit.dense_score} bm25={hit.bm25_score} rerank={hit.rerank_score}"
        )
        print(f"   {hit.text[:140].replace(chr(10), ' ')}...")
    if not hits:
        print("(no results)")
    return 0


def _cmd_ask(pipeline, args) -> int:
    answer = pipeline.ask(args.question, top_k=args.top_k, use_cache=not args.no_cache)
    print(f"Q: {answer.question}")
    print(f"A: {answer.answer}")
    print(
        f"\ngrounded={answer.grounded} refused_reason={answer.refused_reason} cached={answer.cached} "
        f"top_relevance={answer.top_relevance} retrieved={answer.retrieved}"
    )
    print(
        f"model={answer.model} mocked={answer.mocked} latency_ms={answer.latency_ms} "
        f"retrieval_ms={answer.retrieval_ms} generation_ms={answer.generation_ms} usage={answer.usage}"
    )
    if answer.citations:
        print("Sources:")
        for c in answer.citations:
            print(f"  [{c.index}] {c.title} ({c.source}, chunk {c.seq}, score {c.score})")
    return 0


def _cmd_eval(pipeline, args) -> int:
    path = Path(args.golden)
    if not path.is_file():
        print(f"Golden set not found: {path}", file=sys.stderr)
        return 1
    report = run_evaluation(pipeline, load_golden_set(path), k=args.k or pipeline.top_k)
    print(report.format_table())
    return 0


def _cmd_stats(pipeline, args) -> int:
    for key, value in pipeline.stats().items():
        print(f"{key}: {value}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="prod-rag", description="Production RAG — hybrid retrieval + offline evals.")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_ingest = sub.add_parser("ingest", help="Ingest files/directories")
    p_ingest.add_argument("paths", nargs="+")
    p_ingest.set_defaults(func=_cmd_ingest)

    p_search = sub.add_parser("search", help="Retrieve chunks (hybrid | bm25 | dense)")
    p_search.add_argument("query")
    p_search.add_argument("--k", type=int, default=5)
    p_search.add_argument("--mode", choices=["hybrid", "bm25", "dense"], default="hybrid")
    p_search.add_argument("--no-rerank", action="store_true")
    p_search.add_argument("--mmr", action="store_true")
    p_search.set_defaults(func=_cmd_search)

    p_ask = sub.add_parser("ask", help="Ask a grounded question")
    p_ask.add_argument("question")
    p_ask.add_argument("--top-k", type=int, default=None)
    p_ask.add_argument("--no-cache", action="store_true")
    p_ask.set_defaults(func=_cmd_ask)

    p_eval = sub.add_parser("eval", help="Run golden-set evaluation")
    p_eval.add_argument("--golden", default="data/golden_set.json")
    p_eval.add_argument("--k", type=int, default=None)
    p_eval.set_defaults(func=_cmd_eval)

    p_stats = sub.add_parser("stats", help="Show pipeline stats")
    p_stats.set_defaults(func=_cmd_stats)

    p_serve = sub.add_parser("serve", help="Run the FastAPI server")
    p_serve.add_argument("--host", default="127.0.0.1")
    p_serve.add_argument("--port", type=int, default=8000)
    p_serve.set_defaults(func=lambda _a: 0, serve=True)
    return parser


def main(argv: list[str] | None = None) -> int:
    load_dotenv()
    args = build_parser().parse_args(argv)
    if getattr(args, "serve", False):
        import uvicorn

        uvicorn.run("prod_rag.api:create_app", factory=True, host=args.host, port=args.port)
        return 0
    try:
        pipeline = build_pipeline(Settings.from_env())
    except ConfigError as exc:
        print(f"[config error] {exc}", file=sys.stderr)
        return 2
    return int(args.func(pipeline, args) or 0)


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
