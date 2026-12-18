---
title: Linear Algebra Essentials
---

# Linear Algebra Essentials — Vectors, Matrices aur Cosine Similarity

## 1. Introduction

Jab tum text ko embed karte ho, wo ek **vector** banta hai — jaise 1536 numbers ki list
(`[0.12, -0.45, 0.88, ...]`). RAG ka retrieval isi vector space me "similar vectors dhoondhna"
hai. Is chapter me sirf wahi linear algebra seekhenge jo embeddings, attention aur vector
databases ko **formally** samajhne ke liye chahiye.

## 2. Why does this exist?

"Similar documents" ka matlab programmatically kya hai? String matching se nahi hota
("car" vs "automobile" alag strings hain). Vector space me semantic similarity ko
**geometry** me convert kar dete hain: similar meanings = directions me similar vectors =
high cosine similarity. Isliye: RAG retrieval, clustering, reranking — sab isi maths par
chalta hai.

## 3. Learning objectives

- Scalars, vectors, matrices — representation aur shapes
- Dot product, norm, **cosine similarity** — manual computation
- Matrix multiplication — shapes ki logic (deep learning me har layer isi par)
- Embedding dimensionality ka intuition

## 4. Prerequisites

High-school level arithmetic. Python basics [Part 02](../python/index.md) se.

## 5. Conceptual explanation

### Scalars, vectors, matrices, tensors

- **Scalar** = ek number. `5`, `0.7` (temperature).
- **Vector** = ordered list of numbers. Ek document ka embedding: $\mathbf{v} = [0.2, -0.1, 0.9]$.
- **Matrix** = numbers ki 2D grid. Batch of embeddings: $n$ documents × $d$ dimensions.
- **Tensor** = n-dimensional array (deep learning ka general object; ek batch of images:
  4D tensor).

Shape notation: vector $\mathbf{v} \in \mathbb{R}^d$ (d-dim), matrix $A \in \mathbb{R}^{n \times d}$.
Shape ki galtiyan deep learning ka #1 bug hai — isliye shapes ka khayal abhi se rakho.

### Dot product — similarity ka engine

Do vectors ka dot product: corresponding elements multiply karke sum:

$$
\mathbf{a} \cdot \mathbf{b} = a_1 b_1 + a_2 b_2 + \dots + a_d b_d = \sum_{i=1}^{d} a_i b_i
$$

Example: $\mathbf{a} = [1, 2]$, $\mathbf{b} = [3, 4]$: $\mathbf{a}\cdot\mathbf{b} = 1\cdot3 + 2\cdot4 = 11$.

Dot product bada (positive) = vectors ek hi direction me aligned. Zero = orthogonal
(koi relation nahi). Negative = opposite.

### Norm — vector ki length

$$
\|\mathbf{a}\|_2 = \sqrt{a_1^2 + a_2^2 + \dots + a_d^2}
$$

$\mathbf{a} = [3, 4]$: norm $= \sqrt{9+16} = 5$. **Unit vector** = norm 1 — direction only,
magnitude ka koi effect nahi. Embedding models often vectors ko normalise kar dete hain
(unit vectors) — phir dot product hi cosine similarity ban jaata hai.

### Cosine similarity — RAG ka core formula

$$
\cos(\theta) = \frac{\mathbf{a} \cdot \mathbf{b}}{\|\mathbf{a}\| \, \|\mathbf{b}\|}
$$

Range: $[-1, 1]$. $1$ = identical direction, $0$ = orthogonal, $-1$ = opposite. Example:

```text
a = [1, 0, 1], b = [1, 1, 0]
dot = 1·1 + 0·1 + 1·0 = 1
‖a‖ = √2, ‖b‖ = √2
cos = 1 / (√2 · √2) = 0.5
```

**Why cosine and not raw dot product?** Dot product length-sensitive hai — lamba document ka
embedding values bade honge sirf length ki wajah se. Cosine length ko normalise karta hai,
sirf direction compare karta hai. (Normalised vectors ke liye dono same hote hain.)

### Matrix multiplication — shapes ki kahaani

$A \in \mathbb{R}^{n \times d}$ (n documents, d-dim embeddings) × $B \in \mathbb{R}^{d \times m}$
= $C \in \mathbb{R}^{n \times m}$. Rule: **inner dimensions match hone chahiye**, result outer
dimensions ka hota hai.

```text
(2×3) @ (3×4) = (2×4)  ✅
(2×3) @ (2×4) = ERROR  ❌ inner dims 3 ≠ 2
```

