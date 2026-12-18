---
title: Reliability & Observability
---

# Production Reliability & Observability — LLM Systems ko Chalaye Rakhna

## 1. Introduction

Production me LLM app ki real life: 429 rate limits, provider incidents, latency spikes,
cost surprises, quality regressions. Yeh chapter wo engineering patterns deta hai jo
traditional backend reliability se aate hain (timeouts, retries, circuit breakers) +
LLM-specific layers (token budgets, eval regression gates, tracing).

## 2. Why does this exist?

LLM calls slow (seconds), expensive (per-token), fallible (5xx/429), aur nondeterministic
hain. Bina resilience ke: ek provider outage = poora app down. Bina observability ke:
"user ne bola slow hai" — pata nahi latency retrieval me hai ya LLM me. Bina evals ke:
prompt/model change silently quality tod deti hai.

## 3. Learning objectives

- Resilience stack: timeouts, retries (backoff+jitter), circuit breaker, fallbacks,
  graceful degradation, idempotency
- Performance: caching, batching, streaming, token optimisation, model routing
- Evaluation: golden sets, regression gates, online signals
- Observability: structured logs, metrics, tracing, request IDs

## 4. Prerequisites

[Async & Concurrency](../python/async-concurrency.md) + [AI APIs](../generative-ai/llm-api-fundamentals.md).

## 5. Conceptual explanation

### Resilience stack — layer by layer

**Timeout** — har call, har hop. LLM calls: connect timeout (2–5s) + read timeout
(30–120s streaming-aware). **Retry** — sirf transient (429/5xx/network); exponential
backoff + jitter; max attempts 2–4; `Retry-After` respect
([error taxonomy](../generative-ai/llm-api-fundamentals.md)).

**Circuit breaker** — repeated failures par circuit OPEN (fast-fail, provider ko
recover hone ka time), half-open probe, phir close. Bina breaker ke: outage me saare
requests timeout tak wait karte hain (resource exhaustion).

```mermaid
stateDiagram-v2
    [*] --> Closed
    Closed --> Open: failures >= threshold
    Open --> HalfOpen: cooldown over
    HalfOpen --> Closed: probe success
    HalfOpen --> Open: probe fail
```

**Fallback** — primary model fail → fallback model (doosra provider/model) → ya graceful
degradation ("abhi answer nahi de sakta, ticket log kar diya"). Degradation ≠ silence.

**Idempotency** — retries side-effect wale operations (payments, DB writes, ticket
creation) me duplicate bana sakte hain → idempotency keys. LLM chat calls naturally
replayable hain (new completion), lekin **billing** double — isliye retry limits.

### Performance patterns

- **Caching:** identical prompts (deterministic T=0 paths) → cache (Redis, TTL);
  semantic caching (embedding similarity se hit) — risky, eval-first.
- **Batching:** embeddings, non-realtime generation — batch APIs/parallel.
- **Streaming:** perceived latency killer — pehla token jaldi.
- **Token optimisation:** context trimming, prompt compression, history summarization
  ([LLM fundamentals](../deep-learning/llm-fundamentals.md)).
- **Model routing:** easy queries → cheap model, hard → premium — classifier/router ke
  through (cost 50–80% cut realistic).

### Evaluation — regression gates

Offline golden set (CI me) + online signals (feedback, refusal rates)
([RAG evaluation](../rag/evaluation-production.md) + [ML metrics](../machine-learning/ml-foundations.md)).
Release gate: eval pass nahi → deploy blocked. **Prompt/model = versioned artefacts**
like code.

### Observability — three pillars, AI-flavoured

1. **Structured logs** — request_id correlation, redacted payloads (secrets/PII).
2. **Metrics** — latency p50/p95/p99 per stage (embed/retrieve/rerank/generate), error
   rate by class (401/429/5xx/timeout), token cost per endpoint/user, cache hit rate,
   zero-result rate.
3. **Tracing** — distributed trace across pipeline stages; LLM traces (inputs/outputs/
   tool calls) via LangSmith ya OpenTelemetry-style custom spans.

Alerting: error-rate spike, p95 SLO breach, cost/day budget, zero-result rate jump,
eval score drop.

## 6. Internal working

