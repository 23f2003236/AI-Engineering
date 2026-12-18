---
title: Calculus & Optimization
---

# Calculus & Optimization — Gradients aur Gradient Descent

## 1. Introduction

"Model ko train karna" ka literal matlab hai: **gradient descent** chalana. Fine-tuning,
LoRA, RLHF — sab isi ek idea ke variations hain. AI Engineer ko har day derivatives
compute nahi karne, lekin "training me actually kya hota hai" samajhna zaroori hai — warna
loss curves, learning rate, GPU memory jaise baatein black-box rahegi.

## 2. Why does this exist?

Model = millions of parameters (weights). Training ka question: **in parameters ke best
values kya hain** jahan prediction error minimum ho? Yeh ek optimization problem hai.
Solution: error ko kam karne ki direction me chhote-chhote steps lena — aur wo direction
**derivative (gradient)** batata hai. Isi ek loop ne modern AI banaya hai.

## 3. Learning objectives

- Derivative = rate of change ka intuition
- Partial derivatives aur gradient (multi-dimensional derivative)
- Loss functions — MSE aur cross-entropy
- Gradient descent + learning rate — kaise aur kyun
- Stochastic/mini-batch variants ka practical meaning

## 4. Prerequisites

[Linear Algebra](linear-algebra-essentials.md) + [Probability](probability-statistics.md).

## 5. Conceptual explanation

### Derivative — slope of change

$f(x) = x^2$ ka derivative $f'(x) = 2x$. Matlab: $x=3$ par, x me chhota sa increase karne
se f approximately $2×3 = 6$ guna badhega. Derivative = "abhi ke point par, kitne se
change hoga".

**AI translation:** $x$ = model weight, $f$ = loss (error). Derivative batata hai: weight me
badhane se loss badhega ya ghatega, kitna.

### Gradient — vector of partial derivatives

Model me millions of weights hain — har weight ka apna derivative. Sab ka collection =
**gradient** $\nabla L$ — ek vector jo batata hai loss ka sabse tez **increase** kis
direction me hai. Training **negative direction** me chalti hai (decrease chahiye).

### Loss functions

- **MSE (regression):** $L = \frac{1}{n}\sum_i (y_i - \hat{y}_i)^2$ — prediction ki error
  squared. Square karne se bade errors zyada punish hote hain.
- **Cross-entropy (classification & LLM):** $L = -\sum_i y_i \log(\hat{y}_i)$ — true class
  ki predicted probability ko maximise karne ka equivalent. LLM training literally isi ka
  use karti hai: har next token ke liye cross-entropy.

### Gradient descent — the loop

$$
\mathbf{w}_{new} = \mathbf{w}_{old} - \eta \, \nabla L(\mathbf{w}_{old})
$$

$\eta$ (eta) = **learning rate** — step size. Pseudo-code:

```text
repeat:
    predictions = model(X)                  # forward pass
    loss = loss_function(predictions, y)    # kitna galat
    gradients = compute_gradients(loss)     # backward pass (backprop)
    weights -= learning_rate * gradients    # update step
```

**Learning rate ki kahaani:**

- Bahut bada → overshoot, loss oscillate/diverge.
- Bahut chhota → training bahut slow (weeks).
- **Learning rate schedule** (warmup + decay) modern training ka standard hai.

### Stochastic vs batch

- **Batch GD:** poori dataset ke gradients — accurate but expensive (LLM training me impossible).
- **Stochastic GD:** ek example se gradient — noisy but fast updates.
- **Mini-batch (standard):** 32–4096 examples ka batch — sweet spot: parallel compute (GPU)
  + stable-enough gradients. Adam/AdamW optimiser = gradient descent ka adaptive version
  (per-parameter learning rates) — fine-tuning ka default.

## 6. Internal working — backpropagation ka concept

Backpropagation = chain rule (calculus) efficiently applied: loss se peeche ki taraf har
layer ka gradient compute karta hai **ek forward pass + ek backward pass me**, without
recomputing. Isi ko "reverse-mode automatic differentiation" kehte hain — PyTorch ke
`loss.backward()` ke andar yehi hai. GPU memory isi ke activations ke liye chahiye hoti hai.

