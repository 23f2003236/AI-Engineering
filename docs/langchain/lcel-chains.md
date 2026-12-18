---
title: LCEL Runnables & Chain Composition
description: Composing LangChain 1.x Runnables with pipe syntax, RunnableParallel, RunnableLambda, streaming, batching, and when NOT to use LangChain.
tags: [langchain, python]
status: evergreen
difficulty: intermediate
colab: notebooks/10_langchain_lcel.ipynb
---

# 🔗 LCEL Runnables & When NOT to Use LangChain

## 1. Problem Pehle
LLM workflows me prompt formatting → model call → parsing → parallel branching baar-baar repeat hota hai. **LCEL (LangChain Expression Language)** har step ko ek `Runnable` interface (`invoke`, `stream`, `batch`, `ainvoke`) deta hai jisse `prompt | model | parser` pipe syntax clean chalta hai.

## 2. Core Runnable Primitives (LangChain 1.x)
- `ChatPromptTemplate | BaseChatModel | StrOutputParser()`
- `RunnableParallel({"summary": chain_a, "keywords": chain_b})` — concurrent fan-out!
- `RunnableLambda(fn)` — custom Python transforms seamlessly inside pipelines.
- **When NOT to use LangChain:** Agar tumhara app sirf ek simple `/chat` wrapper hai ya custom latency-critical gateway hai (jaise Project 02), to plain `httpx` + Pydantic cleaner aur zero-abstraction-overhead hota hai!

```mermaid
flowchart LR
    In["Input Dict"] --> P["ChatPromptTemplate"]
    P --> M["ChatModel (invoke / stream / batch)"]
    M --> O["StrOutputParser / Pydantic"]
```

## 3. Hands-on Code (Runnable with `langchain_core 1.9.5`)

```python
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables import RunnableLambda, RunnableParallel

prompt = ChatPromptTemplate.from_template("Explain {topic} in one line.")
mock_llm = RunnableLambda(lambda pv: f"[mock] {pv.to_string().splitlines()[-1]} -> Concise vector + LLM pipeline.")

chain = prompt | mock_llm | StrOutputParser()
parallel = RunnableParallel(explain=chain, upper=chain | RunnableLambda(str.upper))
print(parallel.invoke({"topic": "RAG"}))
```

## 4. Interview Q&A

**Q1. LCEL aur LangGraph me responsibility split kya hai?**
*Answer:* LCEL simple linear/parallel DAG steps ke liye best hai; loops, conditional retries, durable checkpoints, aur human interrupts ke liye **LangGraph** use karte hain. Single-turn prompt-parser-LLM chains ke liye LCEL concise hai, jabki error recovery cycles aur agentic state machines clean banane me LangGraph mandatory ho jaata hai.

**Q2. Production me raw `httpx`/OpenAI SDK kab LangChain se better hota hai?**
*Answer:* Jab tight p95 overhead chahiye, minimal dependency tree chahiye, ya custom SSE gateway bana rahe ho jahan framework abstractions sirf debugging obscure karein. Framework upgrades aur hidden prompt formatting surprises avoid karne ke liye high-QPS core gateways me slim raw SDK + typed Pydantic adapters prefer kiye jaate hain.

## 5. Interactive Quiz

<div class="atlas-quiz" data-title="LCEL Check">
  <div class="atlas-quiz-body"></div>
  <script type="application/json">
  {
    "questions": [
      {
        "q": "Multiple independent chains ko ek hi input par concurrently run karne ke liye kaunsa Runnable use hota hai?",
        "options": ["RunnableParallel", "AgentExecutor", "LLMChain"],
        "answer": 0,
        "explain": "RunnableParallel ek dict of branches ko concurrently run karke dict of outputs deta hai."
      }
    ]
  }
  </script>
</div>

**Related:** [LangChain Core](core-concepts.md) · [Project 05 Walkthrough](../projects/05-langchain-app.md) · [LangGraph](../langgraph/graph-fundamentals.md)
