---
title: Learning Roadmap
---

# Complete Learning Roadmap

## Yeh chapter kyun hai?

Ek bade curriculum me sabse bada risk hai **direction ka kho jaana**. 19 parts, dozens of
chapters — bina map ke log 3 hafte me dropout ho jaate hain. Is chapter me pura journey ek
visual roadmap me hai: kis order me kya padhna hai, har stage pe kya banega, aur kya check
hoga ki tum stage clear kar chuke ho.

## Full journey diagram

Neeche wala diagram pura book ka flow hai — top se bottom follow karo. Har node ek Part hai,
aur edges dikhate hain ki kaunsa part kaunse part ka foundation hai.

```mermaid
flowchart TD
    P00["Part 00 — How to Use This Book<br/>(setup + plan)"] --> P01["Part 01 — CS Foundations<br/>computer, terminal, git, networking"]
    P01 --> P02["Part 02 — Python Zero to Advanced<br/>OOP, typing, async, testing"]
    P02 --> P03["Part 03 — Maths & ML Foundations<br/>vectors, probability, gradients"]
    P02 --> P04["Part 04 — Databases & SQL<br/>DBMS, joins, indexing, vector DBs"]
    P03 --> P05["Part 05 — Deep Learning & LLM Foundations<br/>neural nets, transformers, tokens"]
    P04 --> P05
    P05 --> P06["Part 06 — Generative AI Engineering<br/>LLM APIs, prompts, structured output"]
    P06 --> P07["Part 07 — NVIDIA NIM Engineering<br/>hosted models, streaming, tools"]
    P02 --> P08["Part 08 — FastAPI Backend<br/>routes, auth, async, middleware"]
    P07 --> P09["Part 09 — RAG<br/>ingestion → chunking → retrieval → generation"]
    P08 --> P09
    P09 --> P10["Part 10–13 — LangChain / LangGraph / MCP / Agents"]
    P09 --> P14["Part 14–15 — Production AI & DevOps<br/>reliability, eval, Docker, CI/CD"]
    P10 --> P14
    P14 --> P16["Part 16–17 — DSA + AI System Design"]
    P09 --> P18["Part 18 — Projects (8 real codebases)"]
    P16 --> P19["Part 19 — Interview Preparation"]
    P18 --> P19
```

Diagram ko padhne ka tarika: **dependency edges** dekho. RAG ke liye pehle Python, FastAPI
aur LLM internals chahiye. Agents ke liye RAG tak ka clear hona bahut helpful hai. Interview
prep sabse last me hai kyunki wo revision hai, naya learning nahi.

## Stage-wise plan (16 hafte ka realistic schedule)

### Stage 1 — Foundations (Weeks 1–2)

- **Padho:** Part 01 (CS foundations, terminal, Git, networking) + Part 02 (Python).
- **Banao:** Project 01 — Python Engineering Toolkit.
- **Clear signal:** tum `async/await`, decorators, pytest likh sakte ho, aur HTTP request ka
  lifecycle whiteboard pe draw kar sakte ho.

### Stage 2 — Data layer (Weeks 3–4)

- **Padho:** Part 03 (maths/ML essentials) + Part 04 (databases/SQL).
- **Banao:** 50+ SQL exercises (solutions ke saath book me hain), ek small ML notebook.
- **Clear signal:** EXPLAIN output padh sakte ho; cosine similarity manually compute kar sakte ho.

### Stage 3 — AI core (Weeks 5–6)

- **Padho:** Part 05 (neural nets, transformers, LLM fundamentals) + Part 06 (GenAI engineering).
- **Banao:** apna pehla LLM API client — retries, streaming, structured output ke saath.
- **Clear signal:** self-attention ka intuition bina dekhe explain kar sakte ho; temperature
  aur top-p ka practical effect predict kar sakte ho.

### Stage 4 — Backend + NVIDIA (Weeks 7–8)

- **Padho:** Part 07 (NVIDIA NIM) + Part 08 (FastAPI).
- **Banao:** Project 02 — NVIDIA LLM API Gateway (chat + streaming + tests).
- **Clear signal:** streaming endpoint, mock tests, secure env-based keys — sab working.

