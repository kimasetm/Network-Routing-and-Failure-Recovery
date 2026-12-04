# AI-Powered Network Routing and Failure Recovery Simulator

**Artificial Intelligence – Final Project Report**

Repository: https://github.com/kimasetm/Network-Routing-and-Failure-Recovery

---

## 1. Introduction and purpose

Every time we load a web page, data travels through many routers to reach us. A routing system has to answer one question again and again: *what is the best path from here to there?* It must also keep working when equipment breaks: if a router or cable fails, traffic needs a new path quickly.

The purpose of this project was to build a simulator that answers both questions with AI search algorithms:

1. **Routing:** find the cheapest path between two routers in a large network using **A\* Search**.
2. **Comparison:** compare A\* with **Dijkstra's algorithm** on execution time, path cost and number of explored nodes.
3. **Failure recovery:** simulate router and connection failures and automatically recalculate a route that avoids them.
4. **Visualization:** show all of this in an interactive dashboard.

The simulated network has **10,000 routers** (a 100x100 grid) and **19,800 links**.

## 2. Why I chose this project

In this course, search algorithms such as A\* were usually shown on small examples like maze puzzles or route maps with a dozen cities. I wanted to see how they behave on a problem that is large enough to be realistic, and where the answer has practical meaning.

Network routing was a good fit for three reasons:

- **It is a real search problem.** Routers are states, links are actions, and link latency is the step cost, which maps directly to what we learned about state-space search.
- **It has a clear "AI" question.** Is the heuristic in A\* actually worth it compared with the uninformed Dijkstra algorithm? I could measure this instead of just assuming it.
- **Failures make it dynamic.** Recovering from failures shows why fast replanning matters, which is something static textbook examples don't show.

## 3. Technologies used and why

| Technology | Why I chose it |
|---|---|
| **Python** | Readable, and it has strong libraries for graphs, web dashboards and testing. It let me focus on the algorithms. |
| **NetworkX** | A standard Python graph library. I used it to build and store the network. I also used its built-in shortest-path function as an **independent referee** in my tests, to check that my own A\* and Dijkstra give correct answers. My algorithms do not call it. |
| **Streamlit** | Turns a Python script into an interactive web app without writing HTML or JavaScript, which is ideal for a class demonstration. |
| **Plotly** | Interactive charts with zoom and hover. Its heatmap can draw all 10,000 routers efficiently (see Section 7). |
| **Pytest** | Simple, powerful testing. Streamlit's `AppTest` works with pytest, so I could also test the dashboard automatically. |
| **GitHub and GitHub Actions** | Version control with feature branches and Pull Requests, plus automatic test runs on every Pull Request. |

### Why these choices over the alternatives

**The algorithm.** I compared A\* with the other search methods from the course before choosing it:

| Option | Why I did not choose it as the main algorithm |
|---|---|
| **Breadth-first search** | Finds the route with the fewest hops, but ignores link costs, so it can pick a slow route. |
| **Greedy best-first search** | Fast, but it only follows the heuristic, so it does not guarantee the cheapest route. |
| **Dijkstra** | Always finds the cheapest route, but it searches evenly in every direction with no guidance. I kept it as the **baseline** that A\* is measured against. |
| **A\*** (chosen) | Finds the cheapest route, like Dijkstra, as long as the heuristic never overestimates, and it uses the heuristic to explore fewer routers. That trade-off is exactly what the project measures. |

**The tools.**

