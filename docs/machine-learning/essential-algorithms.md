---
title: Essential Algorithms
---

# Essential ML Algorithms — Regression se Neural Networks tak

## 1. Introduction

Yeh chapter classic ML algorithms ka practical tour hai — Linear/Logistic Regression, Decision
Trees, Random Forests, Gradient Boosting, K-Means, aur Neural Networks ka bridge to deep
learning. Interview me "ML basics" poocha jaata hai (especially traditional companies me),
aur in algorithms ki intuition embeddings/classical ML hybrid systems me directly kaam aati hai.

## 2. Why does this exist?

LLM apps me bhi classic ML jagah banati hai: request routing (classify), document
classification, anomaly detection on logs, semantic search ke rerankers. Aur jo engineer
"classical ML samajhta hai" wo LLM behaviour ko bhi better reason karta hai — patterns same
hain, sirf interface badla hai.

## 3. Learning objectives

- Har algorithm ka mental model + kab use karna
- scikit-learn ka standard workflow
- Algorithms ki strengths/weaknesses comparison table
- Neural network se deep learning tak ka bridge

## 4. Prerequisites

[ML Foundations](ml-foundations.md) — splits, metrics, overfitting.

## 5. Conceptual explanation

### Linear Regression

Mental model: **best-fit straight line/hyperplane**. $y = w \cdot x + b$ — weights ko MSE
minimise karne ke liye gradient descent se seekhta hai. Fast, interpretable, baseline ka
king. Weakness: non-linear relationships ko catch nahi karta bina feature engineering ke.

### Logistic Regression

Name me "regression" hai lekin **classification** algorithm hai: linear score ko sigmoid
$\sigma(z) = 1/(1+e^{-z})$ se probability me convert karta hai, cross-entropy loss par train
hoti hai. Production me: intent classification, relevance scoring ka first baseline. Kyun
popular: fast, calibrated-ish probabilities, interpretable weights.

### Decision Trees

Mental model: **if-else flowchart jo data se seekha gaya**. "Document length > 500? → chunk
algos A" type splits entropy/gini impurity se choose hote hain. Interpretable, non-linear
handle karta hai — lekin deep trees overfit heavily (memorise kar dete hain).

### Random Forests

**Ensemble:** 100s of trees, har ek random subset of data + features par trained; prediction
= vote/average. Overfitting ko averaging se control karta hai. Tabular data ka reliable
default. Weakness: large models, inference slower, interpretability kam.

### Gradient Boosting (XGBoost/LightGBM)

Trees **sequentially** banaye jaate hain — har naya tree pichle errors ko fix karta hai
(residuals par fit). Tabular ML competitions ka winner. AI Engineering me: latency/cost
prediction models, relevance rankers ka feature model. Weakness: overfitting tuning
chahiye, sequential training parallel nahi hota easily.

### K-Means Clustering

Unsupervised: k centroids choose karo → points ko nearest centroid assign karo → centroids
recompute → repeat. Embeddings ka **topic discovery** tool: 10k documents ke embeddings ko
k=8 clusters me todo — tumhe automatic rough categories mil jaati hain. Weakness: k choose
karna (elbow/silhouette), random init sensitivity, non-spherical clusters handle nahi karta.

### Neural Networks — deep learning ka gateway

Neuron = linear combination + activation: $a = \sigma(w \cdot x + b)$. Layers stack karke
network banta hai — non-linear functions represent kar sakti hai (universal approximation).
Training = wahi [gradient descent](../mathematics/calculus-optimization.md) + backprop.
Ek chhota network scratch se neeche demo me hai. Deep learning = bade networks, GPUs, bade
data par — [Part 05](../deep-learning/index.md) full module hai.

## 6. Comparison table — interview ready

| Algorithm | Type | Strengths | Weaknesses | Typical use |
|---|---|---|---|---|
| Linear Regression | Regression | Fast, interpretable | Linear only | Baselines, forecasting |
| Logistic Regression | Classification | Probabilities, fast | Linear boundaries | Intent/route classification |
| Decision Tree | Both | Interpretable | Overfits alone | Rule discovery |
| Random Forest | Both | Robust, feature importance | Big/slow inference | Tabular default |
| Gradient Boosting | Both | Best tabular accuracy | Tuning heavy | Ranking, latency models |
| K-Means | Clustering | Simple, scalable | k sensitivity | Embedding topic discovery |
| Neural Network | Both | Non-linear, representation learning | Data/compute hungry | Embeddings, LLMs |

## 7. Code demonstration — scikit-learn workflow + neural net from scratch

