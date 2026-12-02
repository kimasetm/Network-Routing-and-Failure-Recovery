"""Measure route recovery as more and more routers fail.

Run from the project root:
    python scripts/failure_experiment.py                 # 20 trials per failure rate
    python scripts/failure_experiment.py --trials 50 --markdown
"""

import argparse
import platform
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from routing_sim.comparison import format_markdown  # noqa: E402
from routing_sim.experiments import run_failure_experiment  # noqa: E402
from routing_sim.topology import generate_network  # noqa: E402

COLUMNS = ["Failure rate", "Failed routers", "Route hit", "Recovered", "No available route",
           "Median cost increase %", "A* median ms", "Dijkstra median ms",
           "A* median explored", "Dijkstra median explored", "A* = Dijkstra cost",
           "Paths avoid failures", "Recovered = still connected"]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--trials", type=int, default=20)
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--markdown", action="store_true")
    args = parser.parse_args()

    graph = generate_network()
    t0 = time.perf_counter()
    rows = run_failure_experiment(graph, trials=args.trials, seed=args.seed)
    elapsed = time.perf_counter() - t0

    print(f"Random router failures on {graph.number_of_nodes():,} routers; {args.trials} random "
          f"routes per rate (start and destination >= 100 steps apart), seed {args.seed}")
    print(f"Python {platform.python_version()} on {platform.system()} {platform.release()}; "
          f"total {elapsed:.1f} s")
    print()
    table = [{k: row[k] for k in COLUMNS} for row in rows]
    if args.markdown:
        print(format_markdown(table))
    else:
        widths = {k: max(len(k), *(len(str(r[k])) for r in table)) for k in COLUMNS}
        print("  ".join(k.ljust(widths[k]) for k in COLUMNS))
        for r in table:
            print("  ".join(str(r[k]).ljust(widths[k]) for k in COLUMNS))


if __name__ == "__main__":
    main()