| Chosen | Alternatives considered | Why I chose it |
|---|---|---|
| **Python** | Java, C++ | Much less code for the same algorithm, and the libraries I needed (graphs, dashboards, testing) are all available. C++ would be faster, but at 10,000 routers a route takes milliseconds in Python, so speed was not the bottleneck. |
| **NetworkX** | igraph, my own adjacency lists | NetworkX is pure Python, easy to install on Windows, and well documented. igraph is faster but harder to install and less readable. Using a standard library also gave me a trusted shortest-path function to check my own algorithms against. |
| **Streamlit** | Flask with HTML/JavaScript, Dash, a desktop GUI (Tkinter) | Streamlit builds a web dashboard from plain Python, so the time went into the AI part, not into web code. Flask would need a separate front end. Dash is close, but needs more layout code. Tkinter cannot easily show interactive charts. |
| **Plotly** | Matplotlib, PyVis | Matplotlib charts are static images with no zoom or hover. PyVis draws networks nicely but becomes unusable at 10,000 nodes. A Plotly heatmap draws all 10,000 routers as one object. |
| **Pytest** | unittest | Shorter tests and clearer failure messages, and Streamlit's `AppTest` works with it. |
| **A 100 x 100 grid** | Random graphs, real internet maps | A grid gives exactly 10,000 routers, a clear picture, and a heuristic (grid distance) that can be proved admissible. Real maps are listed as a future improvement. |

## 4. A\* Search

### How it works

A\* keeps a *frontier*: a priority queue of routers it could explore next. Each step, it removes the router with the lowest score

```
f(n) = g(n) + h(n)
```

- **g(n):** the real cost of the cheapest path found so far from the start to router *n*.
- **h(n):** the **heuristic**, an estimate of the cost still remaining from *n* to the destination.

It then looks at each neighbour of *n*. If going through *n* gives a neighbour a cheaper path than before, A\* records it and adds the neighbour to the frontier. The search stops as soon as the destination is taken from the frontier. Following the recorded parents back from the destination gives the path.

My implementation (`src/routing_sim/astar.py`) uses Python's `heapq` as the priority queue. When two routers have the same *f*, it prefers the one with the smaller *h* (closer to the goal). It returns a result with the start, destination, path, total cost, number of nodes explored, and execution time in milliseconds. Invalid routers, the same start and destination, and unreachable destinations all return a clear message instead of crashing.

### The heuristic

A\* is only guaranteed to find the cheapest path if the heuristic is **admissible**: it must never overestimate the real remaining cost. I did not want to just assume this, so I based the heuristic on the actual graph.

Routers are on a grid and identified by (row, column), so I used the **Manhattan distance** (rows apart + columns apart) multiplied by a scale factor:

```
h(n) = scale × ( |row_n − row_goal| + |col_n − col_goal| )
```

The scale is calculated from the network as the **smallest link cost per grid step** over all links. In my network every link connects neighbours one step apart, and costs are 1 to 5, so the scale is **1**.

**Why it is admissible:** every link costs at least `scale × (its grid length)`. Any path from *n* to the goal must cover at least the Manhattan distance in grid steps. So any path costs at least `scale × Manhattan distance`, which is exactly *h(n)*. The heuristic can never be too high. The same argument shows it is **consistent** (h(u) ≤ cost(u,v) + h(v) for every link), so A\* never has to re-expand a router.

This also holds after failures: removing links can only make paths more expensive, never cheaper. If a network had "shortcut" links between distant routers, the computed scale would automatically become smaller to keep the guarantee.

My tests check this directly. For four different destinations, they compute the exact remaining cost from all 10,000 routers and confirm *h(n)* is never larger. They also check consistency on every one of the 19,800 links, and admissibility after 500 router failures.

## 5. Dijkstra's algorithm

Dijkstra's algorithm (`src/routing_sim/dijkstra.py`) works the same way but chooses the router with the lowest **g(n)** only, with no heuristic. You can think of it as A\* with *h(n) = 0*. It spreads out evenly in all directions, like a ripple in a pond, until it reaches the destination. It always finds the cheapest path when all costs are positive.

To make the comparison fair, I wrote Dijkstra to match my A\* as closely as possible:

- the same input checks and result format
- the same priority-queue structure
- the same early stop at the destination
- the **same definition of "nodes explored"**: routers taken from the frontier and expanded, including the destination

