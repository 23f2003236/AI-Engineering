---
title: Networking & Web
---

# Networking & Web — HTTP, REST aur Request Lifecycle

## 1. Introduction

Bhai, ek hard truth se shuru karte hain: **AI Engineering mein aaj tum jo bhi kaam karoge,
wo 90% HTTP calls hain.** LLM se baat karna? HTTP request. Vector database se query karna?
HTTP request. Frontend ko response dena? HTTP response. Isliye yeh chapter book ka sabse
high-leverage foundation chapters me se hai — ise rush mat karna.

## 2. Why does this exist?

Maan lo tum browser me type karte ho: `chat.myapp.com`. Uske peeche kya hota hai? Browser
ek naam ko IP address me convert karta hai (DNS), us IP se TCP connection banata hai, HTTP
request bhejta hai, server process usse handle karta hai, response aata hai, browser render
karta hai. Har layer ka ek kaam hai aur ek problem hai jo wo solve karta hai. Yeh lifecycle
samajh gaye to LLM APIs, streaming, auth, rate limits — sab kuch natural lagne lagega.

## 3. Learning objectives

- Client-server architecture aur request-response lifecycle
- HTTP methods, status codes, headers, cookies vs sessions
- JSON aur REST API design
- DNS, TCP/IP basics — kaafi detail me ke interviews me confident raho
- Authentication (kaun ho tum) vs Authorization (kya kar sakte ho)

## 4. Prerequisites

[Computer Fundamentals](computer-fundamentals.md) — processes aur networking stack ka basic idea.

## 5. Conceptual explanation

### Client-server architecture

Client (browser, mobile app, ya tumhara Python script) **request** bhejta hai; server usse
process karke **response** deta hai. Server hamesha available rehta hai (listen karta hai ek
port par), client request start karta hai. AI apps me ek typical chain hoti hai:

```mermaid
sequenceDiagram
    participant U as User (Browser)
    participant FE as Frontend / SPA
    participant API as FastAPI Backend
    participant LLM as NVIDIA NIM API
    participant VDB as Vector DB

    U->>FE: Question type karta hai
    FE->>API: POST /chat (JSON) + JWT token
    API->>VDB: Vector search (relevant chunks)
    VDB-->>API: Top-k documents
    API->>LLM: POST /v1/chat/completions (Bearer key)
    LLM-->>API: Generated answer (SSE stream)
    API-->>FE: Streamed answer
    FE-->>U: Answer render
```

**Diagram kya batata hai:** tumhari app (API) ek orchestrator hai — vector DB se context
leta hai, LLM ko bhejta hai, aur user ko stream karta hai. Har arrow ek HTTP/TLS call hai.
Yehi diagram [RAG introduction](../rag/rag-introduction.md) me phir aayega — ab sirf
"transport" perspective se.

### HTTP aur HTTPS

HTTP ek text-based protocol hai: `method`, `path`, `headers`, `body` (request me), aur
`status`, `headers`, `body` (response me). **HTTPS = HTTP + TLS encryption** — wire par data
encrypted hota hai. Production me HTTP-only kahin nahi chalega; certificates Let's Encrypt
se free milte hain ([Part 15](../devops/docker-cicd.md) me deployment me use karenge).

### HTTP methods — verbs jo intent batate hain

| Method | Matlab | Idempotent? | Example |
|---|---|---|---|
| GET | Data padho | Haan | `GET /documents/42` |
| POST | Naya resource banao | Nahi | `POST /chat` |
| PUT | Replace karo (full) | Haan | `PUT /documents/42` |
| PATCH | Partial update | Nahi (usually) | `PATCH /documents/42` |
| DELETE | Hatao | Haan | `DELETE /documents/42` |

**Idempotent** ka matlab: same request 100 baar bhejo, result waise hi rahe. Retry logic me
yeh concept critical hai — [Part 14](../production-ai/reliability-observability.md) me hum
idempotency keys padhenge.

