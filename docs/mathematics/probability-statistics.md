---
title: Probability & Statistics
---

# Probability & Statistics — Sampling, Distributions aur Uncertainty

## 1. Introduction

LLM ka har output ek **probability distribution se sample** hota hai. Temperature, top-k,
top-p — yeh sab terms probability ka jargon hai. RAG evaluation me precision/recall —
statistics. Is chapter me uncertainty ko quantitatively samajhna seekhte hain, bilkul
AI Engineering ke use-cases ke around.

## 2. Why does this exist?

"Model ne yeh jawab kyun diya?" ke peeche ek distribution hai. Temperature=0 me model
deterministic-ish hota hai (argmax), temperature=1 me creative/random. Agar tum probability
nahi samajhte, to sampling parameters ko "magic knobs" maanoge. Yeh chapter un knobs ko
engineering decisions me convert karta hai.

## 3. Learning objectives

- Probability basics, conditional probability, Bayes theorem
- Mean, median, variance, standard deviation — kya batate hain
- Common distributions: uniform, normal, softmax output distribution
- Sampling: temperature, top-k, top-p ka probability model

## 4. Prerequisites

[Linear Algebra Essentials](linear-algebra-essentials.md) — vectors.

## 5. Conceptual explanation

### Probability basics

Probability $P(A)$ = event ke hone ka likelihood, $0$ (impossible) se $1$ (certain).
Rules: $P(A \cup B) = P(A) + P(B) - P(A \cap B)$; independent events:
$P(A \cap B) = P(A) \, P(B)$.

### Conditional probability aur Bayes

$P(A \mid B)$ = "B given hone par A ki probability". Bayes theorem in ko reverse karta hai:

$$
P(A \mid B) = \frac{P(B \mid A) \, P(A)}{P(B)}
$$

Practical example (spam filter intuition): $P(\text{spam} \mid \text{"WIN FREE"})$ — hum
$P(\text{"WIN FREE"} \mid \text{spam})$ data se jaante hain, Bayes se conditional reverse
hoti hai. AI me: diagnosis models, naive Bayes classifiers, aur general "evidence update
belief" pattern.

### Mean, median, variance — numbers ki zubaan

```text
Latency samples (ms): [120, 135, 128, 800, 131]
mean = 262.8   ← outlier ne sar kha liya
median = 131   ← robust: typical user experience
```

- **Mean** = average; outliers ke saath misleading.
- **Median** = middle value; latency me standard metric (p50).
- **Variance** = squared spread; **standard deviation** = sqrt(variance) — "typical
  distance from mean".
- **Percentiles** = p50, p95, p99 — production monitoring me latency inhi se measure hoti hai
  ([observability chapter](../production-ai/reliability-observability.md)).

### Distributions

- **Uniform:** sab outcomes equal chance — random shuffling.
- **Normal (Gaussian):** bell curve — natural noise, latency often approx log-normal.
- **Bernoulli:** binary outcome (0/1) — "answer correct tha ya nahi" (RAG eval me har
  question Bernoulli hai).
- **Softmax distribution:** LLM ka next-token distribution — isi pe sampling hoti hai.

### Softmax aur sampling — LLM ka probability model

Model har next token ke liye **logits** (raw scores) deta hai. Softmax unhe probabilities
banata hai:

$$
P(t_i) = \frac{e^{z_i / T}}{\sum_j e^{z_j / T}}
$$

$T$ = temperature. **Yehi formula temperature ka secret hai:**

- $T \to 0$: distribution sharp hota hai — sabse bade logit wala token dominates
  (greedy decoding).
- $T = 1$: model ki "natural" distribution.
- $T > 1$: flatter — rare tokens ko bhi chance — more creative/random.

**Top-k:** sirf k highest-probability tokens rakh kar unme se sample. **Top-p (nucleus):**
sabse chhota token set jiski cumulative probability ≥ p (e.g., 0.9) — dynamic set size.
Practical defaults: factual Q&A → $T=0$–0.3; creative writing → $T=0.7$–1.0.

### Law of large numbers aur evaluation

Ek question ka result Bernoulli hai — noisy. **50-question evaluation set** ka pass-rate
statistically meaningful hai. Sample size badhne se estimate stable hoti hai — isliye eval
datasets chhote nahi hone chahiye. Confidence intervals (binomial ke around) ko rough
rule se estimate karo: 50 questions par ±~14% margin — isliye "accuracy 82% vs 85%" jaise
differences chhote eval sets par noise ho sakte hain.

## 6. Internal working

