# Project 05 — LangChain 1.x Application

Verified **LangChain 1.7.0** (`langchain-core 1.9.5`) application — current APIs only (`create_agent`, `@tool` with `Literal` validation, `with_structured_output`, LCEL `Runnable` chains, and `BaseCallbackHandler` telemetry). Deprecated `AgentExecutor` / `LLMChain` / `initialize_agent` ka use nahi kiya gaya hai.

## Architecture

```mermaid
flowchart LR
    User["CLI / Query"] --> Mode{"ATLAS_MOCK?"}
    Mode -->|"1 (offline)"| Mock["DeterministicAtlasChatModel\n(BaseChatModel + bind_tools + stream)"]
    Mode -->|"0 (real)"| NVIDIA["ChatOpenAI\n(NVIDIA integrate.api.nvidia.com/v1)"]
    Mock --> Agent["create_agent (LangChain 1.x)"]
    NVIDIA --> Agent
    Agent <--> Tools["@tool: lookup_order, search_policy,\ncreate_support_ticket (Literal args)"]
    Agent --> CB["AtlasTraceCallback\n(llm_calls, tool_calls, events)"]
    Mock --> Chains["LCEL Chain + TicketTriage\n(with_structured_output)"]
```

## Quick start

=== "Windows PowerShell"

    ```powershell
    cd projects\05-langchain-application
    py -3 -m venv .venv
    .\.venv\Scripts\Activate.ps1
    pip install -e ".[dev]"
    pytest
    $env:PYTHONPATH = "src"
    $env:ATLAS_MOCK = "1"
    python -m atlas_langchain ask "Please check full details for ORD-101"
    python -m atlas_langchain triage "Double refund needed urgently for ORD-202!"
    python -m atlas_langchain stream "What is the refund policy?"
    ```

=== "Linux / Bash"

    ```bash
    cd projects/05-langchain-application
    python3 -m venv .venv
    source .venv/bin/activate
    pip install -e ".[dev]"
    pytest
    PYTHONPATH=src ATLAS_MOCK=1 python -m atlas_langchain ask "Please check full details for ORD-101"
    PYTHONPATH=src ATLAS_MOCK=1 python -m atlas_langchain triage "Double refund needed urgently for ORD-202!"
    PYTHONPATH=src ATLAS_MOCK=1 python -m atlas_langchain stream "What is the refund policy?"
    ```

## Sample input & expected output

```text
> python -m atlas_langchain ask "Please check full details for ORD-101"
[mock-langchain] Verified via tools: Order ORD-101: status=shipped, eta=2 days, carrier=AtlasExpress, amount=INR 2499
trace={"llm_calls": 2, "tool_calls": 1, "errors": [], "event_types": ["llm_start", "llm_end", "tool_start", "tool_end", "llm_start", "llm_end"]}
```

## Security & Troubleshooting

- **Credentials:** `.env` git-ignored hai; `ATLAS_MOCK=0` me `NVIDIA_API_KEY` aur catalog-verified `NVIDIA_MODEL` required hain.
- **Invalid `Literal` tool arg:** Pydantic schema validation automatically rejects disallowed enum values before the tool runs.
- **Possible improvements:** Add Redis/Postgres checkpointing, LangSmith eval datasets, and async `astream` FastAPI wrapper.
