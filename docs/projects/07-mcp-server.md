---
title: Project 07 — Secure MCP 2.x Server
description: Complete walkthrough of atlas_mcp on MCP Python SDK 2.3.0 — MCPServer & Client lifecycle, path traversal sandboxing, read-only SQL validation, constant-time admin_token scopes, and STDIO/Streamable HTTP transports.
tags: [projects, mcp, security]
status: evergreen
difficulty: intermediate
colab: notebooks/12_mcp_client.ipynb
---

# 🛠️ Project 07 Walkthrough — MCP 2.x Server & Security Boundaries

**Folder:** [`projects/07-mcp-server/`](https://github.com/23f2003236/AI-Engineering/tree/main/projects/07-mcp-server) · **Companion Notebook:** [Open in Colab](https://colab.research.google.com/github/23f2003236/AI-Engineering/blob/main/notebooks/12_mcp_client.ipynb) ([Source](https://github.com/23f2003236/AI-Engineering/blob/main/notebooks/12_mcp_client.ipynb))

## 1. Problem & Business Value

Jab har AI app (Claude Desktop, IDE agents, custom FastAPI assistants) apne local files, metrics databases, aur internal runbooks read karna chahta hai, to har client × tool pair (`N × M`) custom glue code likhna unmaintainable ho jaata hai. **Model Context Protocol (MCP)** ek open `N + M` JSON-RPC standard deta hai — lekin bina strict security guards ke tool servers catastrophic bugs khol dete hain:
1. Path traversal (`../../etc/passwd` ya null bytes `\x00`) host secrets leak kar deta hai.
2. Unvalidated SQL tool (`DELETE FROM services;`) agent prompt injection par production tables drop kar deta hai.
3. Privileged state-mutating tools bina scope verification ke open rehte hain.

Project 07 (`atlas_mcp`) **MCP Python SDK `2.3.0`** (`MCPServer` + `Client`) par built ek hardened MCP server hai jo tools, read-only resources, aur reusable prompts expose karta hai — double-layered sandboxing aur full audit trail ke saath.

## 2. Architecture Diagram

```mermaid
flowchart LR
    C["mcp.Client / Host Assistant"] <-->|"In-Memory | STDIO | Streamable HTTP"| S["MCPServer<br/>(atlas-mcp-server)"]
    S --> T1["read_workspace_file<br/>resolve_safe_path()"]
    S --> T2["search_workspace<br/>extension allowlist"]
    S --> T3["query_metrics_db<br/>validate_readonly_sql() + ?mode=ro"]
    S --> T4["set_service_fallback<br/>verify_admin_token()"]
    S --> R["Resources: atlas://docs/*"]
    S --> P["Prompt: incident_triage"]
```

## 3. Tech Choices & Why

| Decision | Choice Made | Why Not Alternatives? |
|---|---|---|
| **MCP SDK Version** | `mcp>=2.0` (`2.3.0`: `MCPServer` + `Client`) | `FastMCP` SDK v2 me rename hokar `mcp.server.mcpserver.MCPServer` bana aur `CallToolResult.is_error` snake_case ho gaya; v1 tutorials v2 me import error dete hain. |
| **SQL Defense-in-Depth** | Syntax validator (`validate_readonly_sql`) + SQLite URI `?mode=ro` | Sirf regex check bypass ho sakta hai ya sirf file permissions clear error message nahi deti; double defense dono levels par block karta hai. |
| **Token Comparison** | `hmac.compare_digest(provided, expected)` | Plain `==` string compare timing side-channel leaks deta hai; `hmac.compare_digest` constant-time verify karta hai. |
| **Transport Support** | In-memory (`Client(server)`), STDIO, Streamable HTTP | In-memory transport deterministic zero-port tests deta hai, STDIO desktop hosts ke liye, aur Streamable HTTP remote servers ke liye (legacy HTTP+SSE deprecated hai). |

## 4. Folder Tour

- [`pyproject.toml`](https://github.com/23f2003236/AI-Engineering/blob/main/projects/07-mcp-server/pyproject.toml) — `mcp>=2.0,<3.0`, `pydantic>=2.7`, `atlas-mcp` CLI script.
- `src/atlas_mcp/security.py` — `resolve_safe_path()`, `validate_readonly_sql()`, `verify_admin_token()`, `SecurityError`, `PermissionDeniedError`.
- `src/atlas_mcp/workspace.py` — sandboxed notes (`architecture.md`, `runbook.md`) and `metrics.db` SQLite bootstrapper.
- `src/atlas_mcp/server.py` — `create_mcp_server()` registering 4 tools, 2 resources, and 1 prompt with `AtlasMCPContext.audit_log`.
- `src/atlas_mcp/client.py` — `run_protocol_smoke_test()` and `run_assistant_with_mcp()`.
- `src/atlas_mcp/cli.py` — `demo`, `ask`, and `serve --transport stdio|streamable-http` commands.
- `tests/` — `test_mcp_server.py`.

## 5. Step-by-Step Build with Real Code

### Step 1: Path Sandboxing, Read-Only SQL & Constant-Time Token Check
`security.py` sabhi unsafe inputs ko tool implementation chalne se pehle reject karta hai. Notice `resolve()` + `relative_to(base)` check symlink ya `../` escapes catch karta hai, aur `validate_readonly_sql` automatic `LIMIT 50` lagata hai taaki giant tables token window overflow na karein:

```python
--8<-- "projects/07-mcp-server/src/atlas_mcp/security.py:22:59"
```

### Step 2: Registering Tools, Resources & Prompts on `MCPServer`
Notice `query_metrics_db` `?mode=ro` URI open karta hai aur `set_service_fallback` `Literal["enabled", "disabled"]` ke saath `verify_admin_token()` enforce karta hai:

```python
--8<-- "projects/07-mcp-server/src/atlas_mcp/server.py:41:129"
```

### Step 3: In-Memory MCP `Client` Lifecycle
`client.py` `async with Client(server)` ke through `list_tools`, `list_resources`, `list_prompts`, aur `call_tool` full protocol handshake execute karta hai:

```python
--8<-- "projects/07-mcp-server/src/atlas_mcp/client.py:19:42"
```

## 6. How to Run (Mock / Local / Live Transport Mode)

=== "Windows PowerShell (Local & Server)"
    ```powershell
    cd projects\07-mcp-server
    py -3 -m venv .venv; .\.venv\Scripts\Activate.ps1
    pip install -e ".[dev]"

    # 1) In-memory protocol smoke & assistant demo (offline, no key)
    $env:PYTHONPATH = "src"
    python -m atlas_mcp demo
    python -m atlas_mcp ask "Check service status"
    python -m atlas_mcp ask "Read outage runbook"

    # 2) Live STDIO server mode (connect from Claude Desktop / Cursor / MCP Inspector)
    $env:ATLAS_MCP_ADMIN_TOKEN = "change-me-strong-token"
    python -m atlas_mcp serve --transport stdio
    ```

=== "Linux / Bash (Local & Server)"
    ```bash
    cd projects/07-mcp-server
    python3 -m venv .venv && source .venv/bin/activate
    pip install -e ".[dev]"

    # 1) In-memory protocol smoke & assistant demo
    PYTHONPATH=src python -m atlas_mcp demo
    PYTHONPATH=src python -m atlas_mcp ask "Check service status"

    # 2) Live STDIO / Streamable HTTP server mode
    ATLAS_MCP_ADMIN_TOKEN="change-me-strong-token" \
      PYTHONPATH=src python -m atlas_mcp serve --transport stdio
    ```

*Note:* Yeh tool-server layer hai — isme model API call ke bajaye host/agent `Client` MCP tools consume karta hai (Capstone Project 08 me yeh server LangGraph + NVIDIA NIM ke saath integrate hota hai).

### Demo Screenshot / Recording Placeholder

```bash
asciinema rec p07-mcp-demo.cast -c "python -m atlas_mcp demo && python -m atlas_mcp ask 'Check service status'"
# Convert to GIF: agg p07-mcp-demo.cast docs/assets/p07-demo.gif
```

## 7. Test Evidence

Actual `pytest` output on `projects/07-mcp-server` (`mcp==2.3.0`):

```text
$ pytest -c projects/07-mcp-server/pyproject.toml projects/07-mcp-server/tests --cov=atlas_mcp -ra --no-header
............s................s                                           [100%]
TOTAL                                                 223      5    98%
Required test coverage of 80% reached. Total coverage: 97.76%
28 passed, 2 skipped in 3.04s
```

*(Note: symlink test skips on non-elevated Windows hosts; 1 `@pytest.mark.live` test skips unless `NVIDIA_API_KEY` is set — live summary verified on 2026-12-18.)*

Tests verify path traversal & SQL DDL rejection (`SecurityError`), protocol-level `CallToolResult.is_error is True` on unauthorized calls, authorized `set_service_fallback` audit logging, resources, prompts, and CLI execution.

## 8. Failure Modes & Defensive Handling

1. **Path traversal (`../../etc/passwd`), absolute paths, or null bytes (`\x00`):** `resolve_safe_path()` throws `SecurityError` aur MCP `Client` ko `res.is_error == True` milta hai without crashing the server.
2. **Multi-statement or write SQL (`SELECT 1; DROP TABLE ...`):** `validate_readonly_sql()` semicolons aur forbidden keywords block karta hai, plus SQLite URI `mode=ro` OS-level read-only safety deta hai.
3. **Unbounded `SELECT *` memory spike:** Query me `LIMIT` na hone par `LIMIT 50` automatically append hota hai.
4. **Unauthorized state mutation:** `set_service_fallback` invalid/empty `admin_token` par `PermissionDeniedError` raise karta hai; valid mutations `ctx.audit_log` me record hoti hain.

## 9. What Changes at 100x Scale

- **Auth Scope:** Shared static `ATLAS_MCP_ADMIN_TOKEN` env var ko **OAuth 2.1 Bearer tokens with short-lived per-user scopes** (`mcp-security-and-oauth.md`) se replace karo.
- **Database Engine:** SQLite `metrics.db` ko read-only PostgreSQL replica role (`GRANT SELECT ONLY`) + connection pooling par migrate karo.
- **Remote Transport:** Local STDIO process ki jagah **Streamable HTTP** (`uvicorn` behind TLS + rate limits) deploy karo taaki multiple remote agent workers connect kar sakein.

## 10. Cost & Latency Notes

- **Tool schema bloat:** Har MCP tool ka JSON Schema + docstring LLM ke har turn me input tokens consume karta hai — sirf minimal, focused tools (4 tools here) expose karo.
- **Result size bounding:** Automatic `LIMIT 50` aur `max_hits=5` ensure karte hain ki ek innocent `search_workspace` call 100,000 tokens return karke context window overflow aur API bill blast na kare.

## 11. Interview Questions & Model Answers

**Q1. MCP architecture me Tools, Resources, aur Prompts ke beech control model ka difference kya hai?**
*Answer:* **Tools** model-controlled executable actions hain (writes/side-effects ke liye strict validation aur approval zaroori hai); **Resources** application/client-controlled read-only URI data (`atlas://docs/...`) hain; **Prompts** user-selected reusable workflow templates hain.

**Q2. `query_metrics_db` me regex validation ke baad bhi SQLite URI `?mode=ro` kyun lagaya gaya hai?**
*Answer:* Yeh defense-in-depth hai. Agar kisi clever SQL obfuscation ya function syntax ne regex validator bypass kar bhi diya, to OS/SQLite driver read-only handle par koi write/DDL commit hi nahi karne dega.

**Q3. `mcp>=2.0` me kya major breaking changes aaye jinke bina v1 tutorials fail hote hain?**
*Answer:* SDK `2.0` me server class `FastMCP` se `MCPServer` (`mcp.server.mcpserver`) rename hui, `CallToolResult.isError` snake_case `is_error` bana, aur remote transport ke roop me legacy HTTP+SSE ki jagah **Streamable HTTP** standard hua.

**Q4. `resolve_safe_path()` me string check (`if ".." in path`) ke bajaye `Path.resolve().relative_to(base)` kyun better hai?**
*Answer:* Naive substring checks URL-encoded paths, mixed Windows/POSIX separators, ya legitimate filenames (`report..v2.md`) me break hote hain. `Path.resolve()` canonical OS path nikalta hai aur `relative_to(base)` mathematically prove karta hai ki target `base` directory ke andar hi hai.

**Q5. `verify_admin_token()` me `==` ki jagah `hmac.compare_digest()` kyun use kiya gaya?**
*Answer:* Standard `==` string comparison pehle mismatch character par turant return karta hai, jo high-precision timing attacks leak kar sakta hai. `hmac.compare_digest()` constant-time comparison karta hai. Both values ko UTF-8 encode karke pass karna chahiye aur empty/missing tokens ko pehle clean `401` boundary par reject karna best practice hai.

## 12. Truthful Resume Bullets

- *Built a hardened Model Context Protocol (MCP Python SDK `2.3.0`) `MCPServer` + `Client` exposing workspace search, metrics SQL querying, service fallback mutation, `atlas://` resources, and triage prompts.*
- *Engineered defense-in-depth MCP security boundaries: `Path.resolve().relative_to()` path sandboxing, read-only SQLite URI `?mode=ro` + keyword/multi-statement guards with automatic `LIMIT` capping, and constant-time `hmac.compare_digest` admin scopes.*
- *Verified full MCP protocol handshakes, error flagging (`is_error`), and audit logging via in-memory `mcp.Client(server)` `pytest` suites alongside STDIO and Streamable HTTP transports.*

## 13. Common Mistakes

- `validate_readonly_sql()` me SQLite `PRAGMA` ya `;` multi-statement block na karna.
- `search_workspace()` me `.git`, `.venv`, ya binary files ignore kiye bina poori directory traverse karna (Extension allowlist `{".md", ".txt", ".json"}` zaroori hai).
- Default hardcoded token `"dev-local-admin-token"` ko production deploy me replace karna bhool jaana.

## 14. Exercises — Extend It Yourself

1. **Streamable HTTP integration test:** Server ko ephemeral localhost port par Streamable HTTP transport se start karke real HTTP MCP `Client` test likho.
2. **Symlink escape guard:** `tmp_path` me workspace ke bahar point karta ek symlink create karke test karo ki `resolve_safe_path()` use reject karta hai.
3. **Structured JSON audit log:** `ctx.audit_log` strings ko timestamp + caller + outcome ke saath JSON lines file me append karo.

## 15. Interactive Quiz

<div class="atlas-quiz" data-title="Project 07 MCP Security Check">
  <div class="atlas-quiz-body"></div>
  <script type="application/json">
  {
    "questions": [
      {
        "q": "MCP SDK 2.x me server class aur recommended remote transport kya hain?",
        "options": ["MCPServer + Streamable HTTP", "FastMCP + HTTP+SSE", "LangServer + gRPC"],
        "answer": 0,
        "explain": "mcp>=2.0 ne MCPServer aur Streamable HTTP standardize kiya hai."
      },
      {
        "q": "Path traversal rokne ke liye sabse reliable Python check kaunsa hai?",
        "options": ["base = root.resolve(); (base / rel).resolve().relative_to(base)", "if '../' in path", "path.replace('..', '')"],
        "answer": 0,
        "explain": "Canonical Path.resolve().relative_to(base) symlinks aur mixed slashes dono handle karta hai."
      }
    ]
  }
  </script>
</div>

**Related:** [Projects Catalog](index.md) · [MCP Fundamentals](../mcp/mcp-fundamentals.md) · [MCP Security & OAuth](../mcp/mcp-security-and-oauth.md)
