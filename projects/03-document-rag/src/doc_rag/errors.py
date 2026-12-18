"""Typed errors for provider calls (embeddings + chat).

Why typed? Because the reaction differs per class:
- auth error      -> do NOT retry; fix configuration
- rate limit      -> retry later (respect Retry-After), maybe reduce concurrency
- upstream 5xx    -> retry with backoff / fallback model
- timeout / net   -> retry with jitter / degrade gracefully
"""
from __future__ import annotations


class ProviderError(RuntimeError):
    """Base class for all model-provider failures."""


class AuthError(ProviderError):
    """401/403 — bad or missing API key, or the key lacks access to the model."""


class RateLimitError(ProviderError):
    """429 — quota/rate limit hit. Retry later."""

    def __init__(self, message: str, retry_after: float | None = None):
        super().__init__(message)
        self.retry_after = retry_after


class UpstreamError(ProviderError):
    """5xx — provider-side failure or malformed upstream response."""

    def __init__(self, message: str, status_code: int | None = None):
        super().__init__(message)
        self.status_code = status_code


class ProviderTimeoutError(ProviderError):
    """The request timed out or the connection could not be made."""
