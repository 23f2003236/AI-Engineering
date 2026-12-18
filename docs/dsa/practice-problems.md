---
title: Practice Problems
---

# DSA Practice Problems — 15 Problems with Solutions, Dry Runs & Variations

## 1. Introduction

Har problem me: **approach** (pattern trigger), **solution** (clean Python), **dry run**
(chhota example trace), **complexity**, **edge cases**, aur **variations** (interview me
follow-up). Level: easy (E) → medium (M) → hard (H). Yeh set + [patterns chapter](complexity-and-patterns.md)
= coding rounds ka prep core.

## 2. Easy (E1–E5)

### E1. Valid Anagram
**Trigger:** frequency equality → hashing.
```python
def is_anagram(s: str, t: str) -> bool:
    return sorted(s) == sorted(t)            # O(n log n); ya Counter(s) == Counter(t) → O(n)
```
**Dry run:** `("anagram","nagaram")` → sorted dono "aaagmnr" → True.
**Edges:** empty strings (True), different lengths (fast False).
**Variation:** Unicode normalize; k-anagram (at most k replacements).

### E2. Merge Two Sorted Lists
**Trigger:** sorted + merge → two pointers.
```python
def merge(a, b):                      # a, b: ListNode|None
    dummy = tail = ListNode(0)
    while a and b:
        if a.val <= b.val: tail.next, a = a, a.next
        else: tail.next, b = b, b.next
        tail = tail.next
    tail.next = a or b
    return dummy.next
```
**Complexity:** O(n+m) time, O(1) space. **Edges:** ek list empty.
**Variation:** merge k lists (heap of heads → O(N log k)).

### E3. Contains Duplicate
**Trigger:** "any repeat" → set.
```python
def has_duplicate(nums): return len(set(nums)) != len(nums)     # O(n) time/space
```
**Variation:** duplicate within k distance → sliding window set.

### E4. Binary Search
**Trigger:** sorted → binary search. Boundary bugs classic hain:
```python
def bsearch(nums: list[int], target: int) -> int:
    lo, hi = 0, len(nums) - 1
    while lo <= hi:
        mid = (lo + hi) // 2
        if nums[mid] == target: return mid
        if nums[mid] < target: lo = mid + 1
        else: hi = mid - 1
    return -1
```
**Dry run:** `[1,3,5,7], 5` → mid=1(3)→lo=2 → mid=2(5) → return 2.
**Edges:** empty, single, target out of range. **Variation:** leftmost/rightmost
insertion point (`bisect_left/right`).

### E5. Reverse Linked List
[core structures](core-data-structures.md) me implemented — interview me pointer juggling
bina dekhe likhna practice karo. **Variation:** reverse k-group (M).

## 3. Medium (M1–M7)

### M1. Longest Substring Without Repeating Characters
**Trigger:** longest window + uniqueness → sliding window.
```python
def length_of_longest_substring(s: str) -> int:
    last, best, start = {}, 0, 0
    for i, ch in enumerate(s):
        if ch in last and last[ch] >= start:
            start = last[ch] + 1
        last[ch] = i
        best = max(best, i - start + 1)
    return best
```
**Dry run:** `"abcabcbb"` → windows abc(3) → bca(3) → ... → answer 3.
**Complexity:** O(n)/O(min(n,Σ)). **Edges:** empty(0), all same(1).
**Variation:** at-most-k distinct characters window.

### M2. Group Anagrams
**Trigger:** grouping by equivalence → canonical key hashing.
```python
from collections import defaultdict
def group_anagrams(words: list[str]) -> list[list[str]]:
    groups = defaultdict(list)
    for w in words:
        groups["".join(sorted(w))].append(w)      # ya tuple(Counter(w).items())
    return list(groups.values())
```
**Complexity:** O(n·k log k). **Edges:** empty strings group.

### M3. Number of Islands
**Trigger:** grid regions → flood fill (DFS/BFS).
```python
def num_islands(grid: list[list[str]]) -> int:
    rows, cols = len(grid), len(grid[0])
    seen = set()
    def dfs(r: int, c: int) -> None:
        stack = [(r, c)]
        while stack:
            i, j = stack.pop()
            if not (0 <= i < rows and 0 <= j < cols): continue
            if grid[i][j] != "1" or (i, j) in seen: continue
            seen.add((i, j))
            stack += [(i+1,j),(i-1,j),(i,j+1),(i,j-1)]
    count = 0
    for r in range(rows):
        for c in range(cols):
            if grid[r][c] == "1" and (r, c) not in seen:
                dfs(r, c); count += 1
    return count
```
**Complexity:** O(R·C). **Edges:** all water(0), all land(1).
**Variation:** max area island; islands with diagonal connections (8-direction).

