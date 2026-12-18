---
title: LLM API Fundamentals
---

# LLM API Fundamentals — Messages, Streaming, Errors aur Cost

## 1. Introduction

Har LLM provider ka API (NVIDIA NIM, OpenAI, Anthropic, local Ollama) aaj ek common shape
follow karta hai: **OpenAI-compatible chat completions**. Is chapter me us shape ko
master karte hain — messages/roles, streaming (SSE), token accounting, aur engineering
grade error handling. Yeh skills direct [NVIDIA chapter](../nvidia-nim/nvidia-setup.md) me
use hongi.

## 2. Why does this exist?

LLM call "simple HTTP request" lagti hai, lekin production me: streams mid-failure hote
hain, rate limits aate hain, costs runaway ho jaate hain, timeouts hang karte hain, token
counts budget tod dete hain. API layer ko **engineering discipline** ke saath likhna hi
difference hai between demo aur product.

## 3. Learning objectives

- Chat completions ka request/response anatomy (messages, roles, params)
- Streaming (SSE) ka client-side parsing
- Token usage tracking + cost calculation
- Error taxonomy: 401/403/429/5xx/timeout/connection — har ek ka handling
- Retry with exponential backoff + timeouts + idempotency basics

## 4. Prerequisites

[Networking & Web](../computer-science/networking-web.md) + [Advanced Python](../python/advanced-python.md) (generators).

## 5. Conceptual explanation

### Request anatomy — OpenAI-compatible

```json
{
  "model": "meta/llama-3.1-70b-instruct",
  "messages": [
    {"role": "system", "content": "Tum ek precise technical assistant ho."},
    {"role": "user", "content": "RAG ek line me explain karo."},
    {"role": "assistant", "content": "..."},
    {"role": "user", "content": "Ab Hindi me do."}
  ],
  "temperature": 0.2,
  "top_p": 0.9,
  "max_tokens": 512,
  "stream": false
}
```

- **system:** behaviour/rules set karta hai (model ko identity + constraints).
- **user:** human input. **assistant:** model ke pichle outputs — conversation state
  **client-side** hota hai (API stateless; poora history har call me bhejte hain).
- Params: temperature/top-p ([LLM fundamentals](../deep-learning/llm-fundamentals.md) me
  mechanism), `max_tokens` output cap, `stream` SSE mode.

### Response anatomy (non-streaming)

```json
{
  "id": "cmpl-...",
  "choices": [
    {"index": 0,
     "message": {"role": "assistant", "content": "RAG retrieved context + LLM generation."},
     "finish_reason": "stop"}
  ],
  "usage": {"prompt_tokens": 34, "completion_tokens": 11, "total_tokens": 45}
}
```

`finish_reason`: `stop` (natural end / stop sequence), `length` (max_tokens hit —
truncated!), `tool_calls` (function calling). **Truncation ko explicitly handle karo** —
`length` ka ignore karna classic bug hai.

### Streaming — Server-Sent Events

`"stream": true` → response ek token stream hai (SSE format):

```text
data: {"choices":[{"delta":{"content":"RAG"}}]}
data: {"choices":[{"delta":{"content":" = retrieval"}}]}
data: [DONE]
```

Client `delta.content` pieces ko append karta hai. Perceived latency dramatically kam —
pehla token ~1s me. Parse pattern: line-by-line, `data: ` prefix strip, JSON parse,
`[DONE]` check.

### Token usage aur cost

`usage` se cost calculate: `cost = prompt_tokens × input_price + completion_tokens ×
output_price` (prices per-million-tokens market me standard unit hote hain). **Har call
log karo** — [production chapter](../production-ai/reliability-observability.md) me cost
dashboards isi data se bante hain. Context bade hote hain to prompt_tokens dominate
karta hai — history trimming + caching ka design yahin se aata hai.

### Error taxonomy — engineering responses

| Error | Matlab | Response |
|---|---|---|
| 401/403 | Invalid/missing key ya permission | Fail fast — config bug, retry na karo |
| 429 | Rate limit | Respect `Retry-After`; exponential backoff + jitter |
| 500/502/503/504 | Server-side issue | Backoff retry (limited attempts) |
| Timeout | Slow/hung | Timeout set karo; retry optional (idempotency soch ke) |
| Connection error | Network down | Backoff + circuit breaker eventually |

**Golden rules:** (1) har call ka **timeout**; (2) retries sirf **transient** errors par
(429/5xx/network), 401 par kabhi nahi; (3) backoff **with jitter** (thundering herd
prevention); (4) retry me idempotency — LLM calls naturally idempotent hain (same request
→ new completion, no side effects) — lekin billing double ho sakti hai, isliye max
attempts limit.

## 6. Internal working

