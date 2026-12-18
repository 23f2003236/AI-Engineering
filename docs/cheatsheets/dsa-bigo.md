---
title: DSA & Big-O Cheatsheet
tags: [cheatsheet, dsa, interview]
---
# 🧩 DSA & Big-O Cheatsheet (Python)

<button type="button" class="atlas-complete atlas-print-btn" onclick="window.print()">🖨️ Print / Save as PDF</button>

| Structure | Lookup / Access | Insert / Delete | Notes |
|---|---|---|---|
| `list` | `O(1)` index / `O(n)` `in` | `O(1)` append / `O(n)` pop(0) | Use `collections.deque` for queues |
| `dict` / `set` | `O(1)` average | `O(1)` average | Order-preserving since Python 3.7 |
| `heapq` | `O(1)` peek `h[0]` | `O(log n)` push/pop | Min-heap; negate values for max-heap |

| Signal in Problem | Pattern | Complexity |
|---|---|---|
| Subarray / substring contiguous condition | Sliding Window + Dict/Set | `O(n)` |
| Sorted array / "min capacity such that..." | Binary Search / BS on Answer | `O(n log R)` |
| "Top-k", "kth largest", merge k lists | Size-k Heap | `O(n log k)` |
| Shortest unweighted steps / level-order | BFS (`deque`) | `O(V + E)` |
| Prerequisites / DAG ordering | Topological Sort (Kahn BFS) | `O(V + E)` |
| Connected groups / dynamic cycle | Union-Find (rank + path comp.) | `O(alpha(n))` |
| Optimal choices + overlapping subproblems | DP (1D/2D memo or table) | `O(states * trans)` |
