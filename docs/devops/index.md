---
title: Part 15 — DevOps & Deployment for AI Engineers
description: Production Dockerfiles, Compose stacks, GitHub Actions CI/CD, economical cloud VM/PaaS deployment, Nginx SSE proxy tuning, monitoring, and secrets hygiene.
tags: [devops, docker, ci-cd]
---

# 🚢 Part 15 — DevOps & Deployment for AI Engineers

## Why This Part Matters
Laptop par `localhost:8000` chalana sirf 50% engineering hai. Real production AI apps ko **reproducible Docker builds, automated CI test/build pipelines, zero-downtime cloud deploys, unbuffered Nginx SSE streaming, structured health checks, aur air-tight secret management** chahiye hota hai — bina unnecessary Kubernetes complexity ya bloated cloud bills ke.

## Prerequisites & Time Estimate
- **Prerequisites:** [Part 01 — Linux/Bash & Networking](../computer-science/bash-scripting-and-linux.md), [Part 08 — FastAPI Backend](../fastapi/fastapi-foundations.md).
- **Estimated Study Time:** 6–8 hours (3 deep chapters + GitHub Actions CI inspect).

## Complete Chapter Map

| Chapter | Kya Seekhoge | Production Outcome |
|---|---|---|
| [Docker & CI/CD](docker-cicd.md) | Multi-stage slim Python `Dockerfile`, non-root user, Compose (`FastAPI + Postgres + Redis`), GitHub Actions CI & Pages | Reproducible containers & strict CI |
| [Cloud Deployment Hands-On](cloud-deployment-hands-on.md) | Economical VPS (`Ubuntu + Docker`), PaaS tradeoffs (Render/Fly/Cloud Run), cold starts, health checks, rollback strategy | Shipping AI APIs publicly on budget |
| [Nginx, SSE Buffering, Monitoring & Secrets](nginx-monitoring-and-secrets.md) | `proxy_buffering off` for LLM token streams, HTTPS TLS, Prometheus/JSON metrics, `.env`/secret rotation | Unbroken streaming & observability |

## Projects This Part Feeds
- [Project 02 — NVIDIA Gateway](../projects/02-nvidia-gateway.md) & [Project 08 — AI Engineering Capstone](../projects/08-ai-capstone.md): Capstone includes complete `Dockerfile`, `docker-compose.yml`, `/healthz`, `/v1/metrics`, aur automated CI workflow checks.
- *(Note: Local testing runs cleanly without Docker Desktop if storage-constrained; Docker manifests remain CI/cloud-ready.)*

## Common Mistakes Beginners Make
1. **Docker image me `.env` ya `.venv` COPY kar dena:** Missing `.dockerignore` build context bloat karta hai aur secret keys container image layers me forever bake ho jaati hain!
2. **Root user par container run karna:** Security compromise par container escape blast radius badhta hai — `useradd` non-root user standard hai.
3. **Default Nginx settings par `/v1/chat/stream` deploy karna:** `proxy_buffering on` (default) saare SSE tokens end tak buffer karke UX freeze kar deta hai!

## 5-Question Self-Check
1. Multi-stage `Dockerfile` final runtime image size aur attack surface kaise kam karta hai?
2. `.dockerignore` me `.git`, `.venv`, aur `.env` include karna kyun non-negotiable hai?
3. FastAPI SSE streaming reverse proxy Nginx ke peeche smooth kaise chalti hai?
4. Healthcheck (`/healthz`) vs Readiness check (`/readyz`) me database dependencies kaise handle karte hain?
5. GitHub Actions me `pytest` aur `mkdocs build --strict` ko fork PRs par secrets expose kiye bina kaise run karte hain?

**Shuru karo:** [Docker & CI/CD →](docker-cicd.md)