```python
# ml_algorithms_demo.py
# 1) sklearn workflow: classify "relevant vs not" for retrieval demo
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report

docs = [
    "neural network training gradient", "sql join query optimisation",
    "transformer attention mechanism", "postgres index btree",
    "embedding cosine similarity", "nosql document store mongodb",
    "backpropagation loss optimiser", "database transactions acid",
]
labels = [1, 0, 1, 0, 1, 0, 1, 0]   # 1 = AI/ML, 0 = database

X_train, X_test, y_train, y_test = train_test_split(
    docs, labels, test_size=0.25, random_state=42, stratify=labels
)
pipe = make_pipeline(TfidfVectorizer(), LogisticRegression())
pipe.fit(X_train, y_train)
print(classification_report(y_test, pipe.predict(X_test), zero_division=0))

# 2) Neural network from scratch: 1 hidden layer, XOR learn kare
import random

def sigmoid(z): return 1 / (1 + pow(2.718281828, -z))

X = [[0,0],[0,1],[1,0],[1,1]]
y = [0,1,1,0]          # XOR
W1 = [[random.uniform(-1,1) for _ in range(4)] for _ in range(2)]
b1 = [0.0]*4; W2 = [random.uniform(-1,1) for _ in range(4)]; b2 = 0.0
lr = 0.5

for epoch in range(20000):
    for xi, yi in zip(X, y):
        h = [sigmoid(sum(W1[i][j]*xi[i] for i in range(2)) + b1[j]) for j in range(4)]
        o = sigmoid(sum(W2[j]*h[j] for j in range(4)) + b2)
        d_o = (o - yi) * o * (1 - o)                      # output delta
        d_h = [d_o * W2[j] * h[j] * (1 - h[j]) for j in range(4)]
        for j in range(4):
            W2[j] -= lr * d_o * h[j]
            for i in range(2):
                W1[i][j] -= lr * d_h[j] * xi[i]
            b1[j] -= lr * d_h[j]
        b2 -= lr * d_o

for xi in X:
    h = [sigmoid(sum(W1[i][j]*xi[i] for i in range(2)) + b1[j]) for j in range(4)]
    o = sigmoid(sum(W2[j]*h[j] for j in range(4)) + b2)
    print(xi, "->", round(o, 3))
```

## 9. Line-by-line explanation

- `TfidfVectorizer()` — text ko sparse vectors me (bag-of-words weighting); [NLP chapter](../deep-learning/nlp-embeddings.md)
  me iski detail hai. `make_pipeline` — vectorizer + model ek object me (deployment hygiene:
  preprocessing bhi serialize hoti hai).
- `stratify=labels` — class proportions train/test me same rakhta hai (imbalance discipline).
- XOR demo deltas: `d_o = (o - yi) * o * (1 - o)` — sigmoid + cross-entropy/MSE derivative
  ka chain rule result; `d_h` backprop through W2.
- 20k epochs — chhota data, manual LR; real training me optimisers/schedules hote hain.

## 10. Execution aur 11. Expected output

```text
              precision    recall  f1-score   support
           0       1.00      1.00      1.00         1
           1       1.00      1.00      1.00         1
...
[0, 0] -> 0.001
[0, 1] -> 0.999
[1, 0] -> 0.999
[1, 1] -> 0.002
```

XOR learned — linear model ise kabhi nahi seekh sakta (non-linear separability), neural
network hidden layer se seekh leta hai. Yeh deep learning ki "power" ka minimal proof hai.
(sklearn output tumhare split pe depend karega.)

## 12. Practical application

- **Routing:** user queries ko fast LogisticRegression se route karo (simple vs complex →
  different models) — model routing [production chapter](../production-ai/reliability-observability.md).
- **Reranking:** boosting model over features (BM25 score, embedding sim, freshness).
- **Clustering:** embeddings par k-means → auto-organise knowledge base.
- **Baseline discipline:** har LLM feature ka ek classical-ML baseline rakhna — kabhi kabhi
  wo hi kaafi hota hai (cheaper, faster).

## 13. Common mistakes

- **Test set pe tune karna** — validation use karo.
- **Scaling skip karna** (linear/logistic/K-means) — distance/gradient based algorithms
  scaled features chahiye.
- **Trees ko unbounded depth** — max_depth/min_samples leaf se regularise.
- **K-means ko semantic samajhna** — embeddings ke bina k-means raw text par useless.

## 14. Performance aur security

- **Performance:** sklearn models CPU-fast; boosting training minutes-scale for millions
  rows; embeddings generation batching se speed up hota hai.
- **Security:** model inversion attacks — training data ke patterns leak ho sakte hain;
  sensitive domains me extra review ([security chapter](../production-ai/ai-security.md)).

## 15. Exercises

1. LogisticRegression ko imbalanced dataset pe test karo — accuracy vs F1 dekho.
2. K-Means (k=3) ko 30 mock embedding vectors pe chalao aur clusters print karo.
3. XOR network me hidden units 2 karke dekho — ab bhi seekhta hai? (Non-linearity capacity
   ka feel.)
4. Decision tree ko max_depth 2 vs None ke saath compare karo — overfitting live dekho.

**Answers:** 3 — 2 units me bhi chalta hai often, but 1 unit pe fail hota hai (capacity).
4 — depth-None tree training accuracy 1.0, test accuracy lower hoga.

## 16. Interview Questions

**Q1. Random Forest vs Gradient Boosting me difference?**
*Answer:* RF = independent trees in parallel, vote/average (variance reduction). GB =
sequential trees, har ek previous residuals ko fit karta hai (bias reduction, better
accuracy with tuning). RF robust default, GB best tabular performance.