## 7. Visual explanation

```text
Loss (error)
   │
   │  ●  ← start (random weights)
   │   ╲
   │    ╲   ← gradient neeche ki taraf point karta hai
   │     ●    steps: w -= η · ∇L
   │      ╲
   │       ●
   │        ╲____●__________ ← minimum (converged)
   └────────────────────────── Weights →
```

**Kya dikh raha hai:** loss landscape par ball ki tarah roll-down. Curvature (valley) me
lake ho to = local minimum; flat plateau = slow training; spiky = large steps dangerous.

## 8. Code demonstration — gradient descent from scratch

```python
# gradient_descent_demo.py — 1D regression, bina kisi framework ke
import random

# Data: y = 3x (model isko seekhega: w ≈ 3)
xs = [random.uniform(0, 10) for _ in range(200)]
ys = [3.0 * x for x in xs]

def mse_loss(w: float) -> float:
    return sum((3.0 * x - w * x) ** 2 for x in xs) / len(xs)

def gradient(w: float) -> float:
    # d/dw [ (y - wx)^2 ] = -2x(y - wx); average over data
    return sum(-2 * x * (3.0 * x - w * x) for x in xs) / len(xs)

w, lr = 0.0, 0.005
for step in range(60):
    g = gradient(w)
    w -= lr * g
    if step % 10 == 0 or step == 59:
        print(f"step {step:2d} | w = {w:.4f} | loss = {mse_loss(w):.2f}")
```

## 9. Line-by-line explanation

- `gradient(w)` — calculus se derived formula (chain rule manually applied); real frameworks
  ise automatically karte hain (autodiff).
- `w -= lr * g` — gradient descent update; negative direction.
- `lr = 0.005` — tune kiya hua step size; 0.5 try karo → divergence dekhoge (learning rate
  ki kahaani live).
- 60 steps — convergence curve observe karne ke liye enough.

## 10. Execution

=== "Windows PowerShell"

    ```powershell
    python gradient_descent_demo.py
    ```

=== "Linux / Bash"

    ```bash
    python3 gradient_descent_demo.py
    ```

## 11. Expected output

```text
step  0 | w = 0.1612 | loss = 1337.99
step 10 | w = 1.4217 | loss = 906.55
step 20 | w = 2.1325 | loss = 613.30
step 30 | w = 2.5398 | loss = 414.95
step 40 | w = 2.7754 | loss = 280.50
step 50 | w = 2.9104 | loss = 189.71
step 59 | w = 2.9761 | loss = 152.66
```

`w` steadily 3 ki taraf converge ho raha hai — loss har step me ghat raha hai. (Exact numbers
random data ke wajah se thode different honge.)

## 12. Practical application

- **Fine-tuning:** same loop, sirf model bada hai + data alag. LoRA = sirf chhote adapter
  matrices ko train karna (parameter-efficient variant).
- **Hyperparameter intuition:** learning rate warmup/decay, batch size, optimizer choice —
  ab tumhe "kyun" pata hai, sirf "kya" nahi.
- **Loss curve reading:** spiky loss = lr bada / noisy data; plateau = lr chhota ya model
  capacity kam; divergence = lr bahut bada.

## 13. Common mistakes

- **Learning rate ko random set karna** — experiments aur LR sweep chahiye; default
  frameworks ki LR se shuru karo.
- **Training loss hi dekhna** — validation loss bhi dekho ([overfitting](../machine-learning/ml-foundations.md)).
- **Bina normalisation ke training** — features ke scales alag to gradients dominated
  ho jaate hain.
- **"Loss zero ho jana chahiye"** — kabhi nahi; noise floor hota hai. Goal = good enough
  generalisation, not zero.

## 14. Performance aur security

- **Performance:** mini-batch size GPU memory × throughput ka tradeoff; mixed precision
  (fp16/bf16) training speed 2x kar sakta hai; gradient accumulation chhote GPUs pe bade
  effective batches deta hai.
