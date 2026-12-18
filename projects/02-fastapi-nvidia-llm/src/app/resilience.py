"""Retry with exponential backoff + jitter — transient errors only."""
from __future__ import annotations

import random
import time
from collections.abc import Callable

from app.transport import LLMAuthError, LLMRateLimitError, LLMServerError

_TRANSIENT = (LLMRateLimitError, LLMServerError, TimeoutError)


def chat_with_retry(
    transport_call: Callable[[], dict],
    max_attempts: int = 3,
    base_delay: float = 0.05,
) -> dict:
    delay = base_delay
    last_exc: Exception | None = None
    for attempt in range(1, max_attempts + 1):
        try:
            return transport_call()
        except LLMAuthError:
            raise                       # config problem — retry useless
        except _TRANSIENT as exc:
            last_exc = exc
            if attempt == max_attempts:
                raise
            wait = getattr(exc, "retry_after", None) or delay
            time.sleep(wait + random.uniform(0, wait * 0.3))   # + jitter
            delay *= 2
    raise last_exc if last_exc else RuntimeError("unreachable")