Circuit breaker counters: rolling window failures; threshold (e.g., 5 failures/30s) →
open for cooldown (30s) → half-open single probe. Retry jitter: uniform 0–50% random —
retry storms se bachav. Token bucket rate limiter: capacity + refill rate — bursts
allow, sustained rate cap.

## 7. Visual explanation

```mermaid
sequenceDiagram
    participant C as Client
    participant GW as Gateway (breaker + limiter)
    participant P as Primary LLM
    participant F as Fallback LLM

    C->>GW: request
    GW->>GW: rate limit + circuit check
    GW->>P: call (timeout 30s, retry ≤2)
    P-->>GW: 429/timeout
    GW->>P: retry with backoff
    P-->>GW: fail again
    Note over GW: circuit opens, fallback path
    GW->>F: call (timeout 30s)
    F-->>GW: response
    GW-->>C: 200 + degraded=true header
```

## 8. Code demonstration — resilient LLM caller (mock transport, runnable)

```python
# resilient_llm.py — timeout+retry+breaker+fallback, mock transport se verified
import random, time
from dataclasses import dataclass, field

class Transient(Exception): ...
class RateLimit(Transient): ...
class ServerError(Transient): ...
class AuthError(Exception): ...

@dataclass
class Breaker:
    fail_threshold: int = 3
    cooldown_s: float = 0.5
    _fails: int = 0
    _opened_at: float | None = None
    def allow(self) -> bool:
        if self._opened_at is None: return True
        if time.time() - self._opened_at >= self.cooldown_s:
            return True                                  # half-open probe
        return False
    def record(self, ok: bool) -> None:
        if ok: self._fails, self._opened_at = 0, None
        else:
            self._fails += 1
            if self._fails >= self.fail_threshold:
                self._opened_at = time.time()

def call_with_resilience(primary, fallback, payload, attempts=3):
    breaker = Breaker()
    delay = 0.2
    if not breaker.allow():                              # circuit open → fallback
        return fallback(payload), "fallback(breaker-open)"
    for attempt in range(1, attempts + 1):
        try:
            out = primary(payload)                       # real code: timeout-having client
            breaker.record(True)
            return out, "primary"
        except AuthError:
            raise                                        # config problem — fail fast
        except (RateLimit, ServerError, TimeoutError) as e:
            breaker.record(False)
            if attempt == attempts:
                break
            wait = getattr(e, "retry_after", None) or delay
            time.sleep(wait + random.uniform(0, wait * 0.3))   # backoff + jitter
            delay *= 2
    return fallback(payload), "fallback(retries-exhausted)"

# --- mock transports ---
def flaky_primary(payload):
    calls = getattr(flaky_primary, "calls", 0) + 1
    flaky_primary.calls = calls
    if calls <= 2:
        raise ServerError("503 downstream")
    return {"reply": "primary answer"}

def stable_fallback(payload):
    return {"reply": "fallback answer (degraded)"}

if __name__ == "__main__":
    payload = {"messages": [{"role": "user", "content": "hi"}]}
    out, path = call_with_resilience(flaky_primary, stable_fallback, payload)
    print(f"path={path} reply={out['reply']}")
```

## 9. Line-by-line explanation

- `Breaker.allow/record` — rolling failure count + cooldown; half-open probe = next
  allow after cooldown.
- Retry loop: transient-only, exponential backoff + jitter; `retry_after` respect.
- AuthError fail-fast — retry policy error-class-driven
  ([taxonomy](../generative-ai/llm-api-fundamentals.md)).
- Fallback result **tagged** (`degraded=true` concept) — response me transparency;
  monitoring me fallback-rate metric bhi.

## 10. Execution aur 11. Expected output

```text
path=primary reply=primary answer
```

(2 failures → retry → success; agar 3+ failures hote to path=`fallback(...)` dikhta.)

## 12. Practical application

- Project 02 gateway: resilience stack built-in; Capstone me full observability.
- SLO example: chat p95 < 4s, availability 99.5%, cost/day budget alert.
- Incident playbook: dashboards → trace request_id → root-cause stage → mitigation
  (breaker/fallback/rate-limit adjust).

## 13. Common mistakes

- **Retry sab kuch par** — 401 pe retry loop = key abuse; transient-only.
- **Jitterless backoff** — synchronized retry storms recovery par.
- **Circuit breaker har-app-instance alag** — distributed state (Redis) for real
  deployments.
- **Cost monitoring sirf bill se** — per-call usage logging + budgets; bill late
  signal hai.
