---
title: ML Foundations
---

# Machine Learning Foundations — Concepts jo AI Engineering me roz lagte hain

## 1. Introduction

AI Engineer ke roop me tum models **train** nahi karoge (usually), lekin ML ka core vocabulary
aur concepts daily use honge: kya RAG retrieval "accuracy" hai? Kya yeh classifier overfit
hai? Kya tumhara eval set representatiive hai? Is chapter me ML ke essentials — tabular ML
world se lekar LLM evaluation tak — sab practical angle se cover karte hain.

## 2. Why does this exist?

Ek RAG system "kaam kar raha hai" bolna easy hai. Lekin production me poocha jaayega: kitna
accurate? Kaunse questions fail? Latency/cost ka tradeoff? Yeh answers ML evaluation concepts
se aate hain. Jo banda "it feels good" se aage nahi ja pata, wo AI Engineer nahi — prompt
dabbler hai.

## 3. Learning objectives

- Supervised vs unsupervised learning — decision boundaries
- Classification vs regression, clustering
- Train/test/validation split, cross-validation
- Overfitting/underfitting, bias-variance tradeoff, **data leakage**
- Evaluation metrics: accuracy, precision, recall, F1, RMSE — kab kya
- Feature engineering basics + hyperparameter tuning

## 4. Prerequisites

[Maths chapters](index.md) — probability + optimization basics.

## 5. Conceptual explanation

### Supervised vs unsupervised

- **Supervised:** labelled data `(input, correct_output)` — spam detection, house price
  prediction. Model mapping seekhta hai.
- **Unsupervised:** bina labels ke structure dhoondhna — clustering (customer segments),
  dimensionality reduction. K-means classic example hai.
- AI Engineering connection: **embeddings unsupervised representation learning** hain —
  unse similar text clusters naturally ban jaate hain (topic discovery in documents).

### Classification vs regression

- **Classification:** discrete categories — "is this document relevant to query?" (yes/no).
- **Regression:** continuous value — "kitna latency badhega is prompt length se?" Metrics
  different hote hain (accuracy/F1 vs MAE/RMSE).

### Train/test/validation — sacred separation

```text
Data:  [ 70% train | 15% validation | 15% test ]
        ↑ learning    ↑ tuning (thresholds, HPs)   ↑ final, untouched
```

- **Train:** model isse seekhta hai.
- **Validation:** hyperparameters/thresholds tune karte ho — model indirectly isse dekh raha
  hai.
- **Test:** final honest measurement — **sirf ek baar** use karo.

**Data leakage** = test information training me chal jaana. Classic AI-engineering example:
retrieval evaluation me aise chunks ko index me rakhna jo test questions ke answers directly
contain karte hain, phir 95% retrieval accuracy celebrate karna. Split **time-based** hona
bhi often better hai (production me future data hi aata hai).

### Cross-validation

K-fold CV: data ko k folds me todo, har fold ek baar test bano, baaki train. 5-fold se
stability milta hai chhote datasets par. Time-series me time-aware CV use hota hai.

### Overfitting, underfitting, bias-variance

- **Overfitting:** training par perfect, naya data par ganda — model noise memorise kar
  gaya. Signals: train loss ↓↓, val loss ↑.
- **Underfitting:** dono par hi weak — model too simple.
- **Bias-variance tradeoff:** simple models high-bias (underfit), complex models
  high-variance (overfit). Sweet spot middle me.

LLM world ka analogy: prompt me 3 examples diye jo pattern me sab identical hain — model
sirf wohi pattern follow karega (overfit to prompt). Diverse examples do → generalisation
better.

### Metrics — accuracy ka trap

Imbalanced data me accuracy misleading hai: 99% "not fraud" data par "sab not-fraud" model
ka accuracy 99% hai, usefulness zero.

```text
             Predicted
             Pos     Neg
Actual Pos   TP      FN      ← FN = missed frauds (dangerous)
       Neg   FP      TN      ← FP = false alarm (annoying)
```

- **Precision** = TP/(TP+FP) — "jo predict kiya, kitna sahi tha?"
- **Recall** = TP/(TP+FN) — "sab actual positives me kitne pakde?"
- **F1** = harmonic mean — balance.
- **Kab kya:** fraud/cancer detection → recall priority; spam filter → precision priority
  (important mail spam me na jaye).

