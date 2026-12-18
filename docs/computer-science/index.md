---
title: Part 01 — Computer Science Foundations
---

# Part 01 — Computer Science & Development Foundations

**Is part ka mission:** AI Engineering ki building, jo bhi ho, ek computer par khadi hoti hai.
Model APIs, vector databases, Docker containers — sab kuch ultimately CPU, RAM, filesystem aur
network par chalta hai. Is part me hum wo foundations build karte hain jo beginners skip kar
dete hain aur phir production me confused hote hain.

## Is part ke chapters

| Chapter | Kya seekhoge | AI Engineering connection |
|---|---|---|
| [Computer Fundamentals](computer-fundamentals.md) | CPU, RAM, processes, threads, OS, filesystem, env vars | LLM apps resource-heavy hoti hain; env vars se secrets manage hote hain |
| [Terminal Basics](terminal-basics.md) | Shell, bash, PowerShell, pipes, process management | Production servers terminal se hi operate hote hain |
| [Networking & Web](networking-web.md) | HTTP, status codes, headers, JSON, REST, DNS, auth | Har LLM call ek HTTP request hai — yeh chapter RAG/API ka foundation hai |
| [Git & GitHub](git-github.md) | Commits, branches, PRs, conflicts, Actions, .gitignore | Deployment GitHub Actions se hoga; secrets yahin se protect karna seekhoge |

## Is part ke baad tumhe kya hona chahiye

1. Process vs thread ka difference practically samajhna (Python async chapter me directly use hoga).
2. Ek HTTP request ka pura lifecycle draw karna — browser se LLM API tak.
3. Git me branch/merge/conflict handle karna, aur `.gitignore` se `.env` secrets bachana.
4. Terminal me files navigate karna, pipes use karna, processes kill karna.

## Learning tips

- Har chapter ke commands **khud type** karo — terminal me muscle memory matter karti hai.
- Networking chapter ka diagram [networking-web](networking-web.md) me hai — usse apne words
  me dubara likhne ki practice karo; interviews me exactly yahi poocha jaata hai.
- Git chapter me ek common mistake section hai — `.env` commit karne wali galti se hi 90%
  beginners ke API keys leak ho jaati hain. Usko dhyan se padho.

**Shuru karo:** [Computer Fundamentals →](computer-fundamentals.md)
