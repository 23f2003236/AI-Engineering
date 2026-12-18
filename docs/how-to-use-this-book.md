---
title: How to Use This Book
---

# How to Use This Book

## 1. Introduction — hum kya seekhne wale hain?

Chalo sabse pehle ek simple sa sawaal. Jab tum "AI Engineer" shabd sunte ho, to dimaag me kya
aata hai? Kuch log sochte hain ki AI Engineer matlab model train karne wala banda. Kuch sochte
hain ki yeh ChatGPT use karne wala banda hai. Dono images partially correct hain, lekin asli
AI Engineering ka scope dono se bahut zyada practical aur zyada interesting hai.

AI Engineering wo discipline hai jisme tum **existing AI models ko use karke** real-world,
production-grade software systems build karte ho. Tum machine learning researcher nahi ho —
tum ek software engineer ho jo AI models ko ek building material ki tarah use karta hai.
Jaise civil engineer cement ko use karta hai (cement banana uska kaam nahi), waise hi AI
Engineer LLMs, embeddings, vector databases aur APIs ko use karke complete systems banata hai.

## 2. Yeh concept exist kyun karta hai?

2018 se pehle AI products banana matlab tha: data collect karo, model train karo, GPU cluster
chahiye, months ka kaam. Lekin phir do cheezein hui:

1. **Foundation models** (GPT, Llama, Mistral, DeepSeek type models) ne "intelligence" ko ek
   API ke peeche daal diya. Ab intelligence ek HTTP call hai.
2. **Engineering stack mature ho gaya** — FastAPI, vector databases, LangChain/LangGraph,
   MCP jaise tools ne us intelligence ko software systems me wire karne ka standard tarika
   de diya.

Isi se ek nayi role bani: **AI Engineer** — jo backend engineering + AI model integration +
production reliability ka combination hai. Aur industry me is role ki demand sirf isliye nahi
hai ki "AI cool hai" — isliye hai ki companies ko aise engineers chahiye jo LLM ke capabilities
aur limitations, dono ko samajh kar reliable systems banayein.

## 3. Learning objectives

Is book ko systematically padhne ke baad tum ye kar paoge:

- LLM-powered applications ko first principles se samajhna (tokens, context window, attention,
  temperature — sab kuch).
- Python me production-quality code likhna: typing, testing, logging, async.
- FastAPI me real backend APIs banana — auth, streaming, rate limiting ke saath.
- Complete RAG system banana: ingestion → chunking → embeddings → retrieval → generation → evaluation.
- NVIDIA NIM jaise hosted model providers ko securely integrate karna.
- LangChain aur LangGraph ke current APIs use karke agents banana.
- MCP servers aur clients likhna.
- LLM apps ko production me chalana: caching, retries, evaluation, monitoring, security.
- Coding rounds (DSA) aur system design rounds me confidently baat karna.

## 4. Prerequisites

Sacchi baat: **koi hardcore prerequisite nahi hai.** Agar tumne kabhi kisi language me "Hello
World" likha hai, to tum yahan se shuru kar sakte ho. Hum Part 01 aur Part 02 me foundations
dubara, properly, build karte hain. Jo cheezein zaroor chahiye:

- Ek computer (Windows, macOS ya Linux — sab ka support hai; har command Windows PowerShell
  aur Linux Bash dono tabs me given hai).
- Basic English reading (technical terminology English me hi hai).
- Consistency — yeh book short hai nahin. Bhai, ek baat seedhi si hai: depth ke liye time lagega.

## 5. AI Engineer vs ML Engineer vs Data Scientist vs Backend Engineer

Yeh confusion interview me bhi poocha jaata hai, isliye ise abhi clear kar do.

