---
title: MCP Security, Permissions & OAuth
description: Defending MCP servers against path traversal, SQL injection, confused-deputy privilege escalation, and prompt injection via resources.
tags: [mcp, security]
status: evergreen
difficulty: intermediate
---

# 🔐 MCP Security, Permissions & Confused-Deputy Defense

## 1. Problem Pehle
MCP server ko aksar filesystem, internal SQL DBs, ya ticketing APIs ka access milta hai — aur arguments LLM (untrusted prompt context) se aate hain! Bina strict validation aur permission boundaries ke ek hidden PDF prompt injection server se files leak ya data corrupt kar sakta hai.

## 2. Five Mandatory MCP Guardrails
1. **Path Sandboxing (`resolve_safe_path`):** `..`, null bytes, symlinks, aur absolute paths reject karo (`target.relative_to(root)`).
2. **Read-Only SQL Validation:** Single-statement `SELECT`/`WITH` allow + `DROP/INSERT/DELETE/;` block + DB connection `mode=ro`.
3. **Scoped Token Auth & Constant-Time Check:**Privileged writes ke liye verified token (`hmac.compare_digest`), never trust client-supplied `user_id`.
4. **Confused-Deputy Prevention:** Remote servers par OAuth bearer token caller identity forward kare; server apni admin key har user ko blind na de!
5. **Audit Trail:** Har tool invocation (`caller`, `tool`, `timestamp`, `status`) log karo.

```mermaid
flowchart LR
    Call["Model Tool Call Args"] --> G1["1. Schema + Path/SQL Guard"]
    G1 -->|"Violation"| Deny["Reject (is_error=True)"]
    G1 --> G2["2. Token / RBAC Permission Scope"]
    G2 -->|"Privileged Write"| Approve["Human / Admin Token Check"]
    G2 -->|"Read-Only"| Run["Execute + Audit Log"]
```

## 3. Hands-on Code (Verified Guard from Project 07)

```python
from pathlib import Path

def resolve_safe_path(root: Path, rel_path: str) -> Path:
    p = Path(rel_path)
    if not rel_path.strip() or p.is_absolute() or "\x00" in rel_path:
        raise ValueError("Invalid path")
    target = (root.resolve() / p).resolve()
    target.relative_to(root.resolve())  # raises ValueError if outside root
    return target

if __name__ == "__main__":
    base = Path(".")
    print("Safe:", resolve_safe_path(base, "README.md").name)
    try:
        resolve_safe_path(base, "../../etc/passwd")
    except ValueError:
        print("Traversal blocked!")
```

## 4. Interview Q&A

**Q1. MCP architecture me "Confused Deputy" attack kya hota hai?**
*Answer:* Jab privileged MCP server shared service account credentials par chalta hai aur low-privilege user prompt injection se server ko high-privilege admin data read/modify karne par majboor kar deta hai. Fix: per-caller OAuth/RBAC delegation.

## 5. Interactive Quiz

<div class="atlas-quiz" data-title="MCP Security Check">
  <div class="atlas-quiz-body"></div>
  <script type="application/json">
  {
    "questions": [
      {
        "q": "MCP file-reader tool me `../../.env` path traversal rokne ka reliable Python check kaunsa hai?",
        "options": ["target.resolve().relative_to(root.resolve())", "if '../' in path: return (only string check)", "Allow all paths"],
        "answer": 0,
        "explain": "Path.resolve() + relative_to() catches encoded/nested/symlink escapes cleanly."
      }
    ]
  }
  </script>
</div>

**Related:** [Building MCP Servers](building-mcp-servers.md) · [AI Security](../production-ai/ai-security.md) · [Project 07](../projects/07-mcp-server.md)
