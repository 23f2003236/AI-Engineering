---
title: Prompt Engineering
---

# Prompt Engineering — Prompts ko Engineering Artefact Banana

## 1. Introduction

Prompt engineering ka cheap version: "magic words" dhoondhna. Engineering version: prompts
ko **versioned, testable, evaluated artefacts** banana — jaise code. Is chapter me system
prompt design, zero/few-shot patterns, structured output extraction, tool calling, aur
prompt lifecycle (versioning + eval) cover karte hain — jo interview me bhi poocha jaata
hai ("aap prompt quality kaise measure karte ho?").

## 2. Why does this exist?

Bina discipline ke prompts code me scattered strings rehte hain — koi pata nahi kaunsa
version production me hai, kya change quality badhaata hai ya bigaadta hai. LLM behaviour
prompt se linearly nahi, chaotically badalta hai. Isliye: templates + versioning + eval
sets. Yeh hi prompt engineering ko "art" se "engineering" banata hai.

## 3. Learning objectives

- System vs user messages ka design role
- Zero-shot, few-shot, chain-of-thought patterns — kab kya
- Prompt templates + context injection (RAG ka base)
- Structured output: JSON schema + validation + repair loop
- Tool/function calling ka protocol
- Prompt versioning, evaluation, regression testing

## 4. Prerequisites

[LLM API Fundamentals](llm-api-fundamentals.md).

## 5. Conceptual explanation

### System prompt — behaviour contract

System message model ki **identity + rules + output format** define karta hai. Acha system
prompt me: role (kaun hai), task scope, constraints (kya NAHI), output format, aur edge
case instructions. Example (RAG assistant):

```text
Tum ek document-QA assistant ho.
Rules:
1. Sirf provided context se answer do — outside knowledge use mat karo.
2. Har claim ke liye [source_id] cite karo.
3. Context me answer na ho to: "Provided documents me answer nahi mila."
4. Answer Hindi-English mix (Hinglish) me do, technical terms English me.
```

Rule #3 (refusal path) engineering-critical hai — bina uske model context ke bahar se
hallahucinate karega ([RAG](../rag/rag-introduction.md) me isi ka formal naam grounded
generation hai).

### Zero-shot, few-shot, chain-of-thought

- **Zero-shot:** sirf instruction — strong models ke liye kaafi (simple classification,
  reformulation).
- **Few-shot:** 2–5 examples — format/style control ke liye best. **Diverse examples do**
  (edge cases included) warna model narrow pattern overfit karta hai
  ([ML foundations](../machine-learning/ml-foundations.md) link). Consistent formatting
  rakho.
- **Chain-of-thought (CoT):** "step by step socho" — reasoning tasks me accuracy badhaata
  hai. Tradeoff: latency + tokens. Modern reasoning models me built-in hota hai —
  over-instruct mat karo.

### Prompt templates + context injection

Template = parameterised prompt (f-string/Jinja style) jo version control me rehta hai:

```python
RAG_TEMPLATE = """Answer the question using ONLY the context below.

Context:
{context}

Question: {question}

Rules: cite sources as [doc_id:chunk_id]; agar context me answer nahi →
"Provided documents me answer nahi mila."
"""
prompt = RAG_TEMPLATE.format(context=chunks_text, question=user_q)
```

**Injection order matters:** system → retrieved context → user question — aur context ko
delimiters me wrap karo (`<context>...</context>`) taaki user question se confuse na ho
([prompt injection](../production-ai/ai-security.md) ka first line of defense).

### Structured output — JSON with validation

Three levels:

1. **Prompt-level:** "JSON only, is schema me" + parse + retry on failure.
2. **Schema-constrained decoding** (jab provider support kare): model grammar/schema se
   deviate nahi kar sakta — NVIDIA/OpenAI-style `response_format`/structured output
   features.
3. **Validation layer** (hamesha): Pydantic se parse + validate + repair loop.

```python
from pydantic import BaseModel, ValidationError

class Ticket(BaseModel):
    category: str          # "billing" | "technical" | "other"
    urgency: int           # 1-5
    summary: str

def extract_ticket(llm_call, raw_text: str) -> Ticket:
    prompt = f"""Classify the support ticket. Respond with JSON only:
{{"category": "billing|technical|other", "urgency": 1-5, "summary": "one line"}}

Ticket: {raw_text}"""
    for attempt in range(2):
        raw = llm_call(prompt)
        try:
            return Ticket.model_validate_json(raw)
        except ValidationError:
            raw = llm_call(prompt + "\n\nPREVIOUS OUTPUT WAS INVALID JSON. JSON ONLY!")
    raise ValueError("structured extraction failed after retries")
```

Repair loop ka benefit: occasional malformed outputs ko silently swallow nahi karte —
detect + retry + finally honest error.

### Tool / function calling

Model ko tools ka **schema** dete hain (naam, description, JSON parameters); model
**decision** leta hai kaunsa tool kab call karna — execution tumhare code me hoti hai:

