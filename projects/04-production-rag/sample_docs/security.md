# Access Control and Secrets

## Tenancy

Every request must carry a tenant identity. The API derives the tenant from the
verified access token, never from a client-supplied header alone. Retrieval is
always filtered by tenant id so one customer can never read another customer's
documents.

## API keys

Provider API keys are stored in the secret manager and injected as environment
variables at runtime. Keys are never written to logs, error messages or traces.
API keys are rotated every 90 days, and immediately after any suspected leak.

## Data handling

Documents marked confidential are encrypted at rest with per-tenant keys. PII
fields are redacted before prompts are written to observability logs. Every tool
or function available to an agent must be on an explicit allowlist.
