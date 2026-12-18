---
title: Nginx SSE Buffering Fix for Streaming LLM APIs
description: Why FastAPI StreamingResponse hangs behind default Nginx reverse proxies and the exact proxy directives needed for token-by-token streaming.
date: 2026-12-17
tags:
  - garden
  - devops
  - fastapi
---

# 🌊 Note: Nginx Reverse Proxy me SSE Streaming Hang Kyun Hota Hai

## Real Production Trap
Localhost (`uvicorn` direct) par tumhara FastAPI `/v1/chat/stream` endpoint ekdum smooth word-by-word stream karta hai. Jaise hi tum VPS/Cloud par **Nginx** reverse proxy lagate ho, frontend 15 second silent freeze rehta hai aur phir **poora paragraph ek saath** dump hota hai!

## Why Nginx Buffers Responses by Default
Performance optimize karne ke liye Nginx upstream FastAPI/Gunicorn responses ko internal buffer (`4KB–32KB`) me collect karta hai before flushing to client — kyunki backend worker jaldi free ho jaaye. Lekin LLM SSE chunks chhote (`20–80 bytes`) hote hain, isliye response complete hone tak buffer full hi nahi hota!

## Exact Working Nginx + FastAPI Pattern

1. FastAPI response header par `X-Accel-Buffering: no` aur `Cache-Control: no-cache` bhejo:

```python
def build_sse_headers() -> dict[str, str]:
    return {
        "Content-Type": "text/event-stream",
        "Cache-Control": "no-cache, no-transform",
        "Connection": "keep-alive",
        "X-Accel-Buffering": "no",  # Nginx ko turant flush karne ka signal
    }

headers = build_sse_headers()
assert headers["X-Accel-Buffering"] == "no"
print("Verified SSE headers:", headers)
```

2. Nginx `location /v1/chat/stream` block me explicitly buffering off + HTTP/1.1 keepalive set karo:

```nginx
location /v1/ {
    proxy_pass http://127.0.0.1:8000;
    proxy_http_version 1.1;
    proxy_set_header Connection "";
    proxy_buffering off;
    proxy_cache off;
    chunked_transfer_encoding on;
    proxy_read_timeout 300s;
}
```

## Verification Tip & Multi-Hop Caveats
Deployed URL par `curl -N https://your-domain.com/v1/chat/stream ...` (`-N` disables curl buffering) chala kar dekho — agar tokens har ~50ms me terminal par print ho rahe hain instead of all at once at the end, Nginx buffering fix ho chuka hai.

Agar Nginx ke aage Cloudflare CDN, AWS ALB, ya corporate API Gateway hai to yeh 3 extra checks verify karo:
1. **Gzip compression off on `text/event-stream`:** Gzip compressor small chunks ko wait karke compress karta hai — streaming routes par `gzip off;` ya `Content-Encoding: identity` ensure karo.
2. **Idle Read Timeout (`proxy_read_timeout`):** Reasoning models aur slow multi-tool agent streams kabhi-kabhi 30-45s silent gap ke baad chunk emit karte hain. Nginx default `60s` kam pad sakta hai; `300s` + server-side SSE heartbeat comment (`: keepalive\n\n` every 15s) connections alive rakhta hai.
3. **Graceful disconnect cleanup:** Jab client browser tab band kare, async FastAPI generator `asyncio.CancelledError` / `await request.is_disconnected()` handle karke upstream NIM/OpenAI stream close kare taaki orphan billing na ho!

See also: [Nginx, Monitoring & Secrets](../../devops/nginx-monitoring-and-secrets.md) · [Streaming Chat UI in JS](../../ai-frontends/streaming-chat-ui-js.md).
