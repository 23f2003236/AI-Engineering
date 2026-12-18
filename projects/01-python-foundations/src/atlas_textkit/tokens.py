"""Token estimation and context budget helpers (heuristic, no tokenizer dependency)."""
from __future__ import annotations


def estimate_tokens(text: str) -> int:
    """Rough token estimate: ~4 characters per token (English heuristic).

    Never use for billing — real token counts come from provider usage data.
    """
    if not text:
        return 0
    return max(1, (len(text) + 3) // 4)


def context_budget(
    system_prompt: str, retrieved_chunks: list[str], question: str,
    max_context_tokens: int = 8000, history_tokens: int = 0, per_message_overhead: int = 4,
) -> dict[str, int]:
    """Compute a context budget breakdown; reports remaining headroom."""
    used = history_tokens + per_message_overhead * (2 + len(retrieved_chunks))
    used += estimate_tokens(system_prompt) + estimate_tokens(question)
    chunk_tokens = [estimate_tokens(c) for c in retrieved_chunks]
    used += sum(chunk_tokens)
    return {
        "used": used,
        "chunks": sum(chunk_tokens),
        "system": estimate_tokens(system_prompt),
        "question": estimate_tokens(question),
        "history": history_tokens,
        "headroom": max(0, max_context_tokens - used),
    }


def trim_to_budget(chunks: list[str], max_tokens: int) -> list[str]:
    """Return the longest prefix of chunks that fits within max_tokens (keeps order)."""
    out: list[str] = []
    used = 0
    for chunk in chunks:
        t = estimate_tokens(chunk)
        if used + t > max_tokens:
            break
        out.append(chunk)
        used += t
    return out