### Status codes — response ki zubaan

- **2xx success:** `200 OK`, `201 Created`, `204 No Content`.
- **3xx redirect:** `301 permanent`, `302 temporary`.
- **4xx tumhari galti (client):** `400 Bad Request` (invalid body), `401 Unauthorized`
  (auth nahi/marakha), `403 Forbidden` (auth hai, permission nahi), `404 Not Found`,
  `429 Too Many Requests` (rate limit — LLM APIs se jhagda hoga isi se!), `422 Unprocessable`
  (FastAPI validation ka favourite).
- **5xx unki galti (server):** `500 Internal Error`, `502 Bad Gateway`, `503 Service
  Unavailable`, `504 Gateway Timeout`.

**401 vs 403 interview favourite hai:** 401 = "main tumhe identify nahi kar paa raha" (login
nahi hai/bad token). 403 = "tum kon ho pata hai, lekin ye action allowed nahi".

### Headers, cookies, sessions

Headers = metadata: `Content-Type: application/json`, `Authorization: Bearer <token>`,
`Retry-After: 30`, `Accept-Encoding: gzip`. **Cookies** browser ke client-side storage me
rahte hain aur har request ke saath automatically jaate hain (browser apps me sessions inhi
se bante hain). **Session** = server-side state jo client ko ek session id se identify hota
hai. API-first AI apps usually **token-based stateless auth** use karti hain (JWT) —
[fastapi-advanced](../fastapi/fastapi-advanced.md) me hum JWT implement karenge.

### JSON — AI Engineering ki lingua franca

JSON = JavaScript Object Notation — human-readable, language-neutral. LLM request body, LLM
response body, vector DB metadata — sab JSON hai. Ek important practical detail: **JSON me
order guarantee nahi hota**, aur numbers (floats) ka precision behaviour language-specific
hoti hai — cost calculations me dhyan dena.

### REST APIs

REST = architectural style: resources (nouns) URL me, verbs HTTP methods me, statelessness
(har request self-contained), aur standard status codes. Ek well-designed REST API ko padh
sakta hai koi bhi developer:

```text
POST   /v1/chat/completions        → chat generate karo
POST   /v1/documents               → document ingest karo
GET    /v1/documents/{id}          → ek document dekho
GET    /v1/documents?status=failed&limit=50  → filter + paginate
DELETE /v1/documents/{id}          → delete
```

### DNS aur TCP/IP basics

- **IP address** = machine ka network address. **TCP** = reliable connection-oriented
  transport (packets ordered, retransmitted). HTTP TCP ke upar chalta hai; QUIC/HTTP3 UDP
  ke upar — abhi ke liye TCP model kaafi hai.
- **DNS** = phonebook: `build.nvidia.com` → IP. Browser OS resolver → recursive DNS →
  authoritative servers. DNS TTL hota hai — records cache hote hain; production me DNS
  failover isi TTL par depend karta hai.

### Authentication vs Authorization

- **Authentication (AuthN):** kaun ho tum? (API key, JWT, OAuth login)
- **Authorization (AuthZ):** kya kar sakte ho? (roles, scopes, permissions)
- **OAuth 2.0** = delegated authorization framework — "Google se login" usi par based hai.
  AI Engineering me OAuth ka common use: user ke behalf pe third-party tools access karna
  (agents me).

## 6. Internal working — ek request ka lifecycle

1. DNS lookup: `integrate.api.nvidia.com` → IP (cache check pehle).
2. TCP handshake (SYN → SYN-ACK → ACK) + TLS handshake (certificates, keys).
3. HTTP request frame bhejo: method + path + headers + body.
4. Server process request (tumhara FastAPI ya NVIDIA ka gateway) — business logic, DB,
   downstream calls.
5. Response bhejo — status + headers + body. Connection reuse hota hai (HTTP/2 keep-alive).

