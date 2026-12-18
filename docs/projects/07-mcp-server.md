---
title: Project 07 — Secure MCP 2.x Server
tags: [projects, mcp, security]
status: evergreen
difficulty: intermediate
---

# 🛠️ Project 07 Walkthrough — MCP 2.x Server & Client

**Folder:** `projects/07-mcp-server/` · **Tests:** `3 passed` (verified on `mcp 2.3.0`)

## Architecture & File Tour
- `src/atlas_mcp/server.py` — `MCPServer` exposing `read_workspace_file`, `search_workspace`, `query_metrics_db`, `set_service_fallback`, plus `atlas://docs/*` resources and `incident_triage` prompt.
- `src/atlas_mcp/security.py` — `resolve_safe_path()` (blocks traversal & null bytes), `validate_readonly_sql()` (blocks DDL/DML/multi-statement), and `verify_admin_token()` (`hmac.compare_digest`).
- `src/atlas_mcp/client.py` — in-memory `mcp.Client(server)` assistant loop.

## Copyable Resume Bullet
- *Built an MCP Python SDK 2.x (`MCPServer` + `Client`) tool server supporting STDIO and Streamable HTTP transports, enforcing workspace path sandboxing, read-only SQL validation, and constant-time admin token scopes.*

## Interview Q&A
**Q1. MCP server me read-only database tool ke liye double defense kaise lagayi gayi hai?**
*Answer:* First layer regex/syntax validator (`validate_readonly_sql`) non-SELECT aur multi-statements reject karta hai; second layer SQLite ko URI `?mode=ro` read-only flag se open karta hai.

**Related:** [Projects Catalog](index.md) · [MCP Security](../mcp/mcp-security-and-oauth.md)