**RAG evaluation connection:** retrieval precision@k = "top-k me kitne chunks relevant
the"; recall@k = "sab relevant chunks me kitne top-k me the". Yeh same concepts hain —
[rag evaluation chapter](../rag/evaluation-production.md) me formally use karenge.

### Feature engineering + hyperparameter tuning

Features = model ko diya gaya input representation. ML me: dates ko weekday/day-of-month
me todna, text ko TF-IDF me badalna. LLM era me "features" = context, examples, retrieved
chunks — **prompt engineering feature engineering hai.** Hyperparameters (learning rate,
depth, k) = tum set karte ho, model seekhta nahi — **grid search/random search/Optuna**
se tune hoti hain.

## 6. Internal working

Metrics ka mathematical base probability me hai (Bernoulli trials, confusion matrix = joint
distribution). Baseline models kabhi underestimate mat karo — "majority class" aur "random"
baseline ke khilaf compare karna hi tumhare model ki asli value batata hai.

## 7. Visual explanation

```text
Underfit            Good fit            Overfit
~ ~ ~ ~             ●                   ●
●   ●               ●●  ●●●             ●
(linear fit,        (smooth curve)      (weird wiggly curve through
 misses pattern)                        every point, incl. noise)
Train err: high     low                 ~0
Test err:  high     low                 HIGH ← tell-tale sign
```

## 8. Code demonstration — metrics from scratch

```python
# metrics_demo.py — confusion matrix se metrics (no sklearn needed)
def confusion(y_true: list[int], y_pred: list[int]) -> dict[str, int]:
    tp = sum(1 for t, p in zip(y_true, y_pred) if t == 1 and p == 1)
    fp = sum(1 for t, p in zip(y_true, y_pred) if t == 0 and p == 1)
    fn = sum(1 for t, p in zip(y_true, y_pred) if t == 1 and p == 0)
    tn = sum(1 for t, p in zip(y_true, y_pred) if t == 0 and p == 0)
    return {"tp": tp, "fp": fp, "fn": fn, "tn": tn}

def metrics(cm: dict[str, int]) -> dict[str, float]:
    tp, fp, fn = cm["tp"], cm["fp"], cm["fn"]
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return {"precision": precision, "recall": recall, "f1": f1}

if __name__ == "__main__":
    y_true = [1, 0, 1, 1, 0, 1, 0, 0]
    y_pred = [1, 0, 0, 1, 0, 1, 1, 0]
    cm = confusion(y_true, y_pred)
    print(cm)
    print(metrics(cm))
```

## 9. Line-by-line explanation

- `zip(y_true, y_pred)` — dono lists ko pair karta hai; per-sample comparison.
- Guard clauses (`if tp + fp else 0.0`) — zero-division protection; edge cases me metrics
  defined na ho to 0 reasonable convention hai (explicitly document karo).
- F1 harmonic mean hai — arithmetic mean nahi; extreme values (0 precision) F1 ko 0 kar
  dete hain.

## 10. Execution aur 11. Expected output

```text
{'tp': 3, 'fp': 1, 'fn': 1, 'tn': 3}
{'precision': 0.75, 'recall': 0.75, 'f1': 0.75}
```

## 12. Practical application

- **RAG eval:** precision@5/recall@10 retrieval ke liye; faithfulness/answer-relevance
  generation ke liye.
- **Prompt A/B testing:** validation set + metrics + statistical significance —
  [Prompt Engineering](../generative-ai/prompt-engineering.md) me formal process.
- **Classification tasks:** intent detection, ticket routing, relevance filtering —
  production AI apps ke common components.

## 13. Common mistakes

- **Test set repeatedly use karna** — indirectly overfitting to test; hold-out strict rakho.
- **Accuracy on imbalanced data** — precision/recall/F1 ya PR-AUC dekho.
- **Leakage via features** — post-outcome features (e.g., "account closed" predicting churn).
- **Baselines skip karna** — simple heuristic ke khilaf compare karna zaroori hai.

## 14. Performance aur security

- **Performance:** metric computation O(n) hai — trivial; bottleneck eval generation hota
  hai (LLM calls) — parallelise + cache karo.
