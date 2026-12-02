A* vs Dijkstra on 10,000 nodes / 19,800 links (seed 42)
Python 3.14.5 on Windows 11; 15 timed runs per algorithm after 1 warm-up, median reported

| Scenario | Start | Destination | Path found | A* cost | Dijkstra cost | Same cost | Hops | A* explored | Dijkstra explored | A* / Dijkstra explored | A* median ms | Dijkstra median ms | Faster |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Short (neighbourhood) | (50, 50) | (53, 54) | Yes | 19 | 19 | True | 7 | 47 | 135 | 0.348 | 0.123 | 0.306 | A* |
| Medium (quarter grid) | (25, 25) | (50, 50) | Yes | 91 | 91 | True | 50 | 1104 | 3135 | 0.352 | 3.32 | 9.399 | A* |
| Straight across (row) | (50, 0) | (50, 99) | Yes | 245 | 245 | True | 119 | 6405 | 9571 | 0.669 | 21.263 | 27.785 | A* |
| Long diagonal (corner to corner) | (0, 0) | (99, 99) | Yes | 348 | 348 | True | 200 | 9997 | 10000 | 1.0 | 37.342 | 28.487 | Dijkstra |
| Long anti-diagonal | (0, 99) | (99, 0) | Yes | 343 | 343 | True | 200 | 9975 | 10000 | 0.998 | 39.876 | 35.959 | Dijkstra |
| Centre to corner | (50, 50) | (99, 99) | Yes | 173 | 173 | True | 100 | 4324 | 9947 | 0.435 | 20.531 | 34.922 | A* |
| Random pair 1 | (63, 11) | (68, 90) | Yes | 191 | 191 | True | 96 | 4543 | 8197 | 0.554 | 15.741 | 23.557 | A* |
| Random pair 2 | (6, 63) | (42, 42) | Yes | 107 | 107 | True | 57 | 1308 | 3145 | 0.416 | 3.988 | 8.422 | A* |
| Random pair 3 | (83, 76) | (79, 61) | Yes | 39 | 39 | True | 21 | 234 | 774 | 0.302 | 0.853 | 2.196 | A* |

All costs match:            True
A* faster / Dijkstra faster / tie: 7 / 2 / 0
Median A*/Dijkstra explored: 0.43
Total median time:          A* 143.0 ms, Dijkstra 171.0 ms
A* heuristic setup (once per graph, not in per-route times): 18.9 ms