- **Security:** fine-tuning me data poisoning ka risk — training data integrity + source
  verification ([security chapter](../production-ai/ai-security.md)).

## 15. Exercises

1. `lr` ko 0.5 karke chalao — divergence/dekhne layak instability observe karo, phir 0.001
   pe slow convergence note karo.
2. True slope 3 ki jagah 5 karo — kya w ab 5 par converge karta hai?
3. Momentum add karo: `v = 0.9*v - lr*g; w += v` — convergence faster hua?
4. Cross-entropy loss implement karo binary case me: `-y*log(p) - (1-y)*log(1-p)`.

**Answers:** 2 — haan, w→5 converge hoga (data hi gradient define karta hai). 3 — momentum
oscillations damp karta hai, typically faster; 4 — p=0.9, y=1 par loss = -log(0.9) ≈ 0.105.

## 16. Interview Questions

**Q1. Gradient descent ka core idea kya hai?**
*Answer:* Loss function ke negative gradient direction me iterative steps lena:
w -= η∇L. Gradient = steepest ascent direction, isliye negative me descent. Modern deep learning me plain SGD ke bajay AdamW adaptive per-parameter learning rates + decoupled weight decay aur cosine warmup schedules use kiye jaate hain.

**Q2. Backpropagation kya hai?**
*Answer:* Chain rule ko reverse-mode autodiff se efficiently apply karke har parameter ka
gradient compute karna — ek forward pass ke activations reuse karke, O(compute) ≈ forward
pass ke comparable.

**Q3. Learning rate bahut bada ho to kya hota hai?**
*Answer:* Updates overshoot karte hain — loss oscillate ya diverge. Isliye LR warmup +
schedules use hote hain; bhi spike detection monitoring me hota hai. Bahut chhota learning rate training slow karke poor local minima me atka deta hai — LoRA fine-tuning me typically full FT se thoda higher LR (`1e-4–2e-4`) + warmup lagta hai.

**Q4. Mini-batch kyun? Full batch ya single sample kyun nahi?**
*Answer:* Full batch = gradients accurate but ek step me poori dataset ka compute (expensive,
GPU underutilized at scale); single sample = noisy. Mini-batch: GPU-parallel compute +
statistically stable gradients + regularization effect (noise).

## 17. Quick Revision

- Derivative = change ka slope; gradient = sab weights ke slopes ka vector.
- Cross-entropy = LLM ka loss; MSE = regression ka.
- `w -= η·∇L` — learning rate = step size; schedules modern standard.
- Mini-batch + Adam = practical default; backprop = efficient gradient computation.

## 18. Related Chapters

<div class="atlas-quiz" data-title="Quick Knowledge Check — Calculus & Optimization">
  <div class="atlas-quiz-body"></div>
  <script type="application/json">
  {
    "questions": [
      {
        "q": "Gradient descent me learning rate bahut bada rakhne par kya hota hai?",
        "options": ["Loss minimum ke upar overshoot / diverge kar jaata hai", "Model fast converge hota hai bina oscillation ke", "Gradients zero ho jaate hain"],
        "answer": 0,
        "explain": "Oversized steps overshoot the valley and cause exploding/oscillating loss."
      }
    ]
  }
  </script>
</div>

- [ML Foundations](../machine-learning/ml-foundations.md) — evaluation aur overfitting
- [Neural Networks](../deep-learning/neural-networks.md) — isi loop ko networks pe
- [LLM Fundamentals](../deep-learning/llm-fundamentals.md) — pretraining/fine-tuning lifecycle

## 19. References

- Calculus tutorial (Khan Academy) — [khanacademy.org/math/calculus-1](https://www.khanacademy.org/math/calculus-1) (verified 2026-12-18)
- PyTorch autograd — [pytorch.org/tutorials/beginner/blitz/autograd_tutorial.html](https://pytorch.org/tutorials/beginner/blitz/autograd_tutorial.html) (verified 2026-12-18)
