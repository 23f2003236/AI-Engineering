---
title: NVIDIA Setup & First Call
---

# NVIDIA Setup & First Call — Secure Integration ka Complete Process

## 1. Introduction

Yeh chapter tumhare NVIDIA hosted inference journey ka Day-0 hai: account bananа, API key
secure karna, environment configure karna, pehli call (curl + Python dono se), aur model
selection ka disciplined process. Har step me security rule ke saath — kyunki API key
leak = credit card leak jaisa serious.

## 2. Why does this exist?

"Copy karo, chal jaata hai" tutorials me do problems hain: (1) key hardcoded rehti hai
— git me leak, (2) model ID old tutorial se aata hai — endpoint 404 deta hai. Yeh chapter
dono problems ko process se fix karta hai: **env-based secrets + verifiable catalog
selection**.

## 3. Learning objectives

- NVIDIA account + API key creation ([build.nvidia.com](https://build.nvidia.com/))
- Env vars `NVIDIA_API_KEY`, `NVIDIA_BASE_URL`, `NVIDIA_MODEL` ka setup — dono OS
- `.env` + `python-dotenv` ka secure pattern
- curl aur Python se pehli chat completion
- Model selection checklist + verification record

## 4. Prerequisites

[LLM API Fundamentals](../generative-ai/llm-api-fundamentals.md) — request anatomy clear
ho, to yeh chapter 20 minute me khatam hoga.

## 5. Conceptual explanation

### Step 1 — Account aur API key

1. [build.nvidia.com](https://build.nvidia.com/) par jao — "NVIDIA API Catalog".
2. Sign up / login (free developer account).
3. Model pages par "Get API Key" (ya profile section) se key generate karo — key
   `nvapi-...` prefix ke saath aati hai.
4. Key ko **turant** apne password manager me save karo (re-generatable hoti hai, lekin
   discipline matter karta hai).

!!! note "Hosted API key ≠ NGC personal key"
    NVIDIA ke do alag key types hote hain: **API Catalog (integrate.api.nvidia.com) ki
    `nvapi-...` hosted inference key** aur **NGC personal key** (registry/containers ke
    liye). Tumhe abhi pehli chahiye. Confusion common hai — dono ke docs pages alag hain.

!!! warning "Free tier quota-limited hai"
    Hosted free endpoints ki usage conditions aur rate limits **change ho sakti hain** —
    current terms NVIDIA ke docs/dashboard par check karo. Book kabhi nahi claim karti ki
    free usage unlimited hai. Production me paid tier ya self-hosted NIM containers plan
    karo.

### Step 2 — Environment variables (secure by design)

Tumhare projects ka contract:

```text
NVIDIA_API_KEY   = nvapi-...        (secret — sirf .env/env var, kabhi code me nahi)
NVIDIA_BASE_URL  = https://integrate.api.nvidia.com/v1   (configurable)
NVIDIA_MODEL     = <tumhara verified model id>           (configurable)
```

=== "Windows PowerShell"

    ```powershell
    # session-only
    $env:NVIDIA_API_KEY = "nvapi-xxxxxxxx"
    $env:NVIDIA_BASE_URL = "https://integrate.api.nvidia.com/v1"
    $env:NVIDIA_MODEL = "meta/llama-3.1-8b-instruct"   # catalog se VERIFY karke!
    python check_config.py
    ```

=== "Linux / Bash"

    ```bash
    export NVIDIA_API_KEY="nvapi-xxxxxxxx"
    export NVIDIA_BASE_URL="https://integrate.api.nvidia.com/v1"
    export NVIDIA_MODEL="meta/llama-3.1-8b-instruct"   # catalog se VERIFY karke!
    python3 check_config.py
    ```

**`.env` pattern** (recommended): project root me `.env` file:

```text
NVIDIA_API_KEY=nvapi-xxxxxxxx
NVIDIA_BASE_URL=https://integrate.api.nvidia.com/v1
NVIDIA_MODEL=meta/llama-3.1-8b-instruct
```

Aur `.gitignore` me `.env` **already committed** hona chahiye (is repo me hai). Code me
load:

```python
# config.py — central config loader (pydantic-settings style pattern)
import os
from dataclasses import dataclass

try:
    from dotenv import load_dotenv
    load_dotenv()          # .env file se load (git-ignored)
except ImportError:
    pass                   # env vars already set hona bhi valid hai

@dataclass(frozen=True)
class NvidiaConfig:
    api_key: str
    base_url: str
    model: str

    @classmethod
    def from_env(cls) -> "NvidiaConfig":
        api_key = os.getenv("NVIDIA_API_KEY")
        if not api_key:
            raise RuntimeError(
                "NVIDIA_API_KEY set nahi hai. .env file banao (.env.example dekho) "
                "ya environment me export karo. Key kabhi code me hardcode na karo."
            )
        return cls(
            api_key=api_key,
            base_url=os.getenv("NVIDIA_BASE_URL", "https://integrate.api.nvidia.com/v1"),
            model=os.getenv("NVIDIA_MODEL", ""),   # no blind default — catalog verify karo
        )
```

Design notes: base URL **configurable** hai (self-hosted NIM container pe same code
chalta hai — sirf URL change); model ka **koi silent default nahi** — tumhe consciously
set karna padega. Yeh deliberate hai.

### Step 3 — Model selection checklist (catalog discipline)

1. [build.nvidia.com](https://build.nvidia.com/) kholo → current catalogue dekho
   (Llama/Nemotron/Mistral/DeepSeek/Qwen families etc.).
2. Model page kholo → **kaunse parameters supported** (temperature, top_p, tool calling,
   structured output, vision?) — verify karo.
3. Model ID **exactly** copy karo (case-sensitive).
4. Usage conditions/rate limits note karo.
5. Apne project README/SOURCE_REGISTER me record karo: model ID + verification date.
6. `NVIDIA_MODEL` env var me daalo — kabhi code me hardcode nahi.

### Step 4 — Pehli call: curl

```bash
curl https://integrate.api.nvidia.com/v1/chat/completions \
  -H "Authorization: Bearer $NVIDIA_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "model": "'"$NVIDIA_MODEL"'",
    "messages": [{"role": "user", "content": "AI Engineering kya hai? Do lines me."}],
    "temperature": 0.2,
    "max_tokens": 200
  }'
```

=== "Windows PowerShell"

    ```powershell
    $body = @'
    {
      "model": "meta/llama-3.1-8b-instruct",
      "messages": [{"role": "user", "content": "AI Engineering kya hai? Do lines me."}],
      "temperature": 0.2,
      "max_tokens": 200
    }
    '@
    Invoke-RestMethod -Uri "$env:NVIDIA_BASE_URL/chat/completions" `
      -Method Post -Headers @{ Authorization = "Bearer $env:NVIDIA_API_KEY" } `
      -ContentType "application/json" -Body $body
    ```

=== "Linux / Bash"

    ```bash
    curl -s "$NVIDIA_BASE_URL/chat/completions" \
      -H "Authorization: Bearer $NVIDIA_API_KEY" \
      -H "Content-Type: application/json" \
      -d "{\"model\": \"$NVIDIA_MODEL\", \"messages\": [{\"role\": \"user\", \"content\": \"AI Engineering kya hai? Do lines me.\"}], \"temperature\": 0.2, \"max_tokens\": 200}"
    ```

Expected: JSON response with `choices[0].message.content` aur `usage` object
([anatomy](../generative-ai/llm-api-fundamentals.md) dekha tha).

### Step 5 — Pehli Python call

```python
# first_nvidia_call.py — httpx ke saath (Python 3.10+)
import httpx, json, sys
sys.path.insert(0, ".")
from config import NvidiaConfig

def chat(cfg: NvidiaConfig, user_text: str) -> dict:
    payload = {
        "model": cfg.model,
        "messages": [{"role": "user", "content": user_text}],
        "temperature": 0.2,
        "max_tokens": 300,
    }
    headers = {"Authorization": f"Bearer {cfg.api_key}"}
    with httpx.Client(timeout=60) as client:        # timeout ALWAYS
        resp = client.post(f"{cfg.base_url}/chat/completions",
                           json=payload, headers=headers)
        resp.raise_for_status()                      # 4xx/5xx → exception
        return resp.json()

if __name__ == "__main__":
    cfg = NvidiaConfig.from_env()
    result = chat(cfg, "Do lines me explain karo: LLM context window kya hota hai?")
    print(result["choices"][0]["message"]["content"])
    print("usage:", result["usage"])
```

**Error handling mapping** (raise_for_status ke saath): 401/403 → key invalid/scope;
429 → rate limit ([retry pattern](../generative-ai/llm-api-fundamentals.md)); 5xx →
transient; timeout/connection — httpx exceptions (`httpx.TimeoutException`,
`httpx.ConnectError`).

## 6. Internal working

`integrate.api.nvidia.com` hosted inference gateway ke peeche NIM microservices chalte
hain — tum OpenAI-compatible contract use karte ho, NVIDIA handles GPU serving. Kyunki
contract OpenAI-shape ka hai, same client code (base URL change karke) OpenAI/Ollama/
vLLM pe bhi chalta hai — **provider abstraction free me milti hai**.

## 7. Visual explanation

```mermaid
sequenceDiagram
    participant You as Your Python app
    participant Env as .env / environment
    participant GW as integrate.api.nvidia.com
    participant NIM as NIM inference service

    Env->>You: NVIDIA_API_KEY, BASE_URL, MODEL (startup par load)
    You->>GW: POST /v1/chat/completions (Bearer key, JSON)
    GW->>NIM: route to selected model
    NIM-->>GW: completion (SSE ya JSON)
    GW-->>You: choices + usage
    Note over You: retry/backoff on 429/5xx, fail-fast on 401
```

## 8. Code demonstration — configuration checker

```python
# check_config.py — setup verification script (key print NAHI karta)
import os

def main() -> None:
    key = os.getenv("NVIDIA_API_KEY")
    base = os.getenv("NVIDIA_BASE_URL", "https://integrate.api.nvidia.com/v1")
    model = os.getenv("NVIDIA_MODEL")
    print(f"NVIDIA_API_KEY set? {'yes (hidden)' if key else 'NO — configure karo'}")
    print(f"NVIDIA_API_KEY shape ok? {'yes' if key and key.startswith('nvapi-') else 'check karo — nvapi- prefix chahiye'}")
    print(f"BASE_URL: {base}")
    print(f"MODEL: {model or 'NOT SET — build.nvidia.com se verify karke set karo'}")

if __name__ == "__main__":
    main()
```

## 9. Line-by-line explanation

- Key ka **presence + shape** check hota hai, value kabhi print nahi hota — logging me
  secret leak prevention ([security](../production-ai/ai-security.md) habit).
- `nvapi-` prefix check — galat key type (NGC key) early catch hota hai.
- Model "NOT SET" error — silent fallback design me bug-machine hota hai; explicit rakhna
  better.

## 10. Execution aur 11. Expected output

```text
NVIDIA_API_KEY set? yes (hidden)
NVIDIA_API_KEY shape ok? yes
BASE_URL: https://integrate.api.nvidia.com/v1
MODEL: meta/llama-3.1-8b-instruct
```

Phir `first_nvidia_call.py` chalao — model ka answer + usage tokens print honge.

## 12. Practical application

- Yeh config + client pattern **Project 02** ([NVIDIA LLM Gateway](../projects/index.md))
  ka base hai.
- Same code `.env` values badal kar kisi bhi OpenAI-compatible endpoint pe chal jaata hai.
- Team me onboarding: `.env.example` commit karo, real `.env` share chat se **nahi** —
  secret manager ya secure channel.

## 13. Common mistakes

- **Key code me hardcode** — git history leak; rotate immediately if happens.
- **`.env` commit kar dena** — `.gitignore` verify karo (`git check-ignore .env`).
- **Old tutorial ka model ID** — 404/model not found; catalog se fresh verify.
- **401 ko retry karna** — key problem hai, retry se kuch nahi hoga.
- **NGC key ko hosted API ki jagah use karna** — 401 milega; alag key types hain.

## 14. Performance aur security

- **Performance:** single client instance reuse (connection pooling); streaming jahan UX
  chahta hai; batch embedding calls.
- **Security:** keys sirf env/.env (git-ignored); key rotation policy; logs me
  redaction; provider errors client ko raw expose nahi; least-privilege scopes
  ([security chapter](../production-ai/ai-security.md)).

## 15. Exercises

1. Apni key setup karo (`.env` + `.gitignore` verify) aur `check_config.py` green karo.
2. `first_nvidia_call.py` chalao — output + usage record karo.
3. Galat key daal ke 401 response dekho — error message note karo (retry na karna
   kyun correct hai, likho).
4. Model selection: catalog se ek model page kholo — supported parameters list likho
   apne notes me.
5. Streaming call karo (`stream: true` + `httpx.stream()`) — tokens live print.

**Answers:** 3 — 401 = credentials issue; retry same failure repeat karega (wasted
billing) — fix config first. 5 — SSE lines parse karo ([streaming pattern](nvidia-chat-streaming-tools.md)).

## 16. Interview Questions

**Q1. API keys ko code me hardcode kyun nahi karte?**
*Answer:* Git history me permanently leak hoti hain; environment-specific config nahi ho
paati; rotation bina redeploy impossible. 12-factor: config environment se aata hai. Accidental commit ho jaane par sirf commit delete kaafi nahi — key immediately revoke/rotate karni padti hai aur test fixtures hamesha fake dummy tokens use karti hain.

**Q2. `.env` file ka security model kya hai?**
*Answer:* Local secrets container — git-ignored, `.env.example` (values ke bina) commit
hota hai template ke liye. Production me proper secret managers (cloud secret stores,
Actions secrets) use hote hain. `.env` ek dev convenience hai, production secret store
nahi.

**Q3. 401 vs 429 — handling me difference?**
*Answer:* 401 auth failure — retry useless, config fix needed (fail fast). 429 rate
limit — Retry-After header respect karke backoff-retry valid. Error class ka behaviour
decide karta hai.

**Q4. Hosted NIM vs self-hosted NIM kab?**
*Answer:* Hosted = zero infra, quick start, catalog variety; quota/latency provider ke
control me. Self-hosted = data control (private VPC), cost at scale, custom models;
ops burden tumhari. Start hosted, move self-hosted jab compliance/cost/scale trigger ho.

## 17. Quick Revision

<div class="atlas-quiz" data-title="Quick Knowledge Check — NVIDIA API & Security">
  <div class="atlas-quiz-body"></div>
  <script type="application/json">
  {
    "questions": [
      {
        "q": "NVIDIA API call par 401 Unauthorized aane par kya karna chahiye?",
        "options": ["5 baar exponential backoff se retry karo", "Fail fast — NVIDIA_API_KEY aur key type verify karo", "Base URL ko HTTP kar do"],
        "answer": 1,
        "explain": "401 credentials/auth failure hai (e.g. wrong key or NGC key vs hosted nvapi- key); retry karne se kuch solve nahi hota."
      },
      {
        "q": "Kaunsi file GitHub repo me commit karni chahiye?",
        "options": [".env", ".env.example (bina real secrets ke)", "Private API key backup JSON"],
        "answer": 1,
        "explain": ".env hamesha .gitignore me rehta hai; sirf placeholder template .env.example commit hota hai."
      }
    ]
  }
  </script>
</div>

- Key from build.nvidia.com (`nvapi-...`), env vars: KEY/BASE_URL/MODEL — configurable,
  never hardcoded.
- `.env` + `gitignore` + `.env.example` pattern; key presence-check, never print.
- Catalog verification: model page → params → ID → record (date ke saath).
- curl + Python (httpx) dono se test; timeout + status-code handling.

## 18. Related Chapters

- [Chat, Streaming & Tools](nvidia-chat-streaming-tools.md) — full client engineering
- [LLM API Fundamentals](../generative-ai/llm-api-fundamentals.md) — retry/stream theory
- [Project 02 — NVIDIA LLM Gateway](../projects/index.md) — complete app

## 19. References

- NVIDIA API Catalog — [build.nvidia.com](https://build.nvidia.com/) (verified 2026-12-18)
- NVIDIA LLM APIs reference — [docs.api.nvidia.com/nim/reference/llm-apis](https://docs.api.nvidia.com/nim/reference/llm-apis) (verified 2026-12-18)
- NVIDIA docs home — [docs.nvidia.com](https://docs.nvidia.com/) (verified 2026-12-18)
- httpx — [python-httpx.org](https://www.python-httpx.org/) (verified 2026-12-18)
- python-dotenv — [saurabh-kumar.com/python-dotenv](https://saurabh-kumar.com/python-dotenv/) (verified 2026-12-18)
