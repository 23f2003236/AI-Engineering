---
title: DSA Advanced Patterns
---

# DSA Advanced Patterns — Heaps, Graphs, Union-Find, Tries, Intervals, Greedy & DP

## 1. Introduction

[Complexity & Patterns](complexity-and-patterns.md) me humne pattern catalogue dekha tha;
[Core Data Structures](core-data-structures.md) me structures ka working model. Ab waqt hai
un patterns ko **production-grade fluency** me convert karne ka. Coding rounds me easy
problems hashing, two pointers aur sliding window se nikal jaate hain — lekin medium/hard
rounds me yeh 11 patterns baar-baar aate hain: **heaps, graph traversal, union-find,
tries, monotonic stack, intervals, binary search on answer, greedy, dynamic programming,
fast & slow pointers, aur prefix sums.**

Har pattern ko ek hi template se padhenge: **kab pehchano (signals) → template →
worked example + dry run → complexity → common mistakes.** Aakhir me pattern-selection
decision map aur complexity cheat-sheet hai — interview se ek raat pehle sirf wahi revise
karna kaafi hai.

## 2. Why does this exist?

Real interview me problem statement pattern ka naam nahi batati. "Minimum capacity in D
days" me binary search chhupa hota hai, "course prerequisites" me topological sort,
"accounts merge" me union-find, "edit distance" me 2D DP. Jo candidate problem padh kar
**signal pehchaan** leta hai, wo brute force likhne se pehle hi sahi direction me sochta
hai. Yehi difference hai: 20 minute me optimal solution vs 45 minute me TLE.

Second reason: yeh patterns sirf interviews ke liye nahi hain. AI engineering me bhi yehi
structures aate hain — top-k retrieval shortlist (heap), agent/workflow dependency DAGs
(topological sort), fuzzy string matching / spell correction (edit distance DP),
autocomplete (trie), entity resolution (union-find), rate/capacity planning (binary search
on answer). Fundamentals yahin bante hain.

## 3. Learning objectives

- Har pattern ka **recognition signal** pehchanna: problem me kya dikhe to kaunsa pattern try karna hai
- **Heaps & priority queues:** `heapq`, size-k heap (top-k / kth), k-way merge
- **Graph traversal:** BFS, DFS, connected components, topological sort (Kahn + DFS), shortest paths (BFS unweighted, Dijkstra with `heapq`)
- **Union-Find:** path compression + union by rank, undirected cycle, connectivity groups
- **Tries:** insert, search, prefix query — O(L) operations
- **Monotonic stack:** next greater element, largest rectangle in histogram
- **Intervals:** merge, insert idea, meeting rooms (min-heap of end times)
- **Binary search on answer:** monotone feasibility predicate, generic template
- **Greedy:** kab correct hota hai, exchange argument, counterexample
- **Dynamic programming:** 1D/2D DP, 0/1 knapsack, LIS, edit distance, memoization vs tabulation
- **Fast & slow pointers:** linked-list cycle detection (Floyd), cycle entry
- **Prefix sums:** range sum O(1), subarray sum = k with hash map
- Har pattern ka template code likhna, dry run karna, complexity justify karna

## 4. Prerequisites

[Complexity & Patterns](complexity-and-patterns.md) (Big-O, Python structure costs) +
[Core Data Structures](core-data-structures.md) (heaps, graphs, tries, union-find ka
overview) + [Python Data Structures](../python/data-structures.md).

## 5. Conceptual explanation

### 5.0 Pattern-selection decision map — signals → candidate pattern

Problem padhne ke baad yeh table 30 second me scan karo. **Pehle simpler patterns check
karo** (hashing, two pointers, sliding window — [Complexity & Patterns](complexity-and-patterns.md)),
phir niche wale advanced patterns.

