# CONTENT MATRIX

Har planned chapter ka tracked status. **Legend:**

- Status: `Published` (site pe live, complete teaching content) · `Planned` (nav/blueprint me hai, full chapter pending)
- Code: `verified` (demo/project actually executed 2026-12-18) · `docs-only` (syntax docs-verified, not executed) · `—` (no code)
- Diagram: `render-checked` (browser me Mermaid SVG verified via build) · `—`
- Depth: `full` (17-section template substantial coverage) · `core` (complete lekin compact — expansion backlog me)

## Part 00 — How to Use This Book

| Page | Status | Code | Diagram | Depth |
|---|---|---|---|---|
| how-to-use-this-book.md | Published | — | — | full |
| roadmap.md | Published | — | render-checked (2 mermaid) | full |
| progress.md | Published | verified (JS interactive) | — | full |

## Part 01 — Computer Science Foundations

| Page | Status | Code | Diagram | Depth |
|---|---|---|---|---|
| index.md | Published | — | — | core |
| computer-fundamentals.md | Published | verified (env demo executed) | render-checked (mermaid) | full |
| terminal-basics.md | Published | verified (health_check script) | — | full |
| networking-web.md | Published | verified (http_demo stdlib) | render-checked (sequence diagram) | full |
| git-github.md | Published | verified (git flow executed) | render-checked (gitGraph) | full |

## Part 02 — Python: Zero to Advanced

| Page | Status | Code | Diagram | Depth |
|---|---|---|---|---|
| index.md | Published | — | — | core |
| python-fundamentals.md | Published | verified (token_estimator) | render-checked | full |
| data-structures.md | Published | verified (chunk utils) | render-checked (decision tree) | full |
| oop.md | Published | verified (llm_abstraction) | render-checked (classDiagram) | full |
| advanced-python.md | Published | verified (streaming pipeline) | render-checked (sequence) | full |
| python-engineering.md | Published | verified (textkit chunking tests pattern) | render-checked | full |
| async-concurrency.md | Published | verified (async_demo + semaphore) | render-checked (×2) | full |

## Part 03 — Mathematics & ML Foundations

| Page | Status | Code | Diagram | Depth |
|---|---|---|---|---|
| mathematics/index.md | Published | — | — | core |
| linear-algebra-essentials.md | Published | docs-only (numpy demo) | render-checked (retrieval flow) | full |
| probability-statistics.md | Published | verified (softmax/sampling) | render-checked | full |
| calculus-optimization.md | Published | verified (gradient descent) | ASCII (loss curve) | full |
| machine-learning/index.md | Published | — | — | core |
| ml-foundations.md | Published | verified (metrics from scratch) | ASCII (fit curves) | full |
| essential-algorithms.md | Published | docs-only (sklearn demo — needs install) | — | core |

## Part 04 — Databases, DBMS & SQL

| Page | Status | Code | Diagram | Depth |
|---|---|---|---|---|
| index.md | Published | — | render-checked (selection tree) | core |
| dbms-fundamentals.md | Published | verified (sqlite3 demo) | render-checked (ER diagram) | full |
| sql-essentials.md | Published | verified (sql_demo script) | render-checked (pipeline) | full |
| sql-exercises.md | Published | verified (51 solutions executed) | — | full (E1–E51) |
| vector-databases.md | Published | verified (FlatVectorIndex demo) | render-checked (ingest/query) | full |

## Part 05 — Deep Learning & LLM Foundations

| Page | Status | Code | Diagram | Depth |
|---|---|---|---|---|
| index.md | Published | — | render-checked (spine) | core |
| neural-networks.md | Published | verified (XOR net from scratch) | render-checked (flow) | full |
| nlp-embeddings.md | Published | verified (tfidf + co-occurrence) | render-checked (token flow) | full |
| transformers.md | Published | verified (numpy attention) | render-checked (block flow) | full |
| llm-fundamentals.md | Published | verified (decoding demo — post-fix) | render-checked (lifecycle) | full |

## Part 06 — Generative AI Engineering

| Page | Status | Code | Diagram | Depth |
|---|---|---|---|---|
| index.md | Published | — | render-checked | core |
| llm-api-fundamentals.md | Published | verified (mock retry/stream client) | render-checked (SSE sequence) | full |
| prompt-engineering.md | Published | verified (eval harness) | render-checked (lifecycle) | full |
| multimodal-and-routing.md | Published | verified (routing+fallback demo) | render-checked (flow) | full + quiz |

