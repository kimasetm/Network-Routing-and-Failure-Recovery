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
python scripts/demo_topology.py   # print a summary of the 10,000-node network
python -m pytest                  # run the test suite
```

The network is generated programmatically from a fixed seed (`42`), so no large dataset is stored in the repository.

## Branching model

| Branch | Purpose |
| --- | --- |
| `main` | Stable, final project only |
| `dev` | Main development and integration branch |
| `feature/*` | One branch per feature, created from the latest `dev` |

All changes reach `dev` through Pull Requests that are reviewed before merging. Nobody pushes directly to `dev` or `main`.

Feature branches: `feature/network-topology`, `feature/astar-routing`, `feature/dijkstra-comparison`, `feature/failure-recovery`, `feature/network-visualization`, `feature/testing-docs`.