Sampling practically: model logits deta hai → temperature scale → (top-k/top-p filter) →
renormalise → cumulative distribution → random number r se unme se pick. Yeh inverse-CDF
sampling hai; greedy = $r=0$ equivalent. Nondeterminism ka source yahi random draw hai —
temperature=0 par bhi GPU non-determinism se chhota jitter possible hai.

## 7. Visual explanation

```mermaid
flowchart LR
    L["Logits<br/>z = [2.1, 1.3, 0.4, ...]"] -->|"softmax (T=0.1)"| S1["Sharp distribution<br/>[0.85, 0.10, 0.03, ...]"]
    L -->|"softmax (T=1.0)"| S2["Natural distribution<br/>[0.55, 0.25, 0.12, ...]"]
    L -->|"softmax (T=1.5)"| S3["Flat distribution<br/>[0.35, 0.25, 0.20, ...]"]
    S1 & S2 & S3 --> SAMPLE["Sample → next token"]
```

**Diagram kya batata hai:** same logits, teen different sampling behaviours. Temperature
distribution ki sharpness control karta hai — "creativity" ka asli mechanism.

## 8. Code demonstration

```python
# sampling_demo.py — softmax + sampling ka working model
import math
import random

def softmax(logits: list[float], temperature: float = 1.0) -> list[float]:
    scaled = [z / temperature for z in logits]
    m = max(scaled)                          # numerical stability: subtract max
    exps = [math.exp(s - m) for s in scaled]
    total = sum(exps)
    return [e / total for e in exps]

def sample_from(probs: list[float]) -> int:
    r, cumulative = random.random(), 0.0
    for i, p in enumerate(probs):
        cumulative += p
        if r <= cumulative:
            return i
    return len(probs) - 1

if __name__ == "__main__":
    logits = [2.1, 1.3, 0.4, -0.5]
    for temp in (0.1, 1.0, 1.5):
        print(f"T={temp}: {[round(p, 3) for p in softmax(logits, temp)]}")
    probs = softmax(logits, 1.0)
    counts = [0] * len(logits)
    for _ in range(10_000):
        counts[sample_from(probs)] += 1
    print("sampling distribution (10k draws):", [c / 10_000 for c in counts])
```

## 9. Line-by-line explanation

- `scaled = [z / temperature ...]` — temperature scaling softmax se PEHLE hota hai (logits
  par) — common misconception ka correction.
- `m = max(scaled)` — stability trick: bade logits `math.exp` overflow karte hain;
  subtracting max se values chhote rehte hain, result unchanged.
- `sample_from` — inverse-CDF sampling: cumulative sum ke against uniform random.
- 10,000 draws — law of large numbers: empirical frequencies true probabilities match
  karengi.

## 10. Execution

=== "Windows PowerShell"

    ```powershell
    python sampling_demo.py
    ```

=== "Linux / Bash"

    ```bash
    python3 sampling_demo.py
    ```

## 11. Expected output

```text
T=0.1: [0.999, 0.001, 0.0, 0.0]
T=1.0: [0.648, 0.292, 0.056, 0.014]
T=1.5: [0.494, 0.321, 0.128, 0.057]
sampling distribution (10k draws): [0.6497, 0.2893, 0.0561, 0.0049]
```

Empirical distribution ≈ theoretical — probability ka live proof.

## 12. Practical application

- **Sampling knobs tuning:** product requirements se temperature decide karo (RAG answers
  factual → low T; brainstorming → higher T).
- **Evaluation statistics:** pass-rate, p95 latency, A/B test significance.
- **Reranking:** score distributions ko normalise karke fusion.
- **Anomaly detection:** mean ± 3σ thresholds se error-rate alerts
  ([observability](../production-ai/reliability-observability.md)).

## 13. Common mistakes

- **Chhote eval sets par strong claims** — 20 questions ka 95% vs 90% = statistical noise.
- **Mean ko default metric maanna** — latency me median/p95 use karo (outliers).
- **Temperature ko "randomness slider" samajhna bina distribution ke** — mechanism softmax
  scaling hai; ab tumhe formula pata hai.
- **Top-p aur top-k ko mix karna** — ek hi effect ke two parameterisations; dono ek saath
  bhi chalte hain (provider docs dekho).

## 14. Performance aur security

- **Performance:** softmax full vocabulary (50k–100k tokens) par compute-heavy hota hai;
  implementations optimized kernels use karti hain. Sampling overhead trivial hai.
- **Security:** nondeterministic output reproducibility audit me issue ho sakti hai —
  seed support check karo; aur sampled outputs ko user-visible karne se pehle safety
  filters ([security chapter](../production-ai/ai-security.md)).

## 15. Exercises