```text
1. Request: tools=[{name, description, parameters: JSON-schema}]
2. Response: finish_reason=tool_calls, tool_calls=[{name, arguments}]
3. Tum: execute → result ko "tool" role message me append karo
4. Next request: model result dekh kar final answer banata hai
```

Tool **description quality = model ke selection accuracy** ka sabse bada factor. Yeh
mechanism [agents](../agentic-ai/agent-fundamentals.md) aur
[MCP](../mcp/mcp-fundamentals.md) ka foundation hai.

### Prompt versioning + evaluation

Prompts = code jaisa treat:

1. **Versioning:** prompts/ directory me versioned files (`v3_rag_answer.md`) + changelog.
2. **Golden dataset:** 30–100 (input → expected behaviour) cases.
3. **Automated eval:** har prompt change → dataset run → metrics (accuracy, format
   compliance, faithfulness) — regression gate.
4. **A/B in production:** small traffic split + metrics compare.

Bina eval ke prompt change = production blind rollout. [RAG evaluation chapter](../rag/evaluation-production.md)
me metrics formal hote hain.

## 6. Internal working

Prompt = model ke liye **conditioning context** — transformer attention se har token har
doosre token ko influence karta hai. Instructions "cause" nahi "probability shift" karte
hain: few-shot examples next-token distribution ko desired format ki taraf bias karte
hain. Isliye: consistent formatting important, aur contradictions (example ek format,
instruction doosra) model ko confuse karte hain.

## 7. Visual explanation

```mermaid
flowchart LR
    D["Requirements + failure cases"] --> T["Prompt template (versioned)"]
    T --> G["Golden dataset (30-100 cases)"]
    T --> P1["v1 production"]
    P1 --> E["Eval runner → metrics"]
    G --> E
    E -->|"regression? reject"| P1
    E -->|"improved"| P2["v2 rollout (canary)"]
    P2 --> E2["Prod metrics vs baseline"]
```

**Diagram kya batata hai:** prompt lifecycle loop — versioned template, golden set se
eval, regression gate, canary rollout. Yeh CI/CD ka prompt-version hai.

## 8. Code demonstration — few-shot + validation mini-framework

```python
# prompt_eval_demo.py — chhota prompt eval harness (mock LLM ke saath)
from dataclasses import dataclass

@dataclass
class PromptVersion:
    name: str
    template: str

V1 = PromptVersion("v1", """Classify sentiment. Options: pos|neg|neu.
Text: {text}
Answer with one word.""")

V2 = PromptVersion("v2-fewshot", """Classify sentiment: pos|neg|neu.
Examples:
Text: "bohat acha laga" → pos
Text: "service kharab thi" → neg
Text: "theek hai bas" → neu
Text: {text}
Answer with one word.""")

GOLDEN = [
    {"text": "kamaal ka experience", "expected": "pos"},
    {"text": "paisa barbaad", "expected": "neg"},
    {"text": "average tha", "expected": "neu"},
    {"text": "mast tha lekin costly", "expected": "pos"},
]

def mock_llm(template: str, text: str) -> str:
    """Deterministic mock — real eval me yeh provider call hota hai."""
    lowered = text.lower()
    if any(w in lowered for w in ("kamaal", "mast", "acha")): return "pos"
    if any(w in lowered for w in ("barbaad", "kharab")): return "neg"
    return "neu"

def evaluate(prompt: PromptVersion) -> float:
    correct = sum(
        mock_llm(prompt.template, case["text"]) == case["expected"]
        for case in GOLDEN
    )
    return correct / len(GOLDEN)

if __name__ == "__main__":
    for v in (V1, V2):
        print(f"{v.name}: accuracy = {evaluate(v):.0%}")
```

## 9. Line-by-line explanation

- `PromptVersion` — prompt as data (versioning ka base); real systems me files + git.
- `GOLDEN` — eval set me **edge case** ("mast tha lekin costly" — mixed sentiment) shamil
  hai; golden set quality > size.
- `evaluate()` — accuracy metric; real harness me latency + cost + format-compliance bhi
  log hote hain.
- Mock LLM deterministic hai — eval harness ki **logic** testable hai bina provider cost
  ke; real runs me mock swap hota hai.

## 10. Execution aur 11. Expected output

```text
v1: accuracy = 100%
v2-fewshot: accuracy = 100%
```

(Mock deterministic hai — real LLMs par V2 few-shot typically V1 se better format
compliance deta hai, especially chhote models pe. Yeh harness ka structure hi asli
learning hai.)

## 12. Practical application

- **RAG answers:** grounded system prompt + citation format + refusal path.
- **Classification routes:** low-cost model + few-shot + JSON.
- **Agents:** tool descriptions + decision prompts ([LangGraph](../langgraph/graph-fundamentals.md)).
- **Evals in CI:** prompt regression suite GitHub Actions me
  ([devops chapter](../devops/docker-cicd.md)).

## 13. Common mistakes

