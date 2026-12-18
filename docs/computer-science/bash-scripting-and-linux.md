---
title: Bash Scripting & Linux Essentials
description: Linux filesystem, permissions, processes, systemd/nohup, curl/jq, and Bash scripting with Windows PowerShell equivalents.
tags: [foundations, devops, linux]
status: evergreen
difficulty: beginner
---

# 🐧 Bash Scripting & Linux Essentials for AI Engineers

## 1. Problem Pehle
Tum Windows laptop par code likh sakte ho, lekin 95%+ AI backends (FastAPI, Docker containers, GitHub Actions CI, cloud VMs) **Linux** par deploy hote hain. Permissions (`chmod`), background processes, log tailing, aur bash automation aana non-negotiable hai.

## 2. Core Concepts & Internals
- **Permissions (`rwx`):** `4=read, 2=write, 1=execute`. `chmod 755 run.sh` (owner rwx, group/others r-x); `chmod 600 .env` (sirf owner read/write — secrets protection!).
- **Streams & Exit Codes:** `0` = success, non-zero = failure. `set -euo pipefail` bash script ko pehle error, undefined variable, ya pipe failure par turant rok deta hai.
- **Process Signals:** `SIGTERM (15)` graceful shutdown (uvicorn connections close karta hai), `SIGKILL (9)` force kill.

```mermaid
flowchart LR
    Script["set -euo pipefail"] --> Env["Load .env safely"]
    Env --> Check["Healthcheck via curl -fsS"]
    Check -->|"exit 0"| Ready["Service Live"]
    Check -->|"exit != 0"| Alert["Fail CI / Restart"]
```

## 3. Hands-on Commands (Both OS)

=== "Linux / Bash"
    ```bash
    #!/usr/bin/env bash
    set -euo pipefail
    chmod 600 .env.example
    tail -n 50 app.log | grep -i "ERROR" || true
    curl -fsS http://127.0.0.1:8000/healthz
    ps aux | grep uvicorn
    ```

=== "Windows PowerShell"
    ```powershell
    $ErrorActionPreference = "Stop"
    Get-Content app.log -Tail 50 | Select-String -Pattern "ERROR"
    Invoke-RestMethod -Uri "http://127.0.0.1:8000/healthz"
    Get-Process | Where-Object { $_.ProcessName -match "python|uvicorn" }
    ```

## 4. Production Notes
- Kabhi bhi `source .env` untrusted file par mat chalao; parser ya `python-dotenv` use karo.
- Docker containers me PID 1 `SIGTERM` handle kare isliye shell form ke bajaye exec form `CMD ["uvicorn", ...]` use karte hain.

## 5. Interview Q&A

**Q1. Bash script ke start me `set -euo pipefail` kyun likhte hain?**
*Answer:* `-e` kisi command fail par script rokta hai, `-u` unset variables par fail karta hai, aur `-o pipefail` pipe chain me kisi bhi command ka non-zero exit code propagate karta hai.

**Q2. `SIGTERM` vs `SIGKILL` me kya difference hai?**
*Answer:* `SIGTERM` (15) app ko cleanup (DB connections/in-flight requests finish) ka mauka deta hai; `SIGKILL` (9) OS turant process terminate karta hai bina cleanup ke. Production deploy rollouts hamesha pehle `SIGTERM` plus grace period bhejte hain taaki active SSE streams aur SQLite commits clean finish hon; deadline exceed par hi `SIGKILL` lagta hai.

## 6. Interactive Quiz

<div class="atlas-quiz" data-title="Linux & Bash Check">
  <div class="atlas-quiz-body"></div>
  <script type="application/json">
  {
    "questions": [
      {
        "q": "Local `.env` secrets file par safe Linux permission kya honi chahiye?",
        "options": ["chmod 600 .env (sirf owner read/write)", "chmod 777 .env", "chmod 444 everyone"],
        "answer": 0,
        "explain": "600 ensures group/world users cannot read your API keys."
      }
    ]
  }
  </script>
</div>

**Related:** [Terminal Basics](terminal-basics.md) · [Docker & CI/CD](../devops/docker-cicd.md) · [Cloud Deployment](../devops/cloud-deployment-hands-on.md)
