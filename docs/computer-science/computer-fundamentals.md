---
title: Computer Fundamentals
---

# Computer Fundamentals — CPU, RAM, Processes aur OS

## 1. Introduction

Ek AI Engineer ke roop me tum 90% waqt "abstraction ke upar" kaam karoge — APIs, Python,
databases. Lekin jab production me ek LLM app slow chalne lagegi, ya Docker container crash
hoga, ya API key env var se load nahi hogi — tab yeh fundamentals hi tumhe bachayenge. Is
chapter me computer ke core pieces samajhte hain, jaise ek mechanic engine khol ke samajhta hai.

## 2. Why does this exist?

Maan lo tumne ek RAG app banayi. 100 users ne ek saath requests bheji. App hang ho gayi.
Ab tumhe debug karna hai — but debug kaise? Agar tumhe nahi pata ki process kya hota hai,
RAM kaise bharti hai, ya filesystem permissions kaise kaam karte hain — to tum sirf guess
karoge. Production engineering me guesswork se bade outages bante hain. Isliye fundamentals
pehle.

## 3. Learning objectives

- CPU, RAM aur storage ke roles ko clearly alag karna
- Process vs thread vs async task — teeno ki comparison
- Memory kaise allocate hoti hai aur memory leak kya hota hai
- OS aur filesystem ka basic model
- Environment variables — AI Engineering me sabse important topic (API keys!)

## 4. Prerequisites

Kuch nahi — bilkul scratch se shuru karte hain.

## 5. Conceptual explanation

### CPU, RAM aur Storage — teeno kya karte hain

Simple analogy se samjho: ek kitchen soch lo.

- **CPU (Central Processing Unit)** = chef. Instructions execute karta hai. Cores = chef ki
  haath ki jodi (multiple hands). Ek modern machine me 8-16 cores common hain.
- **RAM (Random Access Memory)** = counter top. Jitna bada counter, utne saath items rakh
  sakte ho. Fast hai lekin limited (typically 8–64 GB) aur **volatile** — power off hote hi
  saaf ho jaata hai.
- **Storage (SSD/HDD)** = store room. Slow hai (RAM se ~100x), lekin bada aur persistent.
  Yahan files, datasets, model weights rehte hain.

Jab tum ek 7B parameter model locally load karte ho (quantised, ~4GB), to model **storage se
RAM me** aata hai, aur CPU/GPU us RAM se data utha ke process karta hai. RAM kam ho gayi to
system "swap" (disk use karke) karta hai — aur performance tez gir jaati hai. Yeh sabse common
"kyun mera local model slow hai" ka jawab hai.

### Processes aur threads

- **Process** = ek running program ka apna isolated sandbox — apni memory, apne file handles,
  apna environment. Python interpreter chalaya → ek process bana.
- **Thread** = process ke andar ka execution lane. Threads **same memory share karte hain**
  (fast lekin dangerous — ek thread ki galti poore process ko giraa sakti hai).
- **Async task** = cooperative multitasking — ek hi thread par, lekin I/O ka wait time
  overlap karke kaam karna. Python ka `asyncio` isi par based hai.

```mermaid
flowchart TD
    OS["Operating System"] --> P1["Process: Python RAG app<br/>apni memory + env vars"]
    OS --> P2["Process: PostgreSQL<br/>apni memory + env vars"]
    P1 --> T1["Main thread<br/>FastAPI event loop"]
    P1 --> T2["Worker thread pool<br/>CPU-bound tasks"]
    T1 --> A1["Async task: LLM API call"]
    T1 --> A2["Async task: DB query"]
```

**Diagram kya batata hai:** ek machine me OS multiple processes chalata hai. Tumhari AI app
ek process hai, jo andar multiple threads aur (async) tasks chalati hai. FastAPI async tasks
LLM calls ki wait time overlap karta hai — isliye ek thread se hi 100s of concurrent
requests handle ho paati hain. Yeh ek line [async-concurrency](../python/async-concurrency.md)
chapter ka seed hai.

### Memory fundamentals

Memory me do badi categories: **stack** (function calls, chhote fast allocations) aur **heap**
(objects, lists, model weights). Python me garbage collector unused heap memory release karta
hai. **Memory leak** = memory allocate hoti rahi, release nahi hui. Python me leaks rare hain
lekin possible hain — e.g., global cache me har request ka data store karte rahe, kabhi evict
nahi kiya.

