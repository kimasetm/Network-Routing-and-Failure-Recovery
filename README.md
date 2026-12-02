# AI-Powered Network Routing and Failure Recovery Simulator

Artificial Intelligence final project. It simulates a large computer network, routes traffic with **A\* Search**, compares it with **Dijkstra's algorithm**, and recovers from router or link failures by finding an alternative route automatically.

## Features

1. **Network failure recovery.** Simulate router (node) or connection (edge) failures and recalculate an alternative route with A\* Search.
2. **A\* vs Dijkstra comparison.** Compare execution time, path cost, and number of explored nodes.
3. **Network visualization.** An interactive Streamlit + Plotly dashboard showing the network, normal routes, failed devices, and recovered routes.
4. **Scale.** The simulated network has 10,000 nodes (a 100x100 grid).

## Tech stack

Python · NetworkX · Streamlit · Plotly · Pytest · GitHub

## Project structure

```
.
├── .streamlit/        # Dashboard theme
├── app/               # Streamlit dashboard (streamlit_app.py)
├── docs/              # Project documentation and benchmark results
├── scripts/           # Command-line demos
├── src/routing_sim/   # Core package: topology, astar, dijkstra, comparison,
│                      #   failure, visualization (no UI code)
├── tests/             # Pytest test suite (including dashboard tests)
├── CLAUDE.md          # Project rules for Claude Code
├── requirements.txt
└── README.md
```

## Setup

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## Run the dashboard

From the project root, with the virtual environment activated:

```powershell
streamlit run app/streamlit_app.py
```

Then open **http://localhost:8501** in a browser. Without activating the environment, use `.venv\Scripts\python.exe -m streamlit run app/streamlit_app.py`. Stop the server with `Ctrl+C`.

The 10,000-router network is generated once when the server starts (under a second) and cached; clicking buttons never regenerates it. Each browser tab has its own failure simulator, so demos in different tabs don't interfere.

| Tab | What it shows |
|---|---|
| **Network Overview** | Total and active nodes and connections, failed nodes and connections, network status (Healthy, Degraded or Partitioned), and a map of all 10,000 routers |
| **AI Pathfinding** | Pick start, destination and A\* or Dijkstra in the sidebar, then **Find Best Route**: cost, hops, nodes explored, execution time, the full path, and the route on the map and in a zoomed view with link weights |
| **Failure Recovery** | Disable a router or connection on the route (or any custom one, or many random routers) with **Simulate Failure**. Shows the original and recovered routes, cost change, recalculation time and a failure log. **Restore Network** brings everything back; individual components can be restored too |
| **Algorithm Comparison** | **Run Comparison** benchmarks A\* and Dijkstra on 9 standard routes or the current one, optionally on the damaged network: comparison table, execution-time, nodes-explored and path-cost charts, and an explanation |
| **Performance** | Whether the full network loaded, network generation time, last routing and recalculation times, and how the dashboard stays responsive |

**Map legend:** amber circle = start, violet star = destination, blue = best route, dashed grey = original route, green = recovered route, red X / dotted red = failed routers / connections. The background has one cell per router; darker cells have higher average link latency. Drag on a map to zoom; double-click to reset.

**Why it stays fast:** the full map is a single Plotly heatmap (one cell per router) plus at most 6 overlay traces (7 traces in total), instead of 10,000 markers and 19,800 lines. The map uses about 55 KB of data and has the same number of traces with 1 or 2,000 failures. The zoomed view draws real links only for the few hundred routers in its window.

## Usage

```powershell
python scripts/demo_topology.py            # print a summary of the 10,000-node network
python scripts/demo_astar.py               # A* route from (0, 0) to (99, 99)
python scripts/demo_astar.py 10 5 80 90    # A* route from (10, 5) to (80, 90)
python scripts/benchmark.py                # compare A* and Dijkstra
python scripts/demo_failure.py             # simulate failures and route recovery
python -m pytest                           # run the test suite
```

The network is generated programmatically from a fixed seed (`42`), so no large dataset is stored in the repository.

From Python:

```python
from routing_sim.topology import generate_network
from routing_sim.astar import astar_search

graph = generate_network()
result = astar_search(graph, (0, 0), (99, 99))
print(result.path, result.cost, result.nodes_explored, result.execution_time_ms)
```

## A\* Search

A\* (`src/routing_sim/astar.py`) always expands the frontier node with the smallest

```
f(n) = g(n) + h(n)
```

- `g(n)`: cost of the cheapest path found so far from the start to `n`.
- `h(n)`: estimated remaining cost from `n` to the destination.