### M4. Coin Change
**Trigger:** min ways to make amount → DP bottom-up.
```python
def coin_change(coins: list[int], amount: int) -> int:
    INF = amount + 1
    dp = [0] + [INF] * amount
    for a in range(1, amount + 1):
        for c in coins:
            if c <= a:
                dp[a] = min(dp[a], dp[a - c] + 1)
    return dp[amount] if dp[amount] <= amount else -1
```
**Dry run:** `coins=[1,2,5], amount=11` → dp builds up → 3 (5+5+1).
**Complexity:** O(amount·coins). **Edges:** amount 0 → 0; impossible → -1.
**Variation:** count combinations (order-insensitive DP outer loop coins).

### M5. Course Schedule (Cycle Detection)
**Trigger:** prerequisites = directed graph + cycle? → DFS colors ya Kahn.
```python
from collections import deque
def can_finish(n: int, edges: list[tuple[int, int]]) -> bool:
    adj: list[list[int]] = [[] for _ in range(n)]
    indeg = [0] * n
    for course, prereq in edges:                 # prereq → course
        adj[prereq].append(course); indeg[course] += 1
    q = deque(i for i in range(n) if indeg[i] == 0)
    done = 0
    while q:
        node = q.popleft(); done += 1
        for nxt in adj[node]:
            indeg[nxt] -= 1
            if indeg[nxt] == 0: q.append(nxt)
    return done == n                              # topological order completed?
```
**Dry run:** `[[1,0]]` → 0 pehle → course 1 → done=2=n → True. Cycle → stuck → False.
**Complexity:** O(V+E). **Variation:** return actual order (topological sort).

### M6. K Closest Points to Origin
**Trigger:** top-k by metric → heap.
```python
import heapq
def k_closest(points: list[list[int]], k: int) -> list[list[int]]:
    return heapq.nsmallest(k, points, key=lambda p: p[0]**2 + p[1]**2)   # O(n log k)
```
**Variation:** full sort O(n log n) — heap better for small k/streaming.

### M7. LRU Cache
**Trigger:** capacity + eviction by recency → dict + doubly linked list (ya OrderedDict).
```python
from collections import OrderedDict
class LRUCache:
    def __init__(self, capacity: int):
        self.cap = capacity
        self.data: OrderedDict[int, int] = OrderedDict()
    def get(self, key: int) -> int:
        if key not in self.data: return -1
        self.data.move_to_end(key)                 # recently used
        return self.data[key]
    def put(self, key: int, value: int) -> None:
        if key in self.data: self.data.move_to_end(key)
        self.data[key] = value
        if len(self.data) > self.cap:
            self.data.popitem(last=False)          # evict least-recent
```
**Complexity:** O(1) both ops. **Variation:** LFU (frequency + recency tie-break).

## 4. Hard (H1–H3, selected)

### H1. Median of Two Sorted Arrays (binary search partition)
**Approach:** chhoti array par partition binary search — left partition ka max ≤ right
partition ka min. O(log min(n,m)).
```python
def find_median_sorted(a: list[int], b: list[int]) -> float:
    if len(a) > len(b): a, b = b, a
    lo, hi, half = 0, len(a), (len(a) + len(b) + 1) // 2
    while lo <= hi:
        i = (lo + hi) // 2            # a ka left size
        j = half - i                  # b ka left size
        aL = a[i-1] if i > 0 else float("-inf")
        aR = a[i] if i < len(a) else float("inf")
        bL = b[j-1] if j > 0 else float("-inf")
        bR = b[j] if j < len(b) else float("inf")
        if aL <= bR and bL <= aR:
            if (len(a) + len(b)) % 2: return max(aL, bL)
            return (max(aL, bL) + min(aR, bR)) / 2
        if aL > bR: hi = i - 1
        else: lo = i + 1
    raise ValueError("inputs not sorted")
```
**Dry run:** `a=[1,3], b=[2]` → total=3 (odd), half=(3+1)//2=2. First probe i=1
(lo=0, hi=2) → j = half−i = 1. aL=a[0]=1, aR=a[1]=3, bL=b[0]=2, bR=∞.
Condition: aL≤bR (1≤∞ ✓) aur bL≤aR (2≤3 ✓) → valid partition → odd total →
median = max(aL, bL) = max(1, 2) = **2.0** ✓ (jo [1,2,3] ka sahi median hai).
**Edges:** ek array empty (pure binary search on other); equal lengths; duplicates.

