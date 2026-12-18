---
title: Question Bank — LLM, RAG & Agents (50+ Q&A)
description: High-frequency LLM internals, RAG retrieval, evaluation, LangGraph, MCP, and Agentic AI interview questions with answers and follow-ups.
tags: [interview, rag, agents, llm]
status: evergreen
difficulty: intermediate
---

# 🧠 Interview Question Bank — LLMs, RAG, LangGraph, MCP & Agents

Har Q&A auto-sync hokar [Flashcards Trainer](../flashcards.md) me jaata hai!

**Q1. RAG vs Fine-Tuning — kab kaunsa choose karoge?**
*Answer:* Private/mutable knowledge aur verifiable citations ke liye **RAG**; consistent output style/domain tone/structured format distillation ke liye **Fine-Tuning**. Follow-up: *"Agar fine-tune ke baad bhi facts fresh chahiye to?"* → Hybrid: fine-tuned style + RAG retrieval!

**Q2. Hybrid Search me RRF (Reciprocal Rank Fusion) raw score addition se better kyun hai?**
*Answer:* BM25 unbounded scores aur cosine `[-1, 1]` alag scales par hote hain; RRF `1 / (k + rank)` sirf ranks use karta hai isliye zero tuning me stable fusion deta hai.

**Q3. Bi-encoder retriever vs Cross-encoder reranker me architecture difference?**
*Answer:* Bi-encoder query aur doc ko alag embed karta hai (fast ANN recall over millions); Cross-encoder query+doc ko jointly attend karta hai (high precision reranking on top-50 shortlist).

**Q4. Multi-tenant RAG me selective `tenant_id` filter ke saath HNSW recall kyun gir sakta hai?**
*Answer:* Post-filtering top-k global candidates me target tenant ke rare rows miss ho sakte hain. Fix: filtered HNSW iterative scan ya per-tenant partitioning.

**Q5. RAG system me hallucination kam karne ke 4 concrete engineering controls?**
*Answer:* (1) `min_relevance` refusal gate, (2) strict `[1]` citation prompting, (3) Pydantic output validation, (4) offline golden set with unanswerable refusal tests.

**Q6. Transformer Self-Attention me `sqrt(d_k)` scaling kyun zaroori hai?**
*Answer:* Large `d_k` par dot products ka variance badhta hai jisse softmax saturate hokar near-zero gradients deta hai; `sqrt(d_k)` variance ~1 stabilize karta hai.

**Q7. KV-Cache kya hai aur decode phase memory-bandwidth bound kyun hota hai?**
*Answer:* KV-cache past tokens ke Key/Value tensors store karta hai taaki new token generation O(n) rahe; har decode step par poore weights + KV cache GPU HBM se load karne padte hain.

**Q8. Prefill aur Decode latency metrics kya hain?**
*Answer:* Prefill determines **TTFT** (Time To First Token, compute-bound); Decode determines **TPOT / tokens-per-sec** (memory-bandwidth bound).

**Q9. Continuous Batching + PagedAttention (vLLM) throughput kaise badhate hain?**
*Answer:* PagedAttention KV-cache fragmentation khatam karta hai aur continuous batching completed sequences ko turant evict karke naye requests slot karta hai.

**Q10. Indirect Prompt Injection kya hai aur kaise defend karte ho?**
*Answer:* Retrieved docs/webpages me chhupi instructions jo model ko tool misuse par force karein. Defense: XML data isolation, least-privilege read-only tools, schema validation, aur HITL approval gates.

**Q11. LangGraph `interrupt()` aur checkpointer milkar HITL kaise enable karte hain?**
*Answer:* Checkpointer har super-step state persist karta hai; `interrupt()` par graph thread pause hota hai aur `Command(resume=...)` par wahin se resume hota hai.

**Q12. MCP Tools vs Resources vs Prompts me control ka difference?**
*Answer:* Tools model-invoked actions hain (writes need approval); Resources app/user-driven read-only context hain; Prompts user-selected templates hain.

**Q13. MCP SDK 2.x me security boundaries kaise enforce karte ho?**
*Answer:* Path sandboxing (`resolve().relative_to()`), read-only SQL checks (`SELECT` only), caller-scoped OAuth/token verification, aur audit logging.

**Q14. Agent kab banana chahiye aur deterministic workflow kab better hai?**
*Answer:* Fixed predictable steps → deterministic workflow (cheap, reliable, low latency). Dynamic open-ended branching/tool selection → agent with step & cost caps.

**Q15. LLM-as-Judge me position bias aur verbosity bias kaise control karte ho?**
*Answer:* Pairwise A/B comparison me dono orders run karke average nikalo, explicit discrete rubric (1–3 or binary) use karo, aur human labels se calibrate karo.

**Q16. Context engineering me prefix caching kaise maximize karte ho?**
*Answer:* Static system instructions aur tool definitions prompt ke **start** me rakho aur dynamic context/timestamps **end** me.

**Q17. `temperature=0` karne ke baad bhi LLM output 100% deterministic kyun nahi hota?**
*Answer:* Floating-point non-associativity in parallel GPU kernels, MoE batch-dependent routing, aur backend infra updates slight non-determinism la sakte hain.

**Q18. LoRA fine-tuning inference overhead zero kaise rakhta hai?**
*Answer:* Trained low-rank product `(alpha/r) * B @ A` base weight `W0` me directly add/merge ho sakta hai before deployment.

**Q19. Contextual Retrieval chunking quality kaise improve karta hai?**
*Answer:* Har chunk ke upar `[Document | Section]` situating context prepend karne se pronoun ambiguity door hoti hai aur BM25+dense dono recall badhta hai.

**Q20. Agent evaluation me outcome ke saath trajectory eval kyun zaroori hai?**
*Answer:* Model 10 wasteful redundant tool calls ke baad bhi sahi final text de sakta hai — trajectory cost aur efficiency regressions pakadti hai.

**Related:** [Question Bank: Python, SQL & ML](question-bank-python-sql-ml.md) · [Mock Interview](mock-interview.md)