| Role | Main kaam | Typical output | Maths/ML depth | Software engineering depth |
|---|---|---|---|---|
| **Data Scientist** | Data se insights aur predictions nikalna | Notebooks, dashboards, reports | High | Low–Medium |
| **ML Engineer** | Models ko train aur serve karna | Training pipelines, model APIs | High | High |
| **Backend Engineer** | Business logic, APIs, databases | Web services, APIs | Low | High |
| **AI Engineer** | LLM/Foundation-model systems banana | RAG apps, agents, AI features | Medium | High |

Simple mental model: **AI Engineer = Backend Engineer + deep understanding of AI models**
(especially LLMs) + production AI patterns (RAG, agents, evaluation). Isliye is book ka
curriculum bhi isi shape me hai: pehle strong backend foundations (Python, FastAPI, databases,
Docker), phir AI internals, phir production patterns.

## 6. AI Engineer actually kya build karta hai?

Kuch real examples, jo tum is book ke projects me khud banoge:

- **Document Q&A assistant** — company ke 10,000 PDFs pe question-answer system (RAG).
- **Chat gateway** — internal teams ke liye ek single API jo multiple LLM providers ke peeche
  ho (routing, rate limiting, cost tracking).
- **Research agent** — ek agent jo web/documents/tools use karke report banata hai (LangGraph).
- **Tool platform** — MCP server jo AI assistants ko company ke internal tools deta hai.
- **Evaluation pipeline** — har prompt change ke baad automatically regression check karna.

Dhyan do: in sab me "model training" hai hi nahi. Yeh is field ka sabse bada misunderstanding hai.

## 7. Learning environment setup

Pehle Python check karo. Windows pe `py` launcher aata hai Python install ke saath.

=== "Windows PowerShell"

    ```powershell
    py --version
    python --version
    py -3 -m venv .venv
    .\.venv\Scripts\Activate.ps1
    ```

=== "Linux / Bash"

    ```bash
    python3 --version
    python3 -m venv .venv
    source .venv/bin/activate
    ```

