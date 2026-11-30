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
- `tests/`: Pytest tests (run with `.venv\Scripts\python.exe -m pytest`)
- `docs/`: documentation

## Branches

- `main`: the final completed project.
- `dev`: the integration branch.
- Feature branches, in order (each created from the latest `dev`):
  1. `feature/astar-routing`
  2. `feature/dijkstra-comparison`
  3. `feature/failure-recovery`
  4. `feature/network-visualization`
  5. `feature/testing-docs`
- `feature/network-topology` is already merged into `dev` (done).

## GitHub workflow (permanent rules)

1. Always create new feature branches from the **latest `dev`**.
2. Develop and commit code **only on feature branches**.
3. Make **multiple meaningful commits** while developing.
4. Push feature branches to GitHub.
5. Create **one Pull Request per completed feature**, targeting `dev` (`gh pr create --base dev`).
6. **NEVER push code directly to `dev` or `main`.**
7. **NEVER automatically merge Pull Requests.** The user personally reviews and merges each PR on GitHub.
8. After creating a PR, give the user its URL and **STOP**.
9. Wait until the user confirms they manually merged the PR before starting the next feature.
10. After the user confirms the merge, update local `dev` (`git checkout dev`, `git pull --ff-only origin dev`) and create the next feature branch from it.
11. Do **not** create separate PRs for setup, workflow configuration, or documentation-only setup changes. Include necessary configuration updates in the next actual feature PR.
12. Run relevant tests before opening a PR.

## Pull Request contents

Every feature PR must contain:

- A clear title
- A short explanation of the feature
- A summary of what was implemented
- Test results

No AI attribution anywhere: no "Generated with Claude Code" footer in PRs and no `Co-Authored-By` trailer in commits.

## Safety rules

- Never force push.
- No destructive resets (`git reset --hard`, etc.), never rewrite pushed history, and never delete existing work.
- Never create PRs for work that is already merged.
- Never ask for passwords or tokens in chat; if authentication is needed, tell the user exactly what to run (e.g. `! gh auth login`).
- Work in stages: finish the requested stage, report, and stop.
