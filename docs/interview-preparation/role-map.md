---
title: AI Career Role Map
description: Clear skills matrix and interview comparison for AI Engineer, ML Engineer, Data Scientist, LLM Application Developer, and MLOps Engineer roles.
tags: [career, interview]
status: evergreen
difficulty: beginner
---

# AI Career Role Map — Kaunsa Role Kya Maangta Hai?

Beginners aksar *Data Scientist*, *ML Engineer*, *LLM Application Developer*, aur *AI Engineer* ko ek hi job samajh lete hain aur galat portfolio banakar reject hote hain. Yeh role map har role ka daily work, interview rubric, aur is Atlas ke exact preparation path ko clear karta hai.

## 1. Role Summary Snapshot

| Role | Primary Focus | Daily Stack | Portfolio Proof That Wins |
|---|---|---|---|
| **AI Engineer** | End-to-end LLM/RAG/Agent apps, guardrails, evals, APIs | Python, FastAPI, Hybrid RAG, LangGraph, MCP, Eval harnesses | Production-shaped RAG + Agent/MCP apps with tests, auth, evals |
| **LLM Application Developer** | Rapid product workflows, prompting, structured UIs, connectors | Python/TS, LangChain/LangGraph, OpenAI/NIM APIs, React/Streamlit | Reliable tool-calling apps, streaming UX, clean prompt versioning |
| **ML Engineer (MLE)** | Classical & DL modeling, feature pipelines, inference optimization | PyTorch, scikit-learn, XGBoost, ONNX/vLLM, feature stores | Reproducible training + offline/online eval parity + latency benchmarks |
| **Data Scientist (DS)** | Business hypotheses, experimentation, causal/A-B testing, modeling | SQL, Pandas/Polars, stats, LightGBM, notebooks + dashboards | Crisp A/B experiment design, cohort/funnel insights, revenue impact |
| **MLOps Engineer** | GPU clusters, model registries, CI/CD/CT, observability, serving | Docker, Kubernetes, vLLM, Prometheus/Grafana, Terraform, CI/CD | Automated deploy pipelines, GPU utilization math, canary rollbacks |

---

## 2. Skills Matrix (0 = Nice-to-know, 3 = Deep Must-Have)

| Skill Axis | AI Engineer | LLM App Dev | ML Engineer | Data Scientist | MLOps Engineer | Atlas Reference |
|---|:---:|:---:|:---:|:---:|:---:|---|
| **Python & Async (`asyncio`, typing)** | 3 | 2 | 3 | 2 | 3 | [Part 02](../python/index.md) |
| **SQL & Data Modeling** | 2 | 1 | 2 | 3 | 2 | [Part 03](../databases/index.md) |
| **FastAPI, REST, SSE & Auth** | 3 | 3 | 2 | 1 | 3 | [Part 08](../fastapi/index.md) |
| **Statistics, A/B & Experimentation** | 1 | 1 | 2 | 3 | 1 | [Part 01](../mathematics/index.md) |
| **Classical ML & Feature Eng.** | 1 | 1 | 3 | 3 | 1 | [Part 04](../machine-learning/index.md) |
| **PyTorch, Transformers & Fine-Tuning** | 2 | 1 | 3 | 1 | 2 | [Part 05](../deep-learning/index.md), [Part 21](../fine-tuning/index.md) |
| **Hybrid RAG, Chunking & Vector DBs** | 3 | 3 | 2 | 1 | 2 | [Part 09](../rag/index.md) |
| **LangChain / LangGraph / MCP / Agents** | 3 | 3 | 1 | 0 | 1 | [Parts 10–13](../agentic-ai/index.md) |
| **LLM Evals, Guardrails & Security** | 3 | 3 | 2 | 1 | 2 | [Part 14](../production-ai/index.md), [Part 22](../evals/index.md) |
| **Local LLMs, vLLM & Quantization** | 2 | 1 | 2 | 0 | 3 | [Part 20](../local-llms/index.md) |
| **Docker, CI/CD, Observability & K8s** | 2 | 1 | 2 | 0 | 3 | [Part 15](../devops/index.md) |
| **DSA + System Design** | 3 | 2 | 3 | 2 | 3 | [Part 16](../dsa/index.md), [Part 17](../system-design/index.md) |

---

## 3. What Each Interview Actually Tests

