"""API-key authentication, tenant isolation, sliding-window rate limiter, and metrics."""
from __future__ import annotations

import hmac
import threading
import time
from collections import defaultdict, deque
from dataclasses import dataclass, field


class UnauthorizedError(PermissionError):
    """Missing or invalid API key."""


class RateLimitExceededError(RuntimeError):
    """Caller exceeded per-minute request quota."""


@dataclass
class AuthContext:
    tenant_id: str
    api_key: str


class ApiKeyAuthenticator:
    """Constant-time API key lookup mapping key -> tenant_id."""

    def __init__(self, key_map: dict[str, str]) -> None:
        self._key_map = dict(key_map)

    def authenticate(self, provided_key: str | None) -> AuthContext:
        if not provided_key:
            raise UnauthorizedError("Missing X-API-Key header.")
        for expected_key, tenant in self._key_map.items():
            if hmac.compare_digest(provided_key, expected_key):
                return AuthContext(tenant_id=tenant, api_key=expected_key)
        raise UnauthorizedError("Invalid API key.")


class SlidingWindowRateLimiter:
    """In-memory per-tenant sliding-window limiter (Redis ZSET equivalent for single node)."""

    def __init__(self, max_requests: int = 60, window_s: float = 60.0, clock=time.monotonic) -> None:
        self.max_requests = max_requests
        self.window_s = window_s
        self._clock = clock
        self._events: dict[str, deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()

    def check(self, key: str) -> None:
        now = self._clock()
        cutoff = now - self.window_s
        with self._lock:
            q = self._events[key]
            while q and q[0] <= cutoff:
                q.popleft()
            if len(q) >= self.max_requests:
                raise RateLimitExceededError(
                    f"Rate limit exceeded ({self.max_requests} req/{int(self.window_s)}s)."
                )
            q.append(now)


@dataclass
class ServiceMetrics:
    requests_total: int = 0
    cache_hits: int = 0
    refusals: int = 0
    tool_calls: int = 0
    errors: int = 0
    latencies_ms: list[float] = field(default_factory=list)

    def record_latency(self, ms: float) -> None:
        self.latencies_ms.append(ms)
        if len(self.latencies_ms) > 500:
            self.latencies_ms = self.latencies_ms[-500:]

    def snapshot(self) -> dict:
        avg = round(sum(self.latencies_ms) / len(self.latencies_ms), 2) if self.latencies_ms else 0.0
        return {
            "requests_total": self.requests_total,
            "cache_hits": self.cache_hits,
            "refusals": self.refusals,
            "tool_calls": self.tool_calls,
            "errors": self.errors,
            "avg_latency_ms": avg,
        }
