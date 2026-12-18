---
title: Distributed Systems
---

# Distributed Systems — Replication, Consistency, Queues aur Backpressure

## 1. Introduction

Ek machine se aage badhte hi distributed problems shuru: network fail hota hai, data
do machines pe hai — kaunsa sach? Yeh chapter core distributed concepts cover karta hai
— interview me "distributed systems round" ka aur production debugging ka base.

## 2. Why does this exist?

Scale + availability = multiple machines. Multiple machines = partial failures, network
partitions, concurrent writes. In concepts ko samajh ke hi: databases ki behaviour
(replication lag), queues ki guarantees (at-least-once), aur APIs ki semantics
(idempotency) properly design hoti hain.

## 3. Learning objectives

- Replication (leader-follower, multi-leader, leaderless) + sharding/partitioning
- Consistency models + CAP theorem + eventual consistency
- Transactions across services, idempotency, retries
- Distributed locking, message delivery semantics, backpressure
- Circuit breakers at system level

## 4. Prerequisites

[System Design Fundamentals](fundamentals.md) + [DBMS](../databases/dbms-fundamentals.md).

## 5. Conceptual explanation

### Replication patterns

- **Single-leader (standard):** writes → leader; replicas async/sync follow.
  Read scaling + HA; tradeoff = **replication lag** (replica stale reads).
- **Multi-leader:** writes multiple places — conflict resolution complexity; offline-
  capable systems me.
- **Leaderless (Dynamo-style):** quorum reads/writes (W+R>N) — tunable consistency.

### Sharding / partitioning

Data ko nodes me baanto (key range ya **consistent hashing**). Shard key selection
critical: user_id = tenant-local queries efficient; hot-key risk (celebrity user) —
salting. Cross-shard transactions expensive — design me avoid karo (co-locate related
data).

### Consistency + CAP

- **CAP:** partition (network split) hone par consistency **ya** availability — choose
  one. Normal times (no partition) dono possible — CAP ko "partition ke waqt tradeoff"
  samjho.
- **Consistency models:** strong/linearizable (har read latest write) → sequential →
  causal → **eventual** (replica lag window). Practical: reads-corrected-reads
  ("read your own writes" — user ka apna data leader se), monotonic reads.

### Idempotency — the distributed glue

Retries (at-least-once queues, flaky networks) duplicates banate hain:
```text
POST /v1/ingest  with Idempotency-Key: <uuid>
Server: pehli baar process + result cache (key → result, TTL 24h)
Retry same key → cached result (no duplicate work)
```
Har write API + har queue consumer ko idempotent design karo
([reliability](../production-ai/reliability-observability.md)).

### Distributed locking

Cross-instance mutual exclusion: Redis `SET key value NX EX ttl` (fast) ya
ZooKeeper/etcd (stronger). **Fencing tokens** (monotonic version) — stale lock holder
ka stale write block. Leases with TTL — crashed holder ki lock eventually release.

### Message delivery semantics

| Semantics | Matlab | Consumer duty |
|---|---|---|
| At-most-once | loss possible | accept loss |
| **At-least-once** (common) | duplicates possible | **idempotent processing** |
| Exactly-once | marketing-ish | end-to-end de-dup + transactional sinks |

DLQ (dead-letter queue) — repeatedly failing messages ko isolate + alert.

### Backpressure

Consumer fast na ho to: (1) bounded queues (reject/drop policy explicit); (2) rate
limiting upstream; (3) bulkheads (per-dependency isolation); (4) scale consumers.
Bina backpressure ke: memory explosion → cascade failure
([reliability](../production-ai/reliability-observability.md)).

## 6. Visual explanation

```mermaid
flowchart LR
    P["Producer"] --> Q[("Queue<br/>at-least-once + DLQ")]
    Q --> W1["Worker 1<br/>(idempotent)"]
    Q --> W2["Worker 2"]
    W1 & W2 --> DB[("Postgres<br/>leader + replicas")]
    DB -.->|"replication lag"| R["Replica reads<br/>(stale-ok paths)"]
```

