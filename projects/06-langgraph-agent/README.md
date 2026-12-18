# Project 06 — LangGraph Research Agent

Verified **LangGraph 1.3.4** stateful research agent: `StateGraph` + reducers (`add_messages` & `operator.add`), conditional loops, automatic retry & fallback error recovery, `InMemorySaver` checkpointing, **`interrupt()` + `Command(resume=...)`** human-in-the-loop (HITL) approval/revision gate, aur structured `ResearchReport` Pydantic output.

## Architecture

```mermaid
flowchart TD
    START((START)) --> Plan["plan\n(decompose topic)"]
    Plan --> Research["research\n(search_corpus + retry counter)"]
    Research --> Route{"route_after_research"}
    Route -->|"transient error & retries left"| Research
    Route -->|"retries exhausted"| Fallback["fallback_draft"]
    Route -->|"more sub-queries"| Research
    Route -->|"done"| Draft["draft\n(MockSynthesizer | NvidiaSynthesizer)"]
    Draft --> Gate{"human_approval\ninterrupt() HITL gate"}
    Fallback --> Gate
    Gate -->|"action='revise'"| Draft
    Gate -->|"approve / reject"| Finalize["finalize\n(ResearchReport)"]
    Finalize --> END((END))
```

## Quick start

=== "Windows PowerShell"

    ```powershell
    cd projects\06-langgraph-agent
    py -3 -m venv .venv
    .\.venv\Scripts\Activate.ps1
    pip install -e ".[dev]"
    pytest
    $env:PYTHONPATH = "src"
    $env:ATLAS_MOCK = "1"
    python -m atlas_research "Hybrid RAG evaluation" --decision approve
    ```

=== "Linux / Bash"

    ```bash
    cd projects/06-langgraph-agent
    python3 -m venv .venv
    source .venv/bin/activate
    pip install -e ".[dev]"
    pytest
    PYTHONPATH=src ATLAS_MOCK=1 python -m atlas_research "Hybrid RAG evaluation" --decision approve
    ```

## Sample input & expected output

```text
> python -m atlas_research "Hybrid RAG evaluation" --decision approve
Paused at HITL interrupt: True
{
  "topic": "Hybrid RAG evaluation",
  "executive_summary": "Research brief on 'Hybrid RAG evaluation' synthesized from 2 source(s): ...",
  "key_findings": [...],
  "sources": ["rag-eval.md", "rag-hybrid.md"],
  "approved": true,
  "confidence_note": "verified-local-corpus"
}
```

## Security & Troubleshooting

- **HITL approval:** Destructive ya external actions se pehle `interrupt()` graph ko checkpoint par pause karta hai; caller `Command(resume=...)` se resume karta hai.
- **Persistence upgrade:** Production me `InMemorySaver` ko `PostgresSaver` se swap karo taaki process restart par threads survive karein.