Latency = har step ka sum. LLM apps me response generation seconds leta hai — isliye
**streaming** use hoti hai (answer tokens aate hi aate render karne ke liye).

## 7. Visual explanation

Upar sequence diagram pura AI app ka flow dikhata hai. Ek aur mini-diagram — HTTP message
anatomy:

```text
POST /v1/chat/completions HTTP/1.1        ← request line
Host: integrate.api.nvidia.com            ← headers
Authorization: Bearer nvapi-...
Content-Type: application/json

{"model": "...", "messages": [...]}       ← body
```

## 8. Code demonstration — stdlib se HTTP request

```python
# http_demo.py — koi external library nahi, pure Python stdlib
import json
import urllib.request

url = "https://httpbin.org/post"  # echo service: jo bhejo wapas deta hai
payload = json.dumps({"question": "RAG kya hai?", "top_k": 5}).encode("utf-8")

req = urllib.request.Request(
    url,
    data=payload,
    method="POST",
    headers={"Content-Type": "application/json", "X-Request-Id": "demo-001"},
)
with urllib.request.urlopen(req, timeout=10) as resp:   # timeout hamesha!
    print("Status:", resp.status)
    body = json.loads(resp.read().decode("utf-8"))
    print("Server ne echo kiya:", body["json"])
```

## 9. Line-by-line explanation

- `json.dumps(...).encode("utf-8")` — Python dict → JSON text → bytes (HTTP body bytes me
  jaata hai).
- `headers={"Content-Type": ...}` — server ko batata hai body JSON hai. Galat content-type =
  415/400 errors.
- `urllib.request.Request(..., method="POST")` — explicit method; GET default hota hai.
- `timeout=10` — **network calls par timeout hamesha**. Bina timeout ki request hang ho
  sakti hai aur tumhara worker thread/block ho jayega.
- `with ... as resp` — response resource auto-close; connection pool reuse ke liye production
  me `requests`/`httpx` session objects use karte hain.

## 10. Execution

=== "Windows PowerShell"

    ```powershell
    python http_demo.py
    ```

=== "Linux / Bash"

    ```bash
    python3 http_demo.py
    ```

## 11. Expected output

```text
Status: 200
Server ne echo kiya: {'question': 'RAG kya hai?', 'top_k': 5}
```

## 12. Practical application

- **curl se API testing** — bina code likhe kisi bhi endpoint ko probe karo:

```bash
curl -s https://httpbin.org/get | python3 -m json.tool
```

- **Rate limit handling** — 429 aaye to `Retry-After` header respect karo; exponential
  backoff [reliability chapter](../production-ai/reliability-observability.md) me hai.
- **Debugging** — `curl -v` headers dikha deta hai; `422` aaye to response body me FastAPI
  exact field-level validation errors deta hai.

## 13. Common mistakes

- **401/403 ignore karna** — token expire hua hai ya scope missing; error message nahi, headers
  dekho.
- **POST ko idempotent samajhna** — retry on POST without idempotency key = duplicate
  payments/duplicate LLM calls (cost!).
- **Timeouts set na karna** — koi bhi HTTP client default timeout pe bharosa mat karo.
- **JSON me secrets** — API keys body/URL me nahi, `Authorization` header me jaati hain.

## 14. Performance aur security

- **Performance:** connection reuse (keep-alive), gzip, pagination (`limit/offset` ya cursor),
  caching ([fastapi-advanced](../fastapi/fastapi-advanced.md) me Redis caching hai).
- **Security:** TLS everywhere, secrets headers me, input validation server-side (trust
  client kabhi nahi), CORS ko samajh ke configure karo (wildcard `*` + credentials = galat
  combination).

## 15. Exercises

1. `curl -v https://httpbin.org/get` chalao aur DNS, TLS, headers teeno observe karke likho.
2. Upar wala `http_demo.py` chalao; phir `Content-Type` hata ke chalao — error observe karo.
3. `https://httpbin.org/status/429` pe request bhejo — status code aur response headers
   dekho. `Retry-After` header kya kehta hai?

