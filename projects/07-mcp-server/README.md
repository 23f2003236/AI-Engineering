# Project 07 — MCP Server (Model Context Protocol 2.x)

Verified **MCP Python SDK 2.3.0** (`MCPServer` + `Client`) implementation exposing tools, read-only resources, and prompts — with real security boundaries: workspace path sandboxing, read-only SQL validation, aur constant-time admin token verification for state-mutating tools.

> **SDK version note (2026-12-18):** `mcp>=2.0` me `FastMCP` ko `MCPServer` (`from mcp.server.mcpserver import MCPServer`) rename kiya gaya hai aur `Streamable HTTP` current remote transport hai (legacy HTTP+SSE deprecated).

## Architecture

```mermaid
flowchart LR
    C["MCP Client / Assistant"] <-->|"In-memory | STDIO | Streamable HTTP"| S["MCPServer\n(atlas-mcp-server)"]
    S --> T1["read_workspace_file\n(resolve_safe_path guard)"]
    S --> T2["query_metrics_db\n(SELECT-only + LIMIT guard)"]
    S --> T3["set_service_fallback\n(admin_token scope check)"]
    S --> R["Resources\natlas://docs/*"]
    S --> P["Prompts\nincident_triage"]
```

## Quick start

=== "Windows PowerShell"

    ```powershell
    cd projects\07-mcp-server
    py -3 -m venv .venv
    .\.venv\Scripts\Activate.ps1
    pip install -e ".[dev]"
    pytest
    $env:PYTHONPATH = "src"
    python -m atlas_mcp demo
    python -m atlas_mcp ask "Check service status"
    # STDIO server mode (used by MCP hosts):
    python -m atlas_mcp serve --transport stdio
    ```

=== "Linux / Bash"

    ```bash
    cd projects/07-mcp-server
    python3 -m venv .venv
    source .venv/bin/activate
    pip install -e ".[dev]"
    pytest
    PYTHONPATH=src python -m atlas_mcp demo
    PYTHONPATH=src python -m atlas_mcp ask "Check service status"
    # STDIO server mode (used by MCP hosts):
    PYTHONPATH=src python -m atlas_mcp serve --transport stdio
    ```

## Sample input & expected output

```text
> python -m atlas_mcp ask "Check service status"
{
  "discovered_tools": ["read_workspace_file", "search_workspace", "query_metrics_db", "set_service_fallback"],
  "selected_tool": "query_metrics_db",
  "answer": "[assistant+mcp:query_metrics_db] [\n  {\"name\": \"gateway\", \"status\": \"healthy\", ...}\n]"
}
```

## Security & Troubleshooting

- **Path traversal (`../`):** `resolve_safe_path()` blocks relative escapes, null bytes, and absolute paths before reading any file.
- **SQL injection / writes:** `validate_readonly_sql()` rejects `;` multi-statements and any non-SELECT/WITH keywords, plus opens SQLite with `mode=ro`.
- **Privileged writes:** `set_service_fallback` requires `ATLAS_MCP_ADMIN_TOKEN` verification via `hmac.compare_digest`.