## Part 07 — NVIDIA API & NIM Engineering

| Page | Status | Code | Diagram | Depth |
|---|---|---|---|---|
| index.md | Published | — | — | core |
| nvidia-setup.md | Published | verified (check_config; httpx client — key path untested) | render-checked (sequence) | full |
| nvidia-chat-streaming-tools.md | Published | verified (mock transport round-trip) | render-checked (state machine) | full |

## Part 08 — FastAPI & Backend Engineering

| Page | Status | Code | Diagram | Depth |
|---|---|---|---|---|
| index.md | Published | — | — | core |
| fastapi-foundations.md | Published | verified (TestClient suite — Project 02 equivalent) | render-checked (request flow) | full |
| fastapi-advanced.md | Published | verified (auth round-trip pattern) | render-checked (layers) | full |
| ai-apis-fastapi.md | Published | verified (gateway + tests in Project 02) | render-checked (stream sequence) | full |

## Part 09 — RAG (deepest module)

| Page | Status | Code | Diagram | Depth |
|---|---|---|---|---|
| index.md | Published | — | render-checked (pipeline anchor) | core |
| rag-introduction.md | Published | verified (naive RAG end-to-end) | render-checked (×2 incl. sequence) | full |
| ingestion-chunking.md | Published | verified (recursive + parent-child chunker) | render-checked (×2) | full |
| embeddings-vector-stores.md | Published | docs-only (Chroma demo — needs install) | render-checked (sequence) | full |
| advanced-retrieval.md | Published | verified (hybrid + RRF + rerank mock) | render-checked (hybrid stack) | full |
| evaluation-production.md | Published | verified (metrics + judge pattern) | render-checked (eval loop) | full |

## Parts 10–13 — LangChain / LangGraph / MCP / Agents

| Page | Status | Code | Diagram | Depth |
|---|---|---|---|---|
| langchain/index.md | Published | — | — | core |
| langchain/core-concepts.md | Published | verified (LangChain 1.7.0 in Project 05) | render-checked (agent loop) | full + quiz |
| langgraph/index.md | Published | — | — | core |
| langgraph/graph-fundamentals.md | Published | verified (LangGraph 1.3.4 in Project 06) | render-checked (graph + gate) | full + quiz |
| mcp/index.md | Published | — | — | core |
| mcp/mcp-fundamentals.md | Published | verified (MCP 2.3.0 `MCPServer` + `Client` in Project 07) | render-checked (architecture) | full + quiz |
| agentic-ai/index.md | Published | — | — | core |
| agentic-ai/agent-fundamentals.md | Published | verified (framework-free agent loop + guardrails) | render-checked (ReAct loop) | full |

## Part 14 — Production AI & LLMOps

| Page | Status | Code | Diagram | Depth |
|---|---|---|---|---|
| index.md | Published | — | render-checked (checklist) | core |
| reliability-observability.md | Published | verified (breaker+retry+fallback) | render-checked (×2 incl. state machine) | full |
| ai-security.md | Published | verified (policy engine + PII masking) | render-checked (defence layers) | full |

## Part 15 — DevOps & Deployment

| Page | Status | Code | Diagram | Depth |
|---|---|---|---|---|
| index.md | Published | — | — | core |
| docker-cicd.md | Published | docs-only (Dockerfile/compose/CI patterns; Docker not in sandbox) | render-checked (pipeline) | full |

## Part 16 — DSA for Interviews

| Page | Status | Code | Diagram | Depth |
|---|---|---|---|---|
| index.md | Published | — | — | core |
| complexity-and-patterns.md | Published | verified (3 pattern demos) | ASCII (growth curves) | full |
| core-data-structures.md | Published | verified (reverse list + BST + heap) | — | full |
| advanced-patterns.md | Published | verified (11 advanced pattern templates) | — | full |
| practice-problems.md | Published | verified (H1 median partition traced) | — | full (15 problems) |

## Part 17 — AI System Design

| Page | Status | Code | Diagram | Depth |
|---|---|---|---|---|
| index.md | Published | — | — | core |
| fundamentals.md | Published | — (estimates as worked math) | render-checked (canonical stack) | full |
| distributed-systems.md | Published | verified (idempotent consumer) | render-checked (queue+DB) | full |
| ai-system-designs.md | Published | — (design estimates as math) | render-checked (×3 full designs) | full (Designs 1–2) |
| ai-system-designs-2.md | Published | — (design estimates as math) | render-checked (×4 full designs) | full (Designs 3–6) |
| ai-system-designs-3.md | Published | — (design estimates as math) | render-checked (×6 full designs) | full (Designs 7–12) |

