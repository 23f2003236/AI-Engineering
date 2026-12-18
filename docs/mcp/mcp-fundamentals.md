---
title: MCP Fundamentals
---

# MCP Fundamentals — Protocol First Principles se Working Server tak

## 1. Introduction

Problem imagine karo: tumhare paas 5 AI clients hain (IDE assistant, chat app, agent
framework, cron agents...) aur 10 internal tools (DB queries, file search, ticket system).
N×M integration problem — har client har tool ke liye custom glue. **MCP (Model Context
Protocol)** isko N+M bana deta hai: ek open protocol, ek standard — clients MCP bolte
hain, servers MCP bolte hain, middle me koi custom glue nahi. Is chapter me protocol ka
architecture, primitives, transports, aur working code — sab first principles se.

## 2. Why does this exist?

Tool calling ([prompt engineering](../generative-ai/prompt-engineering.md)) me tumne dekha:
tools **apne app ke andar** define hote hain. MCP wo boundary cross karta hai: tools ko
**independent processes/services** me daal do jinko koi bhi MCP-capable client use kar
sake. Benefits: reuse (ek server, sab clients), isolation (tools ka crash/apna process),
permissions (server-level policy), ecosystem (community servers calendar/GitHub/DB ke
liye already exist karte hain).

## 3. Learning objectives

- Host vs Client vs Server roles
- Primitives: Tools, Resources, Prompts — kab kya
- Protocol lifecycle: initialize (capability negotiation) → operation → shutdown
- Transports: STDIO (local processes) aur Streamable HTTP (remote servers)
- Security: least privilege, input validation, permission boundaries
- FastMCP server + client code (current Python SDK)

## 4. Prerequisites

[Tool calling](../generative-ai/prompt-engineering.md) + [FastAPI](../fastapi/fastapi-foundations.md)
(HTTP mental model reuse hota hai).

## 5. Conceptual explanation

### Architecture — teen roles

```mermaid
flowchart LR
    H["Host<br/>(Claude Desktop, IDE, your agent app)"]
    H --> C1["MCP Client<br/>(1:1 with a server)"]
    C1 -->|"STDIO / Streamable HTTP"| S1["MCP Server<br/>(DB tools)"]
    H --> C2["MCP Client"]
    C2 --> S2["MCP Server<br/>(GitHub tools)"]
    S1 --> DB[("PostgreSQL")]
```

- **Host** = LLM application jisme user ka context hai (models chalate ho, tool
  orchestration karte ho). **Client** = host ke andar connector jo ek server se baat
  karta hai (har server ke liye alag client instance). **Server** = tools/resources/
  prompts expose karne wala process/service.
- Host ko multiple servers mil sakte hain (client per server) — tool registry merged
  view host banata hai.

### Primitives — server kya offer karta hai

| Primitive | Kya hai | Control kaun karta hai | Example |
|---|---|---|---|
| **Tools** | Model-invokable functions (actions) | Model decide, **user approves** | `run_query(sql)`, `create_ticket()` |
| **Resources** | Read-only data/context (files, docs) | App-driven (user selects) | `docs://policy.pdf` |
| **Prompts** | Reusable prompt templates | User-driven (selection) | `/review-pr`, `/sql-explain` |

**Tool vs resource ka difference** interview-favourite hai: tools = **actions** (side
effects possible, model proposes + user approves); resources = **context data** (read-only,
app presents). Prompts = user-triggered templates.

### Lifecycle

1. **Initialize:** client ↔ server version + capabilities exchange (server bolta hai:
   "main tools+resources support karta hoon"). Compatibility negotiation isi step me.
2. **Operation:** tools/list, tools/call, resources/read, prompts/get — JSON-RPC messages.
3. **Shutdown:** clean close.

**Capability negotiation ka matlab:** dono sides supported protocol version + features
declare karte hain; newer client + older server = graceful degradation (unknown features
ignore), not crash.

### Transports

- **STDIO** — server ek local subprocess: stdin/stdout par JSON-RPC. Local tools ke liye
  standard (Claude Desktop isi style).
