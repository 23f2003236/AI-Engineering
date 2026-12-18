---
title: Core Data Structures
---

# Core Data Structures — Interview Essentials with Python

## 1. Introduction

Yeh chapter har structure ka working model + Python implementation idioms + "kab use
karo" cover karta hai. Interview me structures ka **conceptual understanding** (internals,
complexity) poocha jaata hai — yahan wahi focus hai.

## 2. Why does this exist?

Structure choice algorithm ka aadha solution hai. "Design a rate limiter" me heap/dict ka
choice, "autocomplete" me trie — pattern recognition structures se start hoti hai.

## 3. Learning objectives

Arrays/strings, hash maps/sets, stacks/queues/deques, linked lists, trees (binary/BST),
heaps, graphs, tries, union-find — har ek: model, complexity, Python idiom, use-case.

## 4. Prerequisites

[Complexity & Patterns](complexity-and-patterns.md) + [Python Data Structures](../python/data-structures.md).

## 5. Conceptual explanation — structure by structure

### Arrays & strings
Contiguous memory (cache-friendly), O(1) index, O(n) insert/delete middle. Python list =
dynamic array (amortised append). String = immutable — building via `join`.

### Hash maps & sets
Hash table (O(1) avg). Interview uses: frequency counts, seen-sets, index maps, memo.
```python
freq: dict[str, int] = {}
for w in words: freq[w] = freq.get(w, 0) + 1     # ya Counter
```

### Stacks, queues, deques
- **Stack** (LIFO): matched brackets, undo, DFS iterative — Python list (append/pop).
- **Queue** (FIFO): BFS, task queues — `collections.deque` (popleft O(1); list.pop(0)
  O(n) interview bug!).
- **Deque:** sliding window max/min (monotonic deque), Palindrome check.

```python
from collections import deque
q = deque(["a", "b"]); q.appendleft("x"); q.pop()   # O(1) dono ends
```

### Linked lists
Node + next; O(1) insert/delete at known position, O(n) access. Python me class-based:
```python
class ListNode:
    def __init__(self, val: int, next: "ListNode | None" = None):
        self.val, self.next = val, next
```
Classic ops: reverse (three pointers), middle (fast/slow), merge two sorted,
cycle detection (Floyd).

### Trees — binary, BST
Binary tree: har node ≤ 2 children. **BST:** left < node < right — search/insert O(log n)
balanced, O(n) degenerate (sorted insert = linked list!). Traversals: inorder (BST →
sorted), preorder (copy/serialize), postorder (delete/evaluate), level-order (BFS).
Recursion natural: base = None node.

```python
def inorder(node):
    if node:
        yield from inorder(node.left)
        yield node.val
        yield from inorder(node.right)
```

### Heaps & priority queues
Binary heap: complete tree, parent ≤ children (min-heap). Python `heapq` = **min-heap**
(max ke liye negate). Top-k streaming, k-th largest, merge k-sorted, Dijkstra.

```python
import heapq
h = [5, 1, 3]; heapq.heapify(h)          # O(n)
heapq.heappush(h, 2); smallest = heapq.heappop(h)
top_k = heapq.nlargest(3, nums)          # O(n log k)
```

