---
title: NoSQL, Redis & Caching Patterns
description: Redis strings, hashes, sorted sets for sliding-window rate limiting, cache invalidation, and SQL vs NoSQL decisions in AI backends.
tags: [databases, redis, system-design]
status: evergreen
difficulty: intermediate
---

# ⚡ NoSQL, Redis & Caching Patterns for AI Systems

## 1. Problem Pehle
Har chat message par Postgres hit karke rate limit check karna ya repeated FAQ prompt par dubara $0.005 ka LLM call karna slow aur mehenga hai. **Redis** (in-memory data structure store) sub-millisecond reads, TTL-based caching, atomic counters, aur distributed rate limits deta hai.

## 2. Core Patterns
- **Cache-Aside + TTL:** Check Redis `GET rag:{tenant}:{hash}` → hit return → miss compute LLM → `SETEX` with TTL.
- **Tenant-Scoped Keys + Invalidation:** Multi-tenant SaaS me kabhi `tenant_id` ke bina cache key mat banao; document update par tenant namespace version bump (`rag:v{rev}:{tenant}:{hash}`) instant invalidation deta hai!
- **Sliding-Window Rate Limiter (Sorted Set `ZSET`):** Store request timestamps, `ZREMRANGEBYSCORE` purane drop karo, `ZCARD` check karo — atomic Lua script race conditions rokta hai.

```mermaid
flowchart LR
    Req["API Request"] --> RL{"Redis Lua Rate Limit\n< 60 req/min?"}
    RL -->|"No"| E429["429 Too Many Requests"]
    RL -->|"Yes"| Cache{"Redis Cache GET"}
    Cache -->|"Hit"| Fast["Return (<2ms)"]
    Cache -->|"Miss"| LLM["Call RAG / NVIDIA NIM -> SETEX"]
```

## 3. Hands-on Python Simulation (Sliding Window + TTL Cache)

```python
import time
from collections import deque

class LocalRedisPatterns:
    def __init__(self):
        self.kv: dict[str, tuple[float, str]] = {}
        self.zsets: dict[str, deque[float]] = {}

    def setex(self, key: str, ttl_s: float, value: str) -> None:
        self.kv[key] = (time.monotonic() + ttl_s, value)

    def get(self, key: str) -> str | None:
        item = self.kv.get(key)
        if not item or item[0] <= time.monotonic():
            self.kv.pop(key, None)
            return None
        return item[1]

    def allow_sliding(self, key: str, limit: int, window_s: float) -> bool:
        now = time.monotonic()
        q = self.zsets.setdefault(key, deque())
        while q and q[0] <= now - window_s:
            q.popleft()
        if len(q) >= limit:
            return False
        q.append(now)
        return True

if __name__ == "__main__":
    r = LocalRedisPatterns()
    r.setex("tenant-a:faq1", 60, "Leave is 12 days")
    print("Cache:", r.get("tenant-a:faq1"))
    print("Rate checks:", [r.allow_sliding("rl:tenant-a", 2, 60) for _ in range(3)])
```

## 4. Interview Q&A

**Q1. Cache stampede (thundering herd) kya hota hai aur kaise rokte ho?**
*Answer:* Jab popular key expire hoti hai aur 500 concurrent requests ek saath DB/LLM hit karti hain. Fix: singleflight lock (ek worker recompute kare), probabilistic early refresh, ya jittered TTL.

**Q2. Distributed rate limiting ke liye Redis me Lua script kyun use karte hain?**
*Answer:* `ZREMRANGEBYSCORE` + `ZCARD` + `ZADD` alag calls me race condition hota hai; Lua script Redis par single-threaded atomically execute hoti hai. Trade-off yeh hai ki Lua scripts ko Redis cluster hash-tags `{tenant_id}` chahiye aur script slow hone par sabhi clients block ho sakte hain, isliye O(1)/bounded logic rakho.

## 5. Interactive Quiz

<div class="atlas-quiz" data-title="Redis & Caching Check">
  <div class="atlas-quiz-body"></div>
  <script type="application/json">
  {
    "questions": [
      {
        "q": "Multi-tenant RAG app me Redis answer cache keys ko document update par safely invalidate karne ka clean pattern kya hai?",
        "options": ["Key me tenant_id + index_version include karna", "Har minute poora Redis FLUSHALL chalana", "Cache me sirf question string rakhna"],
        "answer": 0,
        "explain": "Tenant-scoped + versioned keys se cross-tenant leak aur stale answers dono bach jaate hain."
      }
    ]
  }
  </script>
</div>

**Related:** [DBMS Fundamentals](dbms-fundamentals.md) · [Distributed Systems](../system-design/distributed-systems.md) · [Project 08 Capstone](../projects/08-ai-capstone.md)
