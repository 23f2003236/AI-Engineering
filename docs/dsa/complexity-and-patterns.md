---
title: Complexity & Patterns
---

# Complexity Analysis & Problem-Solving Patterns

## 1. Introduction

Interview me code se pehle **complexity** poochte hain — aur code ke baad bhi. Yeh chapter
Big-O ko intuitive banata hai aur un patterns ki catalogue deta hai jo 80% interview
problems me map karte hain.

## 2. Why does this exist?

"Differential diagnosis" jaisa: problem dekh kar correct approach instantly choose karna
= patterns ki fluency. Complexity analysis se: solution scale karega ya nahi (10 items vs
10M items) — yeh production engineering me bhi directly lagta hai (batch jobs, stream
processing).

## 3. Learning objectives

- Big-O formally + intuitively; best/average/worst
- Common complexity classes + Python structures ki actual costs
- Pattern catalogue: har pattern ka trigger + skeleton
- Recursion vs iteration tradeoffs

## 4. Prerequisites

[Python Data Structures](../python/data-structures.md).

## 5. Conceptual explanation

### Big-O — growth rate ka language

N badhne par operations ka growth. Constants chhodo, dominant term rakho:
`3n² + 100n + 500 → O(n²)`.

| Class | Name | Example | N=1M par feel |
|---|---|---|---|
| O(1) | Constant | dict lookup, list index | instant |
| O(log n) | Logarithmic | binary search, heap push | ~20 steps |
| O(n) | Linear | single pass | fast |
| O(n log n) | Linearithmic | sorting, heap top-k | ~1–2s |
| O(n²) | Quadratic | nested loops | slow (minutes) |
| O(2ⁿ) | Exponential | subset enumeration | impossible (n>25) |

**Best/average/worst:** quicksort worst O(n²) but average O(n log n); hash map worst O(n)
(collisions) but average O(1). Interview me assume-average + worst mention karo.

**Python ka actual cost table** (interview gold):

| Operation | Complexity |
|---|---|
| `list[i]`, `list.append` | O(1) |
| `list.insert(0, x)`, `in list` | O(n) |
| `list.sort` | O(n log n) |
| `dict/set` get/put/in | O(1) avg |
| `heapq.push/pop` | O(log n) |
| `deque` popleft/append | O(1) |
| slicing `a[b:c]` | O(k) copy |
| string concat in loop | O(n²) pattern — join use karo |

### Pattern catalogue — trigger → approach

| Pattern | Trigger (problem me kya dikhe) | Complexity |
|---|---|---|
| **Hashing** | "kya exist karta hai", counting, pairs-sum | O(n) |
| **Two pointers** | sorted array, pairs/triplets, in-place | O(n) |
| **Sliding window** | contiguous subarray/substring, "longest/smallest window" | O(n) |
| **Prefix sum** | range sums, subarray sum = k | O(n) |
| **Fast & slow pointers** | cycle detection, middle element | O(n) |
| **Monotonic stack** | next greater/smaller element | O(n) |
| **Binary search** | sorted data / monotonic answer ("minimum capacity to...") | O(log n) |
| **Intervals** | merge/overlap scheduling | O(n log n) |
| **Heap** | top-k, k-th largest, streaming median | O(n log k) |
| **BFS/DFS** | grid/graph reachability, levels | O(V+E) |
| **Topological sort** | dependencies/ordering | O(V+E) |
| **Union-Find** | connectivity groups, cycle in undirected | O(n α(n)) |
| **Backtracking** | all combinations/permutations, puzzles | exponential |
| **DP** | "min/max cost", overlapping subproblems, choices | O(n·states) |

Interview script: (1) problem paraphrase karo, (2) brute force + complexity bolo,
(3) bottleneck identify (kya O(n²) hai?), (4) pattern map, (5) edge cases, (6) code,
(7) complexity justify.

### Recursion vs iteration

Recursion = clean for tree/graph/divide-conquer; risk = stack depth (Python ~1000) —
deep recursion ko iterative stack me convert karo. Backtracking inherently recursive;
DP top-down (memo) vs bottom-up (table) — space me bottom-up often better.