**Answers:** 2 — httpbin 400/415 return karega ya JSON parse fail hoga (echo service
Content-Type follow karti hai). 3 — `429` status + `Retry-After` header value (seconds) —
yehi pattern LLM APIs use karti hain rate limiting pe.

## 16. Interview Questions

**Q1. 401 aur 403 me difference?**
*Answer:* 401 = authentication failure (identify nahi ho paa rahe). 403 = authenticated ho
lekin is action ki permission nahi. Security hygiene ke hisaab se kabhi kabhi unauthorized tenant resource ID par `403` ke bajay `404` return karte hain taaki attacker ID existence enumerate na kar sake.

**Q2. PUT vs PATCH?**
*Answer:* PUT full replace karta hai (idempotent), PATCH partial update. PUT missing fields
null/default kar sakta hai; PATCH sirf diye gaye fields change karta hai. AI resource updates me partial prompt config change ke liye `PATCH` natural hai, jabki idempotent full document overwrite ke liye `PUT` clean semantics deta hai.

**Q3. HTTP request ka pura lifecycle explain karo (DNS se response tak).**
*Answer:* DNS resolution → TCP handshake → TLS handshake → HTTP request → server processing
(middleware, auth, logic, downstream calls) → response status/headers/body → connection
keep-alive. Streaming responses case me body chunks me aata hai (SSE/chunked).

**Q4. REST API me pagination kaise design karoge?**
*Answer:* Simple: `?limit=50&offset=100`. Better for scale: cursor-based (`?cursor=eyJpZCI6...
`) — offset deep pages par slow hota hai aur concurrent inserts pe duplicates de sakta hai. Cursor pagination `(created_at, id)` composite keyset par O(log N) seek time deti hai, though arbitrary 'Jump to Page 50' UI skip karna padta hai.

## 17. Quick Revision

- Har LLM/AI integration = HTTP + JSON + headers + status codes.
- 429 + Retry-After = rate limiting ka standard pattern.
- AuthN = kaun; AuthZ = kya kar sakta hai.
- Timeout hamesha; secrets sirf headers me; POST idempotent nahi hota.

## 18. Related Chapters

<div class="atlas-quiz" data-title="Quick Knowledge Check — Networking & HTTP">
  <div class="atlas-quiz-body"></div>
  <script type="application/json">
  {
    "questions": [
      {
        "q": "LLM API call par 429 Too Many Requests aane par client ko kya karna chahiye?",
        "options": ["Retry-After header + exponential backoff follow karo", "Turant infinite tight loop me retry karo", "HTTP method GET me badal do"],
        "answer": 0,
        "explain": "429 rate-limit signal hai; Retry-After aur jittered exponential backoff se upstream overload nahi hota."
      },
      {
        "q": "API key / Bearer token kis jagah bhejna safe aur standard hai?",
        "options": ["Authorization HTTP header over HTTPS", "URL query string (?api_key=...)", "Frontend browser localStorage script"],
        "answer": 0,
        "explain": "URL query strings server/proxy logs aur browser history me leak hoti hain; headers over TLS standard hain."
      }
    ]
  }
  </script>
</div>

- [Git & GitHub](git-github.md) — next chapter
- [LLM API Fundamentals](../generative-ai/llm-api-fundamentals.md) — HTTP concepts ka direct apply
- [FastAPI Foundations](../fastapi/fastapi-foundations.md) — server side of the same story

## 19. References

- MDN HTTP guide — [developer.mozilla.org/en-US/docs/Web/HTTP](https://developer.mozilla.org/en-US/docs/Web/HTTP) (verified 2026-12-18)
- RFC 9110 (HTTP semantics) — [httpwg.org/specs/rfc9110.html](https://httpwg.org/specs/rfc9110.html) (verified 2026-12-18)
