---
title: Nginx Reverse Proxy, SSE Buffering, Monitoring & Secrets
description: Fixing Nginx/CDN SSE buffering bugs, TLS termination with Caddy/Nginx, structured logging, health checks, and secret rotation.
tags: [devops, streaming, security]
status: evergreen
difficulty: intermediate
---

# 🛡️ Nginx, SSE Buffering Fixes, Monitoring & Secret Rotation

## 1. Problem Pehle
Localhost par SSE token streaming smooth chalta hai, lekin production Nginx/Cloudflare ke peeche deploy karte hi **saare tokens 8 second baad ek saath** aate hain! Reason: reverse proxies default me HTTP response buffer karte hain jab tak buffer full na ho ya timeout ho!

## 2. Production Nginx Config for Streaming AI APIs

```nginx
location /v1/ {
    proxy_pass http://127.0.0.1:8000;
    proxy_http_version 1.1;
    proxy_set_header Host $host;
    proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;

    # CRITICAL for SSE streaming: disable proxy buffering & gzip compression!
    proxy_buffering off;
    proxy_cache off;
    gzip off;
    proxy_read_timeout 300s;
}
```

And in FastAPI response headers: `X-Accel-Buffering: no`, `Cache-Control: no-cache, no-transform`!

```mermaid
flowchart LR
    Client["Browser SSE Client"] <-->|"TLS HTTPS"| Proxy["Nginx / Caddy\n(proxy_buffering off!)"]
    Proxy <-->|"HTTP/1.1 keepalive"| App["FastAPI Uvicorn Workers"]
    App --> Logs["JSON Logs (request_id, latency_ms, tokens)"]
```

## 3. Secrets & Monitoring Rules
- **Secret Rotation:** Har 90 days (ya leak hone par turant) API keys rotate karo; dual-key overlap window rakho taaki zero downtime rotation ho.
- **Redacted Logging:** Kabhi bhi `Authorization` header ya raw `NVIDIA_API_KEY` log mat karo — sirf `request_id`, `tenant_id`, `model`, `status_code`, `latency_ms`.

## 4. Interview Q&A

**Q1. Production me LLM token streaming ek saath chunk ho kar kyun aati hai aur kaise fix karoge?**
*Answer:* Reverse proxy (`nginx` `proxy_buffering`), gzip compression, ya CDN buffering frames ko hold karti hai. Fix: `proxy_buffering off`, `X-Accel-Buffering: no` header, aur SSE route par gzip disable karo.

## 5. Interactive Quiz

<div class="atlas-quiz" data-title="Nginx & Monitoring Check">
  <div class="atlas-quiz-body"></div>
  <script type="application/json">
  {
    "questions": [
      {
        "q": "Nginx ke peeche FastAPI SSE stream real-time flush nahi ho rahi — kaunsa header/setting missing hai?",
        "options": ["proxy_buffering off / X-Accel-Buffering: no", "gzip on", "expires 30d"],
        "answer": 0,
        "explain": "Default nginx buffering tokens ko memory buffer me rok kar rakhta hai."
      }
    ]
  }
  </script>
</div>

**Related:** [Docker & CI/CD](docker-cicd.md) · [AI APIs with FastAPI](../fastapi/ai-apis-fastapi.md) · [Reliability & Observability](../production-ai/reliability-observability.md)