| Problem me kya dikhe (signal) | Candidate pattern | Typical complexity | Detail |
|---|---|---|---|
| "top k", "kth largest/smallest", streaming, "merge k sorted" | Heap / priority queue | O(n log k) | §5.1 |
| "shortest steps/moves", unweighted graph, grid levels | BFS | O(V+E) | §5.2 |
| "connected", regions/flood fill, "reachable from" | DFS/BFS ya Union-Find | O(V+E) | §5.2, §5.3 |
| "prerequisites", "valid ordering", "can finish all" | Topological sort (Kahn/DFS) | O(V+E) | §5.2 |
| "minimum time/cost", weighted edges, non-negative | Dijkstra (heap) | O((V+E) log V) | §5.2 |
| "are X and Y connected", undirected cycle, Kruskal MST | Union-Find | O(α(n)) per op | §5.3 |
| Prefix queries, autocomplete, "starts with", dictionary search | Trie | O(L) per op | §5.4 |
| Next/previous greater/smaller, histogram, trapping water, span | Monotonic stack | O(n) | §5.5 |
| `[start, end]` ranges, merge/insert, rooms/platforms, overlap | Intervals (sort + sweep/heap) | O(n log n) | §5.6 |
| "minimum speed/capacity/time such that…", min-max / max-min | Binary search on answer | O(n log R) | §5.7 |
| Local best choice provably optimal, activity selection, farthest reach | Greedy (+ exchange argument) | O(n log n) ya O(n) | §5.8 |
| Count ways / min-max cost, choices + overlapping subproblems, strings/grids/knapsack | Dynamic programming | O(states × transition) | §5.9 |
| Linked-list cycle, middle node, kth from end, duplicate number | Fast & slow pointers | O(n), O(1) space | §5.10 |
| Many range sums, "subarray sum = k", running balance | Prefix sums (+ hash map) | O(n) | §5.11 |

Neeche har pattern ko detail me kholte hain.

### 5.1 Heaps & priority queues

**Recognition signals:** "top k", "kth largest/kth smallest", "k most frequent", data
stream me se top-k maintain karna, "merge k sorted lists/arrays", "minimum cost to
connect/assign" jahan har step pe sabse chhota/bada chahiye, Dijkstra, meeting rooms II.
Trigger words: **k, streaming, repeatedly extract min/max**.

**Python tool:** `heapq` **min-heap** deta hai (max-heap ke liye values negate karo).
`heapify` O(n), `heappush`/`heappop`/`heapreplace` O(log n), peek `heap[0]` O(1),
`nlargest(k, nums)`/`nsmallest(k, nums)` O(n log k).

```python
import heapq

def kth_largest(nums: list[int], k: int) -> int:
    heap = nums[:k]                        # min-heap of size k
    heapq.heapify(heap)                    # O(k)
    for x in nums[k:]:
        if x > heap[0]:                    # x belongs to top-k only then
            heapq.heapreplace(heap, x)     # pop smallest, push x: O(log k)
    return heap[0]                         # root = kth largest

def merge_k_sorted(lists: list[list[int]]) -> list[int]:
    heap: list[tuple[int, int, int]] = []  # (value, list_index, element_index)
    for i, arr in enumerate(lists):
        if arr:
            heapq.heappush(heap, (arr[0], i, 0))
    out: list[int] = []
    while heap:
        val, i, j = heapq.heappop(heap)
        out.append(val)
        if j + 1 < len(lists[i]):
            heapq.heappush(heap, (lists[i][j + 1], i, j + 1))
    return out

assert kth_largest([3, 2, 1, 5, 6, 4], 2) == 5
assert merge_k_sorted([[1, 4, 5], [1, 3, 4], [2, 6]]) == [1, 1, 2, 3, 4, 4, 5, 6]
```

**Worked example + dry run — kth largest, `nums=[3,2,1,5,6,4]`, `k=2`:**

Min-heap of size `k=2` me top-2 (k largest) rakhte hain. Root = un top-k me sabse chhota
= kth largest.

| Step | Element | Rule | Heap (array) |
|---|---|---|---|
| init | 3, 2 | `heapify([3, 2])` | `[2, 3]` |
| 1 | 1 | `1 > 2`? no → ignore | `[2, 3]` |
| 2 | 5 | `5 > 2` → `heapreplace` | `[3, 5]` |
| 3 | 6 | `6 > 3` → `heapreplace` | `[5, 6]` |
| 4 | 4 | `4 > 5`? no → ignore | `[5, 6]` |

End: `heap[0] = 5` → kth largest = **5** ✓. Note: `[5, 6]` heap me 6 root ke niche hai
kyunki heap sirf parent ≤ children guarantee karta hai, poora sorted array nahi.

K-way merge ka intuition: har list ka head us list ka smallest remaining element hai;
sab lists ke heads me se global minimum = heap ka root. Usko nikaalo, usi list ka next
element heap me daalo. Heap size kabhi k se zyada nahi hota → har element O(log k).

**Complexity:** kth largest: O(n log k) time, O(k) space (full sort O(n log n) se better
jab k chhota ho ya data stream ho). K-way merge: N = total elements, k = lists → O(N log k)
time, O(k) space. `heapify` O(n), single push/pop O(log n).

**Common mistakes:**