### H2. Longest Increasing Path in Matrix (DFS + memo)
**Trigger:** grid + longest path → DFS with memo (no revisits — strictly increasing
guarantees acyclic).
```python
from functools import lru_cache
def longest_increasing_path(grid: list[list[int]]) -> int:
    rows, cols = len(grid), len(grid[0])
    @lru_cache(maxsize=None)
    def dfs(r: int, c: int) -> int:
        best = 1
        for dr, dc in ((1,0),(-1,0),(0,1),(0,-1)):
            nr, nc = r+dr, c+dc
            if 0 <= nr < rows and 0 <= nc < cols and grid[nr][nc] > grid[r][c]:
                best = max(best, 1 + dfs(nr, nc))
        return best
    return max(dfs(r, c) for r in range(rows) for c in range(cols))
```
**Complexity:** O(R·C) (memo) time/space. **Edges:** single cell → 1; all equal → 1.

### H3. Word Ladder (BFS shortest transformation)
**Trigger:** shortest sequence of transformations → BFS on implicit graph.
```python
from collections import deque
def ladder_length(begin: str, end: str, word_list: set[str]) -> int:
    if end not in word_list: return 0
    q, seen = deque([(begin, 1)]), {begin}
    alpha = set("abcdefghijklmnopqrstuvwxyz")
    while q:
        word, steps = q.popleft()
        if word == end: return steps
        for i in range(len(word)):
            for ch in alpha - {word[i]}:
                cand = word[:i] + ch + word[i+1:]
                if cand in word_list and cand not in seen:
                    seen.add(cand); q.append((cand, steps + 1))
    return 0
```
**Complexity:** O(N·L²·26) worst. **Variation:** bidirectional BFS (meet in middle —
large dictionaries ke liye).

## 5. How to practice — discipline

1. **20 min attempt pehle** (koi hints nahi) — phir approach dekho.
2. Har solution ka dry run + edge cases likho.
3. **Dobara solve** 2 din baad (retention).
4. Mock interview: loud explanation + complexity justify.

## 6. Interview Questions (condensed)

**Q1. DP kab lagate ho?** — Overlapping subproblems + optimal substructure; top-down
memo ya bottom-up table; state definition sabse important step.

**Q2. Binary search on answer?** — Monotonic feasibility ("speed s pe kya possible?") →
binary search over answer space, feasibility check per candidate.

**Q3. BFS vs DFS for shortest path?** — Unweighted → BFS. Weighted → Dijkstra (heap).
Negative weights → Bellman-Ford (concept).

## 7. Quick Revision

- Pattern → problem mapping fluently; dry runs written practice.
- Heap = top-k; sliding window = contiguous; DP = min/max/count choices.
- Edge cases: empty/single/duplicates/overflow-analogues.

<div class="atlas-quiz" data-title="Quick Quiz — DSA Interview Patterns">
<div class="atlas-quiz-body"></div>
<script type="application/json">
{
  "questions": [
    {
      "q": "Unsorted array me 'Two Sum' problem ko O(n^2) brute force se O(n) optimize karne ke liye kaunsa structure use hota hai?",
      "options": [
        "Hash Map (seen value -> index track karke complement lookup)",
        "Recursion tree",
        "Adjacency matrix",
        "Bubble sort"
      ],
      "answer": 0,
      "explain": "Hash map me `target - num` complement check O(1) average time me ho jaata hai, jisse poora solution O(n) time aur O(n) space me solve hota hai."
    },
    {
      "q": "Binary tree level-order traversal aur Top-K frequent elements ke liye kaunse standard DSA structures use hote hain?",
      "options": [
        "Respectively Queue (BFS) aur Min-Heap (`heapq`)",
        "Single integer aur string slice",
        "Circular linked list only",
        "Regex engine"
      ],
      "answer": 0,
      "explain": "Level-order traversal BFS queue se cleanly hota hai, aur Top-K tracking `O(n log k)` me size-K min-heap se implement hota hai."
    }
  ]
}
</script>
</div>

## 8. Related Chapters & References

- [Complexity](complexity-and-patterns.md) · [Structures](core-data-structures.md) ·
  [Interview Guide](../interview-preparation/ai-engineer-interview-guide.md)

**References** (verified 2026-12-18): CP-algorithms —
[cp-algorithms.com](https://cp-algorithms.com/); Python collections/heapq docs —
[docs.python.org](https://docs.python.org/3/library/collections.html)
