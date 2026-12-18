---
title: NVIDIA Chat, Streaming & Tools
---

# NVIDIA Chat, Streaming & Tools — Full Client Engineering

## 1. Introduction

Pehle chapter me pehli call ki. Ab **engineering-grade client** banate hain: streaming
(SSE) parser, structured output, tool calling, embeddings, aur complete error handling —
saare features jo production AI apps me roz use hote hain. Yeh chapter ka client pattern
Project 02 (NVIDIA LLM Gateway) ka core bhi hai.

## 2. Why does this exist?

Demo code me `requests.post` kaafi hai. Production me: stream mid-way toot sakti hai,
tool calls parse karne padte hain, embeddings batch karne hote hain, aur har error type ka
alag response chahiye. Yeh chapter "working" se "reliable" ka bridge hai.

## 3. Learning objectives

- Streaming client (SSE parse + generator interface)
- Structured output with schema + validation
- Tool calling ka complete round-trip
- Embedding calls ka batch pattern
- Full error handling + mockable design (testing ke liye)

## 4. Prerequisites

[NVIDIA Setup](nvidia-setup.md) + [Advanced Python](../python/advanced-python.md) (generators,
context managers).

## 5. Conceptual explanation

### Streaming client — SSE parsing in practice

```text
HTTP response (stream=true):
data: {"id":..., "choices":[{"delta":{"content":"RAG"}}]}\n\n
data: {"id":..., "choices":[{"delta":{"content":" = "}}]}\n\n
data: [DONE]\n\n
```

Parser rules: (1) lines me split — `data: ` prefix strip; (2) `[DONE]` terminator;
(3) **buffer incomplete lines** (network chunks mid-JSON cut kar sakte hain); (4)
`delta.content` may be absent (role-only chunks, tool-call chunks) — defensive `.get()`;
(5) `usage` aksar final chunk me aata hai (jab provider streaming me usage include kare —
verify per provider docs).

### Structured output

Do approaches ([prompt engineering](../generative-ai/prompt-engineering.md) me detail):
(1) prompt-level JSON + Pydantic validate + repair loop; (2) provider-supported
constrained decoding (model page par verify karo ki tumhara selected model structured
output / JSON mode support karta hai — catalog page hi source of truth hai).

### Tool calling round-trip

```text
Request:  tools=[{"type":"function","function":{"name":"get_weather",
                   "description":"Current weather for a city",
                   "parameters":{"type":"object","properties":{
                       "city":{"type":"string"}},"required":["city"]}}}]
Response: finish_reason="tool_calls",
          choices[0].message.tool_calls=[{"id":..,"function":{"name":"get_weather",
                                             "arguments":"{\"city\": \"Delhi\"}"}}]
You:      execute get_weather("Delhi") locally
Next:     messages + {role:"tool", tool_call_id:.., content:"32°C clear"}
Final:    assistant answer uses the tool result
```

Important: `arguments` **JSON string** hota hai — parse karna padta hai. Aur tool result
message me `tool_call_id` match karna hota hai.

### Embeddings

OpenAI-compatible `/v1/embeddings` endpoint (jab catalogue me available ho — verify):

```json
{"model": "<embedding-model-id>", "input": ["text one", "text two"]}
```

Response: `data[i].embedding` — float list. Batch input array se ekonomical hota hai.
[Vector databases chapter](../databases/vector-databases.md) me storage/search side hai.

### Mockable client design

Production client ka dependency-injection shape:

```python
class ChatTransport(Protocol):
    def chat(self, payload: dict) -> dict: ...
    def stream(self, payload: dict) -> "Iterator[dict]": ...
```

Real HTTP transport + MockTransport (tests) — same interface. **CI me kabhi real API key
nahi** — mocked tests fast + free + deterministic ([testing chapter](../python/python-engineering.md)).

## 6. Internal working

SSE over HTTP/1.1 chunked transfer — server har event ke baad flush; client-side read
loop `iter_lines` (httpx/requests) use karta hai. Backpressure: consumer slow ho to TCP
buffer bharta hai — streaming generators me `yield` cadence natural throttle hai.

## 7. Visual explanation

```mermaid
stateDiagram-v2
    [*] --> Streaming
    Streaming --> ParsingChunk: delta.content received
    ParsingChunk --> Streaming: append + yield
    Streaming --> ToolCall: finish_reason=tool_calls
    ToolCall --> Executing: run tool locally
    Executing --> Streaming: append tool msg, second request
    Streaming --> Done: [DONE] received
    Streaming --> Error: 429/5xx/timeout
    Error --> Streaming: retry (transient only)
    Done --> [*]
```

**Diagram kya batata hai:** ek streaming-with-tools call ki state machine — normal flow,
tool round-trip, aur error-retry paths. Production clients yeh states explicitly handle
karte hain.

## 8. Code demonstration — complete client (mock transport ke saath runnable)

