---
title: Computer-Use & Browser Agents
description: How DOM/accessibility-tree vs vision-based browser agents work, action spaces, safety boundaries, and anti-abuse rules.
tags: [agents, multimodal, security]
status: evergreen
difficulty: intermediate
---

# 🌐 Computer-Use & Browser Agents

## 1. Problem Pehle
Har SaaS website ka clean REST API ya MCP server nahi hota. Browser aur OS agents web pages aur GUIs par **observe → decide → act** (click, type, scroll) chalate hain.

## 2. Two Grounding Approaches
- **DOM / Accessibility Tree Agents (e.g. Playwright):** Structured element tree (`role=button`, `name="Submit"`) dete hain — fast, low-token, deterministic selectors!
- **Vision / Screenshot Agents:** Screen screenshot VLM ko bhej kar `(x, y)` coordinates par click karte hain — canvas/desktop apps me helpful par higher latency aur token cost.
- **Hard Safety & Policy Boundaries:**
  - Payment / checkout / destructive account changes par **mandatory human handoff**.
  - Origin allowlists (SSRF & phishing protection).
  - Never automate CAPTCHA/anti-bot bypass or spam/fake engagement!

```mermaid
flowchart LR
    Page["Live Webpage"] --> Obs["Observe: DOM Snapshot + Screenshot"]
    Obs --> LLM["Planner LLM"]
    LLM --> Gate{"Origin Allowed & Safe Action?"}
    Gate -->|"Payment / Auth / Unsafe"| Human["Pause & Ask User"]
    Gate -->|"Safe"| Act["Playwright Click / Fill -> Verify"]
```

## 3. Hands-on Code (Origin & Action Safety Filter)

```python
ALLOWED_ORIGINS = {"https://docs.python.org", "https://23f2003236.github.io"}
SENSITIVE_ACTIONS = {"submit_payment", "delete_account", "transfer_funds"}

def check_browser_action(origin: str, action: str) -> str:
    if not any(origin.startswith(a) for a in ALLOWED_ORIGINS):
        return "BLOCKED_ORIGIN"
    if action in SENSITIVE_ACTIONS:
        return "REQUIRE_HUMAN_APPROVAL"
    return "ALLOW"

if __name__ == "__main__":
    print(check_browser_action("https://docs.python.org/3/", "click_search"))
    print(check_browser_action("https://docs.python.org/3/", "submit_payment"))
```

## 4. Interview Q&A

**Q1. Browser agents me DOM/Accessibility tree screenshot-only vision agents se kab better hote hain?**
*Answer:* Jab page standard HTML/ARIA elements use karta ho — DOM snapshots 10× kam tokens lete hain aur exact element refs click bugs kam karte hain. Trade-off yeh hai ki canvas-heavy UIs ya unlabelled icons par accessibility tree blind padta hai, tab vision screenshot coordinates fallback lagana padta hai.

## 5. Interactive Quiz

<div class="atlas-quiz" data-title="Browser Agents Check">
  <div class="atlas-quiz-body"></div>
  <script type="application/json">
  {
    "questions": [
      {
        "q": "Autonomous browser agent jab checkout/payment page par pahunche to safe production behaviour kya hai?",
        "options": ["Pause karke user ko khud payment complete karne dena", "Hardcoded card details auto-submit karna", "Auth prompts bypass karna"],
        "answer": 0,
        "explain": "Financial aur irreversible actions par strict human-in-the-loop boundary mandatory hai."
      }
    ]
  }
  </script>
</div>

**Related:** [Human-in-the-Loop](../langgraph/human-in-the-loop.md) · [AI Security](../production-ai/ai-security.md)
