---
title: Part 15 — DevOps & Deployment
---

# Part 15 — DevOps & Deployment for AI Engineers

**Is part ka mission:** Code likhna aadha kaam hai; reliably chalana doosra aadha. Yeh
part Docker, CI/CD (GitHub Actions), environment management, aur economical deployment
cover karta hai — specifically AI apps ke context me (GPU-less API apps, background
workers, secrets, health checks).

## Chapter

[Docker & CI/CD](docker-cicd.md) — Dockerfile best practices (multi-stage, layers),
Docker Compose (app + postgres + redis), environment variables/volumes/secrets, GitHub
Actions CI (lint+type+test) + Pages deploy, health checks, production deployment paths,
economical hosting patterns.

## Is part ke baad tumhe kya hona chahiye

1. AI service ka production Dockerfile likhna (multi-stage, non-root, healthcheck).
2. Compose stack chalana: API + Postgres + Redis locally.
3. CI pipeline: lint → type-check → tests → build → deploy.
4. Deployment path choose karna (VM + compose / managed container / serverless tradeoffs).

**Shuru karo:** [Docker & CI/CD →](docker-cicd.md)