### Graphs
Adjacency list (dict[node] → list) — sparse graphs ka standard:
```python
graph: dict[str, list[str]] = {"a": ["b", "c"], "b": ["d"], "c": [], "d": []}
```
BFS (shortest unweighted path, level-order) vs DFS (paths, cycles, components).
Directed → topological sort (Kahn's BFS indegree / DFS postorder). Weighted shortest →
Dijkstra (heap).

```python
def bfs(graph: dict[str, list[str]], start: str) -> list[str]:
    order, seen, q = [], {start}, deque([start])
    while q:
        node = q.popleft()
        order.append(node)
        for nxt in graph[node]:
            if nxt not in seen:
                seen.add(nxt); q.append(nxt)
    return order
```

### Tries (prefix trees)
Prefix search/autocomplete: node children dict, is_end flag. Insert/search O(L) (word
length). Interview: autocomplete, word search, longest prefix.

### Union-Find (Disjoint Set)
Connectivity groups: find (with path compression) + union (by rank) — nearly O(1)
amortised. Uses: connected components, Kruskal MST, cycle detection undirected.

```python
class UnionFind:
    def __init__(self, n: int):
        self.parent = list(range(n)); self.rank = [0] * n
    def find(self, x: int) -> int:
        while self.parent[x] != x:
            self.parent[x] = self.parent[self.parent[x]]   # path compression
            x = self.parent[x]
        return x
    def union(self, a: int, b: int) -> bool:
        ra, rb = self.find(a), self.find(b)
        if ra == rb: return False                          # already connected (cycle!)
        if self.rank[ra] < self.rank[rb]: ra, rb = rb, ra
        self.parent[rb] = ra
        if self.rank[ra] == self.rank[rb]: self.rank[ra] += 1
        return True
```

## 6. Complexity summary table (interview cheat sheet)

| Structure | Access | Search | Insert | Delete | Notes |
|---|---|---|---|---|---|
| Array/list | O(1) | O(n) | O(1)* | O(n) | *append amortised |
| Hash map | — | O(1) avg | O(1) avg | O(1) avg | worst O(n) |
| Stack/queue/deque | — | — | O(1) | O(1) | deque both ends |
| Linked list | O(n) | O(n) | O(1)** | O(1)** | **at known node |
| BST (balanced) | O(log n) | O(log n) | O(log n) | O(log n) | unbalanced → O(n) |
| Heap | — | O(1) peek-min | O(log n) | O(log n) | arbitrary delete O(n) |
| Trie | — | O(L) | O(L) | O(L) | L = word length |
| Union-Find | — | — | O(α) union | — | α ≈ constant |

## 7. Code demonstration — classic implementations (runnable)

```python
# structures_demo.py — linked list reverse + BST insert/search + heap top-k
import heapq
from dataclasses import dataclass

@dataclass
class ListNode:
    val: int
    next: "ListNode | None" = None

def reverse_list(head: ListNode | None) -> ListNode | None:
    prev = None
    while head:
        head.next, prev, head = prev, head, head.next    # 3-pointer swap
    return prev

@dataclass
class BSTNode:
    val: int
    left: "BSTNode | None" = None
    right: "BSTNode | None" = None

def bst_insert(root: BSTNode | None, val: int) -> BSTNode:
    if not root: return BSTNode(val)
    if val < root.val: root.left = bst_insert(root.left, val)
    else: root.right = bst_insert(root.right, val)
    return root

def bst_search(root: BSTNode | None, val: int) -> bool:
    while root and root.val != val:
        root = root.left if val < root.val else root.right
    return root is not None

def top_k(nums: list[int], k: int) -> list[int]:
    return heapq.nlargest(k, nums)                        # O(n log k)

if __name__ == "__main__":
    h = ListNode(1, ListNode(2, ListNode(3)))
    r = reverse_list(h)
    print("reversed:", r.val, r.next.val, r.next.next.val)
    root = None
    for v in (50, 30, 70, 20):
        root = bst_insert(root, v)
    print("search 30:", bst_search(root, 30), "| search 40:", bst_search(root, 40))
    print("top-2:", top_k([7, 2, 9, 4], 2))
```

Expected: `reversed: 3 2 1` · `search 30: True | search 40: False` · `top-2: [9, 7]`.

## 8. Common mistakes

- **`list.pop(0)` as queue** — O(n); deque use karo.
- **heapq max-heap confusion** — min-heap hai; values negate karo.
- **BST assume karna balanced** — sorted inserts degenerate karte hain; balanced
  variants (AVL/red-black — concept level) ya random insert order.
- **Cycle me infinite loop** — visited set (graphs) / fast-slow (lists).
- **Union-Find bina path compression** — tree ban jaata hai, O(n) find.

## 9. Exercises (with verification)

1. Merge two sorted linked lists — O(n+m) pointer walk.
2. BST validate: recursive min/max bounds (inorder ≠ sufficient alone for duplicates
   policy — bounds version standard).
3. Monotonic deque: sliding window maximum O(n).
4. Trie implement + autocomplete prefix list.
5. Union-Find: connected components count from edge list.

**Verification:** 2 — `validate(root, -inf, +inf)` pattern; 3 — deque me indices
descending values; 4 — DFS from each child collecting `is_end` subtree words.

## 10. Interview Questions (condensed)

**Q1. Array vs linked list — kab kya?** — Random access + cache locality → array;
frequent mid-insertions with node references → linked list. Python me practical answer:
almost always list/deque.

**Q2. Heap vs sorted array for streaming top-k?** — Heap O(n log k) + dynamic inserts;
sorted array insert O(n). Streaming = heap.

**Q3. BFS vs DFS kab?** — Shortest path (unweighted) / level structure → BFS; paths,
components, cycle, deep search → DFS. Memory: BFS O(width), DFS O(depth).

**Q4. Trie kab?** — Prefix queries, autocomplete, dictionary search — O(L) independent
of dictionary size.

## 11. Quick Revision

- Structures ka cost table yaad rakho; Python idioms (deque/heapq/Counter) fluent.
- Trees: traversal types + BST invariant + balance awareness.
- Graphs: adjacency list + BFS/DFS + topological + Dijkstra (heap).
- Trie = prefix; Union-Find = connectivity.

<div class="atlas-quiz" data-title="Quick Quiz — Core Data Structures">
<div class="atlas-quiz-body"></div>
<script type="application/json">
{
  "questions": [
    {
      "q": "Average case me Python `dict` lookup aur Stack/Deque push-pop operations ki time complexity kya hoti hai?",
      "options": [
        "O(n log n)",
        "O(1)",
        "O(n^2)",
        "O(log n)"
      ],
      "answer": 1,
      "explain": "Hash table (`dict`/`set`) average lookup aur `collections.deque` ke `append`/`popleft` operations amortized O(1) me chalte hain."
    },
    {
      "q": "Graph BFS traversal implement karte waqt queue ke liye `list.pop(0)` ki jagah `collections.deque.popleft()` kyun prefer kiya jaata hai?",
      "options": [
        "Kyunki `list.pop(0)` har baar elements shift karke O(n) leta hai jabki `deque.popleft()` O(1) hai",
        "Kyunki `deque` automatically sort kar deta hai",
        "Kyunki `list` integers store nahi kar sakta",
        "Kyunki `deque` bina memory ke chalta hai"
      ],
      "answer": 0,
      "explain": "`list.pop(0)` baaki saare elements left shift karta hai (O(n)), isliye large graphs par BFS quadratic ban sakta hai; `deque.popleft()` O(1) hai."
    }
  ]
}
</script>
</div>

## 12. Related Chapters & References

- [Practice Problems](practice-problems.md) — ab real problems
- [Python Data Structures](../python/data-structures.md)

**References** (verified 2026-12-18): heapq —
[docs.python.org/3/library/heapq.html](https://docs.python.org/3/library/heapq.html);
CP-algorithms — [cp-algorithms.com](https://cp-algorithms.com/)

## Flashcard Interview Q&As (Deep Review)

**Q5. LRU Cache `O(1)` get/put internals Hash Map + Doubly Linked List se kaise bante hain?**
*Answer:* Hash Map `key -> node` O(1) lookup deta hai jabki Doubly Linked List `O(1)` me accessed node ko head par move aur least-recently-used tail node ko evict karne deti hai (`collections.OrderedDict` / `functools.lru_cache`). `[tags: dsa, caching]`

**Q6. Trie (Prefix Tree) vs Hash Set autocomplete aur prompt/guardrail prefix matching me kab jeet-ta hai?**
*Answer:* Hash Set exact string lookup O(1) deta hai par 'sabhi commands starting with `/rag`' ke liye poora set scan karega; Trie O(L) prefix length time me completions aur shared prefix compression deta hai. `[tags: dsa, trie]`

**Q7. BFS vs DFS graph traversal shortest path aur cycle detection me kab kaunsa pick karein?**
*Answer:* Unweighted graphs me shortest hops ke liye BFS level-by-level expansion guaranteed minimal path deta hai; exhaustive topological dependencies, backtracking, aur memory-bounded deep paths par DFS compact stack rakhta hai. `[tags: dsa, graphs]`

**Q8. Kahn's Topological Sort DAG execution pipelines aur dependency graphs me cycle kaise pakadta hai?**
*Answer:* In-degree 0 nodes ko queue se pop karke neighbors ki degree decrement karte jaao; agar processed node count total vertices se kam nikle toh graph me illegal dependency cycle present hai. `[tags: dsa, graphs]`

**Q9. Union-Find (Disjoint Set Union) path compression + union by rank ke saath dynamic connectivity kaise speed up karta hai?**
*Answer:* Repeatedly BFS chalane ke bajay `find` parent compression aur rank-balanced union near-constant `O(alpha(N))` amortized time me connected components aur Kruskal MST edges merge karta hai. `[tags: dsa, graphs]`

**Q10. Circular Buffer (`collections.deque(maxlen=K)`) vs Python `list.pop(0)` sliding log/rate-limiter window me farak?**
*Answer:* `list.pop(0)` saare remaining elements left shift karke O(N) leta hai, jabki `deque` doubly-linked blocks par `popleft()` aur bounded append strict O(1) time deta hai — high-QPS rate limiters aur telemetry windows ke liye `deque` standard hai. `[tags: dsa, queues]`

**Q11. Weighted Shortest Path: Dijkstra vs Bellman-Ford negative edge weights par kaise behave karte hain?**
*Answer:* Dijkstra greedy min-heap `O((V+E) log V)` sirf non-negative weights par valid hai; negative edge weights par relaxed distances toot sakti hain — wahan Bellman-Ford `O(VE)` aur negative-cycle detection lagta hai. `[tags: dsa, graphs]`

**Q12. Bloom Filter probabilistic membership RAG URL crawlers aur cache negative-lookups me space kaise bachata hai?**
*Answer:* Bit array + K hashes tiny memory me bata deta hai 'definitely NOT seen' (zero false negatives) ya 'probably seen' (tunable false-positive rate), jisse billion-URL crawler disk/DB checks 95%+ skip hote hain. `[tags: dsa, hashing]`