Neural network layer yehi hai: $Y = XW + b$, jahan $X$ (batch×input_dim), $W$
(input_dim×output_dim). Transformer ki har layer matrix multiplications ka stack hai —
ab shapes padhna aa gaya, architecture ka aadha samajh aa gaya.

## 6. Internal working — vector search ka connection

RAG me query embedding $\mathbf{q}$ banate ho, saare document embeddings
$\{\mathbf{d}_i\}$ ke saath cosine similarity compute karte ho, top-k pick karte ho. Vector
DB (FAISS/pgvector) yeh brute-force $O(n)$ similarity search ko **ANN (approximate nearest
neighbour)** indexes se fast karta hai — [vector databases chapter](../databases/vector-databases.md)
me detail hai.

## 7. Visual explanation

```mermaid
flowchart LR
    Q["Query:<br/>'How do neural nets learn?'"] -->|embed| QV["q vector<br/>(1 × d)"]
    D1["Doc: gradient descent guide"] -->|embed| V1["d1 (1 × d)"]
    D2["Doc: SQL joins manual"] -->|embed| V2["d2 (1 × d)"]
    QV --> CS["cosine(q, d1) = 0.87 ✅<br/>cosine(q, d2) = 0.12 ❌"]
    V1 --> CS
    V2 --> CS
    CS --> TOP["top-k chunks → LLM context"]
```

**Diagram kya batata hai:** semantic similarity vector angle se decide hoti hai — SQL doc
ka embedding query se "door" hota hai, ML doc "paas". Yeh geometry hi retrieval hai.

## 8. Code demonstration — numpy se compute

```python
# linear_algebra_demo.py
import numpy as np

q = np.array([1.0, 0.0, 1.0])          # query embedding (mock, 3-dim)
d1 = np.array([1.0, 1.0, 0.0])         # doc embedding
d2 = np.array([0.0, 1.0, 1.0])

def cosine(a: np.ndarray, b: np.ndarray) -> float:
    return float(np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b)))

print(f"cos(q, d1) = {cosine(q, d1):.4f}")   # 0.5000
print(f"cos(q, d2) = {cosine(q, d2):.4f}")   # 0.5000

# Batch: matrix multiplication se saare scores ek saath
docs = np.stack([d1, d2])                     # (2, 3)
scores = docs @ q / (np.linalg.norm(docs, axis=1) * np.linalg.norm(q))
print("scores:", scores)                      # [0.5 0.5]

# Top-k retrieval
ranked = np.argsort(scores)[::-1]             # descending
print("top-k:", ranked[:1])                   # best document index
```

## 9. Line-by-line explanation

- `np.dot(a, b)` — dot product.
- `np.linalg.norm(a)` — Euclidean (L2) norm.
- `np.stack([d1, d2])` — do vectors ko matrix me shape (2,3) banata hai — batch operations
  ka standard step.
- `docs @ q` — matrix-vector product (broadcasting se division per-row).
- `np.argsort(...)[::-1]` — ascending indices ko reverse = descending order.

## 10. Execution

=== "Windows PowerShell"

    ```powershell
    pip install numpy
    python linear_algebra_demo.py
    ```

=== "Linux / Bash"

    ```bash
    pip3 install numpy
    python3 linear_algebra_demo.py
    ```

## 11. Expected output

```text
cos(q, d1) = 0.5000
cos(q, d2) = 0.5000
scores: [0.5 0.5]
top-k: [0]
```

(Dono scores equal hain kyunki mock vectors symmetric hain — real embeddings me clear
separation hota hai.)

## 12. Practical application

- **Vector DB queries:** pgvector ka `<=>` operator cosine distance hai
  ($1 - \cos$), FAISS me IndexFlatIP inner-product hai.
- **Reranking:** cross-encoder scores ko fusion karte waqt normalisation.
- **Attention mechanism:** $QK^T$ = query-key matrix multiplication — scaled dot-product
  attention ka naam isi maths se aaya hai [transformers chapter](../deep-learning/transformers.md).

## 13. Common mistakes

- **Shape errors ignore karna** — `(2,3) @ (4,2)` aisa error dega jo confusing hota hai;
  pehle shapes print karo.
- **Cosine similarity ko distance samajhna** — similarity (badha = similar) vs distance
  (badha = alag); pgvector `cosine_distance = 1 - cosine_similarity`.
- **Norm-0 division** — zero vector par division by zero; defensive check.
- **Dim mismatch real embeddings me** — query model aur doc model **same** hona chahiye;
  alag models ke embeddings compare karna meaningless.

## 14. Performance aur security

- **Performance:** d=1536 pe brute-force n documents = n×1536 multiply-adds — 1M docs pe
  ~1.5B ops/query. ANN indexes (HNSW/IVF) ise ~log n par laate hain. Batch matmuls GPU pe
  BLAS libraries se parallel hote hain.
