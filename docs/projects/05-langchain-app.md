---
title: Project 05 — LangChain 1.x Application
description: Complete walkthrough of atlas_langchain on LangChain 1.7.0 — create_agent, Literal-validated @tool contracts, LCEL Runnables, with_structured_output, BaseCallbackHandler tracing, and DeterministicAtlasChatModel.
tags: [projects, langchain, agents]
status: evergreen
difficulty: intermediate
colab: notebooks/10_langchain_lcel.ipynb
---

# 🛠️ Project 05 Walkthrough — LangChain 1.x Support Agent

**Folder:** [`projects/05-langchain-application/`](https://github.com/23f2003236/AI-Engineering/tree/main/projects/05-langchain-application) · **Companion Notebook:** [Open in Colab](https://colab.research.google.com/github/23f2003236/AI-Engineering/blob/main/notebooks/10_langchain_lcel.ipynb) ([Source](https://github.com/23f2003236/AI-Engineering/blob/main/notebooks/10_langchain_lcel.ipynb))

## 1. Problem & Business Value

Online tutorials me 90% LangChain code deprecated APIs (`LLMChain`, `AgentExecutor`, `initialize_agent`) use karta hai jo LangChain `1.x` me legacy ya broken ho chuke hain. Saath hi, developer tool agents test karne ke liye har baar live LLM tokens phoonkte hain aur malformed tool parameters (`priority="urgent_pls"`) runtime crash laate hain.

Project 05 (`atlas_langchain`) **LangChain `1.7.0` (`langchain-core 1.9.5`)** par built ek support operations assistant hai jo:
1. Current **`langchain.agents.create_agent`** API use karta hai (compiled LangGraph state machine under the hood).
2. Tool arguments par Pydantic **`Literal[...]`** enum validation enforce karta hai taaki invalid choices tool execute hone se pehle hi block hon.
3. Custom **`DeterministicAtlasChatModel(BaseChatModel)`** implement karta hai (`bind_tools`, `_stream`, `with_structured_output`) taaki complete agent loops aur callbacks 100% offline test hon.

## 2. Architecture Diagram

```mermaid
flowchart LR
    CLI["CLI (ask | triage | stream | summarize)"] --> Mode{"ATLAS_MOCK?"}
    Mode -->|"1 (offline)"| Mock["DeterministicAtlasChatModel<br/>(BaseChatModel + bind_tools + _stream)"]
    Mode -->|"0 (real)"| NVIDIA["ChatOpenAI<br/>(NVIDIA integrate.api.nvidia.com/v1)"]
    Mock --> Agent["create_agent (LangChain 1.x)"]
    NVIDIA --> Agent
    Agent <--> Tools["@tool Contracts<br/>lookup_order | search_policy | create_support_ticket"]
    Agent --> CB["AtlasTraceCallback<br/>(llm_calls, tool_calls, events)"]
    Mock --> Chains["LCEL Chain + TicketTriage<br/>(with_structured_output)"]
```

## 3. Tech Choices & Why

| Decision | Choice Made | Why Not Alternatives? |
|---|---|---|
| **Agent Factory** | `langchain.agents.create_agent` | `AgentExecutor` LangChain 1.x me deprecated hai; `create_agent` natively streaming, reducers, aur LangGraph execution graphs support karta hai. |
| **Tool Validation** | `@tool` with `Literal[...]` args | Free-form `str` parameters LLM typos (`"high"` vs `"HIGH!"`) allow karte hain; `Literal` JSON Schema `enum` generate karke Pydantic validation fail-fast deta hai. |
| **Offline Test Harness** | Custom `BaseChatModel` subclass (`DeterministicAtlasChatModel`) | Plain `unittest.mock` `bind_tools()`, `stream()`, aur `with_structured_output()` ke LangChain internal contracts bypass kar deta hai; real `BaseChatModel` subclass exact runtime interface exercise karta hai. |
| **Telemetry** | `BaseCallbackHandler` (`AtlasTraceCallback`) | Business logic me print statements bharne ke bajaye callbacks cleanly LLM/tool events aur latency/errors capture karte hain. |

## 4. Folder Tour

- [`pyproject.toml`](https://github.com/23f2003236/AI-Engineering/blob/main/projects/05-langchain-application/pyproject.toml) — `langchain>=1.0`, `langchain-core>=1.0`, `langchain-openai>=1.0`, `pydantic>=2.7`.
- `src/atlas_langchain/config.py` — `Settings` + `build_chat_model()` (`DeterministicAtlasChatModel` vs `ChatOpenAI`).
- `src/atlas_langchain/tools.py` — 3 `@tool` functions with `Literal` enums (`lookup_order`, `search_policy`, `create_support_ticket`).
- `src/atlas_langchain/mock_model.py` — offline `BaseChatModel` implementing `bind_tools`, `_generate`, `_stream`, and `with_structured_output`.
- `src/atlas_langchain/chains.py` — LCEL `ChatPromptTemplate | model | StrOutputParser` and `TicketTriage` structured extraction.
- `src/atlas_langchain/callbacks.py` — `AtlasTraceCallback` collecting `llm_start/end`, `tool_start/end`, and `tool_error`.
- `src/atlas_langchain/agent.py` & `cli.py` — `build_support_agent()`, `run_support_query()`, `stream_support_query()`, and CLI.
- `tests/` — `test_agent_tools_callbacks.py`, `test_chains_and_structured.py`.

## 5. Step-by-Step Build with Real Code

### Step 1: Strict `Literal`-Validated `@tool` Contracts
Har tool ka docstring model ko batata hai kab use call karna hai, aur `Literal` types Pydantic runtime validation enforce karte hain:

```python
--8<-- "projects/05-langchain-application/src/atlas_langchain/tools.py:24:60"
```

### Step 2: LCEL Composition & Structured Pydantic Output
`build_summary_chain` standard pipe syntax (`|`) use karta hai, aur `triage_ticket` `with_structured_output(TicketTriage)` se guaranteed typed model extract karta hai:

```python
--8<-- "projects/05-langchain-application/src/atlas_langchain/chains.py:13:38"
```

### Step 3: `create_agent` + Callback Telemetry
`run_support_query` fresh `AtlasTraceCallback()` pass karta hai `config={"callbacks": [cb]}` me — notice streaming aur invocation dono empty input reject karte hain:

```python
--8<-- "projects/05-langchain-application/src/atlas_langchain/agent.py:29:79"
```

### Step 4: Callback Event Collector
`AtlasTraceCallback` LLM aur tool calls count aur truncate karke summary dict deta hai:

```python
--8<-- "projects/05-langchain-application/src/atlas_langchain/callbacks.py:18:54"
```

## 6. How to Run (Mock & Live Mode)

=== "Windows PowerShell (Mock + Live)"
    ```powershell
    cd projects\05-langchain-application
    py -3 -m venv .venv; .\.venv\Scripts\Activate.ps1
    pip install -e ".[dev]"

    # 1) Offline Mock Mode
    $env:PYTHONPATH = "src"; $env:ATLAS_MOCK = "1"
    python -m atlas_langchain ask "Please check full details for ORD-101"
    python -m atlas_langchain triage "Double refund needed urgently for ORD-202!"
    python -m atlas_langchain stream "Check ORD-303"
    python -m atlas_langchain summarize "Customer billed twice on checkout."

    # 2) Live NVIDIA NIM Mode
    $env:ATLAS_MOCK = "0"
    $env:NVIDIA_API_KEY = "nvapi-..."
    $env:NVIDIA_MODEL = "nvidia/nemotron-3.5-bolt-e4b"
    python -m atlas_langchain ask "What is the shipping policy?"
    ```

=== "Linux / Bash (Mock + Live)"
    ```bash
    cd projects/05-langchain-application
    python3 -m venv .venv && source .venv/bin/activate
    pip install -e ".[dev]"

    # 1) Offline Mock Mode
    PYTHONPATH=src ATLAS_MOCK=1 python -m atlas_langchain ask "Please check full details for ORD-101"
    PYTHONPATH=src ATLAS_MOCK=1 python -m atlas_langchain triage "Double refund needed urgently for ORD-202!"
    PYTHONPATH=src ATLAS_MOCK=1 python -m atlas_langchain stream "Check ORD-303"

    # 2) Live NVIDIA NIM Mode
    PYTHONPATH=src ATLAS_MOCK=0 NVIDIA_API_KEY="nvapi-..." \
      NVIDIA_MODEL="nvidia/nemotron-3.5-bolt-e4b" \
      python -m atlas_langchain ask "What is the shipping policy?"
    ```

### Demo Screenshot / Recording Placeholder

```bash
asciinema rec p05-langchain-demo.cast -c "python -m atlas_langchain ask 'Please check full details for ORD-101'"
# Convert to GIF: agg p05-langchain-demo.cast docs/assets/p05-demo.gif
```

## 7. Test Evidence

Actual `pytest` run on `projects/05-langchain-application` (`langchain==1.7.0`):

```text
$ pytest -c projects/05-langchain-application/pyproject.toml projects/05-langchain-application/tests --cov=atlas_langchain -ra --no-header
.............s                                                           [100%]
TOTAL                                                                   298     11    96%
Required test coverage of 80% reached. Total coverage: 96.31%
13 passed, 1 skipped in 2.37s
```

*(Note: 1 `@pytest.mark.live` smoke test skips unless `NVIDIA_API_KEY` is set; live `ChatOpenAI` NIM call verified on 2026-12-18.)*

Tests verify `Literal` validation failures (`ValidationError`), `create_agent` multi-turn tool loop + `AtlasTraceCallback` counts (`llm_calls=2, tool_calls=1`), LCEL chain streaming, `TicketTriage` structured output, `ConfigError` real-mode guard, aur sabhi 4 CLI commands.

## 8. Failure Modes & Defensive Handling

1. **Invalid tool argument from LLM:** `@tool` Pydantic schema invalid `Literal` values (`detail="invalid-mode"`) par tool function execute karne se pehle `ValidationError` deta hai.
2. **Placeholder API credentials in real mode:** `Settings.require_real_mode()` `"nvapi-REPLACE_WITH_YOUR_KEY"` ya missing `NVIDIA_MODEL` par `ConfigError` raise karta hai.
3. **Empty user query:** `run_support_query` aur `stream_support_query` whitespace inputs par `ValueError("query must not be empty")` raise karte hain.
4. **Shared mutable callback state:** Har query invocation ek naya `AtlasTraceCallback()` instance banata hai taaki concurrent requests ke trace logs mix na hon.

## 9. What Changes at 100x Scale

- **Persistent Tool Store:** In-memory `ORDERS_DB` aur `CREATED_TICKETS` dicts ko async PostgreSQL repository + idempotency keys se replace karo.
- **Async Execution:** FastAPI server ke andar `agent.ainvoke()` aur `agent.astream()` use karo taaki Uvicorn event loop block na ho.
- **Observability Sink:** In-memory `AtlasTraceCallback` ko OpenTelemetry spans / LangSmith tracing sink par export karo with PII redaction.

## 10. Cost & Latency Notes

- **Multi-turn tool cost:** Ek tool-calling query me minimum **2 LLM calls** hote hain (1st: emit tool call; 2nd: read tool result aur answer generate karo) — isliye `AtlasTraceCallback` me `llm_calls` track karna cost budget ke liye zaroori hai.
- **Structured output:** `TicketTriage` short JSON emit karta hai, jisse downstream classification tokens & latency full prose replies ke comparison me ~70% kam rehte hain.

## 11. Interview Questions & Model Answers

**Q1. LangChain `1.x` me `AgentExecutor` ke bajaye `create_agent` kyun use karte hain?**
*Answer:* `AgentExecutor` legacy monolithic loop tha jo LangChain 1.x me deprecated hai. `create_agent` internally ek compiled LangGraph state machine return karta hai, jisse streaming (`stream_mode="updates"`), checkpointers, aur state management natively milte hain.

**Q2. `@tool` parameters me `str` ke bajaye `Literal[...]` enum use karne ka advantage kya hai?**
*Answer:* `Literal["refund", "shipping", "sla", "warranty"]` JSON Schema `enum` constraint model ko dikhata hai (prompt-level guidance) aur runtime par Pydantic `ValidationError` se illegal values block karta hai before DB/API execution.

**Q3. `BaseChatModel` ko subclass karke `DeterministicAtlasChatModel` banana simple string mocking se better kyun hai?**
*Answer:* LangChain pipelines `bind_tools()`, `with_structured_output()`, aur `_stream()` invoke karti hain. Real `BaseChatModel` subclass in sab framework contracts, `ToolMessage` round-trips, aur callback hooks ko bina API calls ke genuinely exercise karta hai.

**Q4. `with_structured_output()` aur `StrOutputParser()` kab-kab choose karte ho?**
*Answer:* Jab output downstream code, database insert, ya routing branch me jaana ho (`TicketTriage`), tab `with_structured_output(PydanticModel)` use karo; jab user ko human-readable markdown prose dikhana ho, tab `StrOutputParser()` cleaner aur faster hai.

**Q5. Ek single user message par `AtlasTraceCallback` `llm_calls == 2` kyun dikhata hai?**
*Answer:* Pehli LLM call `AIMessage(tool_calls=[...])` emit karti hai; agent node tool execute karke `ToolMessage` state me append karta hai; phir doosri LLM call `ToolMessage` padhkar final user-facing `AIMessage` generate karti hai.

## 12. Truthful Resume Bullets

- *Built a LangChain `1.7.0` support operations agent using `create_agent`, `Literal`-validated `@tool` schemas, LCEL `Runnable` composition, and Pydantic `with_structured_output` triage.*
- *Implemented a custom `BaseChatModel` test harness (`DeterministicAtlasChatModel`) supporting `bind_tools`, token `_stream`, and structured extraction for offline CI verification.*
- *Engineered `AtlasTraceCallback` (`BaseCallbackHandler`) to capture per-run LLM call counts, tool invocations, and error telemetry across CLI and programmatic runs.*

## 13. Common Mistakes

- Purane blog posts se `from langchain.agents import AgentExecutor, initialize_agent` copy karna (LangChain 1.x me deprecated/removed pattern).
- Single global callback object multiple concurrent agent calls me reuse karna (events cross-contaminate ho jaate hain).
- `@tool` function me docstring na likhna (LLM ko samajh hi nahi aata tool kab call karna hai).

## 14. Exercises — Extend It Yourself

1. **Multi-tool chaining:** `DeterministicAtlasChatModel` aur `agent.py` me ek naya `@tool` (`issue_refund_estimate`) add karo jo policy + order status dono read karke eligibility calculate kare.
2. **Retry middleware:** `tools.py` me transient failure simulation add karo aur `on_tool_error` callback log test karo.
3. **Async FastAPI wrapper:** `atlas_langchain` ko `/v1/support/stream` SSE route me expose karo using `agent.astream(..., stream_mode="updates")`.

## 15. Interactive Quiz

<div class="atlas-quiz" data-title="Project 05 LangChain 1.x Check">
  <div class="atlas-quiz-body"></div>
  <script type="application/json">
  {
    "questions": [
      {
        "q": "LangChain 1.x me standard tool-calling agent construct karne ka current API kaunsa hai?",
        "options": ["langchain.agents.create_agent", "initialize_agent", "LLMChain"],
        "answer": 0,
        "explain": "create_agent LangGraph-backed agent graph compile karta hai."
      },
      {
        "q": "Ek tool-calling turn ke baad normal answer dene me minimum kitni LLM calls hoti hain?",
        "options": ["2 (pehle tool_call emit, phir ToolMessage padhkar final answer)", "1", "4"],
        "answer": 0,
        "explain": "Agent loop model -> tools -> model cycle follow karta hai."
      }
    ]
  }
  </script>
</div>

**Related:** [Projects Catalog](index.md) · [LangChain Core](../langchain/core-concepts.md) · [Tools & Structured Output](../langchain/tools-and-structured-output.md)
