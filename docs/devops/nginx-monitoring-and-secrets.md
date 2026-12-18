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

## Flashcard Interview Q&As (Deep Review)

**Q2. Nginx reverse proxy par LLM SSE streaming token-by-token aane ke bajay buffer hokar ek saath kyun ruk jaati hai?**
*Answer:* Nginx default `proxy_buffering on` upstream bytes ko batch karta hai jab tak buffer fill ya stream close na ho; SSE endpoints par `proxy_buffering off;`, `proxy_cache off;`, aur response `X-Accel-Buffering: no` zaroori hai. `[tags: devops, nginx]`

**Q3. Nginx default `proxy_read_timeout 60s` long reasoning/agent requests par `504 Gateway Time-out` kaise trigger karta hai?**
*Answer:* Agar thinking model 70 seconds silent prefill/reasoning ke baad pehla byte bheje toh Nginx 60s par connection kaat dega — heartbeat SSE comments (`: keep-alive\n\n`) aur higher `proxy_read_timeout` lagao. `[tags: devops, nginx]`

**Q4. TLS termination reverse proxy (Nginx/Caddy) par karne aur internal TLS/mTLS add karne me kya trade-off hai?**
*Answer:* Edge TLS termination certificate renewal (`ACME`/Let's Encrypt) aur HTTP/2 compression centralize karta hai, jabki untrusted shared VPCs ya multi-service clusters me internal mTLS east-west sniffing rokta hai. `[tags: devops, security]`

**Q5. Secrets management: `.env` files vs Cloud Secrets Manager / Vault dynamic rotation me production gap kya hai?**
*Answer:* Static `.env` files disk compromise ya accidental image bake par expose hoti hain aur audit trail nahi detin; Secrets Manager / KMS IAM auth, rotation hooks, aur centralized access audit deta hai. `[tags: devops, security]`

**Q6. Prometheus histograms (`http_request_duration_seconds`) averages ke muqable P95/P99 latency monitoring kyun zaroori hai?**
*Answer:* Average latency `200ms` dikh sakti hai jabki 5% heavy RAG/agent queries `8 seconds` le rahi hon; histogram buckets exact tail P95/P99 aur SLO burn alerts compute karte hain. `[tags: devops, monitoring]`

**Q7. High-cardinality label explosion Prometheus monitoring server ko OOM kaise crash karta hai?**
*Answer:* `user_id`, `request_id`, ya raw `query` ko Prometheus metric labels me daalne se har unique string nayi time-series banati hai; metrics par sirf bounded enums (`route`, `status_code`, `model`) rakho aur IDs logs/traces me bhejo. `[tags: devops, monitoring]`

**Q8. Structured JSON logging (`X-Request-ID`, `tenant_id`, `latency_ms`) plain text `print()` logs se better kyun hai?**
*Answer:* Multiline tracebacks plain text log shippers me break ho jaate hain; structured JSON lines instantly filter/aggregate hoti hain (`status=429 AND model=llama-70b`) bina brittle regex parsing ke. `[tags: devops, observability]`

**Q9. Load balancer par rate limiting (`limit_req_zone`) + FastAPI app-level Redis quota dono alag layer par kyun lagate hain?**
*Answer:* Edge Nginx rate limiting cheap network-level IP floods/DDoS drop karta hai Python workers touch kiye bina, jabki app-level limiter authenticated tenant tiers aur token budgets enforce karta hai. `[tags: devops, security]`

**Q10. Nginx `client_max_body_size` default (`1m`) RAG PDF upload endpoints par kaunsa `413` bug laata hai?**
*Answer:* Default 1 MB cap paar hote hi Nginx `413 Payload Too Large` return karta hai request FastAPI tak pahunche bina; explicit `client_max_body_size 25m;` upload routes par set karke streaming/size validation enforce karo. `[tags: devops, nginx]`

**Q11. Synthetic canary probes vs real-user monitoring (RUM) AI uptime checks me kaise complement karte hain?**
*Answer:* Canary probes har 5 min ek deterministic test query bhej kar night traffic low hone par bhi outage/NIM key expiry turant pakadte hain, jabki RUM real latency distribution aur burst failures capture karta hai. `[tags: devops, monitoring]`

**Q12. Log redaction middleware API keys (`nvapi-...`, `Bearer ...`) aur PII ko log storage me leak hone se kaise bachata hai?**
*Answer:* Log formatter level par regex + field-allowlist masks authorization headers, query secrets, aur emails redact karte hain, warna observability stack khud high-value breach target ban jaata hai. `[tags: devops, security]`

**Q13. Incident Postmortem (blameless) me 'fix the human' ke bajay systemic controls kyun add karte hain?**
*Answer:* Human alertness unreliable hai — agar ek galti se prod key ya empty-index crash hua toh permanent CI tests, pre-commit secret scanners, aur schema checks add karke bug structurally impossible banaya jaata hai. `[tags: devops, operations]`
