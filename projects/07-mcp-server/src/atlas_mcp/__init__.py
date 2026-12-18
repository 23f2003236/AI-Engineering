"""MCP Server & Client (AI Engineering Atlas — Project 07)."""
from .client import run_assistant_with_mcp, run_protocol_smoke_test
from .security import PermissionDeniedError, SecurityError, resolve_safe_path, validate_readonly_sql
from .server import AtlasMCPContext, create_mcp_server
from .workspace import bootstrap_workspace

__all__ = [
    "AtlasMCPContext",
    "PermissionDeniedError",
    "SecurityError",
    "bootstrap_workspace",
    "create_mcp_server",
    "resolve_safe_path",
    "run_assistant_with_mcp",
    "run_protocol_smoke_test",
    "validate_readonly_sql",
]