**Diagram kya batata hai:** queue decouples producer/consumer (backpressure buffer);
consumers idempotent; DB replication ka lag-aware read design.

## 7. Code demonstration — idempotent consumer pattern

```python
# idempotent_consumer_demo.py — at-least-once queue + dedupe store (in-memory)
import time

class IdempotencyStore:
    def __init__(self, ttl_s: float = 300.0):
        self.ttl, self.seen = ttl_s, {}
    def check_and_record(self, key: str) -> bool:
        """True = pehli baar (process karo); False = duplicate (skip)."""
        now = time.time()
        self.seen = {k: t for k, t in self.seen.items() if now - t < self.ttl}
        if key in self.seen:
            return False
        self.seen[key] = now
        return True

def process_message(store: IdempotencyStore, msg_id: str, payload: dict) -> str:
    if not store.check_and_record(msg_id):
        return f"SKIP duplicate {msg_id}"
    # real work: DB write / LLM call (yahan mock)
    return f"PROCESSED {msg_id}: {payload.get('text', '')[:30]}"

if __name__ == "__main__":
    store = IdempotencyStore()
    for attempt in range(3):                       # queue ne 3 baar deliver kiya (retries)
        print(process_message(store, "msg-42", {"text": "index this doc"}))
```

Expected: `PROCESSED msg-42...` → `SKIP duplicate msg-42` → `SKIP duplicate msg-42`.
Production: Redis `SETNX + EXPIRE` ya DB unique constraint (transactional).

## 8. Common mistakes

- **Exactly-once expectation** — end-to-end exactly-once expensive/mostly illusion;
  idempotency + de-dup karo.
- **Replica reads for write-then-read flows** — stale read; own-writes leader se.
- **Shard key random** — cross-shard joins everywhere; co-location socho.
- **Unbounded queues** — memory death; bounded + policy.
- **Locks without TTL/fencing** — crashed holder = deadlock.

## 9. Exercises (condensed)

1. Redis-based distributed lock implement karo (SET NX EX + token + Lua release).
2. Rate limiter (fixed window) — race condition analysis karo (INCR atomic kyun safe).
3. Fan-out fan-in job pipeline design: 10k docs → parallel embed → done-callback.

**Answers:** 2 — INCR atomic hai (single command) — read-then-write naive pattern race
karta hai; 3 — queue + worker pool + aggregation state + idempotent completion.

## 10. Interview Questions (condensed)

**Q1. CAP theorem practical meaning?** — Partition par choose karo: CP (banking,
metadata stores) ya AP (feeds, caches). Most systems per-operation tuning karte hain.

**Q2. Idempotency keys kaise design?** — Client-generated UUID per logical operation;
server stores key→result with TTL; concurrent same-key requests → one wins, other 409/
cached response.

**Q3. Replication lag handle?** — Own-writes → leader; monotonic session reads;
version vectors for conflict-aware reads; UX me eventual consistency accept.

**Q4. Backpressure kaise implement?** — Bounded queues + admission control (429/503),
consumer-side concurrency caps, bulkhead isolation per dependency, autoscale on lag.

## 11. Quick Revision

- Replication: leader-follower standard; lag-aware reads.
- Sharding: consistent hash + shard-key design.
- Idempotency keys + at-least-once consumers = correctness combo.
- Backpressure: bounded queues + bulkheads + admission control.

<div class="atlas-quiz" data-title="Quick Quiz — Distributed Systems">
<div class="atlas-quiz-body"></div>
<script type="application/json">
{
  "questions": [
    {
      "q": "CAP theorem ke mutabik network partition (`P`) hone par distributed system ko kin do properties ke beech choose karna padta hai?",
      "options": [
        "CPU vs RAM",
        "Consistency (`C`) aur Availability (`A`)",
        "SQL vs Python",
        "GET vs POST"
      ],
      "answer": 1,
      "explain": "Partition tolerance mandatory hai kyunki real networks fail hote hain; partition hone par ya to stale read reject karke C chuno ya stale/available response dekar A."
    },
    {
      "q": "Payment ya LLM credit-deduction webhook retries me duplicate side-effects rokne ke liye kaunsa mechanism use hota hai?",
      "options": [
        "Idempotency key (client-generated unique request key ko DB me check/store karna)",
        "DNS cache flush",
        "Large font rendering",
        "Infinite timeout"
      ],
      "answer": 0,
      "explain": "Idempotency key ensure karti hai ki network retry se same operation do baar execute hone par bhi effect sirf ek baar apply ho."
    }
  ]
}
</script>
</div>

