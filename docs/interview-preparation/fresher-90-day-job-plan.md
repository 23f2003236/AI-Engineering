---
title: 90-Day India Job Plan & Cold Outreach Templates
description: Week-by-week 13-week execution roadmap for Indian beginners and career switchers with deliverables, weekly hours, outreach templates, and first 90 days playbook.
tags: [career, roadmap]
status: evergreen
difficulty: beginner
---

# 90-Day AI Engineer Job Plan (Week-by-Week Execution)

*Note on Market Data:* Is guide me koi unverified viral salary figure ya placement claim nahi diya gaya hai; roles aur compensation bands company tier aur city ke hisaab se vary karte hain — target roles directly official career pages aur verified job descriptions se track karo.

Yeh 13-week (90-day) plan **~18–22 hours/week** (weekdays ~2 hrs/day + weekends ~4–5 hrs/day) ke realistic pace par designed hai. Rule simple hai: **har week ek verifiable artifact produce karo**, sirf videos ya notes mat jama karo.

---

## Month 1 — Engineering Foundations, SQL, FastAPI & First Deployed Gateway (Weeks 1–4)

| Week | Weekly Focus & Modules | Hours | Concrete Weekly Deliverables |
|---|---|---:|---|
| **Week 1** | Python typing, dataclasses, error handling, pytest ([Part 02](../python/index.md)) | 18h | Finish **Project 01** (`python-foundations`) with all tests green; write 15 pytest cases from scratch |
| **Week 2** | `asyncio`, `httpx`, SQL indexing & window functions ([Async](../python/async-concurrency.md), [SQL](../databases/sql-exercises.md)) | 20h | Solve first **30 SQL exercises**; build an async semaphore-bounded URL fetcher script |
| **Week 3** | FastAPI, Pydantic v2, SSE streaming, auth & rate limiting ([Part 08](../fastapi/index.md)) | 20h | Finish **Project 02** (`fastapi-nvidia-llm`) with mock + live NIM verification & remaining **21 SQL exercises** |
| **Week 4** | LLM tokens, attention intuition, structured outputs ([Part 05](../deep-learning/index.md), [Part 06](../generative-ai/index.md)) | 20h | Record short architecture demo GIF/notes for Project 02; complete **25 DSA array/hash/sliding-window problems** ([Part 16](../dsa/index.md)) |

**Month 1 Checkpoint:** Tumhare paas tested Python CLI + streaming FastAPI service with `X-Request-ID` & auth + 51 solved SQL queries ready honi chahiye.

---

## Month 2 — Production RAG, Evals, LangGraph & MCP Systems (Weeks 5–8)

| Week | Weekly Focus & Modules | Hours | Concrete Weekly Deliverables |
|---|---|---:|---|
| **Week 5** | Embeddings, chunking tradeoffs, cosine math, document RAG ([Part 09](../rag/index.md)) | 20h | Complete **Project 03** (`document-rag`) end-to-end; test empty index, bad chunk size, and citation formatting |
| **Week 6** | Hybrid BM25 + Dense RRF, MMR, caching & RAG golden evals ([Advanced Retrieval](../rag/advanced-retrieval.md), [Part 22](../evals/index.md)) | 22h | Complete **Project 04** (`production-rag`) + write a 20-query mini golden set with `hit@k`, `MRR`, and refusal rate |
| **Week 7** | LangChain LCEL & stateful LangGraph workflows, HITL `interrupt()` ([Part 10](../langchain/index.md), [Part 11](../langgraph/index.md)) | 20h | Complete **Project 05** & **Project 06** (`langgraph-agent`); trace checkpoint resume + retry exhaustion locally |
| **Week 8** | MCP `2.x` servers, path/SQL security & Capstone start ([Part 12](../mcp/index.md), [Part 13](../agentic-ai/index.md)) | 22h | Complete **Project 07** (`mcp-server`) with path traversal & SQL injection tests + start **Project 08** (`capstone`) |

**Month 2 Checkpoint:** 2 flagship repos polish hokar GitHub par pinned hone chahiye (`Production RAG` + `Capstone` or `LangGraph+MCP`), dono me Mermaid diagram, CI badge, aur zero-key mock mode ho.

---

## Month 3 — Hardening, System Design, Mock Rounds & Targeted Outreach (Weeks 9–13)