```python
# nvidia_client.py — production-shape client; MockTransport se bina key ke bhi testable
import json
from collections.abc import Iterator
from typing import Protocol

class ChatTransport(Protocol):
    def chat(self, payload: dict) -> dict: ...
    def stream(self, payload: dict) -> Iterator[str]: ...

class MockTransport:
    """Deterministic fake — CI/tests ke liye (koi key, koi network nahi)."""
    def chat(self, payload: dict) -> dict:
        user = payload["messages"][-1]["content"]
        tools = payload.get("tools")
        if tools:
            return {"choices": [{"message": {"role": "assistant", "content": "",
                "tool_calls": [{"id": "call_1", "type": "function", "function":
                {"name": "get_weather", "arguments": json.dumps({"city": "Delhi"})}}]},
                "finish_reason": "tool_calls"}], "usage": {"total_tokens": 42}}
        return {"choices": [{"message": {"role": "assistant",
                "content": f"MOCK-ANSWER: {user[:30]}"}, "finish_reason": "stop"}],
                "usage": {"prompt_tokens": 12, "completion_tokens": 9, "total_tokens": 21}}

    def stream(self, payload: dict) -> Iterator[str]:
        text = self.chat(payload)["choices"][0]["message"]["content"]
        for i in range(0, len(text), 5):
            yield text[i:i+5]

def stream_chat(transport: ChatTransport, payload: dict) -> Iterator[str]:
    """SSE stream ko token pieces me yield karta hai."""
    for piece in transport.stream(payload):
        if piece:
            yield piece

def run_tool_call(transport: ChatTransport, payload: dict, tools_impl: dict) -> str:
    """Tool-calling round trip: model decision → local execute → second request."""
    first = transport.chat(payload)
    msg = first["choices"][0]["message"]
    if first["choices"][0].get("finish_reason") != "tool_calls":
        return msg.get("content", "")
    followup = dict(payload)
    messages = list(payload["messages"])
    messages.append(msg)                              # assistant tool_call message
    for tc in msg.get("tool_calls", []):
        name = tc["function"]["name"]
        args = json.loads(tc["function"]["arguments"])
        result = tools_impl[name](**args)
        messages.append({"role": "tool", "tool_call_id": tc["id"],
                         "content": json.dumps(result)})
    followup["messages"] = messages
    second = transport.chat(followup)
    return second["choices"][0]["message"].get("content", "")

if __name__ == "__main__":
    transport = MockTransport()
    payload = {"model": "demo-model", "messages": [{"role": "user", "content": "Delhi ka weather?"}]}
    print("stream:", " | ".join(stream_chat(transport, payload)))

    tools_impl = {"get_weather": lambda city: {"city": city, "temp_c": 32, "cond": "clear"}}
    print("tool flow:", run_tool_call(transport, payload, tools_impl))
```

## 9. Line-by-line explanation

- `ChatTransport(Protocol)` — structural interface: real HTTP transport bhi yehi satisfy
  karega; tests me mock inject ([OOP chapter](../python/oop.md) ka protocol pattern).
- Mock ka tool-call branch — real provider response shape mimic karta hai (finish_reason,
  JSON-string arguments) — parse logic realistic rehta hai.
- `messages.append(msg)` — assistant ka tool_call message conversation me **wapas** jaata
  hai (provider ko context chahiye kaunsa call kis result se joda hai).
- `tool_call_id` matching — multi-tool calls me association clear rehta hai.

## 10. Execution aur 11. Expected output

```text
stream: MOCK- | ANSWE | R: De | lhi k | a wea | ther?
tool flow: MOCK-ANSWER: Delhi ka weather?   (mock ka scripted second response)
```

Real transport ke saath same calls live tokens stream karti hain — code change sirf
transport swap hai.

## 12. Practical application

- **Project 02 gateway:** yeh client + FastAPI streaming endpoints.
- **RAG apps:** embedding batching + retrieval + grounded streaming answers.
- **Agents:** tool registry + round-trip loop ([agents](../agentic-ai/agent-fundamentals.md))
  isi pattern ka generalisation hai.

## 13. Common mistakes

- **Partial SSE lines parse karna buffer ke bina** — mid-chunk JSON parse error;
  buffer + split("\n\n") discipline.
- **`arguments` ko dict maan lena** — string hai, `json.loads` chahiye.
- **tool_call_id na match karna** — multi-turn tool flows me provider validation fail.
- **Model page verify na karna tool-calling ke liye** — har model tools support nahi
  karta; catalog page hi truth hai.
- **Embeddings ko batch na karna** — per-item calls = latency + rate-limit pain.

## 14. Performance aur security

- **Performance:** streaming se perceived latency; async client (httpx.AsyncClient) se
  high concurrency ([async chapter](../python/async-concurrency.md)); embedding batching;
  connection reuse.
