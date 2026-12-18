---
title: Neural Networks
---

# Neural Networks — Neuron se Training Loop tak

## 1. Introduction

Transformer bhi ek neural network hai — bas bahut specific design wala. Isliye "LLM internals"
samajhne ki journey yahan se shuru hoti hai: neuron kya karta hai, layers kaise compose hoti
hain, training loop kaise chalta hai, aur GPU kyun zaroori hai. Har concept ko ek runnable
demo ke saath dekhenge.

## 2. Why does this exist?

Ek perceptron (single neuron) linear problems solve karta hai — XOR tak nahi kar sakta
([essential algorithms](../machine-learning/essential-algorithms.md) me dekha). Layers +
non-linear activations ne is limitation tod diya: deep networks **kisi bhi function ko
approximate** kar sakte hain (universal approximation theorem). Yehi theoretical licence
hai jisne "learning systems" ko practical banaya.

## 3. Learning objectives

- Artificial neuron: weights, bias, activation
- Forward propagation — manually compute karke
- Activation functions (ReLU, sigmoid, GELU) ka role
- Backpropagation + optimisers + training loop ka complete picture
- Regularisation (dropout, batch norm), GPU basics

## 4. Prerequisites

[Calculus & Optimization](../mathematics/calculus-optimization.md) + [Neural nets gateway](../machine-learning/essential-algorithms.md).

## 5. Conceptual explanation

### Artificial neuron

$$
a = \sigma\left(\sum_i w_i x_i + b\right)
$$

Inputs $x_i$, learnable weights $w_i$, bias $b$, activation $\sigma$. Biological inspiration
ka naam hai — engineering me yeh ek **learnable linear transform + non-linearity** hai.
Non-linearity ki zaroorat: layers ka stack bina activation ke = ek bada linear model
(matrix multiplications compose karke linear hi rehte hain) — koi extra power nahi.

### Activation functions

- **ReLU** $\max(0, x)$ — fast, sparsity; default choice for hidden layers.
- **Sigmoid** $\frac{1}{1+e^{-x}}$ — probability outputs (binary); vanishing gradients ki
  wajah se deep hidden layers me avoid.
- **GELU** — smooth ReLU variant; modern transformers (GPT-family) isse use karte hain.
- **Softmax** — vector ko probability distribution me; output layers (classification +
  LLM next-token) me.

### Forward propagation — manual compute

2-input → 2-hidden (ReLU) → 1-output (sigmoid) network:

```text
Inputs:  x = [1.0, 0.5]
W1 = [[0.2, -0.4], [0.7, 0.1]]   (shape 2×2), b1 = [0.0, 0.1]
W2 = [0.5, -0.3], b2 = 0.2

Hidden z = W1ᵀx + b1 = [0.2·1 + 0.7·0.5, -0.4·1 + 0.1·0.5 + 0.1]
        = [0.55, -0.25]
Hidden a = ReLU(z) = [0.55, 0.0]
Output  z2 = 0.5·0.55 + (-0.3)·0.0 + 0.2 = 0.475
Output  a2 = sigmoid(0.475) ≈ 0.617
```

Yeh 10-minute exercise kar lo — "forward pass" ab scary nahi lagega.

### Loss, backprop, optimiser

Training loop ([Part 03](../mathematics/calculus-optimization.md) ka gradient descent) +
network-specific machinery:

1. **Forward pass** — prediction.
2. **Loss** — cross-entropy/MSE.
3. **Backward pass** — chain rule se har weight ka gradient.
4. **Update** — optimiser: SGD plain; **Adam/AdamW** adaptive (per-parameter LR) —
   modern default; **momentum** — oscillation damping.

### Regularisation

- **Dropout:** training me randomly kuch neurons off (p=0.1) — co-adaptation break,
  generalisation up. Inference me off.
- **Batch/LayerNorm:** activations ko normalise — training stability + speed. Transformers
  me **LayerNorm** use hota hai ([transformers chapter](transformers.md)).
- **Early stopping:** validation loss na improve ho to ruk jaao —
  [overfitting](../machine-learning/ml-foundations.md) ka brake.
- **Weight decay (L2):** bade weights ko penalise — smooth solutions.

### GPU fundamentals

Matmuls massively parallel hote hain — GPU = thousands of cores. Training me activations
+ gradients memory me rehte hain: 7B params model ≈ 14GB (fp16 weights) + activations +
optimizer states → fine-tuning me 24–80GB GPU common. Mixed precision (fp16/bf16) =
speed + memory savings. Inference me **KV-cache** (attention keys/values cache) latency
budget ka hero hai.

## 6. Internal working

Backprop = reverse-mode autodiff: computation graph par loss se peeche ki taraf chain rule,
har op ka gradient local derivative compose karke. Ek forward + ek backward pass me **sab**
parameters ke gradients — total compute ≈ 2–3× forward pass. Memory: activations store
hote hain backward ke liye — isliye batch size GPU memory decide karta hai.