## 6. Internal working

Big-O machine-level reality: cache locality (array vs linked list traversal speed),
hash rehashing amortisation, Python ka interpreter overhead (constants bahut bade) —
complexity class phir bhi best predictor.

## 7. Visual explanation

```text
Growth curves (n vs operations):

  O(1) ──────────────────────────── flat
  O(log n) ──_____                  barely rises
  O(n) ────────────────            linear
  O(n log n) ──────────_––         slightly steeper
  O(n²) ───────┐
               │  steep climb
  O(2ⁿ) ┐
        │ vertical wall
```

## 8. Code demonstration — pattern showcase (3 classics)

```python
# patterns_demo.py — hashing, two pointers, sliding window

def two_sum(nums: list[int], target: int) -> tuple[int, int] | None:
    """Hashing: O(n) — value → index map."""
    seen: dict[int, int] = {}
    for i, x in enumerate(nums):
        if target - x in seen:
            return seen[target - x], i
        seen[x] = i
    return None

def is_palindrome(s: str) -> bool:
    """Two pointers: O(n) — inward scan."""
    l, r = 0, len(s) - 1
    while l < r:
        if s[l] != s[r]:
            return False
        l += 1; r -= 1
    return True

def longest_unique_substring(s: str) -> int:
    """Sliding window: O(n) — shrink on duplicate."""
    last: dict[str, int] = {}
    best = start = 0
    for end, ch in enumerate(s):
        if ch in last and last[ch] >= start:
            start = last[ch] + 1
        last[ch] = end
        best = max(best, end - start + 1)
    return best

if __name__ == "__main__":
    print(two_sum([2, 7, 11, 15], 9))            # (0, 1)
    print(is_palindrome("atlas selta"))          # False
    print(longest_unique_substring("abcabcbb"))  # 3 ("abc")
```

Expected output: `(0, 1)` `False` `3`.

## 9. Common mistakes

- **O(1) assume karna bina structure ke** — `in list` O(n) hai.
- **Worst-case ignore** — hash collisions, sorted-input requirement for two pointers.
- **Pattern force karna** — har problem DP nahi hoti; pehle simpler pattern check.
- **Recursion depth blind spot** — Python limit; iterative fallback.

## 10. Exercises (condensed with answers)

1. `two_sum` ka sorted-array variant two pointers se — O(n) time O(1) space.
2. Prefix sum: `range_sum(nums, l, r)` — O(1) per query after O(n) build.
3. Monotonic stack: "next greater temperature" problem — O(n).
4. Binary search on answer: "minimum eating speed (Koko bananas)" — O(n log max).

**Answers:** 2 — `prefix[i+1]-prefix[l]`; 3 — stack of indices, pop while smaller;
4 — feasibility check per candidate speed, binary search over 1..max(piles).

## 11. Interview Questions (condensed)

**Q1. O(n log n) kya hota hai — example ke saath?** — Sorting; mergesort's divide +
linear-merge recurrence; Python `sorted` Timsort O(n log n) worst.

**Q2. Hash map worst case?** — O(n) collisions (adversarial); Python uses SipHash
randomisation to mitigate; load factor resize amortises average O(1).

**Q3. Sliding window kab valid?** — Contiguous + monotonic property (window expand/
shrink me invariant maintain ho — e.g., no-duplicates, sum ≤ k).

## 12. Quick Revision

- Complexity = growth; Python structure costs yaad rakho.
- Pattern catalogue: trigger → skeleton → complexity.
- Interview script: brute → bottleneck → pattern → edges → code → justify.

## 13. Related Chapters & References

<div class="atlas-quiz" data-title="Quick Knowledge Check — DSA Patterns">
  <div class="atlas-quiz-body"></div>
  <script type="application/json">
  {
    "questions": [
      {
        "q": "Contiguous subarray me 'longest substring without repeating characters' solve karne ka optimal pattern kaunsa hai?",
        "options": ["Sliding window + hash map/set — O(n)", "Nested brute force — O(n²)", "Topological sort"],
        "answer": 0,
        "explain": "Sliding window right pointer se expand aur duplicate aane par left pointer se shrink karke O(n) me solve karta hai."
      },
      {
        "q": "Stream me se top-k largest elements maintain karne ki optimal time complexity per element kya hai?",
        "options": ["O(log k) using a min-heap of size k", "O(n log n) sorting every step", "O(k²)"],
        "answer": 0,
        "explain": "Size-k min-heap root par kth-largest rakhta hai; naye element ko compare/replace karne me O(log k) lagta hai."
      }
    ]
  }
  </script>
