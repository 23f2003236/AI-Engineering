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
