---
title: Streaming Chat UI in Vanilla JavaScript (SSE)
description: Consuming FastAPI POST SSE streams using browser fetch + ReadableStream + TextDecoder with AbortController cancel support.
tags: [ai-frontends, streaming, fastapi]
status: evergreen
difficulty: intermediate
---

# ⚡ Streaming Chat UI (`fetch` + `ReadableStream` SSE Parser)

## 1. Problem Pehle
Browser ka built-in `EventSource` sirf `GET` requests support karta hai aur custom `Authorization` / `X-API-Key` headers nahi bhej sakta! Isliye real AI chat apps `fetch(..., { method: "POST" })` + `response.body.getReader()` use karti hain — aur user "Stop Generating" dabaye to `AbortController` se connection cancel karti hain.

```mermaid
sequenceDiagram
    UI->>API: POST /v1/chat/stream (fetch + AbortSignal)
    API-->>UI: text/event-stream chunks ("data: {...}\n\n")
    UI->>UI: TextDecoder + line buffer -> append tokens to DOM
    User->>UI: Click "Stop" -> controller.abort()
```

## 2. Production Vanilla JS Pattern

```javascript
async function streamChat(url, payload, onToken, signal) {
  const res = await fetch(url, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
    signal
  });
  if (!res.ok || !res.body) throw new Error("Stream failed: " + res.status);

  const reader = res.body.getReader();
  const decoder = new TextDecoder("utf-8");
  let buffer = "";

  while (true) {
    const { value, done } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });
    const lines = buffer.split("\n");
    buffer = lines.pop() || ""; // keep partial frame until newline arrives!
    for (const line of lines) {
      if (!line.startsWith("data: ")) continue;
      const chunk = line.slice(6).trim();
      if (chunk === "[DONE]") return;
      onToken(chunk);
    }
  }
}
```

## 3. Common Bug: Splitting TCP Chunks Mid-Line
Ek TCP packet ek `data: {...}` JSON line ko aadha beech me kaat sakta hai! Hamesha `buffer.split("\n")` ke baad `buffer = lines.pop()` rakho taaki incomplete trailing line agle chunk ke saath merge ho!

## 4. Interview Q&A

**Q1. ChatGPT-style POST streaming UI me `EventSource` ke bajaye `fetch` + `ReadableStream` kyun use karte hain?**
*Answer:* `EventSource` sirf `GET` support karta hai (long prompts URL me nahi bhej sakte) aur custom auth headers (`Authorization: Bearer ...`) nahi allow karta; `fetch` POST + headers + `AbortController` deta hai.

## 5. Interactive Quiz

<div class="atlas-quiz" data-title="Streaming UI Check">
  <div class="atlas-quiz-body"></div>
  <script type="application/json">
  {
    "questions": [
      {
        "q": "Browser `ReadableStream` SSE parser me trailing incomplete line ko buffer me kyun hold karte hain?",
        "options": ["Network chunks JSON/data lines ko beech me split kar sakte hain", "Browser UTF-8 support nahi karta", "FastAPI duplicate lines bhejta hai"],
        "answer": 0,
        "explain": "TCP/HTTP chunk boundaries arbitrary bytes par hoti hain — line boundaries par buffer karna zaroori hai."
      }
    ]
  }
  </script>
</div>

**Related:** [AI APIs with FastAPI](../fastapi/ai-apis-fastapi.md) · [Project 02 Gateway](../projects/02-nvidia-gateway.md)
