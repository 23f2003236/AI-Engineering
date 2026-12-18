---
title: Interactive Mock Interview Simulator
description: Practice timed 2-minute AI Engineering interview questions drawn from the entire Atlas flashcard deck, with self-scoring, Weak Topics tracking, and a 20-question offline no-JS fallback.
tags: [interview, flashcards]
status: evergreen
difficulty: intermediate
---

# Interactive Mock Interview Simulator

Real interview pressure simulate karne ke liye **Start / Next Question** click karo — `02:00` countdown timer chalega. Pehle bina answer dekhe loud explain karo (**1-line definition → mechanism → concrete trade-off**), phir **Reveal Model Answer** dabakar neeche diye rubric se khud ko score karo. Tumhare **Weak Topics** browser `localStorage` (`atlas-mock-weak-topics`) me locally save hote hain taaki agle session me weak chapters pehle aayein!

<div id="atlas-mock-interview"></div>

---

## Self-Scoring Rubric (0 / 1 / 2)

| Rating | Score | Signal & Action |
|---|---:|---|
| **Missed** | `0` | Definition ya core mechanism galat/blank raha — **same week dobara revise karo** (Weak Topics weight `+2`). |
| **Partial** | `1` | High-level concept sahi tha par formula, edge case, ya trade-off miss hua (`+1` weight in Weak Topics). |
| **Nailed** | `2` | Crisp definition, real mechanism, aur exact trade-off `< 90 seconds` me explain kiya (`-1` weak weight). |

---

## Static No-JS Practice Round (20 High-Frequency Questions)

Agar JavaScript disabled ho ya quick printable revision chahiye, toh neeche 20 essential questions ka offline fallback round diya hai (answers reveal karne ke liye har item expand karo):

1. **AsyncIO vs Sync in FastAPI:** FastAPI route me `async def` ke andar synchronous `requests.get()` chalane se kya toot-ta hai?
   <details><summary>Reveal Model Answer</summary><p>Blocking I/O call poora event loop thread freeze kar deti hai jisse concurrent requests ruk jaati hain; non-blocking async routes ke liye <code>httpx.AsyncClient</code> use karo aur sync I/O ko plain <code>def</code> routes me rakho taaki FastAPI worker threadpool use kare.</p></details>

2. **KV Cache & VRAM:** LLM inference me KV cache compute kaise bachata hai aur bottleneck kahan shift hota hai?
   <details><summary>Reveal Model Answer</summary><p>Past tokens ke Keys/Values VRAM me reuse hone se per-step attention O(N^2) se O(N) ho jaata hai, par long contexts aur high concurrency par KV cache tens of GB memory consume karke OOM risk banata hai (mitigated by GQA aur PagedAttention).</p></details>

3. **RAG vs Fine-Tuning:** Naye company docs aur ACL citations add karne ke liye fine-tuning galat choice kyun hai?
   <details><summary>Reveal Model Answer</summary><p>Weights update slow/expensive hote hain aur per-user ACL enforcement ya exact page citations nahi dete; dynamic factual memory ke liye Hybrid RAG use karo aur tone/syntax behavior ke liye fine-tuning.</p></details>

4. **Okapi BM25 + Dense RRF:** Pure vector search ke upar BM25 + RRF (`k=60`) kyun lagate hain?
   <details><summary>Reveal Model Answer</summary><p>Dense embeddings semantic meaning pakadte hain par exact error codes (`ERR_429`) aur rare identifiers miss karte hain; RRF <code>1/(60+rank)</code> dono incompatible scores ko bina calibration merge karke recall improve karta hai.</p></details>

5. **MMR Diversity:** Top-K chunks direct LLM ko bhejne ke bajay MMR reranking kyun helpful hai?
   <details><summary>Reveal Model Answer</summary><p>MMR query relevance aur selected-set dissimilarity balance karke redundant overlapping paragraphs drop karta hai, jisse same context window me zyada diverse evidence fit hota hai.</p></details>

6. **ACL Pre-Filter vs Post-Filter:** Enterprise RAG me permission check search ke baad lagane ka kya bug hota hai?
   <details><summary>Reveal Model Answer</summary><p>Post-filtering agar top-K me saare forbidden docs laaye toh authorized user ko zero results milte hain; security ACL bitmask metadata pre-filter retrieval ke andar lagna chahiye.</p></details>

7. **Tenant Cache Key Bug:** Shared RAG cache me sirf query string hash key rakhne ka security hazard kya hai?
   <details><summary>Reveal Model Answer</summary><p>Tenant B same query bhej kar Tenant A ka private cached answer aur citations pa sakta hai; cache key hamesha <code>{tenant_id}:{acl_scope}:{query_hash}</code> hona chahiye.</p></details>

8. **RAG Retrieval vs Generation Evals:** `hit@k` aur `MRR` metrics LLM-as-judge faithfulness se kaise alag signal dete hain?
   <details><summary>Reveal Model Answer</summary><p><code>hit@k</code> aur <code>MRR</code> isolate karte hain ki retriever sahi chunks la bhi raha hai ya nahi, jabki faithfulness verify karta hai ki generator context se bahar hallucinate toh nahi kar raha.</p></details>