- **Streamable HTTP** — current remote transport (HTTP POST + optional SSE stream,
  session management). Purana HTTP+SSE transport deprecated —
  [spec](https://modelcontextprotocol.io/) me migration notes hain. Remote MCP servers =
  Streamable HTTP (auth ke saath).

### Security — the serious part

MCP servers **untrusted user context me privileged tools** expose karte hain — attack
surface real hai:

1. **Least privilege:** tool sirf zaroori scope (read-only default; destructive alag
   tool with explicit approval).
2. **Input validation:** tool arguments = untrusted model output — validate/schema
   enforce ([tool calling security](../production-ai/ai-security.md)).
3. **Permission boundaries:** user-approval flow for sensitive tools; per-tenant tool
   scoping; rate limits.
4. **Confused deputy / injection:** server ko user identity apne auth se verify karo;
   resource content me hidden instructions ka awareness.
5. **Transport security:** remote servers = TLS + auth tokens; STDIO servers = local
   trust + sandboxing where possible.

## 6. Internal working

JSON-RPC 2.0 over transport. `tools/list` response me JSON Schema per tool (model ke
function-calling me wahi schema jaata hai). `tools/call` result me content blocks (text/
resource) — host inhe conversation me daalta hai. FastMCP decorator functions ko schema
introspect karke register karta hai (type hints → schema —
[LangChain tools](../langchain/core-concepts.md) jaisa pattern).

## 7. Code demonstration — MCPServer + Client (MCP SDK 2.x verified)

!!! info "MCP SDK v1 vs v2 note (verified 2026-12-18)"
    `mcp>=2.0` (installed `2.3.0`) me `FastMCP` ko `MCPServer` (`from mcp.server.mcpserver import MCPServer`)
    rename kiya gaya hai. Purane v1 tutorials `mcp<2` par `FastMCP` dikhate hain.

```python
# mcp_server_demo.py — pip install "mcp>=2.0"
from mcp.server.mcpserver import MCPServer

mcp = MCPServer("atlas-tools")

@mcp.tool()
def get_document_summary(doc_id: str) -> str:
    """Return a short summary for a document ID from the knowledge base."""
    # REAL code: DB lookup with tenant checks. Demo: mock.
    if not doc_id.startswith("d"):
        raise ValueError("invalid doc_id format")     # validation = untrusted input guard
    return f"[mock] summary of {doc_id}: 3 sections, leave-policy content"

@mcp.tool()
def create_ticket(title: str, priority: str = "low") -> str:
    """Create a support ticket. Use only when the user explicitly asks."""
    if priority not in {"low", "medium", "high"}:
        raise ValueError("priority must be low|medium|high")
    return f"[mock] ticket created: '{title}' ({priority})"

@mcp.resource("docs://policy/leave")
def leave_policy() -> str:
    """Company leave policy text (read-only context)."""
    return "[mock] Medical leave: 12 days/year..."

if __name__ == "__main__":
    mcp.run(transport="stdio")   # remote ke liye: transport="streamable-http"
```

```python
# mcp_client_demo.py — MCP 2.x Client (in-memory MCPServer ya StdioServerParameters dono support karta hai)
import asyncio
from mcp import Client
from mcp_server_demo import mcp

async def main() -> None:
    async with Client(mcp) as client:
        tools = await client.list_tools()
        print("tools:", [t.name for t in tools.tools])
        result = await client.call_tool("get_document_summary", {"doc_id": "d42"})
        print("call result:", result.content[0].text)

if __name__ == "__main__":
    asyncio.run(main())
```

## 9. Line-by-line explanation

- `MCPServer` (MCP Python SDK 2.x; v1 me `FastMCP`) — server instance; decorator-based registration (type hints se JSON Schema auto).
- `Client(server)` / `stdio_client` — protocol handshake (`initialize`) automatically ya explicitly handle karta hai; `mcp>=2.0` me `CallToolResult.is_error` snake_case hai.
- `ValueError` in tools — schema-validate ke baad bhi runtime validation (defence in
  depth); client ko structured error milta hai.
- `mcp.resource(...)` — read-only primitive; URI-addressable.
- `stdio_client` — server ko **subprocess** me chalata hai (isolation); production
  remote ke liye Streamable HTTP client equivalent.
- `await session.initialize()` — protocol handshake **zaroori** (version negotiation).

## 10. Execution aur 11. Expected output

```text
tools: ['get_document_summary', 'create_ticket']
call result: [mock] summary of d42: 3 sections, leave-policy content
```

(Server subprocess me start hua, initialize handshake hua, tools discovered, call hua.)

## 12. Practical application

- Project 07 (MCP Server): company-knowledge tools + permission handling.
- Hosts: Claude Desktop / IDE agents me tumhara server plug-in — STDIO config.
- Enterprise: DB tools, internal search, ticketing — ek MCP server, sab AI clients.

## 13. Common mistakes

- **Deprecated SSE transport teach karna** — current spec Streamable HTTP; docs verify.
- **Tools me side effects bina approval design** — user confirmation flow missing =
  dangerous autonomy.
- **Tool args blind execute** — model hallucinated arguments real DB pe query chala
  sakte hain; validate + scope.
- **initialize() skip** — protocol errors; handshake mandatory.
- **Ek server me sab kuch** — domain-wise split + least privilege per server.

## 14. Performance aur security

- **Performance:** long-lived sessions (handshake per-session), Streamable HTTP me
  streaming responses, tool result size limits, server-side caching.
- **Security:** transport auth (OAuth/token), tool allowlists per user/tenant, audit
  logs of tool calls, sandboxing local servers, content-size caps
  ([security chapter](../production-ai/ai-security.md)).

## 15. Exercises

1. Server me `search_docs(query: str, limit: int)` tool add karo — validation ke saath;
   client se call karke verify.
2. Resource add karo (`docs://policy/vacation`) aur client se read.
3. Invalid arguments se error path test karo — structured error message dekho.
4. STDIO vs Streamable HTTP config differences likho (local vs remote deploy).

**Answers:** 3 — client ko `isError` + message milta hai; host ise conversation-safe
error bana deta hai. 4 — STDIO: subprocess command+args, local trust; HTTP: URL + auth
headers, TLS, session management.

## 16. Interview Questions

**Q1. MCP architecture roles explain karo.**
*Answer:* Host = LLM app (orchestrates, holds user context); Client = per-server
connector inside host; Server = tools/resources/prompts provider (process/service).
JSON-RPC messages over STDIO (local) ya Streamable HTTP (remote).

**Q2. Tools vs Resources vs Prompts?**
*Answer:* Tools = model-invokable actions (approval-worthy). Resources = read-only
context data (app-driven). Prompts = user-selected reusable templates. Different control
flows — yahi design intent hai. Security rule: destructive ya external-write tools par explicit confirmation aur tight input validation lagao, jabki Resources read-only grounded context supply ke liye rakho.

**Q3. MCP security posture?**
*Answer:* Least privilege per tool, argument validation (model output untrusted),
user-approval for sensitive actions, transport auth (remote), tenant scoping, audit
logging, sandboxing local servers. Retrieved resource text me indirect prompt injection aa sakti hai, isliye server-side path containment (`relative_to`), read-only DB roles, aur scope checks non-negotiable hain.

**Q4. Version compatibility kaise handle hota hai?**
*Answer:* Initialize step me protocol version + capabilities exchange; mismatch pe
graceful degradation (unsupported features ignore) ya explicit error — spec defines
negotiation rules. Production hosts ko unknown tool errors graceful message ke roop me handle karke retry loop me phase-safe fallback chalana chahiye instead of crashing session.

## 17. Quick Revision

- MCP = N+M integration ka solution; open protocol (JSON-RPC).
- Host/Client/Server; tools (actions) vs resources (context) vs prompts (templates).
- STDIO = local subprocess; Streamable HTTP = remote (current spec).
- initialize handshake mandatory; security = validation + approvals + least privilege.

## 18. Related Chapters & References

<div class="atlas-quiz" data-title="Quick Knowledge Check — MCP">
  <div class="atlas-quiz-body"></div>
  <script type="application/json">
  {
    "questions": [
      {
        "q": "MCP me remote servers ke liye current recommended transport kaunsa hai?",
        "options": ["Legacy HTTP+SSE", "Streamable HTTP", "FTP"],
        "answer": 1,
        "explain": "Streamable HTTP current MCP specification ka remote transport hai; local subprocesses ke liye STDIO use hota hai."
      },
      {
        "q": "MCP Python SDK 2.x me v1 ke `FastMCP` class ka naya naam kya hai?",
        "options": ["MCPServer (`from mcp.server.mcpserver import MCPServer`)", "MCPEngine", "FastToolServer"],
        "answer": 0,
        "explain": "mcp>=2.0 me `FastMCP` ko `MCPServer` rename kiya gaya hai."
      }
    ]
  }
  </script>
</div>

- [Agents](../agentic-ai/agent-fundamentals.md) — MCP tools agent loop me
- [AI Security](../production-ai/ai-security.md) — injection/tool permissions

**References** (verified 2026-12-18):
- MCP specification — [modelcontextprotocol.io](https://modelcontextprotocol.io/)
- MCP Python SDK — [py.sdk.modelcontextprotocol.io](https://py.sdk.modelcontextprotocol.io/) (FastMCP guides)
- MCP GitHub org — [github.com/modelcontextprotocol](https://github.com/modelcontextprotocol)