### A. AI Engineer Interview Loop
1. **Screening / Coding (45m):** Python data manipulation, `asyncio` concurrency, rate-limiter / log parser / JSON retry loop, LeetCode Easy-Medium patterns.
2. **Applied LLM & RAG Deep Dive (60m):** Chunking tradeoffs, BM25 vs dense vs RRF, context rot, structured output reliability, prompt injection layers, RAG eval metrics (`hit@k`, MRR, faithfulness).
3. **Architecture & Agent Round (45–60m):** Design multi-tenant RAG or streaming gateway ([Part 17](../system-design/index.md)), state persistence in LangGraph, tool sandboxing in MCP.
4. **Portfolio / Behavioral (45m):** Deep inspection of 1–2 repos — *"Why did you pick SQLite/pgvector here?", "Show me how you tested 429 retries or cross-tenant isolation."*

### B. LLM Application Developer Interview Loop
1. **Practical Build / Pair-Programming (60–90m):** Build a mini tool-calling assistant or streaming FastAPI + clean frontend endpoint live with fallback handling.
2. **Prompting & Structured Outputs (45m):** Pydantic schema enforcement, tool-arg failure recovery, latency optimization (TTFT vs total tokens).
3. **Product & UX Thinking (45m):** Human-in-the-loop approvals, streaming citations cleanly, graceful degradation when upstream LLM times out.

### C. ML Engineer Interview Loop
1. **DSA + ML Coding (60m):** Implement logistic regression / k-means / cosine similarity / mini-batch loop cleanly in NumPy, plus medium algorithmic coding.
2. **ML Theory + Failure Modes (60m):** Bias-variance, class imbalance (`PR-AUC` vs `ROC-AUC`), data leakage, embedding training losses, LoRA matrix decomposition (`W + BA`).
3. **ML System Design (60m):** Two-stage retrieval + ranking architecture (candidate generation -> feature store -> LTR reranker), training-serving skew, shadow deploys.

### D. Data Scientist Interview Loop
1. **SQL + Product Sense (45–60m):** Multi-CTE window functions (`ROW_NUMBER`, `LAG`, retention cohorts — practice all 51 exercises in [SQL Exercises](../databases/sql-exercises.md)), funnel drop debugging.
2. **Experimentation & Stats (45m):** Sample size / MDE math, p-value vs confidence interval, novelty effect, peeking bias, CUPED variance reduction.
3. **Business Case & Modeling (45m):** Framing business KPIs into precision/recall cost matrices and explainable feature importance.

### E. MLOps Engineer Interview Loop
1. **Linux, Docker, Networking & K8s (60m):** Multi-stage container builds, OOMKills, liveness vs readiness probes, GPU node scheduling.
2. **LLM Serving & VRAM Math (45m):** KV cache calculation, PagedAttention, continuous batching, FP16 vs AWQ/INT4 memory footprint ([VRAM Chapter](../local-llms/quantization-and-vram-math.md)).
3. **Reliability & CI/CD (45m):** Canary rollout for prompt/model version changes, OpenTelemetry tracing, budget alerts, automated rollback gates.

---

## 4. Which Track Should You Pick Right Now?

- **Fresher / CS Grad / Backend Dev moving to AI:** Target **AI Engineer** or **LLM App Dev**. Build Projects `02`, `04`, `06`, `07`, and `08` end-to-end and drill SQL + FastAPI + RAG evals.
- **Strong Math + PyTorch / Kaggle background:** Target **ML Engineer**. Pair `03`/`04` retrieval systems with Part 04 (Classical ML), Part 05 (Deep Learning), and Part 21 (Fine-Tuning).
- **Analyst / Non-CS quantitative background:** Target **Data Scientist** first using Part 01 (Math/Stats), Part 03 (51 SQL Exercises), and Part 04 (ML), then expand into LLM evaluation (Part 22).
- **DevOps / SRE / Cloud background:** Target **MLOps Engineer** using Part 08 (FastAPI), Part 14 (Production AI), Part 15 (DevOps/CI), and Part 20 (Local LLMs / vLLM).

> **Red Flag Check:** Resume me *"AI/ML/DS/MLOps Engineer"* sab ek saath mat likho. Ek primary target role choose karo aur top 2 projects us role ke exact rubric ke hisaab se tailor karo.
