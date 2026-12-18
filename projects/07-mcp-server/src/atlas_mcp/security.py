"""Security guards for MCP tools: path sandboxing, read-only SQL, and token scopes."""
from __future__ import annotations

import hmac
import re
from pathlib import Path

FORBIDDEN_SQL_RE = re.compile(
    r"\b(insert|update|delete|drop|alter|create|replace|attach|detach|pragma|vacuum|reindex)\b",
    re.IGNORECASE,
)


class SecurityError(ValueError):
    """Raised when tool input violates a sandbox or query policy."""


class PermissionDeniedError(PermissionError):
    """Raised when a privileged MCP tool is invoked without valid authorization."""


def resolve_safe_path(root: Path, relative_path: str) -> Path:
    """Resolve ``relative_path`` strictly inside ``root`` (prevents traversal & escapes)."""
    raw = (relative_path or "").strip()
    if not raw or "\x00" in raw:
        raise SecurityError("Invalid empty or null-byte path.")
    candidate_rel = Path(raw)
    if candidate_rel.is_absolute():
        raise SecurityError("Absolute paths are forbidden; provide a relative workspace path.")
    base = root.resolve()
    target = (base / candidate_rel).resolve()
    try:
        target.relative_to(base)
    except ValueError as exc:
        raise SecurityError(f"Path traversal rejected: {relative_path!r}") from exc
    return target


def validate_readonly_sql(sql: str, *, max_limit: int = 50) -> str:
    """Allow only single-statement SELECT / WITH queries and enforce a row cap."""
    cleaned = (sql or "").strip().rstrip(";").strip()
    if not cleaned:
        raise SecurityError("SQL query must not be empty.")
    if ";" in cleaned:
        raise SecurityError("Multi-statement SQL is forbidden.")
    lowered = cleaned.lower()
    if not (lowered.startswith("select ") or lowered.startswith("with ")):
        raise SecurityError("Only SELECT or WITH read-only queries are allowed.")
    if FORBIDDEN_SQL_RE.search(cleaned):
        raise SecurityError("Write/DDL/PRAGMA SQL keywords are forbidden.")
    if re.search(r"\blimit\s+\d+\b", cleaned, re.IGNORECASE) is None:
        cleaned = f"{cleaned} LIMIT {max_limit}"
    return cleaned


def verify_admin_token(provided: str, expected: str) -> None:
    """Constant-time verification for privileged MCP tools."""
    if not expected or not provided or not hmac.compare_digest(provided, expected):
        raise PermissionDeniedError("Valid admin_token is required for privileged state changes.")
