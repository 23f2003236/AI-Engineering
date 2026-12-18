---
title: Digital Garden
description: Living engineering notes, dated TILs, release notes, curated reading list, tools comparisons, and changelog for AI Engineering Atlas.
date: 2026-12-18
tags:
  - garden
---

# 🌱 Digital Garden — Notes, TILs & Engineering Lab

[Blue Book](https://lyz-code.github.io/blue-book/) philosophy se inspired: structured 24-part textbook ke saath ek **living digital garden** jahan continuous updates, real production debugging TILs, framework release-notes breakdowns, curated primary sources, aur hands-on tools comparisons milte hain.

RSS updates subscribe karne ke liye [RSS Feed (`feed_rss_created.xml`)](https://23f2003236.github.io/AI-Engineering/feed_rss_created.xml) apne feed reader (Feedly, NetNewsWire, Thunderbird) me add karo.

## 🗂️ Garden Directory

| Section | Kya milega | Date |
|---|---|---|
| [Updates & Changelog](updates.md) | Dated milestones mirroring `CHANGELOG.md` + release notes | 2026-12-18 |
| [Engineering TILs (10+ Snippets)](til.md) | 10 real bugs & gotchas with runnable Python/SQL verification | 2026-12-18 |
| [Model & Framework Release Notes](release-notes.md) | LangChain 1.x, LangGraph 1.x, MCP 2.x, Python 3.12, NVIDIA NIM breakdowns | 2026-12-18 |
| [Curated Reading List (30+ Sources)](reading-list.md) | High-signal papers, RFCs & primary engineering docs | 2026-12-18 |
| [AI Engineer Tools & Stack](tools.md) | Why I use each tool + honest production alternatives | 2026-12-18 |
| [History & Contributors](history.md) | Atlas ki architecture choices, timeline & contributor guide | 2026-12-15 |
| [Note: FastAPI `Annotated` & Scope Bug](notes/fastapi-annotated-depends.md) | `from __future__ import annotations` + DI scope postmortem | 2026-12-10 |
| [Note: MCP v2 Migration Checklist](notes/mcp-v2-server-migration.md) | `FastMCP` -> `MCPServer` & `is_error` snake_case fixes | 2026-12-12 |
| [Note: NIM Reasoning Token Budget](notes/nim-reasoning-token-budget.md) | Kyun small `max_tokens` par reasoning models `content=None` dete hain | 2026-12-14 |
| [Note: Hybrid RAG RRF & MMR Calibration](notes/hybrid-rag-rrf-calibration.md) | Tuned BM25 + Dense `k=60` fusion aur `min_relevance` traps | 2026-12-16 |
| [Note: Nginx SSE Buffering Fix](notes/sse-nginx-proxy-buffering.md) | Streaming chat UIs kyun buffered chunks par hang hoti hain | 2026-12-17 |

!!! tip "How to Contribute a TIL (2-Minute Checklist)"
    Kisi Python, FastAPI, RAG, MCP, ya NVIDIA NIM bug par phase the? Use community ko bachane ke liye share karo:

    1. **Minimal reproduction likho:** <= 20 lines runnable snippet jo bina paid key ke run ho sake.
    2. **Root cause + Fix Hinglish me samjhao:** Sirf symptom nahi, internals kyun break hue wo likho.
    3. **Verify + Cite:** Installed package version + doc URL [Verified Sources](../verified-sources.md) ke format me do.
    4. **Open a PR:** Branch banao, `docs/garden/til.md` (ya `docs/garden/notes/<slug>.md` with `date: YYYY-MM-DD`) update karo, aur `mkdocs build --strict` pass karke [Content Request / PR](https://github.com/23f2003236/AI-Engineering/issues/new/choose) bhejo!