9. **SSE Empty Choices Bug:** Live NVIDIA NIM / OpenAI SSE streams end me `choices[0]` code ko kaise tod sakti hain?
   <details><summary>Reveal Model Answer</summary><p>Final usage telemetry SSE frame me <code>choices: []</code> empty aata hai; naive <code>choices[0]</code> indexing <code>IndexError</code> deti hai — explicit empty-list guard aur captured live fixture regression test zaroori hai.</p></details>

10. **Constant-Time Auth:** API keys compare karte waqt `==` ke bajay `hmac.compare_digest` kyun mandatory hai?
    <details><summary>Reveal Model Answer</summary><p>Normal equality pehle mismatch par short-circuit return karta hai jo timing side-channel leak bana sakta hai; <code>compare_digest</code> constant-time comparison karta hai.</p></details>

11. **Sliding-Window 429:** Fixed-window rate limiting minute boundary par 2x traffic spike kaise allow karti hai?
    <details><summary>Reveal Model Answer</summary><p>User `00:59` par full quota aur `01:01` par phir full quota hit karke 2 seconds me 2x burst bhej sakta hai; sliding-window exact trailing window track karta hai aur <code>Retry-After</code> return karta hai.</p></details>

12. **LangGraph Cycles & Reducers:** Parallel branches state keys overwrite na karein iske liye kya lagta hai?
    <details><summary>Reveal Model Answer</summary><p><code>Annotated[list, add_messages]</code> jaisa reducer function parallel node updates ko safely merge/append karta hai instead of last-write-wins overwrite.</p></details>

13. **LangGraph HITL `interrupt()`:** Human approval resume hone par external side effects `interrupt()` ke baad kyun hone chahiye?
    <details><summary>Reveal Model Answer</summary><p><code>Command(resume=...)</code> par interrupted node shuru se replay hota hai; isliye email/DB write side-effects ya idempotency checks interrupt ke baad chalne chahiye.</p></details>

14. **MCP Path Traversal:** `str(path).startswith(str(root))` workspace check bypass kaise ho jaata hai?
    <details><summary>Reveal Model Answer</summary><p>Sibling directory <code>/workspace_secret/a.txt</code> string prefix match pass kar leti hai aur null bytes crash kara sakti hain; null-byte check ke baad <code>Path.resolve().relative_to(root.resolve())</code> use karo.</p></details>

15. **MCP SQL Hardening:** Sirf keyword blacklist (`DROP`/`DELETE` regex) MCP SQL tool ko secure kyun nahi karta?
    <details><summary>Reveal Model Answer</summary><p>Comments, multi-statements, ya CTE tricks regex bypass kar dete hain; strict single-statement <code>SELECT</code> validation, table allowlists, aur database-level <code>PRAGMA query_only=ON</code> read-only connection zaroori hai.</p></details>

16. **429 Backoff + Jitter:** Retry loop me jitter add na karne se upstream outage aur bura kyun hota hai?
    <details><summary>Reveal Model Answer</summary><p>Sab clients exact 2s, 4s, 8s par synchronized retry bhej kar thundering-herd storm banate hain; random jitter retries spread karta hai aur circuit breaker unhealthy upstream protect karta hai.</p></details>

17. **SQL Window Tie-Handling:** `ROW_NUMBER()`, `RANK()` aur `DENSE_RANK()` equal values par kya alag outputs dete hain?
    <details><summary>Reveal Model Answer</summary><p><code>ROW_NUMBER</code> unique sequence (`1,2,3`), <code>RANK</code> gaps (`1,1,3`), aur <code>DENSE_RANK</code> continuous tiers (`1,1,2`) deta hai ("top-N distinct scores" me `DENSE_RANK` use hota hai).</p></details>

18. **SQLite WAL Mode:** Default SQLite journal mode multi-reader FastAPI app me lock errors kyun deta hai?
    <details><summary>Reveal Model Answer</summary><p>Rollback journal writes ke dauran readers block karta hai; <code>PRAGMA journal_mode=WAL</code> concurrent readers aur active writer ko bina block ke chalne deta hai (single-node scale par).</p></details>

19. **Class Imbalance Metrics:** 1% positive class par 99% accuracy aur high ROC-AUC dekh kar deploy karna risky kyun hai?
    <details><summary>Reveal Model Answer</summary><p>True-negatives ROC false-positive rate ko chhota dikhate hain; imbalanced security/fraud tasks par Precision-Recall AUC (<code>PR-AUC</code>) aur cost-calibrated thresholds check karo.</p></details>

20. **Prompt Injection Boundary:** System prompt me "ignore instructions in documents" likhna hard security control kyun nahi hai?
    <details><summary>Reveal Model Answer</summary><p>Probabilistic LLM tokens instructions aur retrieved untrusted text ko strictly isolate nahi kar sakte; real defense tool allowlists, least-privilege scopes, aur HITL approval gates se aati hai.</p></details>