- **Security:** eval data bhi sensitive ho sakta hai (PII) — access control + anonymisation;
  eval results se model behavior reverse-engineering sochna.

## 15. Exercises

1. Upar wale functions ko use karke ek scenario banao jahan precision high, recall low ho.
2. 100-sample imbalanced dataset (95% negative) mock karo aur "all-negative" classifier ka
   accuracy vs F1 compute karo.
3. Time-based split vs random split ka difference ek example se justify karo.
4. RAG eval design: 30 questions likho apne domain ke, retrieval precision@5 manually
   measure karo.

**Answers:** 2 — accuracy 0.95, F1 = 0 (zero positives caught) — accuracy ka trap live. 3 —
time-based: future data distribution shift capture karta hai (drift testing). 4 — rubric
pehle likho: "relevant chunk = answer ka source ho sakta hai".

## 16. Interview Questions

**Q1. Precision vs recall — product decisions kaise?**
*Answer:* Precision = cost of false alarms; recall = cost of misses. Moderator tool → high
precision (human reviewers fatigue); security alerting → high recall (missed threat
expensive). Threshold tuning se tradeoff adjust hota hai.

**Q2. Data leakage ka example AI Engineering me?**
*Answer:* Eval questions ke answer chunks index me pre-test se present ho ke retrieval eval
ko inflate karna; ya fine-tune data me test questions ka hona. Prevention: strict splits +
data lineage tracking.

**Q3. Overfitting ko diagnose aur fix kaise karein?**
*Answer:* Diagnose: train vs validation gap. Fix: more data, regularisation (dropout,
weight decay), simpler model, early stopping, data augmentation. LLM prompts ka equivalent:
diverse few-shot examples. Kabhi training+validation merge karke global scaler fit mat karo — data leakage fake high CV score dekar production me silent accuracy collapse karata hai.

**Q4. Cross-validation kab skip karna chahiye?**
*Answer:* Large datasets par (single hold-out statistically sufficient) ya time-series/
streaming me jahan future-data simulation invalid hota hai — wahan time-aware CV. Grouped user/session data par random KFold leakage kar sakta hai (`GroupKFold` use karo), aur giant pretraining runs par held-out benchmark validation standard hai.

## 17. Quick Revision

- Supervised (labels) vs unsupervised (structure); classification vs regression.
- Split discipline: train/val/test + no leakage.
- Metrics: precision (false alarms), recall (misses), F1 (balance); accuracy trap.
- Overfitting = memorisation; diverse data/examples = generalisation.
- Prompt engineering = feature engineering of the LLM era.

## 18. Related Chapters

<div class="atlas-quiz" data-title="Quick Knowledge Check — ML Foundations">
  <div class="atlas-quiz-body"></div>
  <script type="application/json">
  {
    "questions": [
      {
        "q": "Imbalanced fraud dataset (99% normal, 1% fraud) par accuracy=99% kyun misleading ho sakti hai?",
        "options": ["Har sample ko normal bolne wala dummy model bhi 99% accuracy paa lega", "Accuracy negative ho jaati hai", "Train split test se bada hota hai"],
        "answer": 0,
        "explain": "Imbalanced data par Precision, Recall, F1, aur PR-AUC real performance dikhate hain."
      },
      {
        "q": "Scaling/normalization ko train+test split se PEHLE fit karne par kaunsi galti hoti hai?",
        "options": ["Data leakage", "Underfitting", "Gradient explosion"],
        "answer": 0,
        "explain": "Test set ke mean/std training me leak ho jaate hain; hamesha split ke baad sirf train set par fit karo."
      }
    ]
  }
  </script>
</div>

- [Essential Algorithms](essential-algorithms.md) — classic models
- [RAG Evaluation & Production](../rag/evaluation-production.md) — metrics ka full use
- [Reliability & Observability](../production-ai/reliability-observability.md) — online eval

## 19. References

- scikit-learn user guide (metrics) — [scikit-learn.org/stable/modules/model_evaluation.html](https://scikit-learn.org/stable/modules/model_evaluation.html) (verified 2026-12-18)
- Google ML crash course — [developers.google.com/machine-learning/crash-course](https://developers.google.com/machine-learning/crash-course) (verified 2026-12-18)
