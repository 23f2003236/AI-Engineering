"""Offline golden-set evaluation for the Capstone RAG + Workflow."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class EvalCase:
    question: str
    expected_source: str | None = None
    expected_term: str | None = None
    expect_refusal: bool = False


def evaluate_assistant(ask_fn, cases: list[EvalCase], *, tenant_id: str) -> dict:
    hits = 0
    answerable = 0
    refusal_ok = 0
    unanswerable = 0
    for case in cases:
        res = ask_fn(tenant_id=tenant_id, question=case.question, use_cache=False)
        if case.expect_refusal:
            unanswerable += 1
            if not res["grounded"]:
                refusal_ok += 1
            continue
        answerable += 1
        sources = [c["source"] for c in res.get("citations", [])]
        source_ok = case.expected_source is None or case.expected_source in sources
        term_ok = case.expected_term is None or case.expected_term.lower() in res["answer"].lower()
        if source_ok and term_ok:
            hits += 1
    return {
        "cases": len(cases),
        "pass_rate": round(hits / answerable, 4) if answerable else 0.0,
        "refusal_accuracy": round(refusal_ok / unanswerable, 4) if unanswerable else 1.0,
    }
