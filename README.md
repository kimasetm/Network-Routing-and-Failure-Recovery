# AI-Powered Network Routing and Failure Recovery Simulator

[![Tests](https://github.com/kimasetm/Network-Routing-and-Failure-Recovery/actions/workflows/tests.yml/badge.svg)](https://github.com/kimasetm/Network-Routing-and-Failure-Recovery/actions/workflows/tests.yml)

Artificial Intelligence final project. The simulator builds a computer network of **10,000 routers**. It routes traffic between any two routers with the **A\* Search** algorithm and compares A\* with **Dijkstra's algorithm**. When routers or links fail, it automatically finds a new route around the failure. An interactive **Streamlit** dashboard shows the whole network, the routes, the failures and the recovered routes.

![Failure recovery in the dashboard](docs/images/failure_recovery.png)

*A router on the best route from (0, 0) to (99, 99) has failed (red X). The simulator recalculated the route (green) around it: cost 348 → 349.*

## Features

- **Large network:** a 100x100 grid of 10,000 routers and 19,800 links. Each link has a latency cost from 1 to 5, generated from a fixed seed so results are reproducible.
- **A\* Search routing:** finds the minimum-cost route between any two routers, using a heuristic that is proven not to overestimate.
- **Dijkstra's algorithm:** the same routing problem solved without a heuristic, for comparison.
- **Algorithm comparison:** both algorithms run on identical routes; route cost, nodes explored, execution time and whether a path was found are measured and charted.
- **Failure simulation:** disable individual routers, individual connections, or hundreds of random routers. All failures are simulated in memory.
- **Automatic route recovery:** if a failure hits the current route, a new route that avoids every failed component is calculated. The result shows the original and new paths, the cost change, and the recalculation time.
- **Unavailable routes:** a clear "No available route" message when the start or destination has failed or the network is cut in two.
- **Restoration:** restore single routers or connections, or the whole network.
- **Interactive dashboard:** a full network map, a zoomed view with real link weights, comparison charts and performance figures.
- **Automated tests:** 169 pytest tests, run automatically by GitHub Actions on every Pull Request.

## AI algorithms used

Routing is a **search problem**: the routers are states, the links are actions, and the link weights are step costs. The goal is the cheapest path from a start state to a goal state.

### A\* Search (`src/routing_sim/astar.py`)

A\* always expands the frontier router with the lowest

```
f(n) = g(n) + h(n)
```

- **g(n)** is the cost of the cheapest path found so far from the start to router *n*.
- **h(n)** is a heuristic estimate of the remaining cost from *n* to the destination.

**Heuristic:** routers sit on a grid, so h(n) is the **Manhattan distance** to the destination (rows apart + columns apart) times a scale factor. The scale is **calculated from the graph**, not assumed: it is the smallest link cost per grid step over all links. On this network every link joins neighbours one step apart and costs at least 1, so the scale is **1**.

**Why the heuristic is admissible:** every link costs at least `scale × its grid length`, so any route from *n* to the destination costs at least `scale × Manhattan distance = h(n)`. The heuristic never overestimates, so A\* always returns the cheapest route. The same reasoning shows it is consistent, so each router is expanded at most once. Failures only remove links, so the guarantee still holds on a damaged network. The tests check this against exact shortest-path distances for every router.

### Dijkstra's algorithm (`src/routing_sim/dijkstra.py`)

Dijkstra always expands the frontier router with the lowest **g(n)**. It is A\* with h(n) = 0: it searches outward evenly in every direction. It uses the same input validation, result format and "nodes explored" definition as A\*, so the comparison is fair.

## Technologies used

| Technology | Used for |
|---|---|
| **Python 3.12+** | All code |
| **NetworkX** | Network graph data structure, and an independent reference to check our shortest paths in tests |
| **Streamlit** | Interactive web dashboard |
| **Plotly** | Network map (heatmap), zoomed network view, comparison charts |
| **pandas** | Table support used by Streamlit |
| **Pytest** | 169 automated tests, including end-to-end dashboard tests with Streamlit `AppTest` |
| **GitHub + GitHub Actions** | Feature branches, Pull Requests, automatic test runs on Python 3.12-3.14 |

A\*, Dijkstra, failure recovery and the benchmark are implemented in this project; NetworkX is used for the graph structure and as an independent check in the tests.

## Project structure

```
.
├── app/streamlit_app.py       # Streamlit dashboard
├── src/routing_sim/           # Core package (no UI code)
│   ├── topology.py            #   10,000-router grid network
│   ├── astar.py               #   A* Search + admissible heuristic
│   ├── dijkstra.py            #   Dijkstra's algorithm
│   ├── comparison.py          #   A* vs Dijkstra benchmark
│   ├── failure.py             #   failure simulation and route recovery
│   ├── experiments.py         #   large-scale random failure experiment
│   └── visualization.py       #   Plotly figures
├── scripts/                   # Command-line demos and benchmarks
├── tests/                     # Pytest tests (169)
├── docs/                      # Final report, slides, demo script, results, screenshots
├── .github/workflows/tests.yml  # GitHub Actions: pytest on Pull Requests
├── .streamlit/config.toml     # Dashboard theme
├── requirements.txt
└── pyproject.toml
```

## Installation

You need **Python 3.12 or newer** (NetworkX 3.7 requires it) and **Git**.

```powershell
git clone https://github.com/kimasetm/Network-Routing-and-Failure-Recovery.git
cd Network-Routing-and-Failure-Recovery
python -m venv .venv
.venv\Scripts\Activate.ps1          # Windows PowerShell
# source .venv/bin/activate         # macOS / Linux
pip install -r requirements.txt
```

All dependencies are listed in `requirements.txt`. The lower bounds are the versions the project was tested with: NetworkX 3.7, Streamlit 1.68, Plotly 7.2, pandas 3.1, pytest 9.2. A fresh clone installed this way passes all tests. No dataset needs to be downloaded: the network is generated in code from seed 42.

## How to run the application

From the project folder, with the virtual environment activated:

```powershell
streamlit run app/streamlit_app.py
```

Then open **http://localhost:8501**. Stop the server with `Ctrl+C`. Without activating the environment, run `.venv\Scripts\python.exe -m streamlit run app/streamlit_app.py` instead.

| Tab | What you can do |
|---|---|
| **Network Overview** | See total, active and failed nodes and connections, the network status (Healthy, Degraded or Partitioned), and a map of all 10,000 routers |
| **AI Pathfinding** | Choose start, destination and A\* or Dijkstra in the sidebar (or a preset), click **Find Best Route**, and see the path, cost, hops, nodes explored and execution time |
| **Failure Recovery** | Choose a router or connection on the route (or a custom one, or many random routers), click **Simulate Failure**, and compare the original and recovered routes. **Restore Network** brings everything back |
| **Algorithm Comparison** | Click **Run Comparison** to benchmark A\* and Dijkstra on 9 standard routes or the current route: table, time chart, nodes-explored chart and cost chart |
| **Performance** | Check the full network loaded, and see the generation, routing and recalculation times |

**Map legend:**
- amber circle = start, violet star = destination
- blue = best route, dashed grey = original route, green = recovered route
- red X = failed router, dotted red = failed connection
- background: one cell per router; darker cells have higher average link latency

Drag on a map to zoom; double-click to reset.

**Why the dashboard stays fast:**
- The network is generated once per server and cached.
- The full map is a single heatmap plus at most 6 overlay traces, instead of 10,000 markers and 19,800 lines. It stays about 55 KB with 1 or 2,000 failures.
- The zoomed view draws real links only for the routers in its window.

### Command-line demos

```powershell
python scripts/demo_topology.py                  # network summary: 10,000 nodes, 19,800 links, connected
python scripts/demo_astar.py 10 5 80 90          # A* route between two routers
python scripts/demo_failure.py                   # failures, recovery, no route, restore
python scripts/benchmark.py --repeats 15         # A* vs Dijkstra benchmark
python scripts/failure_experiment.py             # recovery with 1%-40% of routers failed
```

## Results

All numbers below are real measurements from this code on a Windows 11 laptop with Python 3.14.5. Raw outputs are in [`docs/results/`](docs/results/). Times vary between runs with computer load; costs and node counts do not.

**A\* vs Dijkstra:** 9 routes, 15 timed runs each, median time. Full table: [docs/benchmark_results.md](docs/benchmark_results.md).

| Route | Cost (both) | A\* explored | Dijkstra explored | A\* ms | Dijkstra ms | Faster |
|---|---|---|---|---|---|---|
| Short (50,50)→(53,54) | 19 | 47 | 135 | 0.12 | 0.31 | A\* |
| Medium (25,25)→(50,50) | 91 | 1,104 | 3,135 | 3.32 | 9.40 | A\* |
| Centre to corner (50,50)→(99,99) | 173 | 4,324 | 9,947 | 20.53 | 34.92 | A\* |
| Corner to corner (0,0)→(99,99) | 348 | 9,997 | 10,000 | 37.34 | 28.49 | **Dijkstra** |

- Both algorithms found the **same minimum cost on every route**.
- A\* explored a median of **43%** as many routers as Dijkstra.
- A\* was faster on 7 of 9 routes (1.3-2.8x). **Dijkstra was faster on the 2 corner-to-corner routes**: there the heuristic (1 per step, while links average about 3) rules out almost nothing, and A\*'s extra work per router costs more than it saves.

**Random failures:** 20 random long routes per failure level (start and destination at least 100 steps apart).

| Routers failed | Routes recovered | No available route | Median cost increase |
|---|---|---|---|
| 1% (100) | 20 / 20 | 0 | +0.5% |
| 10% (1,000) | 20 / 20 | 0 | +7.5% |
| 20% (2,000) | 20 / 20 | 0 | +23.9% |
| 30% (3,000) | 19 / 20 | 1 | +46.7% |
| 40% (4,000) | 4 / 20 | 16 | +130.4% |

In every trial, recovered paths avoided all failed components, and A\* and Dijkstra agreed on the cost. A route was reported unavailable exactly when the start and destination were truly disconnected. At 40% failures the grid breaks apart into islands, so most routes become impossible.

## How to test the application

```powershell
python -m pytest            # all 169 tests (about 30-80 seconds)
python -m pytest -v         # list every test
```

| Test file | Tests | What it checks |
|---|---|---|
| `test_topology.py` | 34 | Exactly 10,000 nodes, 19,800 links, positive weights, connected, same seed gives the same network |
| `test_astar.py` | 29 | Known answers on small graphs, matches NetworkX on the full network, heuristic never overestimates, invalid and unreachable requests |
| `test_dijkstra.py` | 8 | Known answers, matches NetworkX, invalid and unreachable requests |
| `test_comparison.py` | 24 | Same cost on 44 routes, A\* never explores more nodes than Dijkstra, benchmark table |
| `test_failure.py` | 38 | Router, connection, multiple and random failures, recovery, no route, start/destination failures, restoration |
| `test_experiments.py` | 4 | Large-scale failure experiment |
| `test_visualization.py` | 16 | Map shows all 10,000 routers in one heatmap, constant trace count with 2,000+ failures, zoomed view |
| `test_dashboard.py` | 16 | The real Streamlit app on the full network: routing, failures, no route, restore, comparison |

**GitHub Actions** (`.github/workflows/tests.yml`) runs the whole suite on Python 3.12, 3.13 and 3.14 for every Pull Request into `dev` or `main`.

## Screenshots

All screenshots were captured from the running dashboard.

| Network overview | AI pathfinding |
|---|---|
| ![Overview](docs/images/dashboard_overview.png) | ![Pathfinding](docs/images/pathfinding.png) |
| **Zoomed view after a failure** | **Algorithm comparison** |
| ![Zoomed failure](docs/images/failure_zoom.png) | ![Comparison](docs/images/comparison.png) |

## Project limitations

- **Simple topology.** The network is a regular grid where every router has at most 4 neighbours. Real networks are irregular, with hubs and long-distance links.
- **Static, simulated link costs.** Weights are random integers from 1 to 5. There is no real traffic, congestion, bandwidth or changing latency. Links are undirected and cost the same in both directions.
- **Weak heuristic on long routes.** The heuristic must assume the cheapest link (cost 1) to stay admissible, while links average about 3. On very long routes A\* prunes almost nothing and can be slower than Dijkstra.
- **Single routes, not routing protocols.** The simulator finds one best route at a time. It does not model routing tables, protocols such as OSPF or BGP, or many traffic flows at once.
- **Recovery recalculates from scratch.** After a failure the whole route is searched again rather than repaired incrementally.
- **Simulation only.** Failures are simulated in memory; nothing connects to real network devices.
- **Timings depend on the computer.** All measurements come from one Windows laptop. The algorithms are pure Python, so absolute times are slower than a compiled implementation would be. The first click in a freshly started dashboard is slower than the warmed-up benchmark numbers.
- **Dashboard state is temporary.** Each browser tab keeps its own copy of the network in memory; refreshing the page resets the simulation. The dashboard always uses the 100x100 grid.

## Future improvements

- **Realistic topologies:** random geometric or scale-free networks, or real ISP maps such as the Internet Topology Zoo.
- **Stronger heuristics:** landmark-based (ALT) heuristics, or bidirectional A\*, to prune more on long routes.
- **Incremental replanning:** algorithms such as D\* Lite or LPA\* that repair a route after a failure instead of starting over.
- **Dynamic traffic:** link costs that change with congestion, and many flows at once.
- **Backup paths:** precomputed disjoint backup routes (fast reroute), so recovery is instant.
- **Search animation:** a dashboard view of which routers each algorithm explored.
- **Deployment:** host the dashboard online, for example on Streamlit Community Cloud.
- **Scale:** faster data structures, such as NumPy or a compiled language, for networks with millions of routers.

## Documentation

- [Final report](docs/final_report.md)
- [Presentation slides](docs/final_presentation.pptx)
- [Final presentation script and video guide](docs/final_presentation_script.md)
- [Demo script](docs/demo_script.md): what to say, step-by-step live demo, backup video
- [Simple presentation](docs/simple_presentation.pptx): 6-slide short version in a dark network-dashboard style
- [Short presentation script and example video guide](docs/presentation_video_script.md)
- [Lessons presentation](docs/lessons_presentation.pptx): 7 slides on the project, a website walkthrough, a summary of the problems I met and what I learned
- [Lessons presentation script and full video guide](docs/lessons_presentation_script.md)
- [Benchmark results](docs/benchmark_results.md)

## Development workflow

- **Branches:**
  - `main` holds the final approved project.
  - `dev` is the integration branch.
  - Each feature was built on its own `feature/*` branch from the latest `dev`: `network-topology`, `astar-routing`, `dijkstra-comparison`, `failure-recovery`, `network-visualization`, `testing-docs`.
- **Pull Requests:** features reach `dev` only through Pull Requests that are tested and reviewed before merging.
