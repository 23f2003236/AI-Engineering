---
title: Gradio, Streamlit & Hugging Face Spaces
description: Building fast Python AI demos with Gradio/Streamlit and deploying live portfolio links on Hugging Face Spaces securely.
tags: [ai-frontends, projects]
status: evergreen
difficulty: beginner
---

# 🎨 Gradio, Streamlit & Hugging Face Spaces Deployment

## 1. Problem Pehle
Recruiters aur hiring managers README ke raw Python files padhne se pehle ek **live demo link** click karna pasand karte hain! Gradio aur Streamlit pure Python me minutes ke andar interactive Chat + Upload UI bana dete hain.

## 2. Gradio vs Streamlit

| Tool | Strength | Streaming Chat | HF Spaces Support |
|---|---|---|---|
| **Gradio** | Built-in `gr.ChatInterface`, REST/MCP API auto-exposed, fastest ML demo | Native generator `yield` | First-class (`sdk: gradio`) |
| **Streamlit** | Multi-page data dashboards, tables, charts | `st.write_stream()` | First-class (`sdk: docker` / `streamlit`) |

## 3. Hands-on Code (Minimal Streaming Gradio Chat Wrapper)

```python
# pip install gradio
# import gradio as gr
def echo_stream_bot(message: str, history: list) -> str:
    # Real app: call Project 02/03/08 service or httpx NVIDIA NIM stream
    return f"[Atlas Demo] Received: {message}"

# gr.ChatInterface(fn=echo_stream_bot, title="AI Engineering Atlas Demo").launch()
print(echo_stream_bot("Explain RAG", []))
```

## 4. HF Spaces Security Checklist
- Space Settings → **Repository Secrets** me `NVIDIA_API_KEY` set karo — kabhi `app.py` me hardcode mat karo!
- Public demo par **rate limits + `max_tokens` cap** rakho taaki bot traffic tumhari free API quota khatam na kare!

## 5. Interactive Quiz

<div class="atlas-quiz" data-title="AI Demos Check">
  <div class="atlas-quiz-body"></div>
  <script type="application/json">
  {
    "questions": [
      {
        "q": "Public Hugging Face Space deploy karte waqt `NVIDIA_API_KEY` kahan store karni chahiye?",
        "options": ["Space Settings -> Secrets me (env var ke roop me)", "app.py file me top par", "README.md me"],
        "answer": 0,
        "explain": "Public Spaces source code visible hota hai — secrets hamesha platform Secrets store me rakho."
      }
    ]
  }
  </script>
</div>

**Related:** [Project 03 RAG](../projects/03-document-rag.md) · [Project 08 Capstone](../projects/08-ai-capstone.md) · [Streaming Chat UI](streaming-chat-ui-js.md)
