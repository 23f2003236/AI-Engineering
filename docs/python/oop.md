---
title: Object-Oriented Programming
---

# Object-Oriented Programming — Classes, Inheritance aur Design

## 1. Introduction

LangChain ke har component, FastAPI ke har endpoint, Pydantic ke har model — sab OOP ke upar
khade hain. Tumhe "pure OOP code" likhna nahi aata hoga har jagah, lekin **classes ko padhna,
design karna aur extend karna** — yeh non-negotiable hai. Is chapter me OOP ko AI Engineering
ke real patterns ke saath seekhte hain: LLM client abstraction, parsers, tools.

## 2. Why does this exist?

Socho tumhare app me 3 LLM providers hain — NVIDIA, OpenAI, local Ollama. Bina abstraction ke:
tumhara har function me `if provider == "nvidia": ... elif ...` spread ho jayega. OOP se ek
clean solution milta hai: ek common interface (`BaseLLMClient`), har provider apni class.
Naya provider? Nayi class — baaki code untouched. Yehi OOP ka asli value hai: **change ko
isolate karna.**

## 3. Learning objectives

- Classes, instances, attributes, methods ka working model
- Inheritance, polymorphism, encapsulation, abstraction — practical me
- MRO (Method Resolution Order) aur dunder methods
- Dataclasses, abstract base classes, protocols, type hints ki OOP connection
- Enums aur simple design patterns (Strategy, Factory)

## 4. Prerequisites

[Python Fundamentals](python-fundamentals.md) + [Data Structures](data-structures.md).

## 5. Conceptual explanation

### Classes aur objects

Class = blueprint; object = us blueprint ka instance, apne data ke saath. Methods ka pehla
parameter `self` hota hai — instance khud.

```python
class LLMClient:
    """Ek basic LLM client — configuration object model me."""

    def __init__(self, model: str, temperature: float = 0.7):
        self.model = model                # instance attribute
        self.temperature = temperature
        self._call_count = 0              # "protected" convention (underscore)

    def generate(self, prompt: str) -> str:
        self._call_count += 1
        return f"[{self.model}] answer for: {prompt}"

    @property
    def call_count(self) -> int:
        return self._call_count           # read-only access

client = LLMClient("llama-3.1-8b")
print(client.generate("RAG kya hai?"))
print(client.call_count)                  # 1
```

`__init__` constructor hai; `self` Python ka explicit convention hai (magic nahi). Class
attributes (instance ke, shared across instances) vs instance attributes me difference
dhyan se dekho — shared mutable class attributes ek common bug source hain.

### Encapsulation, abstraction

Python me strict access modifiers nahi hote — **conventions** hain:

- `_name` = internal, please na chhedo.
- `__name` = name mangling (`_ClassName__name`) — inheritance accidental clashes se bachata hai.
- Public API chhota rakho; complexity andar hide karo = **abstraction**.

### Inheritance aur polymorphism

```python
from abc import ABC, abstractmethod

class BaseLLMClient(ABC):
    """Contract: har provider client isse implement karega."""

    @abstractmethod
    def generate(self, prompt: str) -> str: ...

    @abstractmethod
    def stream(self, prompt: str) -> "Iterator[str]": ...


class MockLLMClient(BaseLLMClient):
    """Testing ke liye — bilkul deterministic."""

    def generate(self, prompt: str) -> str:
        return "MOCK: " + prompt.upper()

    def stream(self, prompt: str) -> "Iterator[str]":
        for token in ["MOCK", ": ", prompt.upper()]:
            yield token


class ConfiguredClient(BaseLLMClient):
    def __init__(self, model: str, base_url: str, api_key: str):
        super().__init__()
        self.model, self.base_url, self.api_key = model, base_url, api_key

    def generate(self, prompt: str) -> str:
        # Real HTTP call yahan hoga (Part 07 me)
        raise NotImplementedError("Part 07 me implement karenge")

    def stream(self, prompt: str) -> "Iterator[str]":
        raise NotImplementedError("Part 07 me implement karenge")


def answer_question(client: BaseLLMClient, question: str) -> str:
    return client.generate(question)     # polymorphism: koi bhi client chalega
```

