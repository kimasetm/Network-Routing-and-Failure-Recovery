# CLAUDE.md

Rules for Claude Code in this project. Follow them in every session.

## Project

**AI-Powered Network Routing and Failure Recovery Simulator**, an Artificial Intelligence final project.

- GitHub repo: https://github.com/kimasetm/Network-Routing-and-Failure-Recovery (public, owned by the user's personal account `kimasetm`)
- Do NOT invite collaborators (including the professor, `dgriff24`) unless the user explicitly asks.
- Platform: Windows. Claude Code runs all Git operations; the user does not type Git commands.

## Requirements

1. **Network failure recovery:** simulate router (node) or connection (edge) failures and automatically recalculate an alternative route with **A\* Search**.
2. **A\* vs Dijkstra comparison:** compare execution time, path cost, and number of explored nodes.
3. **Network visualization:** interactive dashboard showing the network, normal routes, failed devices, and recovered routes.
4. **Scale:** the simulated network MUST contain at least **10,000 nodes**. Start with a **100x100 grid**.

## Technologies

Python, NetworkX, Streamlit, Plotly, Pytest, GitHub.

## Layout

- `src/routing_sim/`: core package (topology, routing, recovery, comparison)
- `app/`: Streamlit dashboard
- `tests/`: Pytest tests
- `docs/`: documentation

## Branching rules

- `main`: stable, final project only. **Never merge into `main` unless the user explicitly asks.**
- `dev`: main development and integration branch.
- Feature branches, each created from the **latest `dev`**:
  1. `feature/network-topology`
  2. `feature/astar-routing`
  3. `feature/dijkstra-comparison`
  4. `feature/failure-recovery`
  5. `feature/network-visualization`
  6. `feature/testing-docs`

## Workflow for each feature

1. Pull the latest `dev`, then create the feature branch from it.
2. Develop with **multiple meaningful commits** as work progresses.
3. Run the relevant tests (`python -m pytest`).
4. Commit the completed changes.
5. Push the feature branch to GitHub.
6. Merge the feature into `dev` (use `--no-ff` to keep feature history visible).
7. Push `dev` to GitHub.
8. Do NOT merge into `main` until explicitly requested.

## Safety rules

- Never force push.
- No destructive resets (`git reset --hard`, etc.) and never delete existing work.
- Never ask for passwords or tokens in chat; if authentication is needed, tell the user exactly what to run.
- Work in stages: finish the requested stage, report, and stop.