## 7. Visual explanation

```mermaid
flowchart LR
    X["x<br/>(inputs)"] --> H1["Hidden layer 1<br/>W·x+b → ReLU"]
    H1 --> H2["Hidden layer 2<br/>W·a+b → ReLU"]
    H2 --> OUT["Output<br/>softmax → P(y)"]
    OUT --> L["Loss<br/>vs true y"]
    L -.->|"gradients (backprop)"| H2
    L -.-> H1
    L -.->|"w -= η·∇L"| X
```

**Diagram kya batata hai:** solid arrows = forward flow (data), dashed = backward flow
(gradients). Training = is cycle ka thousands/billions of iterations.

## 8. Code demonstration — complete neural net from scratch

```python
# neural_net_demo.py — 2-4-1 network, pure Python + manual backprop
import math, random

def relu(x): return max(0.0, x)
def drelu(x): return 1.0 if x > 0 else 0.0
def sigmoid(x): return 1 / (1 + math.exp(-x))

random.seed(42)
# Layer sizes: 2 -> 4 -> 1
W1 = [[random.uniform(-1, 1) for _ in range(4)] for _ in range(2)]
b1 = [0.0] * 4
W2 = [random.uniform(-1, 1) for _ in range(4)]
b2 = 0.0
lr = 0.8

data = [([0, 0], 0), ([0, 1], 1), ([1, 0], 1), ([1, 1], 0)]   # XOR

for epoch in range(5000):
    total_loss = 0.0
    for x, y in data:
        # ---- forward ----
        z1 = [sum(W1[i][j] * x[i] for i in range(2)) + b1[j] for j in range(4)]
        a1 = [relu(z) for z in z1]
        z2 = sum(W2[j] * a1[j] for j in range(4)) + b2
        out = sigmoid(z2)
        total_loss += -(y * math.log(out + 1e-9) + (1 - y) * math.log(1 - out + 1e-9))
        # ---- backward (cross-entropy + sigmoid => (out - y)) ----
        d_out = out - y
        dW2 = [d_out * a1[j] for j in range(4)]
        db2 = d_out
        da1 = [d_out * W2[j] for j in range(4)]
        dW1 = [[da1[j] * drelu(z1[j]) * x[i] for j in range(4)] for i in range(2)]
        db1 = [da1[j] * drelu(z1[j]) for j in range(4)]
        # ---- update ----
        W2 = [W2[j] - lr * dW2[j] for j in range(4)]
        b2 -= lr * db2
        for i in range(2):
            for j in range(4):
                W1[i][j] -= lr * dW1[i][j]
        b1 = [b1[j] - lr * db1[j] for j in range(4)]
    if epoch % 1000 == 0 or epoch == 4999:
        print(f"epoch {epoch:4d}  loss {total_loss:.4f}")

print("\nfinal predictions:")
for x, y in data:
    z1 = [sum(W1[i][j] * x[i] for i in range(2)) + b1[j] for j in range(4)]
    a1 = [relu(z) for z in z1]
    out = sigmoid(sum(W2[j] * a1[j] for j in range(4)) + b2)
    print(f"  x={x} → {out:.3f} (target {y})")
```

## 9. Line-by-line explanation

- `z1` list comprehension — layer ka linear pass (matrix-vector product + bias).
- Loss: binary cross-entropy with `1e-9` epsilon (log(0) protection).
- `d_out = out - y` — sigmoid + cross-entropy ka chain-rule simplification (graduate-level
  shortcut jo bahut readable banata hai).
- `drelu(z1[j])` — ReLU gradient sirf positive z par 1; yahi "dead ReLU" concept ka origin.
- `lr = 0.8` — tiny problem; real networks me 1e-3–1e-4 + Adam.

## 10. Execution aur 11. Expected output

```text
epoch    0  loss 2.8396
epoch 1000  loss 0.0415
epoch 2000  loss 0.0097
epoch 3000  loss 0.0054
epoch 4000  loss 0.0039
epoch 4999  loss 0.0031

final predictions:
  x=[0, 0] → 0.003 (target 0)
  x=[0, 1] → 0.997 (target 1)
  x=[1, 0] → 0.997 (target 1)
  x=[1, 1] → 0.003 (target 0)
```

Loss 2.84 → 0.003; XOR learned perfectly. Backprop ka poora machinery ~60 lines me.

## 12. Practical application

- **Fine-tuning intuition:** LLM fine-tune = yahi loop, bade scale pe (LoRA adapters sirf
  chhote weight matrices train karte hain).
- **Training diagnostics:** loss curve spikes → LR issue; no decrease → data/architecture
  issue.
- **Inference engineering:** KV-cache, batching, quantisation — sab is mechanics ke
  extensions hain.

## 13. Common mistakes