**Polymorphism** = same call, different behaviour — runtime par decide hota hai object ki
class se. `answer_question(MockLLMClient(), "hi")` bhi chalega, real client bhi chalega —
yehi pattern testing aur provider-swapping ki base hai.

### MRO — Method Resolution Order

Diamond problem (multiple inheritance) me Python kis method ko chunega? **MRO** — linear
order jo C3 algorithm se banta hai. Dekho:

```python
class A: def who(self): return "A"
class B(A): def who(self): return "B"
class C(A): def who(self): return "C"
class D(B, C): pass

print(D().who())            # "B" — MRO order follows
print([cls.__name__ for cls in D.__mro__])   # ['D', 'B', 'C', 'A', 'object']
```

Interview one-liner: MRO = the order in which classes are searched for a method; `super()`
usi MRO ka next class call karta hai, "parent" nahi necessarily.

### Dunder methods

```python
class Chunk:
    def __init__(self, text: str, score: float):
        self.text, self.score = text, score

    def __repr__(self):
        return f"Chunk(text={self.text[:20]!r}, score={self.score:.2f})"

    def __len__(self):
        return len(self.text)

    def __eq__(self, other):
        return isinstance(other, Chunk) and self.text == other.text

    def __lt__(self, other):           # sorting enable karta hai
        return self.score > other.score   # higher score = "smaller" for desc sort
```

`__repr__` debugging me gold hai; `__len__`, `__iter__`, `__eq__`, `__call__` (object ko
function bana deta hai — decorators me key) sab [advanced chapter](advanced-python.md) me
deep dive honge.

### Dataclasses — structure with zero boilerplate

```python
from dataclasses import dataclass, field

@dataclass
class Document:
    doc_id: str
    title: str
    tags: list[str] = field(default_factory=list)   # mutable default ka SAFE way
    chunk_count: int = 0

    def summary(self) -> str:
        return f"{self.doc_id}: {self.title} ({self.chunk_count} chunks)"

doc = Document(doc_id="d1", title="RAG Guide")
print(doc)                 # auto-generated __repr__
print(doc == Document("d1", "RAG Guide"))   # auto __eq__
```

`field(default_factory=list)` mutable default ko solve karta hai — yaad rakho, interview
favourite. AI code me request/response models first dataclasses bante hain, phir Pydantic
(FastAPI me) unka runtime-validated version banta hai.

### Protocols — duck typing with types

```python
from typing import Protocol, runtime_checkable

@runtime_checkable
class SupportsGenerate(Protocol):
    def generate(self, prompt: str) -> str: ...

def use_client(client: SupportsGenerate) -> None:
    print(client.generate("hello"))

# Koi bhi class jisme generate() hai — protocol satisfy karta hai, inheritance ki zaroorat nahi
```

**ABC vs Protocol:** ABC = nominal (inheritance chahiye), Protocol = structural (behaviour
kaafi hai). FastAPI ecosystem me dono dikhte hain.

### Enums

```python
from enum import Enum

class Role(str, Enum):
    SYSTEM = "system"
    USER = "user"
    ASSISTANT = "assistant"

print(Role.USER.value)        # 'user'
print(Role("system"))         # parse from string
```

Magic strings ki jagah enums — typos compile-time se pakde jaate hain (linters se), aur
IDE autocomplete deta hai.

## 6. Internal working

- Instances ka data `obj.__dict__` me hota hai; attribute lookup: instance dict → class
  hierarchy (MRO) → `__getattr__` hook.
- Methods class me functions hain; access par **bound method** banta hai (self auto-bind).
- `@abstractmethod` runtime enforce nahi hota — instantiate par hota hai (ABC metaclass).

