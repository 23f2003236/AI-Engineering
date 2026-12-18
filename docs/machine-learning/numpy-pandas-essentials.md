---
title: NumPy, Pandas, Plotting & Scikit-Learn Toolkit
description: Vectorized NumPy array math, Pandas DataFrames for eval/log analysis, Matplotlib/Seaborn visualization workflows, and scikit-learn Pipelines.
tags: [machine-learning, python, data-science]
status: evergreen
difficulty: beginner
colab: notebooks/03_numpy_pandas_toolkit.ipynb
---

# 📊 Data Science Toolkit — NumPy, Pandas, Plotting & Scikit-Learn

## 1. Problem Pehle
Embeddings `(N, 1536)` float matrices hain, RAG golden-set results tabular logs hain, aur latency/cost distributions charts ke bina samajh nahi aate. Python loops `100×` slow hote hain — **NumPy** C-speed vectorization deta hai, **Pandas** tabular data clean/aggregate karta hai, **Matplotlib/Seaborn** insights plot karte hain, aur **scikit-learn** reproducible ML pipelines deta hai.

## 2. Core Mental Models
- **NumPy Vectorization & Broadcasting:** `(1000, 384) @ (384,)` ek single BLAS call me cosine scores nikal deta hai.
- **Pandas:** `read_csv` / `read_json`, `isna().sum()`, `groupby("model")["latency_ms"].quantile(0.95)`, merge/join.
- **Visualization (Matplotlib / Seaborn):** Distribution ke liye `sns.histplot`, latency vs token correlation ke liye `sns.scatterplot`, prompt comparison ke liye `sns.barplot`.
- **Scikit-Learn Pipeline:** `Pipeline([("prep", ...), ("clf", ...)])` preprocessing fit sirf `X_train` par karta hai taaki **data leakage** kabhi na ho!

```mermaid
flowchart LR
    Raw["Eval Logs / Embeddings"] --> NP["NumPy Matrix Ops (L2 norm, dot)"]
    Raw --> PD["Pandas GroupBy / Quantiles"]
    PD --> PLT["Matplotlib / Seaborn Charts"]
    PD --> SK["scikit-learn Pipeline + Cross-Val"]
```

## 3. Hands-on Code (NumPy verified + Pandas/Sklearn pattern)

```python
# Executed & verified with installed numpy 2.5.5
import numpy as np

rng = np.random.default_rng(42)
docs = rng.normal(size=(5, 8))
query = rng.normal(size=(8,))

# Vectorized cosine similarity (no Python loops!)
docs_norm = docs / np.linalg.norm(docs, axis=1, keepdims=True)
q_norm = query / np.linalg.norm(query)
scores = docs_norm @ q_norm
top_idx = np.argsort(-scores)[:3]
print("Top-3 doc indices:", top_idx.tolist(), "scores:", np.round(scores[top_idx], 3).tolist())
```

```python
# Pandas + Matplotlib + scikit-learn workflow (pip install pandas matplotlib seaborn scikit-learn)
import pandas as pd
import matplotlib.pyplot as plt
from sklearn.model_selection import cross_val_score
from sklearn.pipeline import make_pipeline
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression

df = pd.DataFrame({
    "text": ["rag chunking guide", "sql window join", "vector cosine index", "postgres acid transaction"],
    "label": [1, 0, 1, 0],
})
print(df.groupby("label").size())

pipe = make_pipeline(TfidfVectorizer(), LogisticRegression())
scores = cross_val_score(pipe, df["text"], df["label"], cv=2)
print("CV accuracy:", scores.mean())

# Plot latency/metric summary cleanly:
# df["len"] = df["text"].str.len(); df.plot(kind="bar", x="label", y="len"); plt.tight_layout(); plt.savefig("chart.png")
```

## 4. Production Notes & Common Mistakes
- **Row iteration trap:** `df.iterrows()` mat chalao — vectorized column ops ya `.to_dict("records")` use karo.
- **Fit before split:** `StandardScaler().fit(full_X)` leakage bug hai — hamesha `sklearn.pipeline.Pipeline` ke andar rakho.

## 5. Interview Q&A

**Q1. NumPy Python list se itna fast kyun hai?**
*Answer:* Contiguous typed C arrays + SIMD/BLAS vectorization + koi per-element Python object boxing overhead nahi. Python lists scattered heap pointers hold karte hain; NumPy contiguous `float32` blocks BLAS/SIMD hardware instructions se batch multiply karta hai (cosine search me essential).

**Q2. `sklearn.pipeline.Pipeline` use karne ka sabse bada engineering reason?**
*Answer:* Preprocessing (`TfidfVectorizer`, `StandardScaler`) sirf training folds par `.fit()` hoti hai aur validation/test par `.transform()`, jisse data leakage impossible ho jaata hai. Isse training aur inference EXACT same preprocessing graph serializable artifact ke roop me share karte hain, jisse training-serving skew eliminate hota hai.

## 6. Interactive Quiz

<div class="atlas-quiz" data-title="Data Toolkit Check">
  <div class="atlas-quiz-body"></div>
  <script type="application/json">
  {
    "questions": [
      {
        "q": "100,000 normalized embedding vectors ke saath query similarity nikalne ka fastest NumPy tarika kya hai?",
        "options": ["Matrix-vector dot product: docs @ q", "Nested Python for-loop", "Pandas iterrows()"],
        "answer": 0,
        "explain": "Normalized vectors par docs @ q BLAS matrix multiplication microseconds me run hota hai."
      }
    ]
  }
  </script>
</div>

**Related:** [Linear Algebra](../mathematics/linear-algebra-essentials.md) · [ML Foundations](ml-foundations.md) · [Essential Algorithms](essential-algorithms.md)
