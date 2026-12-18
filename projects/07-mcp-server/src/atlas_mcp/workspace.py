"""Sandboxed workspace + SQLite metrics database fixture for Project 07."""
from __future__ import annotations

import sqlite3
from pathlib import Path

SAMPLE_FILES: dict[str, str] = {
    "notes/architecture.md": (
        "# Atlas Platform Architecture\n"
        "- Gateway handles auth, rate limits, and NVIDIA NIM routing.\n"
        "- RAG worker indexes documents into SQLite/pgvector.\n"
    ),
    "notes/runbook.md": (
        "# On-Call Runbook\n"
        "- P1 gateway outage: switch fallback_mode=enabled and notify platform-oncall.\n"
        "- Cache stale issue: run invalidate_cache after index mutation.\n"
    ),
}


def bootstrap_workspace(root: Path) -> tuple[Path, Path]:
    """Create sample workspace files and a local SQLite metrics database."""
    root.mkdir(parents=True, exist_ok=True)
    for rel, content in SAMPLE_FILES.items():
        target = root / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        if not target.exists():
            target.write_text(content, encoding="utf-8")

    db_path = root / "metrics.db"
    conn = sqlite3.connect(db_path)
    try:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS services (
                name TEXT PRIMARY KEY,
                owner TEXT NOT NULL,
                status TEXT NOT NULL,
                fallback_mode TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS incidents (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                service TEXT NOT NULL,
                severity TEXT NOT NULL,
                summary TEXT NOT NULL
            );
            """
        )
        if conn.execute("SELECT COUNT(*) FROM services").fetchone()[0] == 0:
            conn.executemany(
                "INSERT INTO services (name, owner, status, fallback_mode) VALUES (?, ?, ?, ?)",
                [
                    ("gateway", "platform-core", "healthy", "disabled"),
                    ("rag-api", "search-team", "degraded", "enabled"),
                ],
            )
            conn.executemany(
                "INSERT INTO incidents (service, severity, summary) VALUES (?, ?, ?)",
                [
                    ("rag-api", "P2", "Elevated p95 latency during bulk PDF re-index"),
                    ("gateway", "P3", "Upstream 429 burst mitigated by retry backoff"),
                ],
            )
        conn.commit()
    finally:
        conn.close()
    return root, db_path