### Stage 5 — RAG deep dive (Weeks 9–12)

- **Padho:** Part 09 ka har chapter (yeh book ka sabse deep module hai).
- **Banao:** Projects 03 aur 04 — Document RAG Assistant, phir Production-Grade Hybrid RAG.
- **Clear signal:** chunking strategy ka tradeoff explain kar sakte ho; retrieval metrics
  (precision/recall/faithfulness) measure kar sakte ho.

### Stage 6 — Agents ecosystem (Weeks 13–16)

- **Padho:** Part 10–13 (LangChain, LangGraph, MCP, Agentic AI).
- **Banao:** Projects 05–07 — LangChain app, LangGraph research agent, MCP server.
- **Clear signal:** deterministic workflow vs agent ka decision justify kar sakte ho.

### Stage 7 — Production + Interview (Week 17+)

- **Padho:** Part 14–15 (production/LLMOps/DevOps) + Part 16–17 (DSA, system design).
- **Banao:** Project 08 — Capstone AI Knowledge Assistant; interview mocks.
- **Clear signal:** ek deployed, monitored, evaluated system + interview rounds ka confidence.

## Har stage ke outcomes — ek nazar me

```mermaid
flowchart LR
    S1["Stage 1<br/>Foundations"] -->|"Python + Git + HTTP"| S2["Stage 2<br/>Data layer"]
    S2 -->|"SQL + maths"| S3["Stage 3<br/>AI core"]
    S3 -->|"LLM internals"| S4["Stage 4<br/>Backend + NVIDIA"]
    S4 -->|"FastAPI gateway"| S5["Stage 5<br/>RAG deep dive"]
    S5 -->|"production RAG"| S6["Stage 6<br/>Agents"]
    S6 -->|"agents + MCP"| S7["Stage 7<br/>Prod + Interview"]
```

## Rules jo roadmap ko actually kaam karwayengi

1. **Consistency > intensity.** Roz 1–2 ghante, 6 din — Sunday break.
2. **Code bina likhe agla chapter nahi.** Reading passive hai; typing active learning hai.
3. **Broken code debugging me hi asli learning hai.** Error message ko dushman nahi, data samjho.
4. **Har project ko GitHub pe push karo.** Tumhara profile hi tumhara resume hai.
5. **Jab stuck ho 45+ minutes** — search karo, phir AI assistant se poocho, phir notes me
   likho ki kya samajh nahi aaya. Teeno steps zaroori hain.

## Exercises

1. Apne calendar me 16 hafte ke milestones daalo (Stage 1 se 7 tak), realistic hours ke saath.
2. `git --version`, `python --version` verify karke apna "Day 0 done" note likho.
3. Is roadmap ka diagram khud ek baar paper pe banao — yaad hone ke baad.

## Interview Questions

**Q1. Tumne AI engineering kaise seekhi? (interview me 90% chance se yeh aayega)**
*Answer tip:* Ek structured story do — foundations (Python/backend) → LLM internals →
RAG/agents → production concerns. Projects mention karo jo tumne khud banaye. Yeh roadmap
isi story ka skeleton hai.

**Q2. RAG system banate waqt sabse pehla engineering decision kya hota hai?**
*Answer tip:* Data layer: documents kahan se aayenge, kaise parse/store/update honge —
chunking aur retrieval usi pe depend karte hain.

## Quick Revision

- 7 stages: Foundations → Data → AI core → Backend+NVIDIA → RAG → Agents → Prod+Interview.
- Har stage ke saath ek runnable project hai — code likhe bina aage nahi.
- Clear signals per stage tumhara self-assessment hai.

## Related Chapters

- [How to Use This Book](how-to-use-this-book.md)
- [My Progress dashboard](progress.md)
- [Part 01 — CS Foundations](computer-science/index.md)

## References

- Roadmap design reference (digital-garden style structured learning): Blue Book —
  [lyz-code.github.io/blue-book](https://lyz-code.github.io/blue-book/) (inspiration only;
  content original, verified 2026-12-18)