## 6. Network failure recovery

`src/routing_sim/failure.py` contains a `FailureSimulator`. It keeps the original network unchanged and works on a copy:

- **Router failure:** the router and all its links are removed from the copy.
- **Connection failure:** just that one link is removed. Both routers stay up.
- **Multiple failures:** they accumulate until restored, including hundreds of random routers at once.
- **Restore:** a router or connection is put back with its **original** cost. A connection that failed on its own stays down even if its router comes back. `restore_all` resets everything.

Because failed components are **removed from the graph being searched**, neither A\* nor Dijkstra can ever choose them. As an extra safety check, every returned path is verified against the failure list.

The main function is `simulate_failure(start, destination, routers, connections, algorithm)`:

1. Find the current best route.
2. Apply the failures.
3. If a failed component was **on** that route, recalculate a new route. If not, keep the route (no recalculation needed).
4. Return the original path and cost, the new path and cost, the cost change, the recalculation time, and the section of the path that changed.

If the start or destination router has failed, or the failures cut them off from each other, the result says **"No available route"** and explains why.

**Example** (from the command-line demo, A\*, route (0, 0) → (99, 99)):

| Step | Failure | Cost before | Cost after |
|---|---|---|---|
| 1 | Router (49, 51) on the route | 348 | 349 (+1) |
| 2 | Connection (26, 23)–(27, 23) on the new route | 349 | 351 (+2) |
| 3 | Router (0, 99), not on the route | 351 | 351, no recalculation needed |
| 4 | Both neighbours of the destination (99, 99) | 351 | No available route |
| 5 | Restore everything | | 348, the original route again |

When router (49, 51) failed, 51 hops of the old route were replaced by a 49-hop detour between (48, 48) and (68, 77), costing only 1 more.

## 7. Network visualization

The dashboard (`app/streamlit_app.py`) has five tabs:

- **Network Overview:** total and active nodes and connections, and network status
- **AI Pathfinding:** find a route
- **Failure Recovery:** simulate failures and restore
- **Algorithm Comparison:** benchmark A\* and Dijkstra
- **Performance:** loading and timing figures

**The challenge:** drawing 10,000 routers as 10,000 dots, and 19,800 links as 19,800 lines, would make the browser freeze.

**My solution** (`src/routing_sim/visualization.py`):

- **Full map:** the whole network is a single Plotly **heatmap**, one colour cell per router (darker = higher average link latency). Routes, failed routers, failed links, start and destination are drawn on top as a small, fixed number of extra traces (at most 6). Each overlay is one trace that holds many line segments. The map is about 55 KB of data, and has the same number of traces with 1 failure or 2,000.
- **Zoomed view:** shows a small window (for example 13×13 routers) with real links drawn and labelled with their costs, so you can see exactly where a route bends around a failed router.
- **Performance tricks:**
  - The network is generated **once** per server and cached, so clicking buttons never rebuilds it.
  - Each browser tab gets its own failure simulator, so two people demoing at once don't interfere.

![Zoomed view of a failure](images/failure_zoom.png)

*Zoomed view after router (49, 51) failed: the red X marks the failed router and dotted red lines its links. The green recovered route goes around it.*

## 8. Testing with at least 10,000 nodes

I wrote **169 automated tests** with pytest. All of them pass, and GitHub Actions runs them on Python 3.12, 3.13 and 3.14 for every Pull Request.