HTTP clients (requests/httpx) connection pooling karte hain — session reuse karo (per-call
new connection = TLS handshake overhead). SSE = HTTP chunked response; client buffering
`iter_lines` se stream karta hai. JSON parsing har delta chunk par hota hai — partial-line
handling buffer ke saath karo (chunk boundaries words ke beech cut kar sakte hain).

## 7. Visual explanation

```mermaid
sequenceDiagram
    participant C as Client (your code)
    participant P as Provider API

    C->>P: POST /v1/chat/completions (stream=true, Bearer key)
    P-->>C: data: {"delta": {"content": "Hel"}}
    P-->>C: data: {"delta": {"content": "lo!"}}
    P-->>C: data: {"usage": {...}}
    P-->>C: data: [DONE]
    Note over C: Timeout active + errors → backoff/retry
```

## 8. Code demonstration — production-grade client pattern

```python
# llm_client_demo.py — mock transport ke saath real client logic (no keys needed)
import json, time, random
from typing import Iterator

class LLMError(Exception): pass
class LLMAuthError(LLMError): pass
class LLMRateLimitError(LLMError):
    def __init__(self, message, retry_after=None):
        super().__init__(message); self.retry_after = retry_after
class LLMServerError(LLMError): pass

class MockTransport:
    """Fake provider — tests me real API ki jagah (Part 07 me real HTTP version)."""
    def __init__(self, fail_first_n: int = 0):
        self.calls, self.fail_first_n = 0, fail_first_n
    def chat(self, payload: dict) -> dict:
        self.calls += 1
        if self.calls <= self.fail_first_n:
            raise LLMRateLimitError("429 too many requests", retry_after=1)
        return {"choices": [{"message": {"role": "assistant",
                "content": f"echo:{payload['messages'][-1]['content']}"},
                "finish_reason": "stop"}],
                "usage": {"prompt_tokens": 10, "completion_tokens": 5, "total_tokens": 15}}

def chat_with_retry(transport, payload: dict, max_attempts: int = 3):
    """Retry with exponential backoff + jitter — production pattern."""
    delay = 0.25
    for attempt in range(1, max_attempts + 1):
        try:
            return transport.chat(payload)
        except LLMAuthError:
            raise                                    # config error: retry useless
        except (LLMRateLimitError, LLMServerError, TimeoutError) as e:
            if attempt == max_attempts:
                raise
            wait = getattr(e, "retry_after", None) or delay
            time.sleep(wait + random.uniform(0, 0.1))   # + jitter
            delay *= 2
    raise LLMError("unreachable")

def stream_tokens(transport, payload) -> Iterator[str]:
    """Streaming iterator — SSE pattern ka mock equivalent."""
    resp = chat_with_retry(transport, payload)
    text = resp["choices"][0]["message"]["content"]
    for piece in (text[i:i+3] for i in range(0, len(text), 3)):   # token-like chunks
        yield piece

if __name__ == "__main__":
    transport = MockTransport(fail_first_n=1)     # pehli call 429 fail karegi
    payload = {"model": "demo", "messages": [{"role": "user", "content": "RAG kya hai?"}]}
    result = chat_with_retry(transport, payload)
    print("answer:", result["choices"][0]["message"]["content"])
    print("usage:", result["usage"])
    print("stream:", " | ".join(stream_tokens(transport, payload)))
```

## 9. Line-by-line explanation

- Exception hierarchy — callers specific handling kar sakte hain (401 ≠ 429).
- `chat_with_retry` — sirf transient errors par backoff; `retry_after` header respect;
  jitter add (sab clients ek saath retry na karein).
- `stream_tokens` — generator interface: caller `for piece in stream` kare, UI turant
  render kare. Real code me yeh `iter_lines()` SSE parser hota hai.
- Mock transport — **bina API key ke** retry/streaming logic testable; Project 02 me
  pytest isi pattern se real tests chalate hain.

## 10. Execution aur 11. Expected output

```text
answer: echo:RAG kya hai?
usage: {'prompt_tokens': 10, 'completion_tokens': 5, 'total_tokens': 15}
stream: ech | o:R | AG  | kya |  ha | i?
```

(Note: pehli call fail hui, backoff, doosri call success — retry pipeline live.)

## 12. Practical application

- Yehi client pattern [NVIDIA chapter](../nvidia-nim/nvidia-setup.md) me real `httpx` ke
  saath banta hai.
- Cost tracking: `usage` ko DB me log → dashboards + budget alerts.
- Streaming UX: FastAPI `StreamingResponse` + frontend SSE reader.

## 13. Common mistakes

- **Timeout na dena** — hung requests worker threads ko kabza kar lete hain.
- **401 par retry** — useless + alarm noise; config fix chahiye.
- **`finish_reason: length` ignore** — truncated JSON/answers; explicitly detect karo.
- **Jitterless backoff** — server recovery par synchronized retry storm.
- **`usage` ignore** — cost blind spots; bill surprise aata hai.

