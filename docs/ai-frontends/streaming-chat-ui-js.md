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

## Flashcard Interview Q&As (Deep Review)

**Q2. Native `EventSource` API POST-based AI streaming APIs (`/v1/chat/stream`) ke liye kyun kaam nahi karta?**
*Answer:* Browser `EventSource` sirf `HTTP GET` requests support karta hai aur custom `Authorization` headers bhejne me limited hai — LLM chat endpoints JSON message history `POST` par bhejte hain isliye `fetch()` + `ReadableStream` (`getReader()`) standard hai. `[tags: frontend, streaming]`

**Q3. `fetch` streaming me ek TCP chunk me aadhi SSE line (`data: {"del`) ya 3 events ek saath aane ka classic bug kaise fix karte hain?**
*Answer:* `TextDecoder('utf-8', { stream: true })` ke saath persistent line buffer string maintain karo, sirf complete `\n\n` ya `\n` delimited records parse karo aur bacha hua partial tail next chunk ke liye carry karo. `[tags: frontend, sse]`

**Q4. `AbortController` stop-generation button frontend aur backend GPU cost dono kaise bachata hai?**
*Answer:* `controller.abort()` call karte hi browser underlying HTTP connection close karta hai jisse FastAPI `request.is_disconnected()` detect karke upstream NIM/vLLM inference stream turant cancel kar deta hai aur idle token generation band hoti hai. `[tags: frontend, optimization]`

**Q5. Untrusted LLM Markdown output browser me `innerHTML` se directly render karne par kya XSS security hole khulta hai?**
*Answer:* Prompt injection ke through model `<img src=x onerror=alert(...)>` ya malicious `javascript:` links emit kar sakta hai — safe Markdown renderer + DOMPurify sanitizer aur strict URL protocol allowlist (`http`/`https`) mandatory hai. `[tags: frontend, security]`

**Q6. Streaming ke dauran har single token par poora Markdown DOM + syntax highlighting re-parse karne se UI lag kyun hota hai?**
*Answer:* Fast streams (80+ tokens/sec) par naive full re-render main thread freeze karta hai; `requestAnimationFrame` batching ya completed-block splitting lagane se CPU spikes khatam hokar 60fps smooth scrolling aur instant click responsiveness milti hai. `[tags: frontend, performance]`

**Q7. Citation chips (`[doc1:c2]`) interactive kaise banate hain taaki user answer verify kar sake?**
*Answer:* SSE stream end metadata event ya inline markers ko clickable `<button data-cite='...'>` pills me transform karke side drawer me exact retrieved passage snippet aur score highlight karo. `[tags: frontend, rag]`

**Q8. Scroll-to-bottom UX bug: user upar purana answer padh raha ho toh naye tokens par page force-jump kyun nahi hona chahiye?**
*Answer:* Check karo `scrollHeight - scrollTop - clientHeight < threshold` (sticky bottom); sirf jab user bottom ke paas ho tab auto-scroll karo, warna floating 'Jump to latest' button dikhao. `[tags: frontend, ux]`

**Q9. Optimistic UI state aur network timeout / mid-stream `event: error` banner graceful recovery kaise dikhate hain?**
*Answer:* User message turant render karo with abortable skeleton, aur mid-stream error par ab tak receive hue tokens ko retain karke inline retry button + error banner dikhao instead of wiping chat bubble. `[tags: frontend, ux]`