- Python ka `heapq` min-heap hai — max-heap ke liye `-x`; `heapreplace` ke baad value
  wapas nikaalte waqt sign wapas negate karna bhool jaana.
- Top-k ke liye poori list heap me daal kar k baar pop karna → O(n + k log n) ya
  O(n log n); size-k heap O(n log k) deta hai.
- Heap me tuples daalna jisme second element non-comparable ho (e.g. `(val, node)`) →
  tie par `TypeError`. Tie-breaker index add karo: `(val, i, node)`.
- `heapreplace`/`heappop` empty heap par → `IndexError`; pehle `if heap:` check karo.
- `heappush` se sorted maan lena: arbitrary list ko pehle `heapify` karo, warna heap
  property guarantee nahi.

### 5.2 Graph traversal — BFS, DFS, components, topological sort, Dijkstra

**Recognition signals:** entities + relationships; grid; "connected", "reachable",
"shortest number of steps", "minimum time/cost", "ordering with prerequisites",
"can finish all courses", "transform one word into another". Entities = nodes, relations
= edges. Unweighted graph = har edge ki cost 1; weighted = edge par cost.

**Representation:** adjacency list `dict[node, list[node]]` ya `list[list[int]]`. Undirected
edge `(u, v)` ke liye **dono directions** add karo (`u→v` aur `v→u`); bhoolna sabse common
bug hai. Grid implicit graph hai: cell = node, 4 (ya 8) neighbours = edges.

**BFS (Breadth-First Search):** queue (`deque`) se layer-by-layer explore. Unweighted
shortest path, level order, multi-source BFS (saare sources ek saath queue me). Visited
ko **enqueue ke time** mark karo, dequeue ke time nahi.

```python
from collections import deque

def bfs_distances(graph: dict[str, list[str]], start: str) -> dict[str, int]:
    dist = {start: 0}
    q = deque([start])
    while q:
        node = q.popleft()
        for nxt in graph[node]:
            if nxt not in dist:            # mark visited at ENQUEUE time
                dist[nxt] = dist[node] + 1
                q.append(nxt)
    return dist

def count_components(graph: dict[str, list[str]]) -> int:
    seen: set[str] = set()
    components = 0
    for node in graph:                     # outer loop: disconnected parts ke liye
        if node in seen:
            continue
        components += 1
        seen.add(node)
        q = deque([node])
        while q:
            for nxt in graph[q.popleft()]:
                if nxt not in seen:
                    seen.add(nxt)
                    q.append(nxt)
    return components

graph = {"A": ["B", "C"], "B": ["D"], "C": ["D", "E"], "D": ["E"], "E": []}
assert bfs_distances(graph, "A") == {"A": 0, "B": 1, "C": 1, "D": 2, "E": 2}
assert count_components(graph) == 1
assert count_components({**graph, "F": ["G"], "G": ["F"]}) == 2
```

**DFS (Depth-First Search):** stack (iterative) ya recursion — paths, components, cycle
detection. Python recursion limit ~1000 hai; bade graph/grid me iterative stack ya
`sys.setrecursionlimit` (interview me iterative prefer karo). Directed graph me cycle
detection ke liye 3 colors: `0` unvisited, `1` current path me (in-stack), `2` done — edge
to color-1 node = cycle.