## 12. Related Chapters & References

- [AI System Designs](ai-system-designs.md) — distributed patterns ka application

**References** (verified 2026-12-18): Designing Data-Intensive Applications (Kleppmann)
— [dataintensive.net](https://dataintensive.net/); System Design Primer —
[github.com/donnemartin/system-design-primer](https://github.com/donnemartin/system-design-primer)

## Flashcard Interview Q&As (Deep Review)

**Q5. Distributed Tracing (`traceparent` / W3C Trace Context) multi-hop Gateway -> RAG -> LangGraph -> MCP latency bottlenecks kaise dikhata hai?**
*Answer:* Ek single incoming `trace_id` child spans me Gateway auth, BM25 query, Embedding API, Reranker, MCP SQL call, aur LLM TTFT ko waterfall chart me dikhata hai taaki exact p99 culprit optimize ho sake. `[tags: system-design, observability]`

**Q6. Outbox Pattern database writes aur message queue events (`document_uploaded`) ke beech dual-write inconsistency kaise fix karta hai?**
*Answer:* DB commit ke baad broker publish fail hone par orphan state banti hai; same ACID DB transaction me `outbox` table row likh kar background relay reliable at-least-once event delivery guarantee karta hai. `[tags: system-design, distributed]`

**Q7. Leader Election / Distributed Lease locks scheduled ingestion cron jobs me duplicate runs kaise rokte hain?**
*Answer:* Multiple app replicas ek hi cron schedule chalane par duplicate embedding bills banate hain; Redis/DB lease with fencing token + TTL ensure karta hai ki sirf ek active leader batch run kare. `[tags: system-design, distributed]`

**Q8. Hedged Requests vs Blind Retries P99 tail latency reduce karne me kya farak aur cost constraint rakhte hain?**
*Answer:* Hedged request sirf tab backup provider par parallel duplicate call bhejta hai jab primary P95 wait cross kar chuka ho — rare tail latency cut hoti hai (~5% extra calls) jabki blind retries sab slow requests double karti hain. `[tags: system-design, latency]`

**Q9. Eventual Consistency search indexing me read-your-own-writes UX bug kaise dikhta hai aur kaise fix karte hain?**
*Answer:* User PDF upload karte hi turant chat puchta hai jabki async embedding worker ko 3 seconds lagte hain; indexing `status=ready` polling, synchronous small-doc fast path, ya UI progress banner confusion rokta hai. `[tags: system-design, rag]`

**Q10. Rate limiting multi-region APIs me global strict counter vs regional edge quota + async sync trade-off kya hai?**
*Answer:* Cross-region synchronous Redis check har call me 50–150ms WAN RTT add karta hai; regional local token buckets async periodic quota reconciliation ke saath ultra-fast enforcement dete hain with minor burst tolerance. `[tags: system-design, scaling]`

**Q11. Vector index Blue/Green namespace swap zero-downtime embedding upgrades me kyun zaroori hai?**
*Answer:* Live table me mixed old aur new vector dimensions/models overwrite karne se search scores garbage ho jaate hain; naya `v2` index shadow backfill aur eval pass hone ke baad atomic pointer flip seamless swap deta hai. `[tags: system-design, vectordb]`

**Q12. PII encryption-at-rest + envelope encryption (DEK/KEK) enterprise BYOK tenants ke liye kaise kaam karta hai?**
*Answer:* Har tenant ke chunks ek Data Encryption Key (DEK) se encrypt hote hain aur woh DEK customer-controlled KMS Key Encryption Key (KEK) se wrap hota hai — key revoke karte hi tenant data instantly unreadable ho jaata hai. `[tags: system-design, security]`
