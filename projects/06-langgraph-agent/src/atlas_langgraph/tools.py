"""Research tools with optional transient-fault injection for retry testing."""
from __future__ import annotations

from dataclasses import dataclass

CORPUS: list[dict[str, str]] = [
    {
        "source": "rag-hybrid.md",
        "text": "Hybrid retrieval combines Okapi BM25 lexical matching with dense vector similarity via Reciprocal Rank Fusion (k=60).",
    },
    {
        "source": "rag-eval.md",
        "text": "Offline RAG evaluation gates regressions using hit@k, MRR, nDCG, term coverage, and unanswerable refusal accuracy.",
    },
    {
        "source": "langgraph-durability.md",
        "text": "LangGraph persists state at every super-step via checkpointers, enabling thread resume, time-travel debug, and interrupt() HITL gates.",
    },
    {
        "source": "nvidia-nim.md",
        "text": "NVIDIA NIM exposes OpenAI-compatible endpoints at integrate.api.nvidia.com/v1 with Bearer nvapi- keys and SSE streaming.",
    },
    {
        "source": "security-guardrails.md",
        "text": "Production agents isolate untrusted retrieved text from system prompts and enforce approval interrupts before side-effectful writes.",
    },
]


class TransientSearchError(RuntimeError):
    """Simulated upstream timeout / 503 error to test graph retry recovery."""


@dataclass
class SearchHit:
    source: str
    snippet: str
    score: int


class LocalResearchToolbox:
    """Deterministic research toolbox supporting optional transient failure simulation."""

    def __init__(self, fail_first_n_calls: int = 0) -> None:
        self.fail_first_n_calls = fail_first_n_calls
        self.calls = 0

    def search_corpus(self, query: str, max_results: int = 2) -> list[SearchHit]:
        self.calls += 1
        if self.calls <= self.fail_first_n_calls:
            raise TransientSearchError(f"Simulated upstream 503 on search attempt #{self.calls}")

        terms = {w.strip(".,?!:;()[]").lower() for w in query.split() if len(w.strip(".,?!:;()[]")) >= 2}
        scored: list[SearchHit] = []
        for doc in CORPUS:
            hay = (doc["source"] + " " + doc["text"]).lower()
            overlap = sum(1 for t in terms if t in hay)
            if overlap > 0:
                scored.append(SearchHit(source=doc["source"], snippet=doc["text"], score=overlap))
        scored.sort(key=lambda h: (-h.score, h.source))
        if not scored:
            # Fallback to first doc so generic topics still get grounded corpus context
            first = CORPUS[0]
            return [SearchHit(source=first["source"], snippet=first["text"], score=0)]
        return scored[:max_results]