## 14. Performance aur security

- **Performance:** session/connection reuse; streaming se perceived latency; prompt
  caching (jab provider offer kare) repeated system prompts ke liye.
- **Security:** keys sirf server-side env vars se; provider errors ko client ko raw
  expose mat karo (sanitise); per-user rate limiting apne gateway pe bhi
  ([security chapter](../production-ai/ai-security.md)).

## 15. Exercises

1. `MockTransport` me 3 consecutive 429 fail karo — max_attempts=2 pe error propagate
   hona chahiye.
2. Streaming parser likho jo SSE lines (`data: {...}\n\n`) parse kare — partial lines
   buffer handle karke.
3. Cost function: `estimate_cost(usage, input_price, output_price)` likho aur test karo.
4. Timeout simulation: transport me `time.sleep(5)` daalo aur 1s timeout se fail verify.

**Answers:** 2 — buffer accumulate + split on "\n\n"; incomplete tail rakh ke agle chunk
se join. 3 — `prompt/1e6*in_price + completion/1e6*out_price`. 4 —
`httpx.Timeout(1.0)` ya socket timeout → `TimeoutError` path retry karta hai.

## 16. Interview Questions

**Q1. LLM API error handling ka production approach?**
*Answer:* Timeout always; exception taxonomy (auth/ratelimit/server/network); retry with
exponential backoff + jitter sirf transient errors pe; 429 pe Retry-After respect; max
attempts + circuit breaker downstream protection; fallback model option.

**Q2. Streaming kaise implement karte ho?**
*Answer:* SSE: `stream=true`, `iter_lines` parser, `data:` prefix strip, JSON delta parse,
buffer for partial lines, `[DONE]` terminator; client ko generator/FastAPI
StreamingResponse se forward. Errors mid-stream ko handle karna (already-sent content +
final error event) design point hai.

**Q3. Token cost kaise track/control karte ho?**
*Answer:* Usage field log per call (DB), aggregate dashboards, per-user budgets, context
trimming, prompt caching, model routing (cheap model for easy tasks). Cost regression test
eval pipeline me.

**Q4. `finish_reason: length` ka matlab aur handling?**
*Answer:* Output max_tokens se cut hua. Handling: detect + (a) user ko explicitly batao,
(b) continuation request, (c) structured outputs me parse-fail → repair/retry. Production gateways me silent truncation users ko incomplete JSON ya cut-off legal disclaimers dikha sakti hai — metrics me `length_truncation_rate` alert lagao.

## 17. Quick Revision

- OpenAI-compatible shape = messages/roles + params; state client-side.
- Stream = SSE deltas; parse line-by-line with buffer.
- Errors: 401 fail-fast; 429/5xx/network → backoff+jitter+max attempts.
- Usage tracking → cost control; truncation (`length`) explicit handle.

<div class="atlas-quiz" data-title="Quick Quiz — LLM API Fundamentals">
<div class="atlas-quiz-body"></div>
<script type="application/json">
{
  "questions": [
    {
      "q": "OpenAI-compatible Chat Completions API me messages array me standard three roles kaunse hote hain?",
      "options": [
        "admin, guest, bot",
        "system, user, assistant",
        "input, output, error",
        "prompt, response, memory"
      ],
      "answer": 1,
      "explain": "Chat APIs system (behavior instructions), user (query/input), aur assistant (model reply / few-shot examples) roles use karti hain."
    },
    {
      "q": "Agar LLM API se HTTP 429 (Too Many Requests) error aaye, to production client ko kya karna chahiye?",
      "options": [
        "Infinite tight while loop me bina delay ke retry karna chahiye",
        "Exponential backoff with jitter aur Retry-After header respect karke bounded retries karne chahiye",
        "API key frontend JavaScript me move kar deni chahiye",
        "Timeout 0 second set kar dena chahiye"
      ],
      "answer": 1,
      "explain": "Rate-limit (429) errors par bounded retries + exponential backoff + jitter server overload aur thundering herd se bachate hain."
    }
  ]
}
</script>
</div>

## 18. Related Chapters

- [Prompt Engineering](prompt-engineering.md) — message content design
- [NVIDIA Setup](../nvidia-nim/nvidia-setup.md) — real provider ke saath
- [Reliability](../production-ai/reliability-observability.md) — full resilience stack

## 19. References

- OpenAI API reference (compatibility shape) — [platform.openai.com/docs/api-reference/chat](https://platform.openai.com/docs/api-reference/chat) (verified 2026-12-18)
- NVIDIA NIM API — [docs.api.nvidia.com/nim/reference/llm-apis](https://docs.api.nvidia.com/nim/reference/llm-apis) (verified 2026-12-18)
- httpx — [python-httpx.org](https://www.python-httpx.org/) (verified 2026-12-18)
