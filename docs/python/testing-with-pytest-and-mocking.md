---
title: Testing with Pytest & Mocking
description: Writing deterministic CI-safe tests for AI apps using pytest fixtures, parametrize, monkeypatch, and mocked LLM transports.
tags: [python, testing, production]
status: evergreen
difficulty: intermediate
---

# 🧪 Testing with Pytest & Mocking — Bina API Key Burn Kiye CI Green Rakhna

## 1. Problem Pehle
Har `git push` par real LLM APIs call karna slow, flaky, aur mehenga hota hai. Senior AI engineers business logic, retries, RAG retrieval, aur FastAPI endpoints ko **deterministic mocks** ke saath `pytest` me test karte hain — aur live provider tests ko alag mark karte hain.

## 2. Core Concepts
- **Fixtures (`@pytest.fixture` + `tmp_path`):** Temp SQLite DBs aur clean state har test ke liye.
- **`@pytest.mark.parametrize`:** Ek test function me 10 edge cases run karna.
- **Dependency Injection + Transport Mocking:** LLM client ko Protocol/interface ke peeche rakho (`MockTransport` / `MockLLM` — jaise Projects 02–08 me kiya hai!).

```mermaid
flowchart LR
    Test["pytest Test Case"] --> App["FastAPI / RAG Pipeline"]
    App --> Port["LLM Protocol"]
    Port -->|"CI / Unit"| Mock["MockLLM (0ms, deterministic)"]
    Port -->|"Live Smoke"| Real["NVIDIA NIM (ATLAS_MOCK=0)"]
```

## 3. Hands-on Code (Runnable)

```python
import pytest

class FakeGateway:
    def __init__(self, responses: list[str]):
        self._responses = iter(responses)
    def complete(self, prompt: str) -> str:
        return next(self._responses)

def ask_with_retry(gw, prompt: str, attempts: int = 2) -> str:
    for i in range(attempts):
        try:
            return gw.complete(prompt)
        except TimeoutError:
            if i == attempts - 1:
                raise
    raise AssertionError("unreachable")

@pytest.mark.parametrize("text,expected", [("hi", "hi"), ("rag", "rag")])
def test_echo(text, expected):
    assert text == expected
```

=== "Windows PowerShell"
    ```powershell
    pytest -v
    ```

=== "Linux / Bash"
    ```bash
    pytest -v
    ```

## 4. Production Notes
- Non-deterministic LLM outputs test karne ke liye exact string equality ke bajaye **JSON schema validity, citation presence, keyword assertions, aur golden-set `hit@k`** assert karo.

## 5. Interview Q&A

**Q1. Non-deterministic LLM apps ke liye reliable unit tests kaise likhte ho?**
*Answer:* LLM transport ko mock karke business logic, retry/circuit-breaker, RAG retrieval, aur JSON parsers test karte hain; real model quality separate golden-set evaluation suite se measure hoti hai.

**Q2. `monkeypatch` vs dependency injection me kya prefer karte ho?**
*Answer:* Dependency injection (Protocol + factory) clean architecture aur explicit testability deta hai; `monkeypatch` env vars (`ATLAS_MOCK`) override karne me best hai. Overusing `monkeypatch` tests ko internal module import paths se tightly couple kar deta hai; DI boundaries refactor-safe aur explicit contracts enforce karti hain.

## 6. Interactive Quiz

<div class="atlas-quiz" data-title="Pytest & Mocking Check">
  <div class="atlas-quiz-body"></div>
  <script type="application/json">
  {
    "questions": [
      {
        "q": "CI pipeline me har PR par LLM gateway tests kis mode me chalne chahiye?",
        "options": ["Deterministic mocked transport mode me", "Paid production keys par har commit run karke", "Tests skip karke"],
        "answer": 0,
        "explain": "Mocked transports fast, reproducible, aur free CI verification dete hain."
      }
    ]
  }
  </script>
</div>

**Related:** [Python Engineering](python-engineering.md) · [Project 02 Walkthrough](../projects/02-nvidia-gateway.md) · [Evals Driven Development](../production-ai/evals-driven-development.md)
