"""MCP 2.x Server exposing sandboxed tools, read-only resources, and prompts."""
from __future__ import annotations

import json
import os
import sqlite3
from dataclasses import dataclass, field
from pathlib import Path
from typing import Literal

from mcp.server.mcpserver import MCPServer

from .security import resolve_safe_path, validate_readonly_sql, verify_admin_token
from .workspace import bootstrap_workspace


@dataclass
class AtlasMCPContext:
    workspace_root: Path
    db_path: Path
    admin_token: str
    audit_log: list[str] = field(default_factory=list)


def create_mcp_server(
    workspace_root: Path | None = None,
    *,
    admin_token: str | None = None,
) -> tuple[MCPServer, AtlasMCPContext]:
    """Build an MCPServer (mcp>=2.0) with strict input & permission boundaries."""
    root = (workspace_root or Path.cwd() / ".atlas_mcp_workspace").resolve()
    root, db_path = bootstrap_workspace(root)
    token = admin_token if admin_token is not None else os.getenv("ATLAS_MCP_ADMIN_TOKEN", "dev-local-admin-token")
    ctx = AtlasMCPContext(workspace_root=root, db_path=db_path, admin_token=token)

    server = MCPServer(
        name="atlas-mcp-server",
        instructions="Sandboxed AI Engineering Atlas MCP server with read-only defaults and scoped admin writes.",
    )

    @server.tool()
    def read_workspace_file(relative_path: str) -> str:
        """Read a UTF-8 file strictly inside the sandboxed workspace."""
        target = resolve_safe_path(ctx.workspace_root, relative_path)
        if not target.is_file():
            raise FileNotFoundError(f"File not found: {relative_path}")
        ctx.audit_log.append(f"read_workspace_file:{relative_path}")
        return target.read_text(encoding="utf-8")

    @server.tool()
    def search_workspace(query: str, max_hits: int = 5) -> str:
        """Search markdown/text files inside the workspace for matching lines."""
        q = (query or "").strip().lower()
        if not q:
            raise ValueError("query must not be empty")
        hits: list[dict[str, str | int]] = []
        for path in sorted(ctx.workspace_root.rglob("*")):
            if not path.is_file() or path.suffix.lower() not in {".md", ".txt", ".json"}:
                continue
            rel = path.relative_to(ctx.workspace_root).as_posix()
            for lineno, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
                if q in line.lower():
                    hits.append({"file": rel, "line": lineno, "text": line.strip()})
                    if len(hits) >= max_hits:
                        ctx.audit_log.append(f"search_workspace:{q}")
                        return json.dumps(hits, indent=2)
        ctx.audit_log.append(f"search_workspace:{q}")
        return json.dumps(hits, indent=2)

    @server.tool()
    def query_metrics_db(sql: str) -> str:
        """Execute a validated read-only SELECT query on the local metrics SQLite DB."""
        safe_sql = validate_readonly_sql(sql)
        conn = sqlite3.connect(f"file:{ctx.db_path}?mode=ro", uri=True)
        conn.row_factory = sqlite3.Row
        try:
            rows = [dict(row) for row in conn.execute(safe_sql).fetchall()]
        finally:
            conn.close()
        ctx.audit_log.append(f"query_metrics_db:{safe_sql}")
        return json.dumps(rows, indent=2)

    @server.tool()
    def set_service_fallback(
        service: str,
        fallback_mode: Literal["enabled", "disabled"],
        admin_token: str = "",
    ) -> str:
        """Privileged write tool: toggle a service's fallback_mode (requires admin_token)."""
        verify_admin_token(admin_token, ctx.admin_token)
        svc = (service or "").strip()
        if not svc:
            raise ValueError("service must not be empty")
        conn = sqlite3.connect(ctx.db_path)
        try:
            cur = conn.execute(
                "UPDATE services SET fallback_mode = ? WHERE name = ?",
                (fallback_mode, svc),
            )
            conn.commit()
            if cur.rowcount == 0:
                raise ValueError(f"Unknown service: {svc}")
        finally:
            conn.close()
        ctx.audit_log.append(f"set_service_fallback:{svc}={fallback_mode}")
        return f"Updated {svc} fallback_mode={fallback_mode}"

    @server.resource("atlas://docs/architecture")
    def architecture_doc() -> str:
        """Read-only platform architecture notes."""
        return (ctx.workspace_root / "notes" / "architecture.md").read_text(encoding="utf-8")

    @server.resource("atlas://docs/security-policy")
    def security_policy() -> str:
        """Read-only MCP server security policy."""
        return (
            "1. Workspace reads sandboxed via resolve_safe_path().\n"
            "2. SQL tool allows single-statement SELECT/WITH only.\n"
            "3. Write tools require explicit admin_token verification.\n"
        )

    @server.prompt()
    def incident_triage(service: str) -> str:
        """Reusable prompt template for service incident triage."""
        return (
            f"Inspect metrics and runbook for service '{service}'. "
            "Use query_metrics_db and read_workspace_file before recommending fallback."
        )

    return server, ctx