</div>

- [Core Data Structures](core-data-structures.md) → [Practice Problems](practice-problems.md)

**References** (verified 2026-12-18): Python TimeComplexity wiki —
[wiki.python.org/moin/TimeComplexity](https://wiki.python.org/moin/TimeComplexity);
CP-algorithms — [cp-algorithms.com](https://cp-algorithms.com/)

## Flashcard Interview Q&As (Deep Review)

**Q4. Sliding Window variable vs fixed size pattern subarrays/substrings par O(N^2) ko O(N) kaise banata hai?**
*Answer:* Right pointer expand aur left pointer shrink sirf valid/invalid monotonic constraint par aage badhte hain; har element poore loop me at most 2 baar visit hota hai isliye amortized complexity strict O(N) rehti hai. `[tags: dsa, sliding-window]`

**Q5. Two Pointers technique kab Hash Map se space O(N) -> O(1) bachati hai aur kya prerequisite hai?**
*Answer:* Jab array sorted ho ya symmetric palindrome/partition scan chal raha ho toh opposite/fast-slow pointers O(1) auxiliary space me solve karte hain; unsorted index lookup me Hash Map O(N) lagana padta hai. `[tags: dsa, two-pointers]`

**Q6. Binary Search 'Search on Answer Space' pattern ('min capacity in D days') kaise recognize karte hain?**
*Answer:* Jab direct array index nahi balki koi feasibility predicate `can_finish(mid)` monotonic ho (`False, False, True, True`) tab min valid threshold O(log(Range) * check_cost) me nikal aata hai. `[tags: dsa, binary-search]`

**Q7. Monotonic Stack 'Next Greater Element' ya histogram problems ko O(N) me kaise solve karta hai?**
*Answer:* Stack elements strict increasing/decreasing order maintain karte hain — har element ek hi baar push aur ek hi baar pop hota hai jab apna boundary answer milta hai, jisse nested scan eliminate ho jaata hai. `[tags: dsa, stack]`

**Q8. Merge Sort vs Quick Sort worst-case time, stability, aur space complexity me kaise compare hote hain?**
*Answer:* Merge Sort guaranteed O(N log N) aur stable sorting deta hai par O(N) extra buffer leta hai; Quick Sort in-place O(log N) stack par avg fast hai par bad pivot par O(N^2) gir sakta hai unless randomized/Timsort hybrid ho. `[tags: dsa, sorting]`

**Q9. Top-K frequent or Top-K closest RAG chunks ke liye `heapq` vs Full Sort complexity gap kab matter karta hai?**
*Answer:* N=100,000 chunks me se `K=10` nikalne par full sort `O(N log N)` leta hai jabki min-heap of size K `O(N log K)` time aur `O(K)` extra memory me exact top-K maintain karta hai — streaming data par heap only viable choice hai. `[tags: dsa, heaps]`

**Q10. Amortized O(1) dynamic array (`Python list.append`) aur worst-case O(N) resize spike me kya relation hai?**
*Answer:* Capacity geometric ratio (~1.125x–2x) se grow hone par N appends me total copy work <= 2N rehta hai (amortized O(1)), though single resize millisecond latency spike kar sakta hai real-time tight loops me. `[tags: dsa, arrays]`

**Q11. Greedy algorithms kab optimal fail hokar Dynamic Programming maangte hain?**
*Answer:* Greedy sirf tab work karta hai jab greedy-choice property aur optimal substructure hold kare (e.g., interval scheduling); agar current choice future subproblem compatibility bigaade (0/1 Knapsack, Coin Change general) toh DP required hai. `[tags: dsa, dp]`