**Heuristic.** Routers sit on a grid, so `h(n)` is the Manhattan distance to the destination multiplied by a scale factor. The scale is computed from the graph itself as the smallest edge cost per unit of grid distance (`min weight / manhattan length` over all links). On the default grid every link joins neighbours one step apart and weights are 1-5, so the scale is **1**.

**Why it is admissible.** Every link costs at least `scale x` its Manhattan length, so any route from `n` to the destination costs at least `scale x manhattan(n, destination) = h(n)`. The heuristic never overestimates, so A\* returns the minimum-cost path. The same argument shows it is consistent, so each router is expanded at most once. Failed routers or links only make routes longer, so the guarantee still holds after failures. The tests check this against exact shortest-path distances on the full network.

`astar_search` returns a `RouteResult` with the start, destination, path, total cost, number of nodes explored, and execution time in milliseconds. Invalid nodes and unreachable destinations return `found=False` with a message instead of raising an error.

## Branching model

| Branch | Purpose |
| --- | --- |
| `main` | Stable, final project only |
| `dev` | Main development and integration branch |
| `feature/*` | One branch per feature, created from the latest `dev` |

All changes reach `dev` through Pull Requests that are reviewed before merging. Nobody pushes directly to `dev` or `main`.

Feature branches: `feature/network-topology`, `feature/astar-routing`, `feature/dijkstra-comparison`, `feature/failure-recovery`, `feature/network-visualization`, `feature/testing-docs`.

## A\* vs Dijkstra comparison

`src/routing_sim/dijkstra.py` implements Dijkstra's algorithm with the same input validation, result type and definition of "nodes explored" as A\*. `src/routing_sim/comparison.py` runs both on identical requests and measures route cost, nodes explored, execution time (`time.perf_counter`, median of repeated runs after a warm-up) and whether a path was found. `comparison_table()` returns rows ready for the dashboard.

```python
from routing_sim.comparison import run_benchmark, comparison_table
rows = comparison_table(run_benchmark(generate_network(), repeats=7))
```

**Findings** (full table and explanation in [docs/benchmark_results.md](docs/benchmark_results.md)):

- Both algorithms always return the same minimum cost.
- A\* explores a median of 43% as many nodes as Dijkstra, and is 1.3-3x faster on short, medium and most random routes.
- On corner-to-corner routes the heuristic prunes almost nothing (9,997 vs 10,000 nodes), so A\*'s extra per-node work makes **Dijkstra about 10-25% faster**. A\* is not automatically faster.

## Network failure recovery

`src/routing_sim/failure.py` simulates router and connection failures **in memory only**; no real network devices are touched.

`FailureSimulator` keeps the original network unchanged and removes failed routers (with all their links) and failed connections from a working copy. Because failed components are absent from the graph being searched, neither A\* nor Dijkstra can route through them. As an extra safeguard, every route is also checked against the failure list.

```python
from routing_sim.failure import FailureSimulator

sim = FailureSimulator(generate_network())
rec = sim.simulate_failure((0, 0), (99, 99), routers=[(49, 51)])          # A* by default
rec = sim.simulate_failure((0, 0), (99, 99), connections=[((26, 23), (27, 23))],
                           algorithm="Dijkstra")                          # failures accumulate
print(rec.original.path, rec.recovered.path, rec.cost_change, rec.recalculation_time_ms)
sim.restore_router((49, 51)); sim.restore_all()
```

- `simulate_failure()` finds the current best route, applies the failures, and recalculates **only if** a failed component was on that route. It returns both paths, both costs, the cost change, the recalculation time, and `rerouted_segment()` showing where the path changed.
- Failures accumulate across calls. `restore_router`, `restore_connection` and `restore_all` bring components back with their original weights. A connection failed on its own stays down when its router is restored.
- If the start or destination router has failed, or the failures disconnect them, the result says **"No available route"** and why.
- A\*'s heuristic scale is computed once on the healthy network. Failures only remove links, so it stays admissible on any damaged network, and A\* and Dijkstra still agree on costs after failures.

Example (`python scripts/demo_failure.py`, A\*, (0, 0) to (99, 99)):

| Step | Failure | Original cost | Alternative cost | Change | Recalculation |
|---|---|---|---|---|---|
| 1 | Router (49, 51) on the route | 348 | 349 | +1 | ~36 ms |
| 2 | Connection (26, 23)-(27, 23) on the new route | 349 | 351 | +2 | ~37 ms |
| 3 | Router (0, 99), not on the route | 351 | 351 | 0 | not needed |
| 4 | Both neighbours of (99, 99) | 351 | No available route | - | ~58 ms |
| 5 | Restore all | - | 348 | back to original | - |
