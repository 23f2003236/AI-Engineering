"""Offline evaluation harness: retrieval metrics + answer checks on a golden set.

Metrics (computed per question, then averaged):

- hit@k        : 1 if any expected source is in the top-k retrieved sources.
- MRR@k        : 1 / rank of the first expected source (0 if not found).
- nDCG@k       : binary relevance (source is expected or not), discounted by log2(rank+1),
                 normalised by the ideal ranking (IDCG).
- term_coverage: fraction of expected answer terms found in the answer text.
- refusal_acc  : for unanswerable questions, 1 if the system refused (grounded=False).

The golden set is deliberately small and curated — it is a regression gate, not a
benchmark. Extend it every time production logs show a new failure mode.
"""
from __future__ import annotations

import json
import math
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Iterable


@dataclass(frozen=True)
class GoldenItem:
    question: str
    expected_sources: list[str] = field(default_factory=list)
    expected_terms: list[str] = field(default_factory=list)
    expect_refusal: bool = False

    @classmethod
    def from_dict(cls, data: dict) -> "GoldenItem":
        if "question" not in data or not str(data["question"]).strip():
            raise ValueError("golden item needs a non-empty 'question'")
        return cls(
            question=str(data["question"]).strip(),
            expected_sources=[str(s) for s in data.get("expected_sources", [])],
            expected_terms=[str(t) for t in data.get("expected_terms", [])],
            expect_refusal=bool(data.get("expect_refusal", False)),
        )


def load_golden_set(path: str | Path) -> list[GoldenItem]:
    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(raw, list) or not raw:
        raise ValueError("golden set must be a non-empty JSON list of items")
    return [GoldenItem.from_dict(item) for item in raw]


@dataclass(frozen=True)
class ItemResult:
    question: str
    expected_sources: list[str]
    retrieved_sources: list[str]
    hit: bool | None
    reciprocal_rank: float | None
    ndcg: float | None
    term_coverage: float | None
    grounded: bool
    refused: bool
    refusal_correct: bool | None
    answer: str

    def to_dict(self) -> dict:
        return asdict(self)


def hit_at_k(expected_sources: list[str], retrieved_sources: list[str], k: int) -> bool:
    top = retrieved_sources[:k]
    return any(source in top for source in expected_sources)


def reciprocal_rank(expected_sources: list[str], retrieved_sources: list[str], k: int) -> float:
    for rank, source in enumerate(retrieved_sources[:k], start=1):
        if source in expected_sources:
            return 1.0 / rank
    return 0.0


def ndcg_at_k(expected_sources: list[str], retrieved_sources: list[str], k: int) -> float:
    expected = set(expected_sources)
    if not expected or k <= 0:
        return 0.0
    dcg = 0.0
    for rank, source in enumerate(retrieved_sources[:k], start=1):
        if source in expected:
            dcg += 1.0 / math.log2(rank + 1)
    ideal_hits = min(k, len(expected))
    idcg = sum(1.0 / math.log2(rank + 1) for rank in range(1, ideal_hits + 1))
    return dcg / idcg if idcg else 0.0


def term_coverage(expected_terms: Iterable[str], answer: str) -> float | None:
    terms = [term for term in expected_terms if term]
    if not terms:
        return None
    lowered = answer.lower()
    return sum(1 for term in terms if term.lower() in lowered) / len(terms)


@dataclass
class EvalReport:
    k: int
    results: list[ItemResult]

    def aggregate(self) -> dict:
        answerable = [r for r in self.results if r.hit is not None]
        unanswerable = [r for r in self.results if r.refusal_correct is not None]
        coverages = [r.term_coverage for r in self.results if r.term_coverage is not None]

        def mean(values: list[float]) -> float:
            return round(sum(values) / len(values), 4) if values else 0.0

        return {
            "k": self.k,
            "questions": len(self.results),
            "answerable": len(answerable),
            "unanswerable": len(unanswerable),
            "hit_rate": mean([1.0 if r.hit else 0.0 for r in answerable]),
            "mrr": mean([r.reciprocal_rank or 0.0 for r in answerable]),
            "ndcg": mean([r.ndcg or 0.0 for r in answerable]),
            "term_coverage": mean(coverages),
            "refusal_accuracy": mean([1.0 if r.refusal_correct else 0.0 for r in unanswerable]),
        }

    def to_dict(self) -> dict:
        return {"metrics": self.aggregate(), "results": [r.to_dict() for r in self.results]}

    def format_table(self) -> str:
        lines = []
        header = f"{'#':>2}  {'hit':>3}  {'rr':>5}  {'ndcg':>5}  {'cov':>5}  {'ok':>4}  question"
        lines.append(header)
        lines.append("-" * len(header))
        for index, r in enumerate(self.results, start=1):
            hit = "-" if r.hit is None else ("Y" if r.hit else "N")
            rr = "-" if r.reciprocal_rank is None else f"{r.reciprocal_rank:.2f}"
            ndcg = "-" if r.ndcg is None else f"{r.ndcg:.2f}"
            cov = "-" if r.term_coverage is None else f"{r.term_coverage:.2f}"
            ok = "-" if r.refusal_correct is None else ("Y" if r.refusal_correct else "N")
            lines.append(f"{index:>2}  {hit:>3}  {rr:>5}  {ndcg:>5}  {cov:>5}  {ok:>4}  {r.question}")
        metrics = self.aggregate()
        lines.append("")
        lines.append(
            "hit@{k}={hit_rate}  mrr={mrr}  ndcg={ndcg}  term_coverage={term_coverage}  "
            "refusal_accuracy={refusal_accuracy}".format(**metrics)
        )
        return "\n".join(lines)


def run_evaluation(pipeline, items: Iterable[GoldenItem], *, k: int | None = None) -> EvalReport:
    """Ask every golden question (bypassing the cache) and score the results."""
    golden = list(items)
    top_k = k or pipeline.top_k
    results: list[ItemResult] = []
    for item in golden:
        answer = pipeline.ask(item.question, top_k=top_k, use_cache=False)
        retrieved = list(answer.retrieved_sources)[:top_k]
        refused = not answer.grounded

        if item.expect_refusal:
            results.append(
                ItemResult(
                    question=item.question,
                    expected_sources=[],
                    retrieved_sources=retrieved,
                    hit=None,
                    reciprocal_rank=None,
                    ndcg=None,
                    term_coverage=None,
                    grounded=answer.grounded,
                    refused=refused,
                    refusal_correct=refused,
                    answer=answer.answer,
                )
            )
            continue

        results.append(
            ItemResult(
                question=item.question,
                expected_sources=list(item.expected_sources),
                retrieved_sources=retrieved,
                hit=hit_at_k(item.expected_sources, retrieved, top_k),
                reciprocal_rank=reciprocal_rank(item.expected_sources, retrieved, top_k),
                ndcg=ndcg_at_k(item.expected_sources, retrieved, top_k),
                term_coverage=term_coverage(item.expected_terms, answer.answer),
                grounded=answer.grounded,
                refused=refused,
                refusal_correct=None,
                answer=answer.answer,
            )
        )
    return EvalReport(k=top_k, results=results)