| Test file | Tests | Examples of what is checked |
|---|---|---|
| `test_topology.py` | 34 | Exactly 10,000 nodes and 19,800 links; every link joins grid neighbours; all weights 1–5; the network is connected; the same seed gives the same network |
| `test_astar.py` | 29 | Known answers on small hand-built graphs; agrees with NetworkX's shortest path on the full network; heuristic never overestimates; invalid and unreachable requests |
| `test_dijkstra.py` | 8 | Known answers; agrees with NetworkX on the full network; invalid and unreachable requests |
| `test_comparison.py` | 24 | A\* and Dijkstra give the same cost on 44 routes; A\* never explores more nodes than Dijkstra (30 routes) |
| `test_failure.py` | 38 | Router, connection, multiple (up to 1,000 routers + 1,000 links) and repeated failures; recovered paths avoid failures and are optimal; no available route; start/destination failures; restoration back to an identical network |
| `test_experiments.py` | 4 | The large-scale failure experiment |
| `test_visualization.py` | 16 | One heatmap shows all 10,000 routers; trace count stays constant with 2,000+ failures; zoomed view |
| `test_dashboard.py` | 16 | Runs the real Streamlit app on the full network and clicks through routing, failures, no route, restore and comparison |

Other checks I ran:

- **Fresh installation:** cloned the repository into an empty folder, created a new virtual environment, installed only `requirements.txt`, and ran the tests: **all passed**.
- **Browser test:** started the dashboard and drove the whole demo in Chrome with an automated script, with no browser errors. The screenshots in the README come from this.
- **Large-scale failure experiment** (`scripts/failure_experiment.py`): for each failure level, 20 random long routes (start and destination at least 100 grid steps apart), with that share of routers failed at random.

| Routers failed | Route hit by failures | Recovered | No available route | Median cost increase | A\* median ms | Dijkstra median ms |
|---|---|---|---|---|---|---|
| 1% (100) | 11 / 20 | 20 | 0 | +0.5% | 20.78 | 28.79 |
| 5% (500) | 20 / 20 | 20 | 0 | +4.5% | 25.39 | 31.58 |
| 10% (1,000) | 20 / 20 | 20 | 0 | +7.5% | 19.70 | 27.22 |
| 20% (2,000) | 20 / 20 | 20 | 0 | +23.9% | 18.51 | 22.23 |
| 30% (3,000) | 20 / 20 | 19 | 1 | +46.7% | 19.04 | 19.93 |
| 40% (4,000) | 20 / 20 | 4 | 16 | +130.4% | 3.31 | 3.55 |

In **every** trial:
- the recovered path avoided all failed components
- A\* and Dijkstra found the same cost
- "No available route" was reported exactly when the two routers were really disconnected

Up to 20% of routers failed, every route could still be recovered. At 40% the grid breaks into separate islands, so most routes become impossible. The searches also become very fast there, because they run out of reachable routers quickly. (This matches the idea of a *percolation threshold* in grids.)

## 9. Algorithm comparison results

**Method:** both algorithms ran on the same network, routes and link costs. Each route had one untimed warm-up run, then 15 timed runs per algorithm measured with `time.perf_counter`, alternating which algorithm went first. I report the **median** time, because a single slow run (caused by Windows doing something in the background) should not distort the result.

Results (Windows 11 laptop, Python 3.14.5; raw output in `docs/results/benchmark_output.md`):

| Route | Hops | Cost (both) | A\* explored | Dijkstra explored | A\* ms | Dijkstra ms | Faster |
|---|---|---|---|---|---|---|---|
| Short (50,50)→(53,54) | 7 | 19 | 47 | 135 | 0.12 | 0.31 | A\* (2.5x) |
| Medium (25,25)→(50,50) | 50 | 91 | 1,104 | 3,135 | 3.32 | 9.40 | A\* (2.8x) |
| Straight across (50,0)→(50,99) | 119 | 245 | 6,405 | 9,571 | 21.26 | 27.79 | A\* (1.3x) |
| Corner to corner (0,0)→(99,99) | 200 | 348 | 9,997 | 10,000 | 37.34 | 28.49 | **Dijkstra** |
| Anti-diagonal (0,99)→(99,0) | 200 | 343 | 9,975 | 10,000 | 39.88 | 35.96 | **Dijkstra** |
| Centre to corner (50,50)→(99,99) | 100 | 173 | 4,324 | 9,947 | 20.53 | 34.92 | A\* (1.7x) |
| Random (63,11)→(68,90) | 96 | 191 | 4,543 | 8,197 | 15.74 | 23.56 | A\* (1.5x) |
| Random (6,63)→(42,42) | 57 | 107 | 1,308 | 3,145 | 3.99 | 8.42 | A\* (2.1x) |
| Random (83,76)→(79,61) | 21 | 39 | 234 | 774 | 0.85 | 2.20 | A\* (2.6x) |

