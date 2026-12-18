# Model Gateway Runbook

The Model Gateway is the single entry point for all LLM traffic. It exposes an
OpenAI-compatible API and routes requests to one of the configured providers.

## Timeouts and retries

Every upstream call has a 30 second timeout. The gateway retries only transient
failures: HTTP 429 (rate limited) and HTTP 5xx (server errors). Authentication
errors (401/403) are never retried because retrying a bad API key only wastes quota.

## Circuit breaker

The circuit breaker opens after 5 consecutive upstream failures. While open, all
requests fail fast for 60 seconds instead of hammering a struggling provider. After
60 seconds the breaker moves to half-open and lets a single probe request through.

## Fallback

When the circuit breaker is open or the primary provider times out, the gateway
falls back to the secondary provider named `atlas-fallback`. Responses served by
the fallback include the header `X-Routed-Provider: fallback`.

## Health

The `/healthz` endpoint reports gateway status, uptime and the current breaker
state. A non-200 response from `/healthz` is treated as a P1 incident.