- **Security:** embeddings reverse-engineerable hoti hain — sensitive text ka embedding bhi
  sensitive data hai; [security chapter](../production-ai/ai-security.md) me tenant isolation
  dekho.

## 15. Exercises

1. Manually compute: `a=[2,1]`, `b=[1,3]` ka dot product, norms aur cosine similarity.
2. Numpy se unit vectors banao (`a / np.linalg.norm(a)`) aur verify karo ki unka dot
   product hi cosine hai.
3. 5 mock document vectors banao, ek query ke saath top-3 retrieval likho (argsort).
4. Shape exercise: `(3, 128) @ (128, 64)` ka output shape predict karo, phir verify karo.

**Answers:** 1 — dot = $2+3 = 5$; $\|a\|=\sqrt5$, $\|b\|=\sqrt{10}$; cosine =
$5/\sqrt{50} \approx 0.707$. 2 — dot = cosine exactly (norms = 1). 4 — `(3, 64)`.

## 16. Interview Questions

**Q1. Cosine similarity vs dot product vs Euclidean distance?**
*Answer:* Cosine = direction-only similarity (normalised). Dot product = direction +
magnitude. Euclidean = absolute spatial distance (magnitude sensitive). Normalised vectors
me cosine ≡ dot; L2 distance aur cosine monotonically related ($\|a-b\|^2 = \|a\|^2 + \|b\|^2 - 2a\cdot b$).

**Q2. Embedding dimension kya hota hai?**
*Answer:* Embedding vector ki component count (e.g., 1536). Bada dim = expressiveness +
compute/memory cost. Model-specific fixed dimension hota hai — retrieval system design me
hard constraint.

**Q3. Matrix multiplication ki shapes rule kya hai?**
*Answer:* `(a×b) @ (b×c) = (a×c)` — inner dims equal hona mandatory. Deep learning me har
layer ka shape reasoning isi se hota hai. Attention (`Q @ K^T`: `(B,H,T,d) @ (B,H,d,T) -> (B,H,T,T)`) aur LoRA (`W + B@A`) debug karte waqt har tensor shape inline comment likhna bugs turant pakadta hai.

**Q4. Vector search me ANN kyun chahiye?**
*Answer:* Brute-force cosine search O(n×d) hai — millions of vectors pe latency high.
ANN (HNSW, IVF) approximate but ~sub-linear search deta hai with recall/latency tradeoff. Small corpora (<50k chunks) par exact NumPy/SQLite cosine search `<10ms` me 100% recall deti hai — premature HNSW/distributed vector DB complexity avoid karo jab scale chhota ho.

## 17. Quick Revision

- Vector = d numbers; matrix = grid; shapes rule: inner dims match.
- Dot product → alignment; norm → length; cosine = normalised similarity ∈ [-1, 1].
- Normalised embeddings me dot = cosine.
- Retrieval = "query ke direction me sabse paas wale chunks" — geometry hi semantics.

## 18. Related Chapters

<div class="atlas-quiz" data-title="Quick Knowledge Check — Linear Algebra for AI">
  <div class="atlas-quiz-body"></div>
  <script type="application/json">
  {
    "questions": [
      {
        "q": "Jab embedding vectors L2-normalised hote hain (unit length = 1), tab cosine similarity kiske barabar hoti hai?",
        "options": ["Dot product (a · b)", "Euclidean distance squared", "Matrix determinant"],
        "answer": 0,
        "explain": "cos(a, b) = (a·b) / (||a|| ||b||); jab norms 1 hain to dot product hi exact cosine similarity ban jaata hai."
      },
      {
        "q": "Shape (4, 8) aur (8, 3) matrices multiply karne par output shape kya hogi?",
        "options": ["(4, 3)", "(8, 8)", "Multiply invalid hai"],
        "answer": 0,
        "explain": "Inner dimensions (8 == 8) match karti hain, aur outer dimensions (4, 3) result shape banti hai."
      }
    ]
  }
  </script>
</div>

- [Probability & Statistics](probability-statistics.md) — sampling ki maths
- [NLP & Embeddings](../deep-learning/nlp-embeddings.md) — embeddings ka ML context
- [Vector Databases](../databases/vector-databases.md) — is maths ka engineering form

## 19. References

- NumPy docs — [numpy.org/doc](https://numpy.org/doc/stable/) (verified 2026-12-18)
- Cosine similarity (Wikipedia overview) — [en.wikipedia.org/wiki/Cosine_similarity](https://en.wikipedia.org/wiki/Cosine_similarity) (verified 2026-12-18)
