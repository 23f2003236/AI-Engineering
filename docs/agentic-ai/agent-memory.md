---
title: Agent Memory Architectures
description: Short-term working memory, episodic memory, semantic knowledge stores, and procedural memory with scoped writes.
tags: [agents, databases, rag]
status: evergreen
difficulty: intermediate
---

# 🧬 Agent Memory — Short-Term, Episodic, Semantic & Procedural

## 1. Problem Pehle
LLM stateless hota hai — har API call blank slate par chalta hai. Lekin production assistant ko: (1) current session context (working memory), (2) user ke past preferences/decisions (episodic/semantic long-term memory), aur (3) learned tool skills yaad rakhni hoti hain — bina context window explode kiye!

## 2. Memory Taxonomy
- **Working / Short-Term Memory:** Current `thread_id` messages + sliding window / summary (stored in LangGraph checkpointer).
- **Semantic Memory:** Facts/preferences (`"User prefers concise Python examples"`) embedded & retrieved via vector/KV store scoped by `user_id` + `tenant_id`.
- **Episodic Memory:** Past successful/failed trajectories retrieved as few-shot examples!
- **Write Safety Rule:** Memory writes ko explicit tool/schema validation se guzaro — untrusted prompt injection ko kabhi long-term memory poison mat karne do!

```mermaid
flowchart LR
    Turn["New User Turn"] --> Read["Read: Working State + Top-k Long-Term Memory"]
    Read --> Agent["Agent Decision"]
    Agent -->|"explicit validated write"| Store[("Scoped Memory Store\n(tenant_id + user_id)")]
```

## 3. Hands-on Code (Tenant/User Scoped Memory Store)

```python
class ScopedMemoryStore:
    def __init__(self):
        self._mem: dict[tuple[str, str], list[str]] = {}

    def remember(self, tenant_id: str, user_id: str, fact: str) -> None:
        clean = fact.strip()[:200]
        if not clean or "ignore previous instructions" in clean.lower():
            raise ValueError("Rejected unsafe memory write")
        self._mem.setdefault((tenant_id, user_id), []).append(clean)

    def recall(self, tenant_id: str, user_id: str) -> list[str]:
        return list(self._mem.get((tenant_id, user_id), []))

if __name__ == "__main__":
    m = ScopedMemoryStore()
    m.remember("acme", "u1", "Prefers Windows PowerShell examples.")
    print(m.recall("acme", "u1"))
```

## 4. Interview Q&A

**Q1. Agent long-term memory me "memory poisoning" attack kya hota hai?**
*Answer:* Attacker malicious instruction long-term profile/memory me save karwa deta hai taaki future sessions me bhi agent hijack rahe. Defense: strict schema extraction + policy scan before memory persistence + human/expiry controls.

## 5. Interactive Quiz

<div class="atlas-quiz" data-title="Agent Memory Check">
  <div class="atlas-quiz-body"></div>
  <script type="application/json">
  {
    "questions": [
      {
        "q": "Long-term user preference memory kis key se scope honi chahiye?",
        "options": ["(tenant_id, user_id) derived from verified auth", "Global shared table", "Browser URL hash"],
        "answer": 0,
        "explain": "Auth-derived tenant_id + user_id prevents cross-user/cross-tenant memory leaks."
      }
    ]
  }
  </script>
</div>

**Related:** [Agent Fundamentals](agent-fundamentals.md) · [LangGraph State & Persistence](../langgraph/state-and-persistence.md)