**What the results show:**

1. **Same cost every time.** Both algorithms are exact, and my heuristic never overestimates, so A\* never gives a worse route.
2. **A\* explores fewer nodes:** a median of **43%** of what Dijkstra explores, because the heuristic steers it towards the destination.
3. **A\* is usually faster, but not always.** It won 7 of 9 routes, by 1.3x to 2.8x. On the two **corner-to-corner** routes, **Dijkstra was faster** (Dijkstra took about 24% and 10% less time). On those routes A\* explored 9,997 and 9,975 of 10,000 routers, almost the same as Dijkstra. The heuristic assumes every remaining step costs 1, but links actually average about 3, so when the destination is very far away almost every router still looks promising. A\* then does the same work as Dijkstra *plus* computing the heuristic for each router, so it is slower.

**Repeatability:** the exact times change from run to run because of laptop load. I ran the benchmark **four times** during the project, and the costs, node counts and winner of each route were the same every time.

**Dashboard timings:** in the dashboard, the first actions after starting the server are slower than these warmed-up benchmark numbers. In one session:
- network generation: 193 ms
- first corner-to-corner A\* search: 117.6 ms
- first recalculation: 91.7 ms

Running the same operations from a script took about 50 ms, 37 ms and 36 ms. The dashboard does no warm-up and Streamlit is also doing other work, so I report both kinds of number separately.

## 10. Problems encountered and how I solved them

1. **Making sure the heuristic was admissible.** My first idea was to use the plain Manhattan distance, which is only safe because the cheapest link costs 1. Instead, I calculated the scale from the graph (the smallest cost per grid step), proved why it never overestimates, and wrote tests that compare it with exact distances for every router.

2. **A\* was not always faster.** I expected A\* to win every time, but the benchmark showed Dijkstra winning on corner-to-corner routes. Instead of hiding this, I investigated it (see Section 9) and documented it. It taught me that an admissible heuristic can be too weak to help.

3. **The heuristic setup was slow.** The benchmark showed that preparing the heuristic took about **68 ms**, longer than any single route search. The code checked the node types on every link (39,600 checks). I changed it to check each router once, which brought it down to about **15–19 ms**. I also made it run once per network instead of once per route.

4. **Fair timing.** Timings on a laptop are noisy. I added a warm-up run, repeated each measurement, alternated which algorithm ran first, and reported the median.

5. **A wrong test, not a wrong algorithm.** One Dijkstra test expected a specific path, but two different paths had the same cost. The algorithm was correct, so I fixed the test to accept either path.

6. **Off-by-one in hop counts.** My first A\* demo printed "201 hops" when the path had 201 *routers*, which is 200 hops. I fixed the label.

7. **Recovered routes looked identical.** In the first failure demo, the shortened original and new paths looked the same, because the detour was hidden in the middle. I added a function that extracts just the rerouted section, which the dashboard also uses.

8. **Drawing 10,000 routers.** Drawing each router and link separately would freeze the browser, so I used one heatmap plus a fixed number of overlay traces (Section 7).

9. **Dashboard bugs found by testing:**
   - The automated dashboard tests showed that after finding a route, the failure picker still defaulted to "Custom" instead of "On current route", so a demo would fail the wrong router. I fixed it by only showing that choice once a route exists.
   - Browser screenshots showed that after clicking **Simulate Failure** the page jumped back to the first tab. The cause was a message box above the tabs that appeared and disappeared between reruns, which made Streamlit rebuild the tabs. I gave messages a fixed container.
   - Legends overlapped chart titles in narrow columns, and the zoomed view sometimes missed the failed router. I fixed both.