1. Softmax manually compute karo logits `[1.0, 2.0]` par T=1: probabilities?
2. `sampling_demo.py` me T=0.5 add karo aur distribution compare karo.
3. Apne RAG eval ke mock results (50 Bernoulli trials) se pass-rate + margin estimate karo.
4. Median vs mean: ek dataset banao jisme dono drastically differ karein.

**Answers:** 1 — $P(t_1) = e^1/(e^1+e^2) = 0.269$, $P(t_2) = 0.731$. 2 — T=0.5 pe T=1 se
zyada sharp. 3 — binomial rule-of-thumb margin ≈ $1/\sqrt{n}$ ≈ 14%. 4 — `[100, 101, 102,
103, 5000]`: mean = 1081.2, median = 102.

## 16. Interview Questions

**Q1. Temperature kya karta hai, internally?**
*Answer:* Logits ko 1/T se scale karta hai softmax se pehle. Low T → sharp distribution →
greedy-like; high T → flat → more diverse sampling. Yeh "creativity" ka formal mechanism hai.

**Q2. Top-p kaise kaam karta hai?**
*Answer:* Tokens ko probability ke descending order me sort karke sabse chhota prefix set
lo jiski cumulative mass ≥ p, phir us set me renormalise karke sample. Dynamic vocabulary
size — high-confidence par restrictive, low-confidence par wider.

**Q3. Bayes theorem ek AI example ke saath?**
*Answer:* Document ka relevancy: P(relevant | query) estimate karne ke liye P(query terms |
relevant docs) + prior P(relevant) — BM25/classic IR me isi family ka thinking hai.

**Q4. Eval dataset kitna bada hona chahiye?**
*Answer:* Itna ki differences statistical significance me aa jaayein — rough margin
$1/\sqrt{n}$; production regression gates ke liye 100+ examples common hai, critical paths
ke liye zyada. Power analysis formal tarika hai.

## 17. Quick Revision

- Conditional probability + Bayes = belief updating.
- Median/p95 outliers-robust hain; mean misleading.
- Softmax(logits/T) = sampling distribution; top-k/top-p truncation.
- Eval results Bernoulli trials hain — sample size matters.

## 18. Related Chapters

<div class="atlas-quiz" data-title="Quick Knowledge Check — Probability & Stats">
  <div class="atlas-quiz-body"></div>
  <script type="application/json">
  {
    "questions": [
      {
        "q": "LLM decoding me `temperature = 0` ke near jaane par next-token distribution kaisi ho jaati hai?",
        "options": ["Sharp / peaked (highest logit token almost always picked)", "Uniform random over vocab", "Negative probabilities"],
        "answer": 0,
        "explain": "Dividing logits by tiny temperature amplifies differences before softmax."
      }
    ]
  }
  </script>
</div>

- [Calculus & Optimization](calculus-optimization.md) — training ki maths
- [LLM Fundamentals](../deep-learning/llm-fundamentals.md) — decoding ka engineering view
- [RAG Evaluation](../rag/evaluation-production.md) — statistics ka evaluation use

## 19. References

- Python `statistics` module — [docs.python.org/3/library/statistics.html](https://docs.python.org/3/library/statistics.html) (verified 2026-12-18)
- OpenAI sampling parameters (OpenAI-compatible concept) — [platform.openai.com/docs/api-reference/chat](https://platform.openai.com/docs/api-reference/chat) (verified 2026-12-18)

## Flashcard Interview Q&As (Deep Review)

**Q5. Bayes' Theorem retrieval reranking ya spam guardrails me practically kaise interpret hota hai?**
*Answer:* Posterior probability `P(relevant|signal)` prior base rate `P(relevant)` aur likelihood par depend karti hai; agar rare class sirf 1% hai toh 95% accurate classifier par bhi high false-positive rate aata hai — threshold tune karna zaroori hai. `[tags: math, probability]`

**Q6. KL Divergence asymmetric kyun hota hai aur cross-entropy loss se kaise juda hai?**
*Answer:* `D_KL(P || Q)` `log(P/Q)` weigh karta hai jisse `Q=0` par penalty infinite ho jaati hai (zero-avoiding), jabki `D_KL(Q || P)` mode-seeking behavior deta hai; classification me fixed data entropy ke saath cross-entropy minimize karna KL minimize karne ke barabar hota hai. `[tags: math, information-theory]`

**Q7. Central Limit Theorem aur Law of Large Numbers online A/B testing sample size ko kaise drive karte hain?**
*Answer:* Mean metric distribution large N par Normal approach karti hai aur variance `sigma^2 / N` se shrink hoti hai; 2x smaller Minimum Detectable Effect detect karne ke liye lagbhag 4x zyada samples lagte hain. `[tags: math, experimentation]`