**Q2. K-means ka working explain karo.**
*Answer:* Init k centroids → assign points to nearest (Euclidean) → recompute centroids as
means → repeat till convergence. Local optimum, init-sensitive (k-means++), k hyperparameter
(elbow/silhouette se choose).

**Q3. Neural network linear regression se better kyun hai complex data pe?**
*Answer:* Non-linear activations stack hone se non-linear decision boundaries/functions
represent hote hain; linear models sirf hyperplanes. Universal approximation theorem bade
networks ka theoretical backing hai. Trade-off yeh hai ki tabular datasets par shallow/medium tabular data me gradient-boosted trees (XGBoost/LightGBM) neural nets se faster aur interpretable rehte hain.

**Q4. LLM apps me classical ML kahan fit hota hai?**
*Answer:* Routing/classification, reranking feature models, cost/latency prediction,
anomaly detection, embeddings clustering for organisation — cheap-fast components around
expensive LLM calls. Ek lightweight TF-IDF + LogisticRegression router `<5ms` me trivial FAQs handle karke LLM spend aur tail latency dono heavily cut kar sakta hai.

## 17. Quick Revision

- Linear/logistic regression = baselines; trees/RF/GB = tabular workhorses.
- K-means = embedding clusters; scaling discipline.
- Neural net = non-linear function approximator; backprop se train.
- Har LLM feature ka classical baseline rakhna = engineering discipline.

## 18. Related Chapters

<div class="atlas-quiz" data-title="Quick Knowledge Check — Essential ML Algorithms">
  <div class="atlas-quiz-body"></div>
  <script type="application/json">
  {
    "questions": [
      {
        "q": "Tabular classification/regression datasets par Gradient Boosting (XGBoost/LightGBM) Random Forest se aksar better kyun perform karta hai?",
        "options": ["Har sequential tree pichle trees ke residual errors ko fix karta hai", "Wo sirf 1 tree banata hai", "Wo labels use nahi karta"],
        "answer": 0,
        "explain": "Boosting reduces bias sequentially by fitting residuals, while Random Forest reduces variance by averaging."
      }
    ]
  }
  </script>
</div>

- [Neural Networks](../deep-learning/neural-networks.md) — deep dive into nets
- [Vector Databases](../databases/vector-databases.md) — embeddings storage/search
- [Prompt Engineering](../generative-ai/prompt-engineering.md) — LLM-era "features"

## 19. References

- scikit-learn — [scikit-learn.org/stable/](https://scikit-learn.org/stable/) (verified 2026-12-18)
- XGBoost docs — [xgboost.readthedocs.io](https://xgboost.readthedocs.io/) (verified 2026-12-18)

## Flashcard Interview Q&As (Deep Review)

**Q5. Random Forest bagging vs Gradient Boosting (XGBoost/LightGBM) variance aur bias par kaise kaam karte hain?**
*Answer:* Bagging independent deep trees ko average karke variance kam karta hai aur parallelizable hai, jabki Boosting sequentially pichhle residuals fit karke bias kam karta hai par learning rate aur early stopping na ho toh overfit kar sakta hai. `[tags: ml, trees]`

**Q6. Support Vector Machines aur margin maximization high-dimensional sparse text features par effective kyun hain?**
*Answer:* SVM sirf decision boundary ke nearest support vectors par hinge loss optimize karta hai aur L2 regularization large feature dims par margin wide rakh kar generalization protect karta hai, though millions rows par kernel training O(N^2) slow ho jaati hai. `[tags: ml, classification]`

**Q7. K-Means clustering embeddings par chalate waqt Euclidean distance vs Cosine similarity issue kya hota hai?**
*Answer:* K-Means centroid averages aur Euclidean distances minimize karta hai; agar embeddings L2-normalized (`||v||=1`) hon toh squared Euclidean distance monotone relation se cosine distance ke equivalent ho jaata hai aur clusters semantically consistent bante hain. `[tags: ml, clustering]`

**Q8. Principal Component Analysis (PCA) embeddings reduce karne ke liye kab useful hai aur kya trade-off hai?**
*Answer:* PCA orthogonal linear projections se max variance directions preserve karta hai aur storage/index latency ghatata hai, par linear hone ki wajah se non-linear semantic manifolds distort ho sakte hain — Matryoshka native truncation zyada clean rehta hai. `[tags: ml, embeddings]`

**Q9. Confusion matrix se Precision, Recall aur F1-score business cost ke hisaab se kaise pick karte hain?**
*Answer:* False positive costly ho (e.g., wrong medical/legal assertion) toh high Precision aur threshold tuning prioritize karo; false negative costly ho (e.g., PII leak / fraud miss) toh Recall ya `F2` maximize karo instead of blind accuracy. `[tags: ml, metrics]`

**Q10. Hyperparameter search me Grid Search ke muqable Random Search / Optuna TPE better kyun hota hai?**
*Answer:* Grid search unimportant dimensions par wasted evaluations repeat karta hai jabki Random Search aur Bayesian TPE important parameters (jaise learning rate) par dense sampling karke same compute budget me better optima dhoondhte hain. `[tags: ml, tuning]`
