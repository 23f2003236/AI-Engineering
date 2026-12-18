# Cost Controls

## Budgets

Each tenant has a monthly budget of 500 USD. Alerts fire at 80 percent of the
budget and requests are rejected when the hard limit is reached.

## Caching

A semantic answer cache stores frequent questions for a short time to avoid paying
for the same generation twice. In production the cache saved about 22 percent of
total tokens.

## Batching

Embedding jobs for bulk document imports are batched and scheduled overnight.
Batching embeddings reduces per-call overhead and keeps interactive latency low.

## Model routing

Simple classification and extraction tasks are routed to smaller, cheaper models.
Only complex reasoning requests are sent to the largest model, which cuts cost
without hurting quality on easy traffic.