Expected output `Python 3.12.x` jaisa hona chahiye (3.10+ bilkul theek hai). Agar Python nahi
hai to [python.org](https://www.python.org/downloads/) se latest stable version install karo —
Windows installer me **"Add Python to PATH"** checkbox zaroor tick karna (yeh sabse common
beginner mistake hai).

Editor: **VS Code** + Python extension + Pylance kaafi hai. Terminal: Windows pe PowerShell,
Linux/macOS pe bash/zsh. Git: [git-scm.com](https://git-scm.com/downloads) se install karo aur
`git --version` se verify karo.

## 8. Is book ko effectively kaise use karein

1. **Sequence follow karo** — Part 00 → 01 → 02 → ... linear order beginner ke liye best hai.
   Agar tum already Python aate ho, to Part 02 ko skim karke code exercises kar lo.
2. **Har chapter ke code KHUD type karo** — copy-paste se understanding nahi aati. Muscle
   memory real cheez hai.
3. **Exercises skip mat karo** — exercises aur interview questions har major chapter me hain;
   wo actual learning ka proof hain.
4. **Projects ko chalao** — Part 18 me har project ka complete runnable code hai. Use
   apne machine pe clone karke, tests chala kar, modify karke dekho.
5. **Progress track karo** — har chapter ke end me "Mark chapter as complete" button hai
   (browser-local storage; doosre device pe sync nahi hota — yeh limitation saaf hai).
6. **REFERENCE mode** — baad me jab production kaam karna ho, yeh book ek reference atlas
   ki tarah bhi use hoti hai: search box se topic dhundo, seedha chapter kholo.

## 9. Recommended learning order

Detail [Roadmap](roadmap.md) me hai, lekin short version:

- **Weeks 1–2:** Part 01 + Part 02 (foundations). Daily 1–2 ghante.
- **Weeks 3–4:** Part 03 + Part 04 (maths/ML essentials + databases). SQL exercises zaroor karo.
- **Weeks 5–6:** Part 05 + Part 06 (LLM internals + GenAI engineering). Yahan pehli baar
  LLM API call khud karoge.
- **Weeks 7–8:** Part 07 + Part 08 (NVIDIA NIM + FastAPI). Project 02 ready hoga.
- **Weeks 9–12:** Part 09 (RAG — deepest module) + Projects 03–04.
- **Weeks 13–16:** Part 10–13 (LangChain, LangGraph, MCP, agents) + Projects 05–07.
- **Weeks 17+:** Part 14–15 (production + DevOps), Part 16–17 (DSA + system design),
  capstone project, interview prep.

## 10. Skills aur outcomes — part ke hisaab se

| Part ke baad | Tum ye genuinely kar paoge |
|---|---|
| Part 01 | Terminal me comfortable, HTTP lifecycle samajhte ho, Git se kaam karte ho |
| Part 02 | Production-style Python: OOP, typing, async, tests |
| Part 03 | Embeddings, cosine similarity, gradient descent ka maths khud likho |
| Part 04 | Normalised schema design, joins, window functions, EXPLAIN padhna |
| Part 05 | Transformer ka forward pass kahani ki tarah explain kar sakte ho |
| Part 06 | LLM API integrations: streaming, structured output, retries |
| Part 07 | NVIDIA hosted models ka secure integration |
| Part 08 | Production-grade FastAPI services |
| Part 09 | End-to-end RAG system with evaluation |
| Part 10–13 | Chain/graph/MCP-based AI systems |
| Part 14–15 | Deployed, monitored, secured AI apps |
| Part 16–17 | Interview rounds: DSA + system design |
| Part 18–19 | Portfolio projects + interview readiness |

## Exercises

1. Apne machine pe Python 3.12+ aur Git install/verify karo (dono OS ke commands upar hain).
2. `atlas-practice` naam ka folder banao, usme `.venv` banao aur activate karo — dono OS ke
   commands khud likho bina dekhe.
3. `python --version` ka output apne notes me likho — 3 months baad yehi basics interview me
   kaam aayenge.

**Exercise 3 answer:** koi fixed answer nahi — expected behaviour: command chalne par
`Python 3.12.16` jaisa version string print hota hai. Agar error aaye, PATH issue hai.

## Interview Questions

**Q1. AI Engineer aur ML Engineer me difference kya hai?**
*Answer:* ML Engineer primarily models train/serve karta hai (data pipelines, training jobs,
GPU infra). AI Engineer primarily existing foundation models ko software products me integrate
karta hai (APIs, RAG, agents, prompt engineering, evaluation). AI Engineer ka ML depth medium
hota hai, software engineering depth high.

**Q2. Agar tumhe ek "AI feature" implement karna ho, to approach kya hogi?**
*Answer:* Pehle requirements: input/output format, latency budget, accuracy bar, cost budget.
Phir decide: kya simple prompt-based solution kaafi hai, RAG chahiye (private knowledge), ya
fine-tuning (rare). Phir evaluation design karo pehle hi — bina evaluation ke LLM feature
production me blind faith hai.

**Q3. Yeh book job guarantee deta hai?**
*Answer:* Nahi — aur jo bhi resource guarantee deta hai, usse savdhani se lena chahiye. Yeh
book engineering ability build karne ki koshish karti hai, jo hiring ka strongest factor hai.

## Quick Revision

- AI Engineer = backend engineering + foundation model integration + production AI patterns.
- Model training AI Engineer ka core kaam nahi hai — integration hai.
- Environment: venv + pip + editor; har command Windows + Linux dono me available hai book me.
- Learning order linear rakho, exercises skip na karo, projects chalao.

## Related Chapters

- [Learning Roadmap](roadmap.md) — full visual path
- [Computer Fundamentals](computer-science/computer-fundamentals.md) — agla chapter

## References

- Python downloads aur versions — [python.org](https://www.python.org/downloads/) (verified 2026-12-18)
- Git — [git-scm.com](https://git-scm.com/downloads) (verified 2026-12-18)
- VS Code — [code.visualstudio.com](https://code.visualstudio.com/) (verified 2026-12-18)