- **Security:** tool arguments validate karo (model output = untrusted input!) — path
  traversal/SQLi in tool args possible; tool permissions least-privilege
  ([security chapter](../production-ai/ai-security.md)).

## 15. Exercises

1. `MockTransport` me 429 fail-then-succeed inject karo + retry wrapper
   ([pattern](../generative-ai/llm-api-fundamentals.md)) — test verify karo.
2. Real NVIDIA streaming call karo — tokens live print (T≈0.2).
3. Structured output: JSON-only prompt + Pydantic validate + repair loop — 3 test cases.
4. Multi-tool test: do tools, model dono me se select kare (mock me hardcode) —
   round-trip verify.
5. Embedding batching helper likho: list of texts → batched calls → single list of
   vectors (semaphore-bounded).

**Answers:** 3 — failure case me "PREVIOUS OUTPUT INVALID" retry; 5 —
`asyncio.Semaphore(5)` + `gather` ([async chapter](../python/async-concurrency.md)).

## 16. Interview Questions

**Q1. Streaming response ka client-side engineering?**
*Answer:* SSE line parsing with buffer, delta extraction, terminator check, generator
interface for UI consumption, mid-stream error handling (partial content + error event),
timeout on idle reads.

**Q2. Tool calling me kya validate karna chahiye?**
*Answer:* arguments JSON parse + schema validation (model output untrusted hai), tool
name known hai?, permissions (kaunsa tool kis user ke liye allowed), output size limits,
aur execution timeouts. Tool result conversation me sahi tool_call_id ke saath wapas.

**Q3. Embedding calls ko production-grade kaise banate ho?**
*Answer:* Batching + bounded concurrency, retry/backoff on 429/5xx, deterministic error
taxonomy, dimension validation (expected dim), cache repeated texts, aur eval —
retrieval quality per embedding model. Asymmetric NIM embedding models par index time `input_type='passage'` aur search time `input_type='query'` explicitly pass karna zaroori hai warna scores distort hote hain.

**Q4. Mock-based testing kyun prefer karte ho CI me?**
*Answer:* Deterministic, fast, free (no billing), network-independent. Real-API tests
staging me scheduled/optional — live integration verification ke liye. Pure mocks live API schema drift miss kar sakte hain — jaise empty `choices: []` SSE frames — isliye mock unit suites ke saath opt-in `@pytest.mark.live` smoke tests pair karo.

## 17. Quick Revision

- Transport protocol + DI = testable client; mock me real response shapes mimic karo.
- SSE: buffer + `data:` strip + `[DONE]`; defensive `.get()` on deltas.
- Tools: JSON-string args parse + validate; tool message + id matching; verify model
  support in catalog.
- Embeddings batch + dimension checks; errors transient-only retry.

<div class="atlas-quiz" data-title="Quick Quiz — NVIDIA API & NIM">
<div class="atlas-quiz-body"></div>
<script type="application/json">
{
  "questions": [
    {
      "q": "NVIDIA hosted NIM APIs ke liye `NVIDIA_API_KEY` aur model config store karne ka safe tareeka kya hai?",
      "options": [
        "Git-committed Python files aur client-side JS me hardcode karna",
        "Environment variables / untracked `.env` file me rakhna aur `.env.example` template commit karna",
        "URL query parameter me bhejna",
        "Markdown chapter me paste kar dena"
      ],
      "answer": 1,
      "explain": "Secrets kabhi Git ya browser JS me nahi jaane chahiye; `.env` ko `.gitignore` me rakho aur server-side env vars load karo."
    },
    {
      "q": "Streaming chat completions (`stream=True`) use karne ka sabse bada UX benefit kya hai?",
      "options": [
        "Total billing cost 0 ho jaati hai",
        "Time-to-First-Token (TTFT) low lagta hai kyunki tokens SSE chunks me turant display hote rehte hain",
        "Model training automatic ho jaati hai",
        "401 authentication bypass ho jaata hai"
      ],
      "answer": 1,
      "explain": "SSE streaming me user ko poore response generate hone ka wait nahi karna padta, perceived latency dramatically improve hoti hai."
    }
  ]
}
</script>
</div>

## 18. Related Chapters

- [NVIDIA Setup](nvidia-setup.md) — config foundation
- [FastAPI AI APIs](../fastapi/ai-apis-fastapi.md) — endpoints banao
- [Agent Fundamentals](../agentic-ai/agent-fundamentals.md) — tools ka agent-scale form

## 19. References

- NVIDIA LLM APIs — [docs.api.nvidia.com/nim/reference/llm-apis](https://docs.api.nvidia.com/nim/reference/llm-apis) (verified 2026-12-18)
- NVIDIA catalog (per-model pages) — [build.nvidia.com](https://build.nvidia.com/) (verified 2026-12-18)
- httpx streaming — [python-httpx.org/quickstart/#streaming-responses](https://www.python-httpx.org/quickstart/) (verified 2026-12-18)