## 7. Visual explanation

```mermaid
classDiagram
    class BaseLLMClient {
        <<abstract>>
        +generate(prompt) str*
        +stream(prompt) Iterator*
    }
    class MockLLMClient {
        +generate(prompt) str
        +stream(prompt) Iterator
    }
    class NVIDIAClient {
        -api_key str
        -base_url str
        +generate(prompt) str
        +stream(prompt) Iterator
    }
    BaseLLMClient <|-- MockLLMClient
    BaseLLMClient <|-- NVIDIAClient
```

**Diagram kya batata hai:** abstraction (base contract) + implementations. App code sirf
base class ko jaanta hai — naya provider add karna = naya subclass, zero changes elsewhere.

## 8. Code demonstration — complete runnable example

```python
# llm_abstraction.py — polymorphism demo, bina kisi dependency ke
from abc import ABC, abstractmethod

class BaseLLMClient(ABC):
    @abstractmethod
    def generate(self, prompt: str) -> str: ...

class MockLLMClient(BaseLLMClient):
    def __init__(self, prefix: str = "MOCK"):
        self.prefix = prefix
    def generate(self, prompt: str) -> str:
        return f"{self.prefix}: {prompt[::-1]}"   # reversed text — clearly fake

class EchoLLMClient(BaseLLMClient):
    def generate(self, prompt: str) -> str:
        return f"ECHO: {prompt}"

def run_pipeline(client: BaseLLMClient) -> None:
    print(client.generate("atlas"))

if __name__ == "__main__":
    run_pipeline(MockLLMClient())
    run_pipeline(EchoLLMClient())
```

## 9. Line-by-line explanation

- `class BaseLLMClient(ABC)` + `@abstractmethod` — direct instantiation block hoti hai;
  subclasses ko contract enforce hota hai.
- `prompt[::-1]` — slice trick se string reverse (mock output obviously fake dikhane ke
  liye — test me confusion na ho).
- `run_pipeline(client: BaseLLMClient)` — **dependency injection** ka seed: caller decide
  karta hai kaunsa client. Testing me mock inject hota hai — yehi pattern Project 02 me
  use karenge.

## 10. Execution aur 11. Expected output

```text
MOCK: salta
ECHO: atlas
```

## 12. Practical application

- **LangChain/LangGraph:** chat models, retrievers, nodes — sab interfaces ke peeche.
- **FastAPI:** dependency injection system isi design par based hai.
- **Pydantic:** models = enhanced dataclasses (validation + serialization).
- **Your projects:** tool classes, parser classes, storage abstractions (vector store
  swap-able rakhne ke liye).

## 13. Common mistakes

- **Shared mutable class attributes** — `class X: items = []` sab instances me share hota
  hai; `__init__` me instance-level banao.
- **Deep inheritance hierarchies** — 3+ levels deep = usually design smell; composition
  prefer karo ("has-a" vs "is-a").
- **God classes** — ek class me sab kuch; single responsibility principle yaad rakho.
- **`super().__init__()` bhool jaana** multiple inheritance me — MRO ke through init chain
  toot jaati hai.
- **Dataclass me mutable default directly** — `tags: list = []` ❌ (dataclass bhi reject
  karta hai); `field(default_factory=list)` ✅.

## 14. Performance aur security

- **Performance:** attribute lookup instance dict me fast hai; hot path me `functools.cached_property`
  (compute once) useful. Inheritance depth lookup ko thoda slow karta hai — negligible in practice.
- **Security:** encapsulation se sensitive fields (api_key) ko repr/logs me leak hone se
  bachao — `__repr__` me secrets mask karo. Yeh habit [security chapter](../production-ai/ai-security.md)
  me formalise karenge.

## 15. Exercises

1. `@dataclass Chunk(text, score)` banao with `__lt__` for descending score sort; list ko
   sort karke verify karo.
