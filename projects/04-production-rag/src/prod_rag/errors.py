"""Typed provider errors: the retry policy depends on the class."""
from __future__ import annotations


class ProviderError(RuntimeError):
    """Base class for model provider failures."""


class AuthError(ProviderError):
    """401/403 — configuration problem; do NOT retry."""


class RateLimitError(ProviderError):
    """429 — retry later, honour Retry-After."""

    def __init__(self, message: str, retry_after: float | None = None):
        super().__init__(message)
        self.retry_after = retry_after


class UpstreamError(ProviderError):
    """5xx or malformed upstream payload — retry with backoff."""

    def __init__(self, message: str, status_code: int | None = None):
        super().__init__(message)
        self.status_code = status_code


class ProviderTimeoutError(ProviderError):
    """Connect/read timeout — retry with jitter or degrade."""