- **Activations bhool jaana** — network linear ban jaata hai; stack useless.
- **Learning rate bina tune** — divergence/slow dono common; LR sweep karo.
- **Dropout inference me on rakhna** — outputs random ho jaate hain; `model.eval()`.
- **Loss = 0 expect karna** — noise floor; validation metrics dekho.
- **`exp` overflow** — logits big par softmax/sigmoid NaN; subtract-max trick
  ([probability chapter](../mathematics/probability-statistics.md) me implement kiya).

## 14. Performance aur security

- **Performance:** batch matmuls; mixed precision; gradient accumulation; data loading
  pipeline ko GPU se aage rakho (bottleneck often I/O hota hai).
- **Security:** training data provenance (poisoning risk); model files ko untrusted input
  maano (pickle execution risk — `torch.load` weights_only mode etc.).

## 15. Exercises

1. Manual forward pass: upar wala numeric example verify karo (calculator/numpy).
2. Hidden units 4 → 2 karke XOR test karo; phir 1 unit pe — fail hona chahiye (capacity).
3. `drelu` ko ReLU ki jagah sigmoid se replace karo — training kaisi chali? (Vanishing
   gradient live dekho.)
4. Learning rate sweep: 0.05, 0.8, 5.0 — behaviour note karo.
5. Momentum add karo (v = 0.9v − lr·g) — convergence speed compare.

**Answers:** 2 — 1 hidden unit pe XOR impossible (linear separable nahi). 3 — sigmoid
hidden me slow/unstable training (gradients shrink layer-by-layer). 4 — 5.0 pe oscillation
ya divergence; 0.05 pe slow.

## 16. Interview Questions

**Q1. Backpropagation explain karo.**
*Answer:* Reverse-mode automatic differentiation — computation graph par loss se backward
chain rule, har parameter ka gradient ek pass me. Cost ≈ 2–3× forward pass. Training me activations forward pass se memory me rakhni padti hain, isliye large-context fine-tuning par gradient checkpointing compute trade karke VRAM bachata hai.

**Q2. Vanishing/exploding gradients — kya aur kaise mitigate?**
*Answer:* Deep networks me gradients multiply hote hain chain rule se — chhote derivatives
(vanish) ya bade (explode). Fixes: ReLU-family activations, proper init (He/Xavier),
batch/layer norm, residual connections (transformers), gradient clipping.

**Q3. Dropout kya karta hai aur kab off hota hai?**
*Answer:* Training me random neurons zero (regularisation — co-adaptation break). Inference
me disabled + scaling compensated. Model.eval() / training flag se control. Modern LLMs inference aur post-pretraining me kam dropout (`0–0.05`) aur weight decay prefer karte hain kyunki massive datasets khud overfitting kam kar dete hain.

**Q4. GPU kyun zaroori hai LLMs ke liye?**
*Answer:* Training/inference = massive dense matmuls — GPU thousands of cores + high
memory bandwidth se orders-of-magnitude faster. Plus KV-cache memory bandwidth bound hota
hai — serving hardware ka design isi pe based hai.

## 17. Quick Revision

- Neuron = linear + activation; layers compose → non-linear function approximator.
- Training loop: forward → loss → backward (autodiff) → update.
- AdamW + LR schedule = modern default; regularisation = dropout/norm/early-stop.
- GPU = parallel matmuls; memory = activations + optimizer states.

## 18. Related Chapters

<div class="atlas-quiz" data-title="Quick Knowledge Check — Neural Networks">
  <div class="atlas-quiz-body"></div>
  <script type="application/json">
  {
    "questions": [
      {
        "q": "Activation functions (ReLU/GELU) hata kar sirf linear layers stack karne se kya hoga?",
        "options": ["100 layers bhi ek single linear transformation me collapse ho jayengi", "Model 100x zyada non-linear patterns seekhega", "Backpropagation ruk jayegi"],
        "answer": 0,
        "explain": "Composition of linear functions is always linear — non-linear activations give neural networks expressive power."
      }
    ]
  }
  </script>
</div>

- [NLP & Embeddings](nlp-embeddings.md) — text in, vectors out
- [Transformers](transformers.md) — architecture of modern LLMs
- [LLM Fundamentals](llm-fundamentals.md) — lifecycle

## 19. References

- 3Blue1Brown neural networks (visual) — [youtube.com/playlist?list=PLZHQObOWTQDNU6R1_67000Dx_ZCJB-3pi](https://www.youtube.com/playlist?list=PLZHQObOWTQDNU6R1_67000Dx_ZCJB-3pi) (verified 2026-12-18)
- PyTorch nn tutorial — [pytorch.org/tutorials](https://pytorch.org/tutorials/) (verified 2026-12-18)
- He init paper — [arxiv.org/abs/1502.01852](https://arxiv.org/abs/1502.01852) (verified 2026-12-18)
