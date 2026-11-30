# CLAUDE.md

Rules for Claude Code in this project. Follow them in every session.

## Project

**AI-Powered Network Routing and Failure Recovery Simulator**, an Artificial Intelligence final project.

- GitHub repo: https://github.com/kimasetm/Network-Routing-and-Failure-Recovery (public, owned by the user's personal account `kimasetm`)
- Do NOT invite collaborators (including the professor, `dgriff24`) unless the user explicitly asks.
- Platform: Windows. Claude Code runs all Git and GitHub operations; the user does not type Git commands.

## Requirements

1. **Network failure recovery:** simulate router (node) or connection (edge) failures and automatically recalculate an alternative route with **A\* Search**.
2. **A\* vs Dijkstra comparison:** compare execution time, path cost, and number of explored nodes.
3. **Network visualization:** interactive dashboard showing the network, normal routes, failed devices, and recovered routes.
4. **Scale:** the simulated network MUST contain at least **10,000 nodes**. Start with a **100x100 grid**.

## Technologies

Python, NetworkX, Streamlit, Plotly, Pytest, GitHub.

## Layout

- `src/routing_sim/`: core package (topology, routing, recovery, comparison). No UI code.
- `app/`: Streamlit dashboard
- `scripts/`: command-line demos
- `tests/`: Pytest tests (`python -m pytest`, using `.venv\Scripts\python.exe`)
- `docs/`: documentation

## Branches

- `main`: contains only the final approved version.
- `dev`: the integration branch.
- Planned feature branches:
  1. `feature/network-topology` (done, merged into `dev`)
  2. `feature/astar-routing`
  3. `feature/dijkstra-comparison`
  4. `feature/failure-recovery`
  5. `feature/network-visualization`
  6. `feature/testing-docs`

## Pull Request workflow (permanent rules)

- Every new feature branch starts from the **latest `dev`**.
- All development happens on feature branches.
- Make real, incremental commits during development.
- Push commits **only to the active feature branch**.
- Create GitHub Pull Requests with **`dev` as the base branch** (`gh pr create --base dev`).
- **Never merge a PR automatically** during feature development. The user reviews and merges.
- **Never push directly to `dev` or `main`.**
- Run relevant tests before opening a PR, and report the results in the PR description.
- After each PR is merged, update local `dev` (`git checkout dev` then `git pull --ff-only`) before starting another feature.
- Merging `dev` into `main` happens only when the user explicitly asks, also through a PR.

## Safety rules

- Never force push.
- No destructive resets (`git reset --hard`, etc.), never rewrite pushed history, and never delete existing work.
- Never create PRs for work that is already merged.
- Never ask for passwords or tokens in chat; if authentication is needed, tell the user exactly what to run (e.g. `! gh auth login`).
- Work in stages: finish the requested stage, report, and stop.
