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

## Flashcard Interview Q&As (Deep Review)

**Q2. Short-term working memory vs Episodic vs Semantic vs Procedural agent memory ka practical map kya hai?**
*Answer:* Working memory active graph state/messages hai; Episodic past successful interaction trajectories store karta hai (few-shot reuse); Semantic user/domain facts vector/KV store me rakhta hai; Procedural updated system instructions/rules persist karta hai. `[tags: agents, memory]`

**Q3. Automatic background memory extraction vs explicit `save_memory` tool call me trade-off kya hai?**
*Answer:* Tool-based writes explicit aur auditable hote hain (sirf zaroori facts save hote hain) jabki background extractor har turn par extra LLM cost khaata hai par user ke implicit preferences bina model decision bhoolne ke capture karta hai. `[tags: agents, memory]`

**Q4. Stale ya contradictory user facts ('User moved from Delhi to Bengaluru') long-term memory me kaise update karte hain?**
*Answer:* Blind append karne par dono conflicting cities top-K me aati hain; conflict-resolution upsert flow semantic match check karke old fact supersede/delete (`valid_until` timestamp) mark karta hai. `[tags: agents, memory]`

**Q5. Multi-tenant agent memory me namespace isolation bhoolne se kya catastrophic leak hota hai?**
*Answer:* Shared vector table me bina `tenant_id` aur `user_id` compound predicate ke ek customer ki private support history doosre customer ke personalization prompt me leak ho jaati hai. `[tags: agents, security]`

**Q6. Memory retrieval prompt injection vector kaise ban sakti hai?**
*Answer:* Agar untrusted external document ya adversarial prompt agent ki long-term memory me save ho jaaye toh woh persistence attack ('sleeper prompt injection') har future session me wapas load hota rahega — memory writes ko sanitize aur audit karo. `[tags: agents, security]`