2. `BaseParser` ABC banao with `parse(text) -> dict`; `JSONParser` implement karo (json.loads).
3. Protocol version of `SupportsGenerate` likho aur ek ordinary class (no inheritance) se
   satisfy karo.
4. MRO experiment: upar wala D(B, C) example chalao aur `__mro__` print karo.

**Answers (verification):** 1 — `sorted(chunks)` descending score deta hai. 2 —
`JSONParser().parse('{"a":1}')` → `{'a': 1}`. 3 — `isinstance(obj, SupportsGenerate)` →
`True` (runtime_checkable ke saath). 4 — MRO: D, B, C, A, object.

## 16. Interview Questions

**Q1. `self` kya hai?**
*Answer:* Instance ka reference jo method call par automatically bind hota hai (bound
method). Python ise explicit rakhta hai — clarity ke liye. Static utilities ke liye `@staticmethod` (`self` nahi) aur alternate constructors ke liye `@classmethod` (`cls` argument) use karne se class API clean rehti hai.

**Q2. MRO kaise kaam karta hai?**
*Answer:* C3 linearization se classes ka deterministic order banta hai; attribute/method
lookup us order me hota hai; `super()` MRO ka agla class hai, sirf "parent" nahi. Multiple inheritance mixins me `super()` cooperative calls expect karta hai; shallow composition + `Protocol` interfaces deep diamond hierarchies se zyada maintainable hote hain.

**Q3. Dataclass vs Pydantic model?**
*Answer:* Dataclass = stdlib, type hints + boilerplate removal; validation nahi. Pydantic =
runtime validation + serialization (JSON), FastAPI ka core. Internal structures → dataclass;
API boundaries → Pydantic.

**Q4. ABC vs Protocol kab use karein?**
*Answer:* ABC jab tum framework/library design kar rahe ho aur explicit inheritance chahte
ho; Protocol jab third-party/duck-typed objects ko accept karna hai without forcing
inheritance. AI apps me `Protocol` best fit hai kyunki mock testing adapters bina library base classes import ya inherit kiye cleanly type-check ho jaate hain.

## 17. Quick Revision

- Class = blueprint; `self` = instance; `__init__` = setup.
- Abstraction (ABC/Protocol) + polymorphism = swappable implementations.
- MRO deterministic hai; `super()` MRO-aware hai.
- Dataclasses (stdlib) aur Pydantic (validation) — dono production staples.
- Composition > inheritance jab doubt ho.

## 18. Related Chapters

<div class="atlas-quiz" data-title="Quick Knowledge Check — Python OOP">
  <div class="atlas-quiz-body"></div>
  <script type="application/json">
  {
    "questions": [
      {
        "q": "Swappable `MockLLM` aur `NvidiaChatLLM` classes likhne ke liye static duck-typing ka clean Python tool kaunsa hai?",
        "options": ["`typing.Protocol`", "Multiple nested `if isinstance()` checks", "Global mutable flags"],
        "answer": 0,
        "explain": "Protocol lets independent classes satisfy the same interface without forced inheritance."
      }
    ]
  }
  </script>
</div>

- [Advanced Python](advanced-python.md) — dunders aur magic methods ki poori depth
- [FastAPI Foundations](../fastapi/fastapi-foundations.md) — Pydantic models in action
- [Agent Fundamentals](../agentic-ai/agent-fundamentals.md) — tool classes ka design

## 19. References

- Python classes tutorial — [docs.python.org/3/tutorial/classes.html](https://docs.python.org/3/tutorial/classes.html) (verified 2026-12-18)
- dataclasses — [docs.python.org/3/library/dataclasses.html](https://docs.python.org/3/library/dataclasses.html) (verified 2026-12-18)
- PEP 544 (Protocols) — [peps.python.org/pep-0544](https://peps.python.org/pep-0544/) (verified 2026-12-18)
