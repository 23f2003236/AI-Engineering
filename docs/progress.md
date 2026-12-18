---
title: My Progress
---

# My Progress Dashboard

Yeh page tumhari **chapter completion tracking** dikhata hai. Har chapter ke end me
"Mark chapter as complete" button hai — click karne par wo chapter yahan done show hota hai.

!!! warning "Storage sirf tumhare browser me hai"
    Progress **localStorage** me store hoti hai — matlab: (1) doosre browser/device pe sync
    nahi hogi, (2) browser data clear karne par reset ho jayegi, (3) koi server, koi login,
    koi backend involve nahi hai. Yeh ek honest, privacy-friendly local feature hai — fake
    accounts jaisi koi cheez yahan nahi hai.

<div class="atlas-progress-body"></div>

<script type="application/json" class="atlas-registry">
{
  "chapters": [
    { "path": "how-to-use-this-book/", "title": "How to Use This Book" },
    { "path": "roadmap/", "title": "Learning Roadmap" },
    { "path": "computer-science/computer-fundamentals/", "title": "P01: Computer Fundamentals" },
    { "path": "computer-science/terminal-basics/", "title": "P01: Terminal Basics" },
    { "path": "computer-science/networking-web/", "title": "P01: Networking & Web" },
    { "path": "computer-science/git-github/", "title": "P01: Git & GitHub" },
    { "path": "python/python-fundamentals/", "title": "P02: Python Fundamentals" },
    { "path": "python/data-structures/", "title": "P02: Python Data Structures" },
    { "path": "python/oop/", "title": "P02: Object-Oriented Programming" },
    { "path": "python/advanced-python/", "title": "P02: Advanced Python" },
    { "path": "python/python-engineering/", "title": "P02: Python Engineering" },
    { "path": "python/async-concurrency/", "title": "P02: Async & Concurrency" },
    { "path": "mathematics/linear-algebra-essentials/", "title": "P03: Linear Algebra Essentials" },
    { "path": "mathematics/probability-statistics/", "title": "P03: Probability & Statistics" },
    { "path": "mathematics/calculus-optimization/", "title": "P03: Calculus & Optimization" },
    { "path": "machine-learning/ml-foundations/", "title": "P03: ML Foundations" },
    { "path": "machine-learning/essential-algorithms/", "title": "P03: Essential Algorithms" },
    { "path": "databases/dbms-fundamentals/", "title": "P04: DBMS Fundamentals" },
    { "path": "databases/sql-essentials/", "title": "P04: SQL Essentials" },
    { "path": "databases/sql-exercises/", "title": "P04: SQL Exercises" },
    { "path": "databases/vector-databases/", "title": "P04: Vector Databases" },
    { "path": "deep-learning/neural-networks/", "title": "P05: Neural Networks" },
    { "path": "deep-learning/nlp-embeddings/", "title": "P05: NLP & Embeddings" },
    { "path": "deep-learning/transformers/", "title": "P05: Transformers" },
    { "path": "deep-learning/llm-fundamentals/", "title": "P05: LLM Fundamentals" },
    { "path": "generative-ai/llm-api-fundamentals/", "title": "P06: LLM API Fundamentals" },
    { "path": "generative-ai/prompt-engineering/", "title": "P06: Prompt Engineering" },
    { "path": "generative-ai/multimodal-and-routing/", "title": "P06: Multimodal, Routing & Caching" },
    { "path": "nvidia-nim/nvidia-setup/", "title": "P07: NVIDIA Setup & First Call" },
    { "path": "nvidia-nim/nvidia-chat-streaming-tools/", "title": "P07: Chat, Streaming & Tools" },
    { "path": "fastapi/fastapi-foundations/", "title": "P08: FastAPI Foundations" },
    { "path": "fastapi/fastapi-advanced/", "title": "P08: FastAPI Advanced" },
    { "path": "fastapi/ai-apis-fastapi/", "title": "P08: AI APIs with FastAPI" },
    { "path": "rag/rag-introduction/", "title": "P09: RAG Introduction" },
    { "path": "rag/ingestion-chunking/", "title": "P09: Ingestion & Chunking" },
    { "path": "rag/embeddings-vector-stores/", "title": "P09: Embeddings & Vector Stores" },
    { "path": "rag/advanced-retrieval/", "title": "P09: Advanced Retrieval" },
    { "path": "rag/evaluation-production/", "title": "P09: RAG Evaluation & Production" },
    { "path": "langchain/core-concepts/", "title": "P10: LangChain Core Concepts" },
    { "path": "langgraph/graph-fundamentals/", "title": "P11: LangGraph Fundamentals" },
    { "path": "mcp/mcp-fundamentals/", "title": "P12: MCP Fundamentals" },
    { "path": "agentic-ai/agent-fundamentals/", "title": "P13: Agentic AI Fundamentals" },
    { "path": "production-ai/reliability-observability/", "title": "P14: Reliability & Observability" },
    { "path": "production-ai/ai-security/", "title": "P14: AI Security" },
    { "path": "devops/docker-cicd/", "title": "P15: Docker & CI/CD" },
    { "path": "dsa/complexity-and-patterns/", "title": "P16: Complexity & Patterns" },
    { "path": "dsa/core-data-structures/", "title": "P16: Core Data Structures" },
    { "path": "dsa/advanced-patterns/", "title": "P16: Advanced Patterns" },
    { "path": "dsa/practice-problems/", "title": "P16: Practice Problems" },
    { "path": "system-design/fundamentals/", "title": "P17: System Design Fundamentals" },
    { "path": "system-design/distributed-systems/", "title": "P17: Distributed Systems" },
    { "path": "system-design/ai-system-designs/", "title": "P17: AI System Designs (1–2)" },
    { "path": "system-design/ai-system-designs-2/", "title": "P17: AI System Designs II (3–6)" },
    { "path": "system-design/ai-system-designs-3/", "title": "P17: AI System Designs III (7–12)" },
    { "path": "interview-preparation/ai-engineer-interview-guide/", "title": "P19: AI Engineer Interview Guide" }
  ]
}
</script>

## Ye feature technically kaise kaam karta hai?

1. Har chapter page ke content ke end me ek button inject hota hai (`docs/javascripts/extra.js`).
2. Click karne par `localStorage` me `"atlas-progress-completed"` key ke andar page path +
   timestamp save hota hai.
3. Yeh dashboard page registry (upar embedded JSON) padhkar har chapter ka status render karta hai
   aur overall percentage calculate karta hai.
4. Quizzes bhi isi tarah localStorage me score save karte hain (`atlas-quiz:<page>:<n>` keys).
