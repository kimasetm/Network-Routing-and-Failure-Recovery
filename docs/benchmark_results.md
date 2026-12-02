# A\* vs Dijkstra benchmark results

Produced with `python scripts/benchmark.py --repeats 15 --markdown`. Raw output: [results/benchmark_output.md](results/benchmark_output.md).

- **Network:** 100x100 grid, 10,000 nodes, 19,800 links, weights 1-5, seed 42
- **Environment:** Python 3.14.5, Windows 11 laptop
- **Method:** both algorithms run on the same graph, start, destination and weights. One untimed warm-up, then 15 timed runs per algorithm (`time.perf_counter`), alternating which algorithm runs first. The **median** time is reported.

| Scenario | Start | Destination | Hops | Cost (both) | A\* explored | Dijkstra explored | A\* / Dijkstra explored | A\* median ms | Dijkstra median ms | Faster |
|---|---|---|---|---|---|---|---|---|---|---|
| Short (neighbourhood) | (50, 50) | (53, 54) | 7 | 19 | 47 | 135 | 0.35 | 0.12 | 0.31 | A\* (2.5x) |
| Medium (quarter grid) | (25, 25) | (50, 50) | 50 | 91 | 1,104 | 3,135 | 0.35 | 3.32 | 9.40 | A\* (2.8x) |
| Straight across (row) | (50, 0) | (50, 99) | 119 | 245 | 6,405 | 9,571 | 0.67 | 21.26 | 27.79 | A\* (1.3x) |
| Long diagonal (corner to corner) | (0, 0) | (99, 99) | 200 | 348 | 9,997 | 10,000 | 1.00 | 37.34 | 28.49 | **Dijkstra** (24% less time) |
| Long anti-diagonal | (0, 99) | (99, 0) | 200 | 343 | 9,975 | 10,000 | 1.00 | 39.88 | 35.96 | **Dijkstra** (10% less time) |
| Centre to corner | (50, 50) | (99, 99) | 100 | 173 | 4,324 | 9,947 | 0.43 | 20.53 | 34.92 | A\* (1.7x) |
| Random pair 1 | (63, 11) | (68, 90) | 96 | 191 | 4,543 | 8,197 | 0.55 | 15.74 | 23.56 | A\* (1.5x) |
| Random pair 2 | (6, 63) | (42, 42) | 57 | 107 | 1,308 | 3,145 | 0.42 | 3.99 | 8.42 | A\* (2.1x) |
| Random pair 3 | (83, 76) | (79, 61) | 21 | 39 | 234 | 774 | 0.30 | 0.85 | 2.20 | A\* (2.6x) |

**Summary**

- Both algorithms found the same minimum cost in all 9 scenarios.
- A\* was faster in 7 scenarios (1.3-2.8x) and Dijkstra in 2 (the corner-to-corner diagonals).
- A\* expanded a median of **43%** as many nodes as Dijkstra.
- Total median time across all 9 routes: A\* 143.0 ms, Dijkstra 171.0 ms.
- A\*'s heuristic setup (computing the scale factor once per graph) took 18.9 ms in this run and is not included in the per-route times.

## What the results mean

**Route cost.** The costs are always identical. Both algorithms are exact. A\*'s heuristic never overestimates (see the README), so it cannot miss a cheaper route.

**Nodes explored.** Dijkstra spreads out evenly in every direction, like a ripple, until it reaches the destination. A\* leans towards the destination, so it skips routers that are clearly heading the wrong way. A\* can never explore more nodes than Dijkstra here: every node A\* expands has a true cost below the optimum, and Dijkstra must expand all of those too. The tests check this.

**Why the saving shrinks for long routes.** The heuristic assumes every remaining step costs 1, the cheapest link. Real links average about 3. For a short route the heuristic still separates "towards" from "away" clearly. For a corner-to-corner route the destination is so far away, and the estimate so optimistic, that almost every router looks promising before the goal is reached. A\* then expands 9,997 of 10,000 routers, essentially the same as Dijkstra.

**Execution time.** A\* does a little more work per node: it computes the heuristic and stores a larger heap entry. When it explores far fewer nodes (short, medium, centre-to-corner and random routes) that extra work is easily repaid. When it explores the same number of nodes (the corner-to-corner diagonals) the per-node overhead remains, so Dijkstra is faster. A\* is not automatically faster; its advantage depends on how much the heuristic prunes.

**Reliability of the timings.** Absolute times change between runs with laptop load. In an earlier run the anti-diagonal took about twice as long as the diagonal, although both do the same work, because of background load. Across four separate benchmark runs during development, the costs and nodes explored were identical every time (the algorithms are deterministic), and the same algorithm won each scenario every time. Compare times *within a row* rather than across runs.