- **Evals sirf releases pe** — nightly drift detection bhi (provider-side model updates).

## 14. Performance aur security

- **Performance:** connection pooling, streaming, caching layers, routing; capacity
  planning (concurrency limits per provider quota).
- **Security:** logs/traces me PII/secrets redaction; trace access control; fallback
  responses me data leakage check ([security chapter](ai-security.md)).

## 15. Exercises

1. Breaker ko open-state me force karo — fallback bypass verify karo.
2. Retry storm simulation: 100 parallel callers, jitter on/off — recovery pattern dekho.
3. Token budget middleware likho: per-user daily limit → 429 with reset info.
4. Ek metrics mini-dashboard: mock usage logs se p95 + cost/day compute.

**Answers:** 2 — without jitter synchronized waves dikhti hain; with jitter spread.
4 — sort latencies, p95 = 95th percentile index; cost groupby day.

## 16. Interview Questions

**Q1. LLM call ka production-grade resilience design?**
*Answer:* Timeouts (connect+read), transient-only retries with exponential backoff +
jitter + Retry-After, circuit breaker (fast-fail during incidents), fallback model /
graceful degradation, idempotency for side-effectful operations, per-user rate limits.

**Q2. Observability for AI apps — kya measure karte ho?**
*Answer:* Per-stage latency percentiles, error taxonomy rates, token cost (per user/
endpoint/day), cache hit rates, quality signals (eval scores, feedback, refusal rate) —
correlated via request_id + traces.

**Q3. Cost optimisation levers?**
*Answer:* Model routing (cheap-first), context trimming/summarization, prompt caching,
response caching for deterministic paths, batching for offline work, token budgets per
user. Har optimization apply karne se pehle golden evaluation baseline lock karo taaki sasta model ya aggressive prompt trimming silently accuracy collapse na kare.

**Q4. Regression gate kaise kaam karta hai?**
*Answer:* Golden dataset + automated eval on every prompt/model/chunk change in CI;
metrics vs baseline compare; threshold se neeche = deploy blocked. Nightly drift runs
provider updates ke liye.

## 17. Quick Revision

- Timeout + transient-retry (backoff+jitter) + breaker + fallback = baseline stack.
- Streaming + caching + routing = latency/cost levers.
- Golden-set regression gates + nightly drift = quality safety net.
- Observability: logs (redacted), metrics (latency/cost/errors/quality), traces.

<div class="atlas-quiz" data-title="Quick Quiz — Production AI & LLMOps">
<div class="atlas-quiz-body"></div>
<script type="application/json">
{
  "questions": [
    {
      "q": "LLM API gateway me Circuit Breaker pattern kis problem ko prevent karta hai?",
      "options": [
        "Tokenization mistakes ko",
        "Downstream provider outage ke dauran failing requests ko continuously send karke cascading failures aur latency spikes rokna",
        "CSS theme reset ko",
        "Git merge conflicts ko"
      ],
      "answer": 1,
      "explain": "Circuit breaker repeated upstream failures ke baad temporarily fail-fast karta hai (ya fallback route trigger karta hai) taaki threadsexhaust na hon."
    },
    {
      "q": "Production AI observability me ek single user request ke saare steps (retrieval -> rerank -> LLM -> tool call) ko correlate karne ke liye kya attach kiya jaata hai?",
      "options": [
        "Random font size",
        "Request ID / Trace ID aur structured span metrics (latency, token usage, cost)",
        "User ka plaintext password",
        "Whole vector database dump"
      ],
      "answer": 1,
      "explain": "Distributed tracing (Trace ID + Spans) har stage ki exact latency, token consumption, aur failure root-cause pinpoint karti hai."
    }
  ]
}
</script>
</div>

## 18. Related Chapters & References

- [AI Security](ai-security.md) — next · [RAG Evaluation](../rag/evaluation-production.md) ·
  [Docker & CI/CD](../devops/docker-cicd.md)

**References** (verified 2026-12-18):
- Google SRE book (SLOs, circuit breaking concepts) — [sre.google/sre-book](https://sre.google/sre-book/table-of-contents/)
- OpenTelemetry — [opentelemetry.io/docs](https://opentelemetry.io/docs/)
- LangSmith tracing — [docs.smith.langchain.com](https://docs.smith.langchain.com/)
