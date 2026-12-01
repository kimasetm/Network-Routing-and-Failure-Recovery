# AI-Powered Network Routing and Failure Recovery Simulator

Artificial Intelligence final project. It simulates a large computer network, routes traffic with **A\* Search**, compares it with **Dijkstra's algorithm**, and recovers from router or link failures by finding an alternative route automatically.

> **Status:** project setup. The application has not been built yet.

## Planned features

1. **Network failure recovery.** Simulate router (node) or connection (edge) failures and recalculate an alternative route with A\* Search.
2. **A\* vs Dijkstra comparison.** Compare execution time, path cost, and number of explored nodes.
3. **Network visualization.** An interactive Streamlit + Plotly dashboard showing the network, normal routes, failed devices, and recovered routes.
4. **Scale.** The simulated network has at least 10,000 nodes, starting with a 100x100 grid.

## Tech stack

Python · NetworkX · Streamlit · Plotly · Pytest · GitHub

## Project structure

```
.
├── app/               # Streamlit dashboard
├── docs/              # Project documentation
├── scripts/           # Command-line demos
├── src/routing_sim/   # Core simulator package (topology, routing, recovery)
├── tests/             # Pytest test suite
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

## Usage

```powershell
python scripts/demo_topology.py            # print a summary of the 10,000-node network
python scripts/demo_astar.py               # A* route from (0, 0) to (99, 99)
python scripts/demo_astar.py 10 5 80 90    # A* route from (10, 5) to (80, 90)
python scripts/benchmark.py                # compare A* and Dijkstra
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
