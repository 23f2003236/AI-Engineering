---
title: Cloud Deployment Hands-On (VMs, Containers & PaaS)
description: Deploying FastAPI AI services on Linux VMs, Render/Railway/Cloud Run, HF Spaces, and GitHub Actions CD safely.
tags: [devops, fastapi, deployment]
status: evergreen
difficulty: intermediate
---

# ☁️ Cloud Deployment Hands-On — VMs, Containers & Managed PaaS

## 1. Problem Pehle
Local `uvicorn` par app chalne ke baad asli challenge hota hai: public HTTPS URL dena, `.env` secrets safely inject karna, container restarts handle karna, aur GitHub `main` push par auto-deploy karna — bina unnecessary cloud bill ke!

## 2. Deployment Options (Verify Current Terms Before Choosing)

| Platform Type | How It Deploys | Best For | Key Watchout |
|---|---|---|---|
| **Static Site (GitHub Pages)** | GitHub Actions `deploy-pages` | Books, docs, client-side SPAs (yeh Atlas!) | No server-side Python execution |
| **Gradio / Streamlit Spaces (HF)** | Push repo + `app.py` | Quick interactive portfolio AI demos | Ephemeral disk on free tiers; sleep after inactivity |
| **Managed Containers (Render / Railway / Cloud Run)** | `Dockerfile` build + env secrets | FastAPI + Postgres/Redis APIs | Cold starts on free tiers; verify current free-tier limits |
| **Linux VM + Docker Compose + Caddy** | `docker compose up -d` | Full control, predictable `$5–20/mo` cost | You manage OS updates & DB backups |

*Honesty note: Cloud free tiers aur pricing limits aksar change hote hain — deploy karte waqt official pricing page zaroor verify karo.*

```mermaid
flowchart LR
    Code["GitHub Repo (main)"] --> CI["GitHub Actions: pytest + build"]
    CI -->|"Docker Image / Webhook"| Cloud["Cloud Run / Render / Linux VM"]
    Cloud --> Caddy["TLS / HTTPS Reverse Proxy"]
    Cloud --> Env["Platform Secret Store (NVIDIA_API_KEY)"]
```

## 3. Step-by-Step Linux VM / PaaS Checklist
1. Expose `GET /healthz` returning `200 OK` only when DB/pipeline initializes cleanly.
2. Bind Uvicorn to `0.0.0.0` and read `PORT` env var (`uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}`).
3. Never bake `.env` into Docker image — inject `NVIDIA_API_KEY`, `ATLAS_MOCK`, `DATABASE_URL` from platform Secrets UI!

## 4. Interview Q&A

**Q1. Cloud PaaS par uvicorn host `127.0.0.1` ke bajaye `0.0.0.0` par kyun bind karte hain?**
*Answer:* `127.0.0.1` sirf container ke loopback interface par sunta hai; load balancer/platform proxy bahar se connect karne ke liye `0.0.0.0` (all interfaces) required hota hai. Security note: direct public VM par firewall/reverse-proxy (Nginx/ALB) ke peeche rakho taaki raw app port direct internet par TLS ke bina exposed na ho.

## 5. Interactive Quiz

<div class="atlas-quiz" data-title="Cloud Deploy Check">
  <div class="atlas-quiz-body"></div>
  <script type="application/json">
  {
    "questions": [
      {
        "q": "Managed cloud container par `NVIDIA_API_KEY` dene ka safe tarika kya hai?",
        "options": ["Platform ke Environment/Secrets manager me set karna (runtime injection)", "Dockerfile me ENV NVIDIA_API_KEY=... likhna", "Frontend JS me paste karna"],
        "answer": 0,
        "explain": "Dockerfile ENV ya repo files me secrets image layers aur git history me leak ho jaate hain."
      }
    ]
  }
  </script>
</div>

**Related:** [Docker & CI/CD](docker-cicd.md) · [Nginx, Monitoring & Secrets](nginx-monitoring-and-secrets.md) · [Project 08 Capstone](../projects/08-ai-capstone.md)