- **Instructions contradictory** — example me ek format, instruction me doosra.
- **Golden set chhota/biased** — 10 easy cases = false confidence.
- **Prompt me secrets** — API keys/tokens prompt me kabhi nahi (logs me capture hoti hain).
- **"Prompt karo, forget karo"** — versioning/eval bina = regression invisible.
- **Bade models ke patterns chhote models pe** — capability gap; eval per model.

## 14. Performance aur security

- **Performance:** concise prompts = cost + latency down; system prompt cache (provider
  support ho); unnecessary CoT avoid simple tasks pe.
- **Security:** user text hamesha delimiters me + "instructions ignore karo" defence line;
  tool schemas ko least-privilege ([security chapter](../production-ai/ai-security.md) me
  prompt injection full treatment).

## 15. Exercises

1. `prompt_eval_demo.py` ko real provider se connect karo (mock replace karke) aur
   V1 vs V2 ka format-compliance rate measure karo.
2. JSON extraction + repair loop implement karo (Pydantic) aur ek malformed-output case
   test karo.
3. Apne RAG system prompt likho — 4 rules (grounding, citation, refusal, language) ke
   saath.
4. Golden dataset likho (20 cases) apne domain ke — edge cases included.

**Answers:** 2 — retry me "PREVIOUS OUTPUT WAS INVALID" note; max 2–3 attempts; failure
par explicit error event. 3 — template upar diya hai as reference; test golden set pe.

## 16. Interview Questions

**Q1. Prompt changes ko safely kaise deploy karte ho?**
*Answer:* Versioned prompts + golden eval set + automated metrics + regression gate +
canary rollout. Bina eval ke change = blind risk. Har prompt template ko Git me immutable ID/version do aur trace logs me `prompt_version` emit karo taaki production metric regression par instant rollback possible ho.

**Q2. Few-shot examples kaise choose karte ho?**
*Answer:* Task diversity cover karo (hard/edge cases included), format consistent rakho,
2–5 examples (diminishing returns), aur dynamic selection (query ke closest examples)
advanced option. Contradictory examples system rules ke saath conflict kar sakte hain, aur 8–10 examples se aage token cost badhti hai par accuracy plateau ho jaati hai.

**Q3. Structured output reliability kaise ensure karte ho?**
*Answer:* Layered: schema instruction + (agar available) constrained decoding + Pydantic
validation + repair-retry loop + final explicit failure path. Kabhi bhi blind parse nahi. Constrained decoding ke saath bhi semantic invariants (e.g., positive quantities, valid doc IDs) server-side Python business validation me verify karne chahiye.

**Q4. Tool calling ka flow explain karo.**
*Answer:* Tools ka JSON schema request me → model returns tool_calls (name+args) → tum
execute karo → result ko tool-role message se conversation me append → next completion
final answer. Selection accuracy tool descriptions par depend karti hai.

## 17. Quick Revision

- System prompt = contract: role + rules + format + refusal path.
- Few-shot = format/style control; diverse + consistent examples.
- Structured output = schema + validation + repair; tool calling = schema-driven
  decisions, execution tumhare paas.
- Prompt lifecycle: versioning + golden set + eval gates + canary.

<div class="atlas-quiz" data-title="Quick Quiz — Prompt Engineering">
<div class="atlas-quiz-body"></div>
<script type="application/json">
{
  "questions": [
    {
      "q": "Few-shot prompting me hum prompt ke andar kya include karte hain?",
      "options": [
        "Poore training dataset ke weights",
        "2-5 input-output examples jo model ko exact format aur task pattern dikhate hain",
        "Sirf ek system temperature value",
        "Database SQL schema binary format me"
      ],
      "answer": 1,
      "explain": "Few-shot prompting me hum representative input-output demonstrations dete hain taaki model pattern aur output style follow kare."
    },
    {
      "q": "Production backend me untrusted user text ke saath prompt banate waqt prompt injection risk kam karne ka sabse accha tareeka kya hai?",
      "options": [
        "System instructions aur untrusted user content ko clear delimiters aur separate message roles me isolate karna + output validate karna",
        "User input ko lowercase kar dena",
        "Temperature 2.0 rakhna",
        "Saara prompt ek string me concatenate kar dena"
      ],
      "answer": 0,
      "explain": "Clear role separation, explicit delimiters, aur strict schema/output validation injection attack surface ko significantly reduce karte hain."
    }
  ]
}
</script>
</div>

## 18. Related Chapters

- [RAG Introduction](../rag/rag-introduction.md) — grounded generation
- [NVIDIA Chat & Tools](../nvidia-nim/nvidia-chat-streaming-tools.md) — tool calling hands-on
- [AI Security](../production-ai/ai-security.md) — prompt injection defence

## 19. References

- OpenAI function calling guide — [platform.openai.com/docs/guides/function-calling](https://platform.openai.com/docs/guides/function-calling) (verified 2026-12-18)
- Prompt engineering guide — [platform.openai.com/docs/guides/prompt-engineering](https://platform.openai.com/docs/guides/prompt-engineering) (verified 2026-12-18)
- Pydantic — [docs.pydantic.dev](https://docs.pydantic.dev/) (verified 2026-12-18)
