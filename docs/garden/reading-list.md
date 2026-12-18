---
title: Curated Reading List
description: 32 primary-source papers, engineering RFCs, and official specifications for AI Engineers, each with a concise engineering takeaway.
date: 2026-12-18
tags:
  - garden
  - reference
---

# 📚 Curated Reading List — 32 Primary Sources (High-Signal Only)

Random AI hype threads aur copy-pasted blog posts skip karo. Har item neeche **primary paper, official engineering blog, ya formal spec** hai — aur har entry ke saath likha hai ki **exactly kyun padhna chahiye**.

## 1. Transformers, Attention & LLM Scaling
1. **Attention Is All You Need (Vaswani et al., 2017)** — [arxiv.org/abs/1706.03762](https://arxiv.org/abs/1706.03762) — Self-attention `QK^T`, scaled dot-product aur positional encoding ka original mathematical derivation.
2. **GPT-3: Language Models are Few-Shot Learners (Brown et al., 2020)** — [arxiv.org/abs/2005.14165](https://arxiv.org/abs/2005.14165) — Prove karta hai ki in-context prompting bina weight updates ke generalize kar sakti hai.
3. **Training Compute-Optimal LLMs / Chinchilla (Hoffmann et al., 2022)** — [arxiv.org/abs/2203.15556](https://arxiv.org/abs/2203.15556) — Batata hai ki parameters aur training tokens ~1:20 ratio me scale karne chahiye, sirf model size nahi.
4. **FlashAttention (Dao et al., 2022)** — [arxiv.org/abs/2205.14135](https://arxiv.org/abs/2205.14135) — IO-aware GPU SRAM tiling se O(N^2) HBM memory bottleneck khatam karke attention accelerate karna.
5. **PagedAttention / vLLM (Kwon et al., 2023)** — [arxiv.org/abs/2309.06180](https://arxiv.org/abs/2309.06180) — Virtual memory paging jaisa KV-cache block allocator jo serving throughput 2-4x badhata hai.
6. **RoFormer / Rotary Position Embeddings (Su et al., 2021)** — [arxiv.org/abs/2104.09864](https://arxiv.org/abs/2104.09864) — Llama, Qwen, aur Mistral models me relative position encoding kaise work karti hai.
7. **GQA: Grouped-Query Attention (Ainslie et al., 2023)** — [arxiv.org/abs/2305.13245](https://arxiv.org/abs/2305.13245) — KV heads share karke inference KV-cache VRAM 4-8x kam karne ka standard architecture.

## 2. RAG, Embeddings & Retrieval Engineering
8. **Retrieval-Augmented Generation (Lewis et al., 2020)** — [arxiv.org/abs/2005.11401](https://arxiv.org/abs/2005.11401) — Parametric weights vs non-parametric dense retrieval index combine karne ka foundational paper.
9. **Dense Passage Retrieval / DPR (Karpukhin et al., 2020)** — [arxiv.org/abs/2004.04906](https://arxiv.org/abs/2004.04906) — In-batch negatives ke saath bi-encoder retrieval embeddings train karne ki technique.
10. **Reciprocal Rank Fusion (Cormack et al., 2009)** — [dl.acm.org/doi/10.1145/1571941.1572114](https://dl.acm.org/doi/10.1145/1571941.1572114) — Calibrated probability scores ke bina heterogeneous rankers (BM25 + Vector) merge karne ka math.
11. **Maximal Marginal Relevance / MMR (Carbonell & Goldstein, 1998)** — [dl.acm.org/doi/10.1145/290941.291025](https://dl.acm.org/doi/10.1145/290941.291025) — Retrieval chunks me redundancy hata kar relevance vs diversity balance karna.
12. **Anthropic: Contextual Retrieval (2024)** — [anthropic.com/news/contextual-retrieval](https://www.anthropic.com/news/contextual-retrieval) — Har chunk ko document-level context prepend karke hybrid retrieval failure rate drastically ghatana.
13. **RAGAS: Automated Evaluation of RAG (Es et al., 2023)** — [arxiv.org/abs/2309.15217](https://arxiv.org/abs/2309.15217) — Faithfulness, Context Recall aur Answer Relevance ko reference-free metrics me formalize karna.
14. **Lost in the Middle (Liu et al., 2023)** — [arxiv.org/abs/2307.03172](https://arxiv.org/abs/2307.03172) — Empirically dikhata hai ki LLMs long context ke start/end par dhyan dete hain aur beech ke facts miss karte hain.

## 3. Fine-Tuning, Quantization & Alignment
15. **LoRA: Low-Rank Adaptation (Hu et al., 2021)** — [arxiv.org/abs/2106.09685](https://arxiv.org/abs/2106.09685) — Frozen base weights ke upar low-rank `BA` matrices train karke memory 10x bachana.
16. **QLoRA (Dettmers et al., 2023)** — [arxiv.org/abs/2305.14314](https://arxiv.org/abs/2305.14314) — 4-bit NormalFloat quantization + paged optimizers se single 48 GB GPU par 65B model fine-tune karna.
17. **Direct Preference Optimization / DPO (Rafailov et al., 2023)** — [arxiv.org/abs/2305.18290](https://arxiv.org/abs/2305.18290) — Alag RLHF reward model aur PPO loop ke bina chosen vs rejected pairs par stable alignment.
18. **AWQ: Activation-aware Weight Quantization (Lin et al., 2023)** — [arxiv.org/abs/2306.00978](https://arxiv.org/abs/2306.00978) — Salient 1% channels protect karke 4-bit quantization loss nearly zero rakhna.

## 4. Agents, Tools & Evaluation
19. **ReAct: Reasoning and Acting (Yao et al., 2022)** — [arxiv.org/abs/2210.03629](https://arxiv.org/abs/2210.03629) — Thought → Action → Observation loop jo LLM tool agents ka backbone bana.
20. **Anthropic: Building Effective Agents (2024)** — [anthropic.com/research/building-effective-agents](https://www.anthropic.com/research/building-effective-agents) — Deterministic workflows vs autonomous agents choose karne ki practical engineering taxonomy.
21. **Judging LLM-as-a-Judge / MT-Bench (Zheng et al., 2023)** — [arxiv.org/abs/2306.05685](https://arxiv.org/abs/2306.05685) — Pairwise LLM judging biases (position bias, verbosity bias) aur calibration methods.
22. **Model Context Protocol Specification** — [modelcontextprotocol.io](https://modelcontextprotocol.io/) — Host-Client-Server JSON-RPC architecture, Tools/Resources/Prompts aur Streamable HTTP transport rules.

## 5. Production Backend, APIs, Security & Standards
23. **OWASP Top 10 for LLM Applications** — [owasp.org/www-project-top-10-for-large-language-model-applications](https://owasp.org/www-project-top-10-for-large-language-model-applications/) — Prompt injection, insecure output handling, excessive agency aur data poisoning threat catalog.
24. **FastAPI Official Documentation** — [fastapi.tiangolo.com](https://fastapi.tiangolo.com/) — Async dependency injection, Pydantic v2 serialization aur OpenAPI schema generation patterns.
25. **Pydantic v2 Validation Docs** — [docs.pydantic.dev](https://docs.pydantic.dev/latest/) — Strict structured output contracts (`model_validate_json`, `Field`) Rust core ke saath.
26. **NVIDIA NIM LLM API Reference** — [docs.api.nvidia.com/nim/reference/llm-apis](https://docs.api.nvidia.com/nim/reference/llm-apis) — Hosted `integrate.api.nvidia.com/v1` endpoints, chat/embeddings schemas aur error contracts.
27. **PostgreSQL Documentation & Indexes** — [postgresql.org/docs](https://www.postgresql.org/docs/) — `EXPLAIN ANALYZE`, MVCC isolation levels, B-Tree/GIN indexing aur transactional locking.
28. **pgvector GitHub & HNSW Index Guide** — [github.com/pgvector/pgvector](https://github.com/pgvector/pgvector) — Iterative filtering, HNSW `m`/`ef_construction` tuning aur relational + vector joins.
29. **LangChain Python Docs (v1.x)** — [docs.langchain.com](https://docs.langchain.com/) — Modern `create_agent`, `@tool` contracts, runnable pipelines aur structured outputs.
30. **LangGraph Documentation (v1.x)** — [docs.langchain.com/oss/python/langgraph](https://docs.langchain.com/oss/python/langgraph/) — State reducers, checkpointers, retries, subgraphs aur `interrupt()` human-in-the-loop patterns.
31. **Google SRE Book (Handling Overload & Cascading Failures)** — [sre.google/sre-book/table-of-contents](https://sre.google/sre-book/table-of-contents/) — Token-bucket rate limiting, load shedding, exponential backoff aur circuit breakers.
32. **HTTP/1.1 & Server-Sent Events (MDN Web Docs)** — [developer.mozilla.org/en-US/docs/Web/API/Server-sent_events](https://developer.mozilla.org/en-US/docs/Web/API/Server-sent_events) — `text/event-stream` framing aur connection lifecycle jo token streaming powers karta hai.
