---
title: Project 06 — LangGraph Research Agent
description: Complete walkthrough of atlas_langgraph on LangGraph 1.3.4 — StateGraph reducers, cyclic retry/fallback error recovery, InMemorySaver checkpoints, interrupt() HITL approval/revision loops, and ResearchReport output.
tags: [projects, langgraph, agents]
status: evergreen
difficulty: advanced
colab: notebooks/11_langgraph_state_hitl.ipynb
---

# 🛠️ Project 06 Walkthrough — Stateful LangGraph Research Agent

**Folder:** [`projects/06-langgraph-agent/`](https://github.com/23f2003236/AI-Engineering/tree/main/projects/06-langgraph-agent) · **Companion Notebook:** [Open in Colab](https://colab.research.google.com/github/23f2003236/AI-Engineering/blob/main/notebooks/11_langgraph_state_hitl.ipynb) ([Source](https://github.com/23f2003236/AI-Engineering/blob/main/notebooks/11_langgraph_state_hitl.ipynb))

## 1. Problem & Business Value

Simple linear LLM chains teen production realities me toot jaati hain:
1. **Transient tool failures:** Search API ya database glitch aane par poora research run crash ho jaata hai aur shuru se restart karna padta hai.
2. **Irreversible actions without human oversight:** Agent bina review ke external report publish ya ticket mutate kar deta hai.
3. **Lost intermediate state:** Revision mangne par poora research dobara run hota hai kyunki collected findings persist nahi hote.

Project 06 (`atlas_langgraph`) **LangGraph `1.3.4`** par ek durable **Research Agent** banata hai jisme multi-step sub-query looping, bounded retry with `fallback_draft` degradation, `InMemorySaver` checkpoint persistence, **`interrupt()` / `Command(resume=...)`** Human-in-the-Loop (HITL) approve/revise/reject cycle, aur validated `ResearchReport` synthesis shaamil hain.

## 2. Architecture Diagram

```mermaid
flowchart TD
    START((START)) --> Plan["plan_node<br/>(generate sub_queries)"]
    Plan --> Research["research_node<br/>(search_corpus + retry counter)"]
    Research --> Route{"route_after_research"}
    Route -->|"transient error & retries left"| Research
    Route -->|"attempts > max_retries"| Fallback["fallback_draft_node<br/>(degraded report)"]
    Route -->|"next sub-query"| Research
    Route -->|"all queries done"| Draft["draft_node<br/>(ResearchReport)"]
    Draft --> Gate{"human_approval_node<br/>interrupt() HITL Pause"}
    Fallback --> Gate
    Gate -->|"action='revise'"| Draft
    Gate -->|"approve / reject"| Finalize["finalize_node<br/>(final_report)"]
    Finalize --> END((END))
```

## 3. Tech Choices & Why

| Decision | Choice Made | Why Not Alternatives? |
|---|---|---|
| **Orchestration** | LangGraph `StateGraph` (`1.3.4`) | Cycles (retry loop + revision loop) aur durable thread pause/resume plain linear LCEL pipes me cleanly represent nahi hote. |
| **State Reducers** | `add_messages` + `Annotated[list[str], operator.add]` | Parallel/looping nodes me normal list overwrite pichle findings mita deti hai; `operator.add` reducer append semantics enforce karta hai. |
| **HITL Mechanism** | Native `interrupt()` + `Command(resume=...)` | Custom polling tables likhne ke bajaye LangGraph checkpointer exact super-step state serialize karke thread pause aur resume karta hai. |
| **Fault Simulation** | `LocalResearchToolbox(fail_first_n_calls=...)` | Production retry aur fallback branches randomly reproduce nahi hoti; deterministic fault injection CI me dono paths verify karta hai. |

## 4. Folder Tour

- [`pyproject.toml`](https://github.com/23f2003236/AI-Engineering/blob/main/projects/06-langgraph-agent/pyproject.toml) — `langgraph>=1.0`, `langchain-core>=1.0`, `pydantic>=2.7`.
- `src/atlas_langgraph/state.py` — `ResearchState` TypedDict with reducers + `ResearchReport` Pydantic schema.
- `src/atlas_langgraph/tools.py` — `LocalResearchToolbox` with `TransientSearchError` fault injection.
- `src/atlas_langgraph/config.py` — `Settings`, `MockSynthesizer`, and `NvidiaSynthesizer` (`with_structured_output(ResearchReport)`).
- `src/atlas_langgraph/graph.py` — `build_research_graph()`, `start_research()`, `resume_research()`.
- `src/atlas_langgraph/cli.py` — CLI runner simulating pause → decision (`approve`/`revise`/`reject`).
- `tests/` — `test_graph_workflow.py` covering HITL, revision loop, retry recovery, and fallback degradation.

## 5. Step-by-Step Build with Real Code

### Step 1: State Schema with Append Reducers
Notice `findings`, `sources`, aur `audit_log` `Annotated[list[str], operator.add]` use karte hain taaki har research iteration naye items append kare:

```python
--8<-- "projects/06-langgraph-agent/src/atlas_langgraph/state.py:13:38"
```

### Step 2: Retry-Aware Research Node & Conditional Routing
`research_node` `TransientSearchError` catch karke state me `attempts` aur `last_error` update karta hai — node exception throw karke crash hone ke bajaye `route_after_research` decide karta hai retry karna hai ya `fallback_draft` par degrade karna hai:

```python
--8<-- "projects/06-langgraph-agent/src/atlas_langgraph/graph.py:45:79"
```

### Step 3: Native HITL Gate (`interrupt()`) & Revision Routing
`human_approval_node` graph execution freeze kar deta hai aur `Command(resume=decision)` milne par `approve`, `revise` (loops back to `draft`), ya `reject` branch execute karta hai:

```python
--8<-- "projects/06-langgraph-agent/src/atlas_langgraph/graph.py:106:153"
```

### Step 4: Compiling Graph with Checkpointer
`InMemorySaver` har super-step snapshot persist karta hai (`thread_id` keyed) aur `start_research`/`resume_research` clean caller interface dete hain:

```python
--8<-- "projects/06-langgraph-agent/src/atlas_langgraph/graph.py:154:201"
```

## 6. How to Run (Mock & Live Mode)

=== "Windows PowerShell (Mock + Live)"
    ```powershell
    cd projects\06-langgraph-agent
    py -3 -m venv .venv; .\.venv\Scripts\Activate.ps1
    pip install -e ".[dev]"

    # 1) Offline Mock Mode
    $env:PYTHONPATH = "src"; $env:ATLAS_MOCK = "1"
    python -m atlas_research "Hybrid RAG evaluation" --decision approve
    python -m atlas_research "LangGraph HITL" --decision reject

    # 2) Live NVIDIA NIM Mode
    $env:ATLAS_MOCK = "0"
    $env:NVIDIA_API_KEY = "nvapi-..."
    $env:NVIDIA_MODEL = "nvidia/nemotron-3.5-bolt-e4b"
    python -m atlas_research "Hybrid RAG evaluation" --decision approve
    ```

=== "Linux / Bash (Mock + Live)"
    ```bash
    cd projects/06-langgraph-agent
    python3 -m venv .venv && source .venv/bin/activate
    pip install -e ".[dev]"

    # 1) Offline Mock Mode
    PYTHONPATH=src ATLAS_MOCK=1 python -m atlas_research "Hybrid RAG evaluation" --decision approve

    # 2) Live NVIDIA NIM Mode
    PYTHONPATH=src ATLAS_MOCK=0 NVIDIA_API_KEY="nvapi-..." \
      NVIDIA_MODEL="nvidia/nemotron-3.5-bolt-e4b" \
      python -m atlas_research "Hybrid RAG evaluation" --decision approve
    ```

### Demo Screenshot / Recording Placeholder

```bash
asciinema rec p06-langgraph-demo.cast -c "python -m atlas_research 'Hybrid RAG evaluation' --decision approve"
# Convert to GIF: agg p06-langgraph-demo.cast docs/assets/p06-demo.gif
```

## 7. Test Evidence

Actual `pytest` run on `projects/06-langgraph-agent` (`langgraph==1.3.4`):

```text
$ pytest -c projects/06-langgraph-agent/pyproject.toml projects/06-langgraph-agent/tests --cov=atlas_langgraph -ra --no-header
.............s                                                           [100%]
TOTAL                                                           244     10    96%
Required test coverage of 80% reached. Total coverage: 95.90%
13 passed, 1 skipped in 1.68s
```

*(Note: 1 `@pytest.mark.live` smoke test skips unless `NVIDIA_API_KEY` is set; live `NvidiaSynthesizer` HITL graph verified on NVIDIA NIM 2026-12-18.)*

Tests verify `InMemorySaver` checkpoint inspection at pause (`snapshot.next == ('human_approval',)`), HITL approve/revise/reject transitions, single-failure retry recovery, aur retry-exhaustion `fallback_draft` degradation.

## 8. Failure Modes & Defensive Handling

1. **Transient search failures within budget:** `attempts <= max_retries` hone par `route_after_research` wapas `research` node par loop karta hai aur success par `attempts` zero reset hota hai.
2. **Persistent upstream outage:** Retries exhaust hone par graph crash nahi hota — `fallback_draft_node` available partial findings se `confidence_note="low (fallback mode)"` report banata hai aur human reviewer ko surface karta hai.
3. **Human requests revision (`action="revise"`):** Graph `draft` par wapas jaata hai bina search dobara run kiye, `reviewer_feedback` incorporate karke dubara `human_approval` par pause hota hai.
4. **Empty topic:** `plan_node` empty string par turant `ValueError("topic must not be empty")` raise karta hai.

## 9. What Changes at 100x Scale

- **Persistent Checkpointer:** `InMemorySaver` process restart par state kho deta hai; production multi-worker pods me **`PostgresSaver`** (`langgraph-checkpoint-postgres`) use karo taaki threads days/weeks baad bhi resume ho sakein.
- **Parallel Sub-query Fan-out:** Sequential `query_index` loop ki jagah LangGraph **`Send()` API** se saare sub-queries parallel map-reduce me chalao.
- **Exponential Backoff / Rate-Aware Retries:** Graph-level retry loop me backoff timer ya async queue delay add karo taaki failing upstream API flood na ho.

## 10. Cost & Latency Notes

- **Zero wasted re-research on revision:** Revision loop seedha `draft` node par jaata hai, isliye search tool calls aur findings collection repeat nahi hote.
- **Checkpointing cost:** Har super-step state serialize hota hai — state me raw MBs of HTML store karne ke bajaye sirf concise snippets aur source IDs rakho.

## 11. Interview Questions & Model Answers

**Q1. LangGraph me `operator.add` reducer na lagane par `findings: list[str]` me kya bug aayega?**
*Answer:* Default LangGraph state updates overwrite semantics use karte hain — har node return purani list replace kar dega. `Annotated[list[str], operator.add]` lagane se har iteration ke naye findings aur audit logs pichli list me safely append hote hain.

**Q2. `interrupt()` HITL gate technically kaam kaise karta hai?**
*Answer:* Jab node `interrupt(payload)` call karta hai, LangGraph checkpoint save karke execution suspend karta hai aur `__interrupt__` metadata caller ko return karta hai. Jab human decision `Command(resume=decision)` ke saath same `thread_id` par invoke hota hai, graph checkpoint reload karke us node ko resume value ke saath re-run karta hai.

**Q3. `research_node` exception raise karne ke bajaye state me `last_error` kyun return karta hai?**
*Answer:* Agar node uncaught exception raise kare to graph immediately abort ho jayega aur `fallback_draft` node tak nahi pahunch payega. Error ko explicit state field (`attempts`, `last_error`) me capture karne se conditional edge retry vs graceful fallback cleanly route kar sakta hai.

**Q4. `InMemorySaver` production deployment me kyun kaafi nahi hai?**
*Answer:* `InMemorySaver` ek single Python process ke RAM me state rakhta hai. Multi-worker load balancers (jahan resume request doosre pod par ja sakti hai) ya server restart par checkpoints lost ho jayenge — isliye production me `PostgresSaver` ya Redis checkpointer chahiye.

**Q5. `revision` loop `plan` ke bajaye `draft` par wapas kyun jaata hai?**
*Answer:* Human reviewer summary ya tone refine karne ko bol raha hai, na ki search queries rewrite karne ko. `draft` node par loop karne se collected `findings` aur `sources` reuse hote hain, latency aur tool cost dono bachte hain.

## 12. Truthful Resume Bullets

- *Architected a stateful LangGraph `1.3.4` research agent featuring `Annotated` append reducers, bounded retry/fallback error routing, and `ResearchReport` Pydantic structured synthesis.*
- *Implemented durable human-in-the-loop (HITL) approval and revision workflows using `InMemorySaver` checkpointing, `interrupt()`, and `Command(resume=...)` across persistent `thread_id`s.*
- *Verified graph state snapshots, retry recovery, graceful fallback degradation, and revision loops via fault-injected deterministic `pytest` suites.*

## 13. Common Mistakes

- Checkpointer compile kiye bina `interrupt()` call karna (`ValueError: interrupt requires a checkpointer`).
- `resume_research` invoke karte waqt alag `thread_id` bhej dena (graph paused checkpoint nahi dhoondh paata).
- Infinite revision/retry loop chhod dena bina `max_retries` ya iteration cap ke.

## 14. Exercises — Extend It Yourself

1. **Max revision cap:** `ResearchState` me `revision_count` aur `max_revisions=3` add karo taaki infinite revise loops auto-finalize hon.
2. **SQLite checkpointer:** `InMemorySaver` ki jagah `SqliteSaver` plug karke prove karo ki separate Python process me same `thread_id` resume hota hai.
3. **Parallel fan-out:** `plan_node` se `Send("research", ...)` pattern implement karke sub-queries concurrently execute karo.

## 15. Interactive Quiz

<div class="atlas-quiz" data-title="Project 06 LangGraph Check">
  <div class="atlas-quiz-body"></div>
  <script type="application/json">
  {
    "questions": [
      {
        "q": "LangGraph me retry budget exhaust hone par graph crash hone se kaunsa pattern bachata hai?",
        "options": ["Conditional edge routing to a fallback_draft node", "time.sleep(999)", "Global try/except around print()"],
        "answer": 0,
        "explain": "route_after_research attempts > max_retries par fallback_draft route karta hai."
      },
      {
        "q": "Paused LangGraph thread ko human decision ke saath resume karne ke liye kya pass karte hain?",
        "options": ["Command(resume=decision) with same thread_id", "New thread_id with empty dict", "Graph recompile"],
        "answer": 0,
        "explain": "Checkpointer thread_id ke base par paused state reload karta hai."
      }
    ]
  }
  </script>
</div>

**Related:** [Projects Catalog](index.md) · [LangGraph Fundamentals](../langgraph/graph-fundamentals.md) · [Human-in-the-Loop](../langgraph/human-in-the-loop.md)
