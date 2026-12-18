---
title: Resume & Portfolio Templates
description: ATS-friendly fresher/transition AI Engineer resume structure, truthful bullet formula, and GitHub portfolio checklist.
tags: [career, interview, projects]
status: evergreen
difficulty: beginner
---

# 📄 ATS-Friendly AI Engineer Resume & Portfolio Guide

## 1. Truthful Bullet Formula
`[Strong Action Verb] + [What You Built & Tech] + [Measured Test/Behavior Outcome]`
- **Weak:** *"Worked on RAG chatbot using LangChain."*
- **Strong:** *"Built a multi-tenant Hybrid RAG service (FastAPI, SQLite/Okapi BM25 + dense RRF, lexical reranker) with TTL/LRU cache invalidation and an automated golden-set evaluation suite (`pytest` verified)."*

## 2. Clean 1-Page ATS Structure
```text
NAME | City, India | GitHub (23f2003236) | LinkedIn | Email
SUMMARY: 2 lines — Python/FastAPI backend + RAG/Agent systems builder.
SKILLS: Python, FastAPI, Pydantic v2, PostgreSQL/pgvector, Redis, Docker, LangGraph, MCP, pytest.
PROJECTS (Pick best 3 from Atlas Projects 02, 04, 06, 07, 08 — with live demo & test badges!)
EXPERIENCE / INTERNSHIPS / HACKATHONS
EDUCATION & CERTIFICATIONS
```

## 3. GitHub Repo Checklist (Before Sending to Recruiters)
1. Clean `README.md` with **Mermaid architecture diagram**, quick-start commands (Windows + Linux), and `pytest` output screenshot/log.
2. Zero committed `.env` secrets (always `.env.example` + offline `ATLAS_MOCK=1` mode so recruiters can test in 30s without API keys!).
3. Live clickable demo link (GitHub Pages or HF Spaces).

**Related:** [90-Day Job Plan](fresher-90-day-job-plan.md) · [Part 18 Projects](../projects/index.md)