### Problems I did not fully solve

- **A\* is still slower than Dijkstra on corner-to-corner routes.** I found out why (the heuristic is admissible but too weak on long routes) and documented it, but I did not build a stronger heuristic. Landmark heuristics (ALT) would be the next step (Section 12).
- **Timing is still noisy.** Warm-up runs, repeats and medians made the results stable enough to compare, but times still change slightly between runs and between computers. Path costs and explored-router counts are exact. Times are only approximate.
- **Recovery searches again from scratch.** After a failure, the program runs a full new A\* search. This is fast enough at 10,000 routers, but it does not reuse the old search the way D\* Lite would.
- **Only a grid network.** All results come from a 100 x 100 grid. I did not test on irregular or real internet topologies, so the A\* vs Dijkstra numbers may differ there.
- **Heavy failures cannot be recovered.** When about 40% of routers fail, the grid splits into pieces, and many routes become impossible. The program reports "no available route" correctly, but no routing algorithm can fix a disconnected network.
- **The dashboard only runs locally.** I did not deploy it online, so someone has to install Python and run it to try it.

## 11. What I learned

- **Admissibility is something you prove, not assume.** A heuristic's correctness depends on the actual edge costs. A heuristic that is safe is not automatically useful: mine was admissible but too optimistic to help on long routes.
- **Measure before you claim.** "A\* is faster than Dijkstra" is what I expected, but the real answer was "usually, and it depends on how much the heuristic prunes." Careful benchmarking (warm-up, repetition, median) was needed to see this clearly.
- **Testing finds real bugs.** Comparing my algorithms with an independent reference (NetworkX) on thousands of routes gave me confidence they are correct. The dashboard tests and screenshots found bugs I would not have noticed by reading the code.
- **Scale changes the design.** Code that is fine for 100 routers, such as drawing every node, does not work for 10,000. Choosing the right representation (a heatmap) mattered more than small optimizations.
- **Network resilience has limits.** A grid network stays well connected even with 20% of its routers down, but around 40% it falls apart.
- **Professional workflow.** I used feature branches, Pull Requests reviewed before merging, and automatic testing with GitHub Actions.

## 12. Future improvements

- **Realistic networks:** irregular topologies (scale-free networks, or real ISP maps such as the Internet Topology Zoo) instead of a grid.
- **Stronger heuristics:** landmark-based heuristics (ALT) or bidirectional A\* to prune more on long routes.
- **Incremental replanning:** D\* Lite or LPA\*, which repair a route after a failure instead of searching again from scratch.
- **Dynamic traffic:** link costs that change with congestion, and many traffic flows at the same time.
- **Backup routes:** precompute disjoint backup paths so recovery is instant (like "fast reroute" in real networks).
- **Search animation:** show which routers each algorithm explored, to make the difference between A\* and Dijkstra visible.
- **Online deployment:** host the dashboard on Streamlit Community Cloud so anyone can try it.

## 13. Conclusion

I built a working simulator that routes traffic across a **10,000-router network** with A\* Search and compares it with Dijkstra's algorithm. It recovers automatically from router and connection failures and shows everything in an interactive dashboard. 169 automated tests confirm the algorithms are correct on the full network, and that failed components are never used.

The comparison gave an honest and interesting result:
- Both algorithms always find the same cheapest route.
- A\* explores fewer than half as many routers in a typical case and is faster on most routes.
- But on very long routes the heuristic barely helps, and Dijkstra is faster.

The failure experiment showed the network can lose 20% of its routers and still recover every tested route.

Overall, this project showed me how AI search algorithms work in a realistic setting, why heuristic design matters, and why measured evidence is better than assumptions.