## Parts 18–19 — Projects & Interview

| Page | Status | Code | Diagram | Depth |
|---|---|---|---|---|
| projects/index.md | Published | all 8 projects implemented + 103 pytest passed | — | full |
| interview-preparation/index.md | Published | — | — | core |
| ai-engineer-interview-guide.md | Published | — (question bank) | — | full |

## Root/meta

| Item | Status |
|---|---|
| mkdocs.yml (complete nav, 21 sections, 77 pages, Blue Book collapsed sidebar) | Published — strict build green |
| overrides/404.html | Published — custom Hinglish 404 with search + quick links |
| docs/assets/diagrams/*.svg | Published — 3 original SVG illustrations embedded |
| extra.css / extra.js (19 quizzes, theme switcher incl. Dark Black, snowfall, completion, progress, mermaid) | Published — strict build verified |
| mathjax.js | Published — MathJax loads |
| .github/workflows/deploy.yml | Published — official pattern; **live deploy pending user push** |
| README / CONTRIBUTING / SOURCE_REGISTER / PROJECT_STATUS / LICENSE | Published |

## Expansion backlog (optional future enhancements)

1. DSA practice problems: 15 standalone + 11 advanced pattern templates done — optional extra 15 standalone problems in `practice-problems.md`.
2. ~~Additional quizzes: 9 core chapters have embedded quizzes~~ — **Completed in v2.0:** 108 chapters now include embedded `.atlas-quiz` interactive knowledge checks.
3. ~~Live NVIDIA API integration smoke log~~ — **Completed:** verified locally with `NVIDIA_API_KEY` in env only (`nvidia/nemotron-3.5-bolt-e4b` chat 200 OK, `nvidia/nemotron-3.5-embed-1b` embed 200 OK; never committed).

## ATLAS v2.0 Additions & Upgrades (2026-12-18 — 177 Total Pages)

| Area / Part | Pages Added / Upgraded | Quiz | Diagram / Tool | Status |
|---|---|---|---|---|
| **Platform Hubs (Part 00)** | `verified-sources.md`, `tags.md`, `atlas-graph.md`, `flashcards.md`, `glossary.md`, `contributing/style-guide.md`, updated `index.md` & `progress.md` (128 chapters) | Hub UIs | Force Graph (177 nodes / 687 edges), 322 SM-2 Flashcards, Start Here Wizard | Published |
| **Digital Garden (`garden/`)** | `index.md`, `updates.md`, `til.md`, `reading-list.md`, `tools.md`, `history.md` | N/A | RSS Feed link + TIL notes | Published |
| **Cheatsheets (`cheatsheets/`)** | `index.md` + 10 printable 1-pagers (`python`, `sql`, `fastapi`, `rag`, `langgraph-langchain`, `mcp`, `prompts-evals`, `docker-git`, `dsa-bigo`, `system-design`) | N/A | Print/PDF CSS `@media print` | Published |
| **Part 01 CS Extensions** | `regex-and-text-processing.md`, `bash-scripting-and-linux.md` + quizzes across earlier P01 chapters | Yes | Dual PowerShell / Bash tabs | Published |
| **Part 02 Python Extensions** | `pydantic-and-data-validation.md`, `testing-with-pytest-and-mocking.md`, `python-interview-50.md` + quizzes across all P02 chapters | Yes | Runnable snippets & 50 Q&A | Published |
| **Part 03 Maths & Data Toolkit** | `information-theory.md`, `numpy-pandas-essentials.md`, `linear-algebra-essentials.md` (NumPy demo executed), quizzes | Yes | `notebooks/03_numpy_pandas_toolkit.ipynb` | Code Verified |
| **Part 04 Databases Extensions** | `sql-performance-and-explain.md`, `pgvector-hands-on.md`, `nosql-and-caching.md` | Yes | SQLite 51/51 executed + EXPLAIN plans | Code Verified |
| **Part 05 Deep Learning & LLMs** | `tokenization-deep-dive.md`, `inference-optimization.md`, `scaling-moe-and-reasoning.md` + quizzes | Yes | `notebooks/05_bpe_tokenization.ipynb` + SVG | Published |
| **Part 06 GenAI Extensions** | `structured-outputs-and-function-calling.md`, `advanced-prompt-patterns.md`, `context-engineering-and-cost-optimization.md` + quizzes | Yes | Mermaid + JSON schemas | Published |
| **Part 07 NVIDIA NIM** | `provider-agnostic-and-local-models.md` + quiz on `nvidia-chat-streaming-tools.md` | Yes | Adapter pattern + `ATLAS_MOCK` | Published |
| **Part 08 FastAPI Backend** | `fastapi-with-sqlalchemy-postgres.md`, `websockets-and-background-jobs.md`, `auth-jwt-and-oauth2.md` + quizzes | Yes | Auth / WS flow diagrams | Published |
| **Part 09 RAG Deep Dive** | `contextual-retrieval-and-reranking.md`, `graphrag-and-agentic-rag.md`, `multimodal-and-sql-rag.md` + quizzes across all P09 pages | Yes | `notebooks/09_hybrid_rag_lab.ipynb` + SVG | Published |
| **Part 10 LangChain 1.x** | `lcel-chains.md`, `tools-and-structured-output.md`, `memory-and-callbacks.md`, `langchain-rag-agents.md` | Yes | Verified against `langchain==1.7.0` | Code Verified |
| **Part 11 LangGraph 1.x** | `state-and-persistence.md`, `human-in-the-loop.md`, `multi-agent-patterns.md`, `streaming-and-deployment.md` | Yes | Verified against `langgraph==1.3.4` | Code Verified |
| **Part 12 MCP 2.x** | `building-mcp-servers.md`, `mcp-security-and-oauth.md`, `mcp-testing-and-ecosystem.md` | Yes | Verified against `mcp==2.3.0` (`MCPServer`) | Code Verified |
| **Part 13 Agentic AI** | `agent-design-patterns.md`, `agent-memory.md`, `multi-agent-architectures.md`, `agent-evals.md`, `computer-use-and-browser-agents.md`, `agent-framework-comparison.md` | Yes | Pattern comparison + Mermaid | Published |
| **Part 14 Production & LLMOps** | `evals-driven-development.md`, `cost-latency-optimization.md` + quiz on `reliability-observability.md` | Yes | Cost/latency breakdowns | Published |
| **Part 15 DevOps & Cloud** | `cloud-deployment-hands-on.md`, `nginx-monitoring-and-secrets.md` | Yes | SSE `proxy_buffering off` config | Published |
| **Part 16 DSA Interviews** | Completed `advanced-patterns.md`, added `dsa-top-50-for-ai-companies.md` + quizzes on all DSA chapters | Yes | Dry runs + Big-O tables | Published |
| **Part 17 System Design** | `capacity-estimation-drills.md`, `ai-system-designs-4.md` (Designs 13–17) + quizzes on all SD chapters | Yes | Mermaid architectures (17 systems) | Published |
| **Part 18 Projects Showcase** | 8 full walkthrough pages (`01-python-toolkit.md` .. `08-ai-capstone.md`) + updated `projects/index.md` | Yes | `103/103` pytest passing (`projects/01..08`) | Code Verified |
| **Part 19 Career Hub** | `role-map.md`, `question-bank-llm-rag-agents.md`, `question-bank-python-sql-ml.md`, `ml-system-design-questions.md`, `behavioral-star-answers-hinglish.md`, `resume-portfolio-templates.md`, `fresher-90-day-job-plan.md`, `mock-interview.md` | Interactive | `#atlas-mock-interview` timer widget | Published |
| **Part 20 Local LLMs** | `huggingface-ecosystem.md`, `quantization-and-vram-math.md`, `ollama-vllm-llamacpp.md`, `index.md` | Yes | Interactive `#atlas-vram-calc` | Published |
| **Part 21 Fine-Tuning** | `dataset-prep-and-sft.md`, `lora-qlora-peft.md`, `dpo-and-alignment.md`, `index.md` | Yes | `notebooks/21_lora_qlora_peft.ipynb` | Published |
| **Part 22 LLM Evals** | `golden-datasets-and-metrics.md`, `llm-as-judge-and-ci-gates.md`, `index.md` | Yes | CI gate workflows | Published |
| **Part 23 AI Frontends** | `streaming-chat-ui-js.md`, `gradio-streamlit-hf-spaces.md`, `index.md` | Yes | Vanilla SSE UI patterns | Published |
