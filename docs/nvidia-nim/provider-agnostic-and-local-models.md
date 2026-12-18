---
title: Provider-Agnostic Adapters & Local Models (Ollama)
description: Building a clean LLM provider adapter over NVIDIA NIM, OpenAI-compatible endpoints, Ollama local models, and fallback switching.
tags: [nvidia, local-llm, fastapi]
status: evergreen
difficulty: intermediate
---

# 🔌 Provider-Agnostic Design & Local Models (Ollama)

## 1. Problem Pehle
Book me primary provider **NVIDIA NIM** hai (`https://integrate.api.nvidia.com/v1`), lekin production engineers kabhi ek vendor par locked nahi rehte! Agar rate limit hit ho, data privacy local server maange, ya new model test karna ho, to ek **Provider Adapter (`Protocol`)** tumhe config change se NVIDIA NIM, Ollama (`http://localhost:11434/v1`), ya kisi bhi OpenAI-compatible endpoint par switch karne deta hai.

## 2. OpenAI-Compatible Endpoint Matrix

| Provider / Runtime | Base URL | Auth Header | Use Case |
|---|---|---|---|
| **NVIDIA NIM Hosted** | `https://integrate.api.nvidia.com/v1` | `Bearer nvapi-...` | Fast cloud inference (`nvidia/nemotron-3.5-bolt-e4b`, etc.) |
| **Ollama (Local)** | `http://localhost:11434/v1` | `Bearer ollama` (dummy) | Offline laptop dev, zero API cost |
| **vLLM (Self-Hosted)** | `http://your-gpu-host:8000/v1` | Custom Bearer token | High-throughput VPC deployment |
| **MockTransport** | In-process Python | None | CI/CD unit tests (`ATLAS_MOCK=1`) |

```mermaid
flowchart LR
    App["Your App / FastAPI"] --> Port["ChatTransport Protocol"]
    Port --> NIM["NVIDIA NIM Adapter"]
    Port --> OLL["Ollama Local Adapter"]
    Port --> MOCK["Deterministic Mock Adapter"]
```

## 3. Hands-on Code (Provider-Agnostic Adapter Pattern)

```python
from dataclasses import dataclass
from typing import Protocol

@dataclass(frozen=True)
class ProviderProfile:
    name: str
    base_url: str
    model: str
    api_key: str

class ChatClient(Protocol):
    def ask(self, prompt: str) -> str: ...

class OpenAICompatibleAdapter:
    def __init__(self, profile: ProviderProfile):
        self.profile = profile

    def build_request(self, prompt: str) -> dict:
        return {
            "url": f"{self.profile.base_url.rstrip('/')}/chat/completions",
            "headers": {"Authorization": f"Bearer {self.profile.api_key}"},
            "json": {"model": self.profile.model, "messages": [{"role": "user", "content": prompt}]},
        }

if __name__ == "__main__":
    nim = OpenAICompatibleAdapter(ProviderProfile("nvidia", "https://integrate.api.nvidia.com/v1", "nvidia/nemotron-3.5-bolt-e4b", "env-key"))
    ollama = OpenAICompatibleAdapter(ProviderProfile("ollama", "http://localhost:11434/v1", "llama3.2", "ollama"))
    print("NIM target   :", nim.build_request("Hi")["url"])
    print("Ollama target:", ollama.build_request("Hi")["url"])
```

## 4. Interview Q&A

**Q1. Vendor lock-in avoid karne ke liye LLM integration code kaise structure karte ho?**
*Answer:* Provider-specific HTTP details ko ek clean `Protocol`/adapter class ke peeche hide karke, jisse app business logic aur tests provider-independent rahein aur config (`BASE_URL`, `MODEL`) env se switch ho sake.

## 5. Interactive Quiz

<div class="atlas-quiz" data-title="Provider-Agnostic Check">
  <div class="atlas-quiz-body"></div>
  <script type="application/json">
  {
    "questions": [
      {
        "q": "NVIDIA NIM aur Ollama dono me same OpenAI-compatible client code kyun chal jaata hai?",
        "options": ["Dono `/v1/chat/completions` request/response JSON contract implement karte hain", "Dono same GPU use karte hain", "Ollama NVIDIA cloud par chalta hai"],
        "answer": 0,
        "explain": "OpenAI-compatible `/v1/chat/completions` shape standard interface ban chuka hai."
      }
    ]
  }
  </script>
</div>

**Related:** [NVIDIA Setup](nvidia-setup.md) · [Local LLMs Part 20](../local-llms/index.md) · [Project 02 Gateway](../projects/02-nvidia-gateway.md)

## Flashcard Interview Q&As (Deep Review)

**Q2. NVIDIA NIM `integrate.api.nvidia.com/v1` OpenAI SDK compatibility ka production advantage kya hai?**
*Answer:* Standard `/v1/chat/completions` aur `/v1/embeddings` wire protocol follow hone se same `httpx` client sirf `base_url` aur `api_key` swap karke cloud NIM, local NIM microservice, aur Ollama endpoints par zero app rewrite me chal jaata hai. `[tags: nvidia-nim, architecture]`

**Q3. Asymmetric embedding models jaise `nvidia/nv-embedqa-e5-v5` me `input_type` parameter miss karne par kya bug hota hai?**
*Answer:* Passage aur query encoders alag instruction prefixes expect karte hain; indexing par `passage` aur retrieval par `query` na bhejne par cosine score calibration aur `hit@5` recall silently degrade ho jaata hai. `[tags: nvidia-nim, embeddings]`

**Q4. NVIDIA NIM self-hosted container vs managed Build API privacy aur latency me kaise compare hote hain?**
*Answer:* Managed endpoints quick PoC aur pay-per-token bursting dete hain, jabki self-hosted NIM containers data VPC ke andar rakh kar strict residency, TensorRT-LLM compiled low TTFT, aur predictable GPU cost dete hain. `[tags: nvidia-nim, deployment]`

**Q5. Provider-agnostic adapter layer me capability negotiation (`supports_streaming`, `supports_json_schema`) kyun zaroori hai?**
*Answer:* Har model endpoint `response_format: json_schema` ya parallel tool calls support nahi karta; explicit adapter capability flags unsupported parameters send karke `400 Bad Request` crash roktein hain aur prompt fallback chalate hain. `[tags: nvidia-nim, adapter]`

**Q6. Live NIM SSE stream parsing me final `choices: []` chunk par kaunsa real bug aata hai?**
*Answer:* OpenAI-compatible streams last usage summary chunk me `choices` empty list bhejti hain; `choices[0]` direct access `IndexError` raise karke poori stream tod deta hai — empty guard + captured SSE fixture test mandatory hai. `[tags: nvidia-nim, streaming]`

**Q7. Multi-provider router me primary NIM timeout hone par local Ollama fallback lagane ke risks kya hain?**
*Answer:* Local fallback model context window, JSON tool syntax, aur instruction compliance me weak ho sakta hai; fallback response metadata me `degraded: true` flag aur lower context cap bhejna safe design hai. `[tags: nvidia-nim, resilience]`

**Q8. API timeout config me single scalar timeout ke bajay separate `connect`, `read`, `write`, `pool` kyun rakhte hain?**
*Answer:* Streaming LLM endpoints ko pehla token ya pause tokens ke beech lamba `read` window chahiye, par dead TCP server par `connect=5s` fast fail hona chahiye taaki circuit breaker turant fallback switch kar sake. `[tags: nvidia-nim, networking]`