### Operating system aur filesystem

OS = resource manager. Tumhare paas jo bhi chalta hai (network access, file access, CPU time),
OS gate ke par se decide karta hai. **Filesystem** ek tree hai — Linux/macOS pe `/` se shuru
(`C:\` on Windows), directories nested. Kaafi OS-level cheezein file permissions se govern hoti
hain (Linux me `rwx` owner/group/others) — Docker chapters me yeh bahut kaam aayega.

### Environment variables — AI Engineering ka favourite topic

Env vars = process-level configuration, OS se bahar se inject hoti hai:

```bash
export NVIDIA_API_KEY="nvapi-xxxx"   # Linux/macOS
```

```powershell
$env:NVIDIA_API_KEY = "nvapi-xxxx"   # Windows PowerShell
```

**AI Engineering connection:** API keys code me **hardcode kabhi nahi karni** — env vars (ya
`.env` file, jo git me commit nahi hoti) se load hoti hain. Yeh security ka pillar #1 hai aur
[Part 07](../nvidia-nim/nvidia-setup.md) me ise properly implement karoge.

## 6. Internal working — ek command chalne ka pura journey

Jab tum `python app.py` chalate ho:

1. Shell ek **fork** karta hai — OS naya process banata hai.
2. Naya process Python interpreter ko memory me load karta hai (disk → RAM).
3. Python tumhara script parse karta hai, bytecode banata hai, execute karta hai.
4. Script jab network call karta hai (LLM API), OS ke network stack se request jaati hai.
5. Jab process khatam hota hai, uski RAM wapas OS ko mil jaati hai.

Yeh 5 steps samajh lo — phir "process died", "OOM killed", "port already in use" jaise errors
se darr nahi lagega.

## 7. Visual explanation

Upar wala mermaid diagram processes/threads/tasks ka tree dikhata hai. Ek aur angle — memory
hierarchy (speed vs size):

| Layer | Speed | Size | Persistent? |
|---|---|---|---|
| CPU registers | fastest | bytes | no |
| CPU cache | very fast | MBs | no |
| RAM | fast | GBs | no |
| SSD | slow | TBs | yes |
| Network/cloud | slowest | unlimited | yes |

## 8. Code demonstration — env vars ke saath pehla program

```python
# check_env.py — env vars padhna (python-dotenv ke bina, pure stdlib)
import os

python_ver = os.sys.version.split()[0]
print(f"Python version: {python_ver}")
print(f"CPU cores: {os.cpu_count()}")
print(f"NVIDIA_API_KEY set hai? {'haan' if os.getenv('NVIDIA_API_KEY') else 'nahi'}")
print(f"Home directory: {os.getenv('HOME') or os.getenv('USERPROFILE')}")
```

## 9. Line-by-line explanation

- `import os` — OS se interact karne ka standard module (env vars, paths, processes).
- `os.getenv('NVIDIA_API_KEY')` — env var padhta hai; missing ho to `None` milta hai. Note:
  **kabhi bhi key ka value print mat karo** — sirf presence check karo. Logging me secrets
  jaana ek classic security bug hai.
- `os.getenv('HOME') or os.getenv('USERPROFILE')` — Linux/macOS pe `HOME`, Windows pe
  `USERPROFILE` hota hai. Cross-platform thinking isi tarah ki hoti hai.

## 10. Execution

=== "Windows PowerShell"

    ```powershell
    $env:NVIDIA_API_KEY = "nvapi-demo-not-real"
    python check_env.py
    ```

=== "Linux / Bash"

    ```bash
    export NVIDIA_API_KEY="nvapi-demo-not-real"
    python3 check_env.py
    ```

## 11. Expected output

```text
Python version: 3.12.16
CPU cores: 8
NVIDIA_API_KEY set hai? haan
Home directory: /home/z
```

Output machine ke hisaab se badlega (cores, home path) — yeh normal hai.

## 12. Practical application

Production me env vars ko deployment layer inject karti hai: Docker (`-e NVIDIA_API_KEY=...`),
GitHub Actions (`${{ secrets.NVIDIA_API_KEY }}`), ya cloud secret managers. Tumhara code
sirf `os.getenv()` karta hai — code change kiye bina config badal sakte ho. Yeh
[12-factor app](https://12factor.net/config) principle hai.

## 13. Common mistakes

- **Key hardcode karna** — `API_KEY = "nvapi-abc123"` — git history me hamesha ke liye leak.
  Fix: env vars + `.env` + `.gitignore`.
- **RAM vs storage confuse karna** — "1TB disk hai to model load ho jayega" — nahi, load RAM
  me hota hai.
- **Threads ko async samajhna** — threads OS-level hain, async tasks cooperative hain. Part
  02 me iska pura chapter hai.
- **Env var set karke current shell me test na karna** — PowerShell me `$env:X="y"` sirf
  current session ke liye hota hai; permanent ke liye system settings chahiye.

## 14. Performance aur security notes

- **Performance:** memory-bound workload (model loading) pe RAM budget plan karo; Docker me
  `--memory` limit dena seekhoge, warna container OOM kill hota hai.
- **Security:** env vars child processes ko inherit hoti hain — isliye production me
  unstructured dump (`env` command) sensitive jagah par share karna risky hai.

## 15. Exercises

1. Apne machine pe CPU cores aur RAM size nikalo (Python se ya system settings se).
2. Ek env var set karo, Python se presence check karo (value print nahi karna!).
3. Task Manager (Windows) / `htop` (Linux) kholo aur dekho kaunse processes chal rahe hain —
   top 3 memory consumers note karo.

**Answers:** 1–3 hands-on hain. Verification signal: Python me `os.cpu_count()` ek integer
deta hai; htop/TM me sorted-by-memory view me tumhara browser aksar top pe hota hai.

## 16. Interview Questions

**Q1. Process aur thread me kya difference hai?**
*Answer:* Process isolated memory + OS-level scheduling ke saath ek running program hai;
thread usi process ki memory share karne wali execution lane hai. Inter-process communication
IPC (pipes/sockets) se hoti hai; threads directly shared memory use karte hain (locking
zaroori).

**Q2. LLM app me memory leak ka common pattern kya hoga?**
*Answer:* Unbounded in-memory caching — har request ka response/context store karte rahe,
eviction policy nahi. Fix: bounded LRU cache ya Redis with TTL. Streaming generators ya unclosed `httpx.AsyncClient` sessions ko request scope ke bahar hold rakhna bhi RAM steadily leak karke OOM kills trigger karta hai.

**Q3. Env vars production me kyun prefer karte hain hardcoded keys ki jagah?**
*Answer:* Config vs code separation: deployment environment ke hisaab se values badalti hain,
secrets codebase/history me leak nahi hoti, aur rotation bina redeploy ke possible hai. Trade-off yeh hai ki missing/typos env vars startup par silently fail kar sakte hain, isliye Pydantic `Settings` se boot-time validation lagana best practice hai.

## 17. Quick Revision

- CPU executes, RAM holds (volatile), storage persists (slow).
- Process = sandbox; threads share memory; async tasks overlap I/O waits.
- Env vars = config injection ka standard way; AI keys ka home.
- Errors like "OOM killed", "port in use" ab tumhe meaningful lagenge.

## 18. Related Chapters

<div class="atlas-quiz" data-title="Quick Knowledge Check — Computer Fundamentals">
  <div class="atlas-quiz-body"></div>
  <script type="application/json">
  {
    "questions": [
      {
        "q": "API secrets ko code me hardcode karne ke bajaye environment variables me kyun rakhte hain?",
        "options": ["Taaki code repo public hone par keys leak na hon aur env-per-deploy switch ho sake", "CPU speed 2x karne ke liye", "RAM free karne ke liye"],
        "answer": 0,
        "explain": "12-factor config keeps secrets strictly out of version control."
      }
    ]
  }
  </script>
</div>

- [Terminal Basics](terminal-basics.md) — is knowledge ko hands-on karna
- [Async & Concurrency](../python/async-concurrency.md) — threads vs async ki poori picture
- [NVIDIA Setup](../nvidia-nim/nvidia-setup.md) — env vars ka real use

## 19. References

- Python `os` module — [docs.python.org/3/library/os.html](https://docs.python.org/3/library/os.html) (verified 2026-12-18)
- 12-factor config principle — [12factor.net/config](https://12factor.net/config) (verified 2026-12-18)