**Topological sort (Kahn's algorithm):** DAG me har edge `u → v` ka matlab "u pehle, phir
v". Indegree 0 wale nodes se queue shuru karo; node nikaalo, uske neighbours ki indegree
ghatao, jo 0 ho jaaye queue me daalo. Agar order me saare `n` nodes nahi aaye → **cycle
hai** (topological order possible nahi).

```python
from collections import deque

def topo_order(n: int, edges: list[tuple[int, int]]) -> list[int]:
    """edges: (prerequisite, course). Order return karta hai; cycle ho to []."""
    adj: list[list[int]] = [[] for _ in range(n)]
    indeg = [0] * n
    for prereq, course in edges:
        adj[prereq].append(course)
        indeg[course] += 1
    q = deque(i for i in range(n) if indeg[i] == 0)
    order: list[int] = []
    while q:
        node = q.popleft()
        order.append(node)
        for nxt in adj[node]:
            indeg[nxt] -= 1
            if indeg[nxt] == 0:
                q.append(nxt)
    return order if len(order) == n else []      # leftover nodes => cycle

assert topo_order(4, [(1, 0), (2, 0), (3, 1), (3, 2)]) == [3, 1, 2, 0]
assert topo_order(2, [(0, 1), (1, 0)]) == []
```

DFS alternative (concept): DFS postorder likho, phir reverse karo — DAG me reverse
postorder valid topological order hota hai. Cycle detection ke liye 3-color zaroori hai.
Kahn queue-based hai, cycle detect karna trivial (`len(order) != n`), aur lexicographic
order chahiye to queue ki jagah min-heap use karo.

**Shortest path fundamentals:**

- **Unweighted** (har edge cost 1) → **BFS**. Pehli baar node discover hone par jo distance
  milti hai wahi shortest hai, kyunki BFS layer `d` ke saare nodes layer `d+1` se pehle
  process karta hai.
- **Weighted, non-negative** → **Dijkstra** (min-heap). Har baar sabse chhoti tentative
  distance wala node pop karo (finalize), uske outgoing edges relax karo:
  `if d + w < dist[v]: dist[v] = d + w; push (d + w, v)`. Purane (stale) heap entries ko
  `if d > dist[u]: continue` se skip karo.
- **Negative edges** → Dijkstra invalid; Bellman-Ford O(V·E) (concept level — relabel
  edges V−1 times). Negative cycle → shortest path undefined.

```python
import heapq

def dijkstra(graph: dict[str, list[tuple[str, int]]], start: str) -> dict[str, float]:
    INF = float("inf")
    dist: dict[str, float] = {node: INF for node in graph}
    dist[start] = 0
    heap: list[tuple[float, str]] = [(0, start)]
    while heap:
        d, u = heapq.heappop(heap)
        if d > dist[u]:                    # stale entry (u pehle improve ho chuka)
            continue
        for v, w in graph[u]:
            nd = d + w
            if nd < dist[v]:               # relaxation
                dist[v] = nd
                heapq.heappush(heap, (nd, v))
    return dist

G = {"A": [("B", 4), ("C", 1)], "B": [("D", 1)], "C": [("B", 2), ("D", 5)], "D": []}
assert dijkstra(G, "A") == {"A": 0, "B": 3, "C": 1, "D": 4}
```

**Worked example + dry run — BFS on `graph`:**

`graph = {"A": ["B","C"], "B": ["D"], "C": ["D","E"], "D": ["E"], "E": []}`

| Step | Pop | Neighbours | Action | Queue after | dist |
|---|---|---|---|---|---|
| start | — | — | enqueue A | `[A]` | A:0 |
| 1 | A | B, C | dono new → enqueue | `[B, C]` | A:0, B:1, C:1 |
| 2 | B | D | new → enqueue | `[C, D]` | D:2 |
| 3 | C | D, E | D visited → skip; E new → enqueue | `[D, E]` | E:2 |
| 4 | D | E | E visited → skip | `[E]` | — |
| 5 | E | — | — | `[]` | — |

Final distances: `A:0, B:1, C:1, D:2, E:2` ✓. D ko B ne layer 2 pe discover kar diya;
C se aane wale duplicate edge ko `visited` check ne ignore kiya — isliye "mark at enqueue"
zaroori hai (warna D queue me do baar aa sakta hai).

Kahn dry run: `n=4`, edges `(1,0), (2,0), (3,1), (3,2)` (1,2,3 prerequisites hain 0 ke
liye; 3 prerequisite hai 1 aur 2 ke liye). Indegree: `[2, 1, 1, 0]` → queue `[3]`.

| Pop | Indegree updates | Queue after | Order |
|---|---|---|---|
| 3 | 1: 1→0 (enqueue), 2: 1→0 (enqueue) | `[1, 2]` | `[3]` |
| 1 | 0: 2→1 | `[2]` | `[3, 1]` |
| 2 | 0: 1→0 (enqueue) | `[0]` | `[3, 1, 2]` |
| 0 | — | `[]` | `[3, 1, 2, 0]` |

Order `[3, 1, 2, 0]` → 3 sabse pehle, 0 sabse aakhir ✓.

Dijkstra dry run (`G` upar wala): `dist = {A:0, B:∞, C:∞, D:∞}`, heap `[(0, A)]`.

| Pop `(d, u)` | Action | `dist` after |
|---|---|---|
| `(0, A)` | relax B: `0+4=4`; relax C: `0+1=1`; push `(4,B)`, `(1,C)` | A:0, B:4, C:1, D:∞ |
| `(1, C)` | relax B: `1+2=3 < 4` push `(3,B)`; relax D: `1+5=6` push `(6,D)` | A:0, B:3, C:1, D:6 |
| `(3, B)` | relax D: `3+1=4 < 6` push `(4,D)` | A:0, B:3, C:1, D:4 |
| `(4, B)` | stale (`4 > 3`) → skip | unchanged |
| `(4, D)` | D ka koi outgoing edge nahi | unchanged |
| `(6, D)` | stale (`6 > 4`) → skip | unchanged |

Final: `A:0, B:3, C:1, D:4` ✓. Stale entries heap me pade rehte hain — `d > dist[u]`
check unhe ignore karta hai. BFS hota to A→B = 1 hop, A→C→B = 2 hops — weighted graph me
BFS galat answer deta, isliye Dijkstra chahiye.

**Complexity:** BFS/DFS O(V+E) time, O(V) space (adjacency list khud O(V+E)). Connected
components O(V+E). Kahn O(V+E) time, O(V+E) space. Dijkstra binary heap ke saath
O((V+E) log V) time, O(V+E) space (lazy heap me har edge ek entry push kar sakta hai).

**Common mistakes:**

- `list.pop(0)` ko queue samajhna → O(n) per pop; `deque.popleft()` O(1) hai.
- Visited ko dequeue ke time mark karna → same node queue me multiple baar, BFS/level
  logic bigadta hai (ya exponential blow-up).
- Disconnected graph me outer loop bhoolna → sirf start component count hota hai.
- Undirected edge ke liye sirf ek direction add karna.
- Kahn me cycle check na karna (`len(order) != n`), ya DFS topo me reverse karna bhoolna.
- Dijkstra weighted graph ke bajaye BFS use karna; negative weights par Dijkstra chalana;
  stale heap entries skip na karna.
- Grid DFS recursion depth (R·C > 1000 ho sakta hai) → iterative stack.

### 5.3 Union-Find (Disjoint Set Union)

**Recognition signals:** "are these two connected?" (dynamic edges aate hue), undirected
graph me cycle detect karna, redundant edge, number of provinces/connected components,
accounts merge, Kruskal MST, transitive grouping ("same cluster", "same email").
Union-Find **undirected connectivity** ka data structure hai — directed reachability ke
liye BFS/DFS chahiye.

Do optimisations: **union by rank** (chhota tree bade tree ke root ke niche jodo → height
O(log n)) aur **path compression** (find ke waqt har node ko seedha root se jodo → tree
flatten). Dono ke saath amortised O(α(n)) per operation — practically constant.

```python
class UnionFind:
    def __init__(self, n: int) -> None:
        self.parent = list(range(n))
        self.rank = [0] * n
        self.components = n

    def find(self, x: int) -> int:
        while self.parent[x] != x:
            self.parent[x] = self.parent[self.parent[x]]   # path halving
            x = self.parent[x]
        return x

    def union(self, a: int, b: int) -> bool:
        ra, rb = self.find(a), self.find(b)
        if ra == rb:
            return False                   # already same set
        if self.rank[ra] < self.rank[rb]:
            ra, rb = rb, ra                # ra = higher-rank root
        self.parent[rb] = ra
        if self.rank[ra] == self.rank[rb]:
            self.rank[ra] += 1
        self.components -= 1
        return True

uf = UnionFind(5)
edges = [(0, 1), (1, 2), (0, 2), (3, 4)]
cycle_edges = [e for e in edges if not uf.union(*e)]
assert cycle_edges == [(0, 2)]
assert uf.components == 2
```

**Worked example + dry run — `n=5`, edges `(0,1), (1,2), (0,2), (3,4)`:**

| Edge | Roots (`find`) | Action | `parent` after | `components` |
|---|---|---|---|---|
| init | — | — | `[0, 1, 2, 3, 4]` | 5 |
| (0, 1) | 0, 1 | rank equal → `parent[1]=0`, `rank[0]=1` | `[0, 0, 2, 3, 4]` | 4 |
| (1, 2) | 0, 2 | `rank[0]=1 > rank[2]=0` → `parent[2]=0` | `[0, 0, 0, 3, 4]` | 3 |
| (0, 2) | 0, 0 | same root → `False` (cycle!) | unchanged | 3 |
| (3, 4) | 3, 4 | rank equal → `parent[4]=3`, `rank[3]=1` | `[0, 0, 0, 3, 3]` | 2 |

`cycle_edges = [(0, 2)]` ✓, `components = 2` ✓. "Redundant connection" problem isi ka
seedha application hai: tree + ek extra edge me pehla edge jo `union` `False` return kare,
wahi cycle banata hai — wahi remove karna hai.

**Complexity:** O(α(n)) amortised per `find`/`union` (path compression + union by rank),
O(n) space. Bina path compression ke (sirf union by rank): O(log n) worst per find. Bina
dono ke: chain ban sakti hai → O(n) worst. `E` edges process karna: O(E·α(n)).

**Common mistakes:**

- Path compression ya union by rank me se ek bhi na karna → worst-case O(n) find, TLE.
- `parent[a] == parent[b]` compare karke "same set" maan lena — roots compare karo
  (`find(a) == find(b)`), parent pointers direct root hi nahi hote.
- `rank` tabhi badhao jab dono roots ka rank equal ho; har union par badhana galat hai.
- 1-indexed nodes (1..n) me array size `n` lena → size `n+1` lo.
- Recursive `find` me deep tree par recursion limit; iterative halving safe hai.
- Directed graph me Union-Find laga dena — cycles/reachability directed me BFS/DFS/colors
  se aate hain.

### 5.4 Tries (prefix trees)

**Recognition signals:** "starts with", autocomplete/suggestions, prefix search, dictionary
+ wildcard (`.` kisi bhi letter ke liye), Word Search II (board + word list), longest
common prefix, spell checker. Key insight: **shared prefixes ek hi path share karte hain**,
isliye search ki cost dictionary size se independent O(L) hai (L = word/prefix length).

Har node ke paas `children` dict (character → child node) aur `is_end` flag hota hai.
`is_end=True` sirf word ke last node par — tabhi pata chalta hai ki prefix khud ek complete
word hai ya sirf kisi word ka hissa.

```python
class TrieNode:
    def __init__(self) -> None:
        self.children: dict[str, "TrieNode"] = {}
        self.is_end = False

class Trie:
    def __init__(self) -> None:
        self.root = TrieNode()

    def insert(self, word: str) -> None:
        node = self.root
        for ch in word:
            if ch not in node.children:
                node.children[ch] = TrieNode()
            node = node.children[ch]
        node.is_end = True                 # yahan ek word complete hota hai

    def _walk(self, prefix: str) -> TrieNode | None:
        node = self.root
        for ch in prefix:
            if ch not in node.children:
                return None
            node = node.children[ch]
        return node

    def search(self, word: str) -> bool:
        node = self._walk(word)
        return node is not None and node.is_end

    def starts_with(self, prefix: str) -> bool:
        return self._walk(prefix) is not None

t = Trie()
t.insert("apple")
assert t.search("apple") is True
assert t.search("app") is False
assert t.starts_with("app") is True
t.insert("app")
assert t.search("app") is True
assert t.search("ap") is False
```

**Worked example + dry run — insert `"apple"`, `"app"`; queries:**

Tree: `root → a → p → p → l → e`. `insert("apple")` ke baad sirf node `e` par `is_end=True`.
`insert("app")` me `a, p, p` nodes pehle se hain (reuse), sirf second `p` par `is_end=True`
set hota hai.

| Operation | Path walked | Node exists? | `is_end`? | Result |
|---|---|---|---|---|
| `insert("apple")` | a → p → p → l → e | create all | mark e | — |
| `search("apple")` | a → p → p → l → e | yes | True | **True** |
| `search("app")` | a → p → p | yes | False (abhi) | **False** |
| `starts_with("app")` | a → p → p | yes | (not checked) | **True** |
| `insert("app")` | a → p → p (reuse) | mark 2nd p | mark 2nd p | — |
| `search("app")` | a → p → p | yes | True | **True** |
| `search("ap")` | a → p | yes | False | **False** |

**Complexity:** insert/search/starts_with O(L) time (L = word/prefix length). Space
O(total nodes) ≤ O(total characters inserted + 1); dict children ke saath sirf existing
edges store hote hain (fixed 26-array wale implementation me per-node 26 slots → zyada
memory, chhote alphabet par fast).

**Common mistakes:**

- Har node par `is_end=True` set kar dena → `search("ap")` galti se True dega.
- `search` me sirf path exist karna check karna (`is_end` bhoolna) → prefix ko word maan
  lena.
- `starts_with` ke liye `is_end` check karna → galat False.
- Class-level mutable default (`children = {}`) → saare instances same dict share karenge.
- Fixed 26-size array use karna jab alphabet guaranteed lowercase na ho.
- Delete operation ke baad `is_end`/pruning na karna (agar delete support chahiye).

### 5.5 Monotonic stack

**Recognition signals:** "next greater element", "next smaller element", "previous
greater/smaller", "how many days until a warmer temperature", "span", largest rectangle
in histogram, trapping rain water, "remove k digits"/"remove duplicate letters" (monotonic
stack on strings). Array me aise pairs dhoondhne hain jahan **ek element ka pehla bada /
chhota element** chahiye — O(n²) nested loop ko stack se O(n) banao.

Invariant: stack ke andar values monotonic (next-greater ke liye decreasing). Naya element
aane par jo stack-top usse chhote hain, unka answer wahi naya element hai → pop karke
answer likh do. Har index ek baar push aur at most ek baar pop hota hai → total O(n).

```python
def next_greater(nums: list[int]) -> list[int]:
    res = [-1] * len(nums)
    stack: list[int] = []                  # indices with pending next-greater
    for i, x in enumerate(nums):
        while stack and nums[stack[-1]] < x:
            res[stack.pop()] = x           # x is the first greater element to the right
        stack.append(i)
    return res

def largest_rectangle(heights: list[int]) -> int:
    heights = heights + [0]                # sentinel 0 flushes the stack at the end
    stack: list[int] = []                  # indices, heights increasing
    best = 0
    for i, h in enumerate(heights):
        while stack and heights[stack[-1]] >= h:
            height = heights[stack.pop()]
            left = stack[-1] if stack else -1     # previous smaller element
            best = max(best, height * (i - left - 1))
        stack.append(i)
    return best

assert next_greater([2, 1, 2, 4, 3]) == [4, 2, 4, -1, -1]
assert largest_rectangle([2, 1, 5, 6, 2, 3]) == 10
assert largest_rectangle([2, 4]) == 4
```

**Worked example + dry run 1 — next greater, `nums=[2, 1, 2, 4, 3]`:**

| `i` | `x` | Pops → answer set | Stack after (indices) |
|---|---|---|---|
| 0 | 2 | — | `[0]` |
| 1 | 1 | `nums[0]=2 < 1`? no → push | `[0, 1]` |
| 2 | 2 | pop 1 → `res[1]=2`; `nums[0]=2 < 2`? no (strict) → push | `[0, 2]` |
| 3 | 4 | pop 2 → `res[2]=4`; pop 0 → `res[0]=4`; push | `[3]` |
| 4 | 3 | `nums[3]=4 < 3`? no → push | `[3, 4]` |

End me stack `[3, 4]` ke indices unresolved → unka answer `-1` (initial value). Final
`res = [4, 2, 4, -1, -1]` ✓. Duplicate `2` par strict `<` ki wajah se equal element
"greater" nahi maana gaya — yehi "next strictly greater" ka correct behaviour hai.

**Worked example + dry run 2 — largest rectangle, `heights=[2, 1, 5, 6, 2, 3]` (+ sentinel `0`):**

Idea: har bar `height = heights[mid]` ke liye maximum width tab tak milti hai jab tak
left/right me usse chhota bar na mile. Stack me increasing heights ke indices rakho;
jab chhota bar `h` aaye, pop karke `left = stack[-1]` (previous smaller) aur
`right = i` (current smaller) → width = `i - left - 1`, area = `height × width`.

| `i` | `h` | Pops → area | Stack after | `best` |
|---|---|---|---|---|
| 0 | 2 | — | `[0]` | 0 |
| 1 | 1 | pop 0: h=2, left=−1, w=1 → 2 | `[1]` | 2 |
| 2 | 5 | — | `[1, 2]` | 2 |
| 3 | 6 | — | `[1, 2, 3]` | 2 |
| 4 | 2 | pop 3: h=6, left=2, w=1 → 6; pop 2: h=5, left=1, w=2 → **10** | `[1, 4]` | 10 |
| 5 | 3 | — | `[1, 4, 5]` | 10 |
| 6 | 0 | pop 5: h=3, left=4, w=1 → 3; pop 4: h=2, left=1, w=4 → 8; pop 1: h=1, left=−1, w=6 → 6 | `[6]` | 10 |

Answer **10** (height 5, indices 2–3: width 2) ✓. Sentinel `0` ne end me bache hue
saare bars ko flush kar diya — warna stack me bache elements ka area miss ho jaata.

**Complexity:** O(n) time — har index exactly ek baar push, at most ek baar pop; nested
`while` dekh kar O(n²) mat samajhna, amortised analysis se total pops ≤ n. O(n) space
worst case (strictly increasing/decreasing array).

**Common mistakes:**

- Stack me sirf values rakhna aur index bhool jaana — width/distance ke liye index
  chahiye.
- Duplicate values par `<` vs `<=` ka farak na samajhna: strict next-greater ke liye
  `nums[top] < x`; histogram me `>=` bhi chal jaata hai kyunki sentinel sab flush karta hai.
- End me stack flush na karna (sentinel ya alag loop bhoolna) → pending answers `-1` ya
  areas miss.
- Histogram me width formula galat: `i - left - 1` (pop ke **baad** ka stack top
  previous smaller hai).
- `min`/`max` ya height subtract karne me galti — area me `height` popped bar ki hai,
  kisi wall ki nahi.

### 5.6 Intervals (Sort + Sweep / Min-Heap)

**Recognition signals:** `[start, end]` ranges, "merge overlapping", "insert interval", "minimum meeting rooms / GPUs needed".
**Template:** Start time par sort karo; overlap check: `curr_start <= prev_end`. Room count ke liye min-heap of active `end` times rakho!

```python
import heapq

def merge_intervals(intervals: list[list[int]]) -> list[list[int]]:
    intervals.sort()
    merged = [intervals[0]]
    for s, e in intervals[1:]:
        if s <= merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], e)
        else:
            merged.append([s, e])
    return merged

def min_meeting_rooms(intervals: list[list[int]]) -> int:
    intervals.sort()
    ends: list[int] = []
    for s, e in intervals:
        if ends and ends[0] <= s:
            heapq.heappop(ends)
        heapq.heappush(ends, e)
    return len(ends)
```

### 5.7 Binary Search on Answer

**Recognition signals:** "minimum speed / capacity / days such that feasible", monotone boolean predicate `feasible(x)`.
**Template:** `lo, hi = min_possible, max_possible`; jab `feasible(mid)` True ho to `ans = mid; hi = mid - 1` (minimize) else `lo = mid + 1`. **Complexity:** `O(n log R)`.

### 5.8 Greedy Algorithms

**Recognition signals:** Activity selection, jump game (track `farthest` reachable index), gas station. **Rule:** hamesha quick counterexample try karo — agar local best choice future options permanently kharab kare (jaise coin change with `[1, 3, 4]` target `6`), to Greedy fail hota hai aur DP chahiye!

### 5.9 Dynamic Programming (1D / 2D)

**Recognition signals:** Count ways, min/max cost with overlapping subproblems (0/1 Knapsack, LIS, Edit Distance).
**Template:** State define karo (`dp[i][j]`), recurrence likho, base cases set karo, aur space optimize karo jab row `i` sirf row `i-1` par depend kare!

```python
def edit_distance(a: str, b: str) -> int:
    m, n = len(a), len(b)
    dp = [[0] * (n + 1) for _ in range(m + 1)]
    for i in range(m + 1): dp[i][0] = i
    for j in range(n + 1): dp[0][j] = j
    for i in range(1, m + 1):
        for j in range(1, n + 1):
            cost = 0 if a[i - 1] == b[j - 1] else 1
            dp[i][j] = min(dp[i - 1][j] + 1, dp[i][j - 1] + 1, dp[i - 1][j - 1] + cost)
    return dp[m][n]

assert edit_distance("kitten", "sitting") == 3
```

### 5.10 Fast & Slow Pointers + 5.11 Prefix Sums

- **Fast & Slow (Floyd):** `slow = slow.next`, `fast = fast.next.next` — cycle detect `O(n)` time, `O(1)` space; middle node of linked list.
- **Prefix Sum + Hash Map (`subarray_sum == k`):** `seen = {0: 1}`, running `pref += x`, `count += seen.get(pref - k, 0)`, `seen[pref] += 1` (`O(n)`).

## 6. Quick Revision & Cheat-Sheet

- Heap → top-k (`O(n log k)`). BFS → unweighted shortest path. Kahn → DAG topological order. Union-Find → undirected components. Monotonic stack → next greater/histogram (`O(n)`). DP → overlapping subproblems.

<div class="atlas-quiz" data-title="Quick Knowledge Check — Advanced DSA Patterns">
  <div class="atlas-quiz-body"></div>
  <script type="application/json">
  {
    "questions": [
      {
        "q": "Overlapping intervals me minimum meeting rooms / GPU slots nikalne ke liye optimal pattern kya hai?",
        "options": ["Start time par sort + min-heap of active end times — O(n log n)", "Nested O(n²) check", "Topological sort"],
        "answer": 0,
        "explain": "Min-heap root earliest-finishing meeting deta hai; agar naya start >= earliest end, room reuse hota hai."
      }
    ]
  }
  </script>
</div>

## 7. Related Chapters

- [Complexity & Patterns](complexity-and-patterns.md) · [Practice Problems](practice-problems.md) · [Top 50 DSA for AI](dsa-top-50-for-ai-companies.md)