| Week | Weekly Focus & Modules | Hours | Concrete Weekly Deliverables |
|---|---|---:|---|
| **Week 9** | Complete Capstone (`Project 08`), Dockerfiles, CI gates, guardrails ([Part 14](../production-ai/index.md), [Part 15](../devops/index.md)) | 22h | **Project 08** green with `>=80%` test coverage, tenant-isolation tests, and clean [ATS Resume](resume-portfolio-templates.md) |
| **Week 10** | AI System Design drills + Capacity math ([Part 17](../system-design/index.md), [SD Guide](ml-system-design-questions.md)) | 20h | Practice drawing **6 full architectures** from memory (`Enterprise RAG`, `Streaming Gateway`, `MCP Platform`, etc.) on blank page in 30 mins each |
| **Week 11** | Question Banks + Flashcards + Behavioral STAR stories ([STAR](behavioral-star-answers-hinglish.md), [Q&A Bank](question-bank-llm-rag-agents.md)) | 18h | Draft all **8 STAR stories** from real debugging work; run **5 timed Mock Rounds** via [Mock Simulator](mock-interview.md) |
| **Week 12** | Targeted Applications + Proof-of-Work Cold Outreach (India startups & product teams) | 18h | Send **20 tailored applications + 15 proof-of-work outreach messages** (not spam!); contribute 1 real test/doc PR to an AI repo |
| **Week 13** | Interview Loop Execution, Post-Interview Retrospective & Weak-Topic Patching | 18h | Log every missed interview question in Weak Topics tracker, patch gaps in code, iterate resume bullets from feedback |

---

## Cold Outreach & Referral Templates (Proof-of-Work Driven)

Generic *"Hi sir please refer me"* messages 95% ignore hote hain. Recruiter ya Staff Engineer ko **specificity + proof** bhejo.

### Template 1 — Referral Request to AI/Backend Engineer (LinkedIn / Email)

> **Subject:** Quick question on your RAG pipeline + application for AI Engineer (`[Job ID]`)
>
> Hi `<Name>`, I read `<Company>`'s engineering post / product release around `<specific AI feature>`.
> I recently built an open-source multi-tenant Hybrid RAG + LangGraph system in Python/FastAPI with BM25+RRF retrieval, `X-API-Key` constant-time auth, sliding-window 429 rate limiting, and an offline golden-set evaluation suite (`hit@k`, `MRR`, refusal accuracy) running in CI without live key lock-in: `<GitHub Link>`.
>
> I saw the `<Role Name>` opening (`<Job Link>`). Based on my projects (`<Resume Link>`), would you be open to a quick referral or pointing out one gap I should strengthen before applying?

### Template 2 — Direct Founder / Hiring Manager Note (Early-Stage Startup)

> Hi `<Name>`, I noticed `<Company>` is hiring an AI/Backend Engineer to scale `<product workflow>`. I recorded a 60-second walkthrough of a production-shaped **MCP 2.x + LangGraph workflow** I built (`Path.resolve()` sandbox, read-only SQL guards, checkpoint recovery, and mock+live NVIDIA NIM parity): `<Repo/Demo Link>`. Happy to share a 2-page technical breakdown or tackle a small take-home task if helpful.

### Template 3 — GitHub "Micro-PR" Strategy (Highest Conversion for Freshers)

1. Target 5–10 open-source AI tools ya startup SDKs jo tum use karte ho.
2. Open issues me **missing regression test**, **broken docs example**, ya **edge-case handling** (e.g. empty stream choice chunk, timeout config) solve karke crisp PR open karo.
3. Ek merged meaningful PR engineering maturity dikhati hai jo 10 certifications nahi dikha sakti.

---

## First 30 / 60 / 90 Days After Getting Hired

- **Days 1–30 (Map Reality, Ship Safe Fixes):** Local dev setup document karo jahan friction aaye (pehli PR onboarding doc fix ho sakti hai), existing golden evals aur error logs dekho, low-risk tests aur observability spans add karo.
- **Days 31–60 (Own a Vertical Slice):** Ek retrieval bottleneck, prompt latency issue, ya caching pipeline end-to-end metrics ke saath improve karo; har change before/after eval run se justify karo.
- **Days 61–90 (Multiply Team Leverage):** Architecture Decision Records (ADRs) likho, flaky eval tests stabilize karo, aur cross-team API contracts tight karo.
