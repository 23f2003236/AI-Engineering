---
title: AI Engineering Glossary (A–Z)
description: 120+ essential AI Engineering terms explained in crisp Hinglish with chapter links.
tags:
  - glossary
  - foundations
---

# 📖 AI Engineering Glossary (A–Z)

Kisi bhi term par quickly revision karna ho to filter box me type karo.

<input id="atlas-glossary-filter" type="search" placeholder="Search term (e.g. RRF, KV-cache, LoRA, MCP)..." aria-label="Filter glossary terms" style="width:100%;max-width:460px;padding:0.55rem 0.85rem;border-radius:8px;border:1px solid rgba(148,163,184,0.4);background:transparent;color:inherit;margin-bottom:1rem;" />

<div id="atlas-glossary-list" markdown="1">

| Term | Hinglish Explanation | Deep Dive |
|---|---|---|
| **ACID** | Atomicity, Consistency, Isolation, Durability — reliable database transactions ki 4 guarantees. | [DBMS Fundamentals](databases/dbms-fundamentals.md) |
| **Activation Function** | Neural network layer me non-linearity laane wala function (ReLU, GELU, Sigmoid) taaki complex patterns seekh sake. | [Neural Networks](deep-learning/neural-networks.md) |
| **Agent** | LLM + tools + memory jo goal ke hisaab se loop me khud decide karta hai ki agla action kya lena hai. | [Agent Fundamentals](agentic-ai/agent-fundamentals.md) |
| **ANN (Approximate Nearest Neighbor)** | Millions of vectors me exact O(n) scan ke bajaye sub-linear time me top-k similar vectors dhoondhna (HNSW, IVF). | [Vector Databases](databases/vector-databases.md) |
| **API Gateway** | Centralized proxy jo auth, rate limiting, routing, fallback, aur token accounting handle karta hai. | [FastAPI AI APIs](fastapi/ai-apis-fastapi.md) |
| **ASGI** | Asynchronous Server Gateway Interface — Python async web servers (Uvicorn + FastAPI) ka standard. | [FastAPI Foundations](fastapi/fastapi-foundations.md) |
| **Attention (Self-Attention)** | Har token ko sequence ke baaki sab tokens ke relevance ke hisaab se weighted blend karne ka mechanism (`softmax(QK^T/sqrt(d_k))V`). | [Transformers](deep-learning/transformers.md) |
| **Backpropagation** | Chain rule se loss ka gradient har weight tak piche propagate karna taaki optimizer weights update kare. | [Neural Networks](deep-learning/neural-networks.md) |
| **Batching** | Multiple inputs ko ek saath group karke GPU/API throughput badhana. | [Multimodal & Routing](generative-ai/multimodal-and-routing.md) |
| **Bias-Variance Tradeoff** | Underfitting (too simple) vs overfitting (training data ratt lena) ke beech ka balance. | [ML Foundations](machine-learning/ml-foundations.md) |
| **BM25 (Okapi BM25)** | Keyword/lexical ranking formula jo term frequency saturation aur document length normalize karta hai; exact IDs me best. | [Advanced Retrieval](rag/advanced-retrieval.md) |
| **BPE (Byte-Pair Encoding)** | Frequent character/byte pairs ko merge karke subword vocabulary banane ka tokenization algorithm. | [NLP & Embeddings](deep-learning/nlp-embeddings.md) |
| **Checkpointer** | LangGraph me har super-step ke baad state save karne wala store (`InMemorySaver` / `PostgresSaver`) — crash resume + HITL enable karta hai. | [LangGraph Fundamentals](langgraph/graph-fundamentals.md) |
| **Chunking** | Bade documents ko overlap ke saath searchable chunks me todna taaki embeddings aur LLM context clean rahe. | [Ingestion & Chunking](rag/ingestion-chunking.md) |
| **Circuit Breaker** | Consecutive upstream failures par temporary traffic rook kar fallback par bhejna taaki cascading outage na ho. | [Reliability & Observability](production-ai/reliability-observability.md) |
| **Citation Grounding** | Answer me har factual claim ko `[1]`, `[2]` retrieved chunk IDs se link karna aur unverified guesses refuse karna. | [RAG Introduction](rag/rag-introduction.md) |
| **Context Window** | Ek LLM call me input + output tokens ki maximum allowed limit. | [LLM Fundamentals](deep-learning/llm-fundamentals.md) |
| **Cosine Similarity** | Do vectors ke beech angle ka cosine (`[-1, 1]`); length ignore karke sirf semantic direction compare karta hai. | [Linear Algebra](mathematics/linear-algebra-essentials.md) |
| **Cross-Encoder Reranker** | Query + candidate chunk ko ek saath model me daal kar high-precision relevance score nikalna (top-50 → top-5). | [Advanced Retrieval](rag/advanced-retrieval.md) |
| **Data Leakage** | Test/future data ki jankari training preprocessing me leak ho jana — fake high accuracy deta hai. | [ML Foundations](machine-learning/ml-foundations.md) |
| **Dead-Letter Queue (DLQ)** | Retries exhaust hone ke baad failed ingestion jobs ko inspect/replay ke liye alag queue me bhejna. | [AI System Designs II](system-design/ai-system-designs-2.md) |
| **DPO (Direct Preference Optimization)** | Reward model ke bina chosen vs rejected outputs par seedhe LLM align karne ki technique. | [Fine-Tuning & Alignment](fine-tuning/index.md) |
| **Embedding** | Text/image ko fixed-dimension dense vector (e.g. 384/1024/2048 floats) me map karna jahan similar meaning paas hote hain. | [NLP & Embeddings](deep-learning/nlp-embeddings.md) |
| **EXPLAIN / EXPLAIN ANALYZE** | SQL database query planner kaise scan/index/join chalayega (aur actual runtime kya raha) dekhne ka tool. | [SQL Essentials](databases/sql-essentials.md) |
| **Faithfulness** | RAG metric: kya generated answer sirf retrieved context par based hai (no hallucination)? | [RAG Evaluation](rag/evaluation-production.md) |
| **Few-Shot Prompting** | Prompt ke andar 2–5 solved input-output examples dekar format aur accuracy improve karna. | [Prompt Engineering](generative-ai/prompt-engineering.md) |
| **Function / Tool Calling** | LLM ko typed JSON schemas dena taaki wo text ke bajaye structured tool name + arguments emit kare. | [NVIDIA Chat & Tools](nvidia-nim/nvidia-chat-streaming-tools.md) |
| **GIL (Global Interpreter Lock)** | CPython lock jo ek process me ek waqt me sirf ek thread ko Python bytecode chalane deta hai (I/O par release hota hai). | [Async & Concurrency](python/async-concurrency.md) |
| **Golden Dataset** | Hand-curated questions + expected sources/answers ka regression suite jo har prompt/code change par run hota hai. | [RAG Evaluation](rag/evaluation-production.md) |
| **Gradient Descent** | Loss surface ke negative gradient ki direction me step le kar weights optimize karne ka algorithm. | [Calculus & Optimization](mathematics/calculus-optimization.md) |
| **Hallucination** | Jab LLM confident tone me galat ya context se bahar invented facts bol deta hai. | [LLM Fundamentals](deep-learning/llm-fundamentals.md) |
| **HITL (Human-in-the-Loop)** | Destructive ya high-risk action se pehle workflow `interrupt()` par ruk kar human approval lena. | [LangGraph Fundamentals](langgraph/graph-fundamentals.md) |
| **HNSW** | Hierarchical Navigable Small World — multi-layer graph index jo high-recall, sub-millisecond vector search deta hai. | [Vector Databases](databases/vector-databases.md) |
| **Hybrid Search** | Dense semantic vectors + sparse BM25 keywords ko combine karke RRF se merge karna. | [Advanced Retrieval](rag/advanced-retrieval.md) |
| **Idempotency** | Same request/key dobara chalane par duplicate side effects na hona (safe retries ke liye essential). | [Distributed Systems](system-design/distributed-systems.md) |
| **Indirect Prompt Injection** | Retrieved documents ya tool outputs me chhupi malicious instructions jo agent ko hijack karne ki koshish karein. | [AI Security](production-ai/ai-security.md) |
| **KV-Cache** | Transformer inference me past tokens ke Key/Value tensors store rakhna taaki har new token generation O(n) rahe. | [Transformers](deep-learning/transformers.md) |
| **LCEL** | LangChain Expression Language — `prompt | model | parser` pipe composition jisme `invoke/stream/batch` milta hai. | [LangChain Core](langchain/core-concepts.md) |
| **LoRA / QLoRA** | Base weights freeze rakh kar chhote low-rank adapter matrices (aur 4-bit quantized base) fine-tune karna. | [Fine-Tuning & Alignment](fine-tuning/index.md) |
| **MCP (Model Context Protocol)** | Open JSON-RPC protocol jo Host/Client aur external Tools/Resources/Prompts servers ko N+M standard par jodta hai. | [MCP Fundamentals](mcp/mcp-fundamentals.md) |
| **MMR (Maximal Marginal Relevance)** | Retrieval diversity formula jo query relevance aur already-selected chunks se redundancy balance karta hai. | [Advanced Retrieval](rag/advanced-retrieval.md) |
| **MRR (Mean Reciprocal Rank)** | Pehle sahi retrieved document ki rank ke reciprocal (`1/rank`) ka average across queries. | [RAG Evaluation](rag/evaluation-production.md) |
| **nDCG** | Normalized Discounted Cumulative Gain — ranking quality metric jo top positions par relevant docs ko zyada weight deta hai. | [RAG Evaluation](rag/evaluation-production.md) |
| **NVIDIA NIM** | NVIDIA Inference Microservices — OpenAI-compatible API (`integrate.api.nvidia.com/v1`) ya self-hosted containers. | [NVIDIA Setup](nvidia-nim/nvidia-setup.md) |
| **pgvector** | PostgreSQL extension jo `vector(d)` columns, `<=>` cosine distance, aur HNSW/IVFFlat indexes SQL ke andar deta hai. | [Vector Databases](databases/vector-databases.md) |
| **Quantization** | Model weights ko FP16/BF16 se INT8 ya INT4 (GGUF/AWQ) me compress karke VRAM aur latency kam karna. | [Local LLMs](local-llms/index.md) |
| **RAG** | Retrieval-Augmented Generation — private/fresh chunks retrieve karke LLM context me inject karna with citations. | [RAG Introduction](rag/rag-introduction.md) |
| **Rate Limiting** | Token bucket / sliding window se per-user ya per-tenant RPM/TPM traffic cap karna (`429`). | [Reliability & Observability](production-ai/reliability-observability.md) |
| **ReAct** | Reason + Act loop jahan model pehle thought likhta hai, tool call karta hai, observation padhta hai, phir repeat/answer karta hai. | [Agent Fundamentals](agentic-ai/agent-fundamentals.md) |
| **Reducer** | LangGraph state field ka merge function (jaise `add_messages` append karta hai vs default overwrite). | [LangGraph Fundamentals](langgraph/graph-fundamentals.md) |
| **RRF (Reciprocal Rank Fusion)** | Score-scale-free merge formula `sum(1 / (k + rank))` (typically `k=60`) jo BM25 aur dense lists ko combine karta hai. | [Advanced Retrieval](rag/advanced-retrieval.md) |
| **SSE (Server-Sent Events)** | HTTP response stream (`text/event-stream`) jisse LLM tokens real-time client tak stream hote hain. | [LLM API Fundamentals](generative-ai/llm-api-fundamentals.md) |
| **Streamable HTTP** | Current MCP remote transport spec (HTTP POST + optional SSE stream; legacy HTTP+SSE deprecated). | [MCP Fundamentals](mcp/mcp-fundamentals.md) |
| **Structured Output** | LLM se strict Pydantic/JSON Schema match karta hua output enforce karna (`with_structured_output`). | [Prompt Engineering](generative-ai/prompt-engineering.md) |
| **Temperature / Top-p** | Token sampling controls: `temperature` logits scale karta hai (0 = deterministic); `top-p` cumulative probability mass trim karta hai. | [LLM Fundamentals](deep-learning/llm-fundamentals.md) |
| **Tenant Isolation** | Server-verified `tenant_id` se DB, vectors, cache, aur rate limits strictly separate rakhna taaki cross-tenant leak zero ho. | [AI System Designs III](system-design/ai-system-designs-3.md) |
| **Token** | Tokenizer (BPE) se nikla subword unit (~0.75 English word; Hindi/code me zyada tokens). | [NLP & Embeddings](deep-learning/nlp-embeddings.md) |
| **TTFT** | Time To First Token — user query bhejne se pehla streamed token dikhne tak ki latency. | [AI System Designs II](system-design/ai-system-designs-2.md) |

</div>
