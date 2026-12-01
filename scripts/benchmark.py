"""Benchmark A* Search against Dijkstra on the 10,000-node network.

Run from the project root:
    python scripts/benchmark.py                 # 7 timed runs per algorithm
    python scripts/benchmark.py --repeats 15
    python scripts/benchmark.py --markdown      # print a Markdown table
"""

import argparse
import platform
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from routing_sim.comparison import (  # noqa: E402
    DEFAULT_REPEATS,
    comparison_table,
    format_markdown,
    heuristic_setup_ms,
    run_benchmark,
    summarize,
)
from routing_sim.topology import generate_network  # noqa: E402

COLUMNS = [
    ("Scenario", 33), ("Hops", 5), ("A* cost", 8), ("Dijkstra cost", 14), ("A* explored", 12),
    ("Dijkstra explored", 18), ("A* median ms", 13), ("Dijkstra median ms", 19), ("Faster", 16),
]


def print_text_table(rows):
    print("  ".join(name.ljust(width) for name, width in COLUMNS))
    print("  ".join("-" * width for _, width in COLUMNS))
    for row in rows:
        print("  ".join(str(row[name]).ljust(width) for name, width in COLUMNS))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--repeats", type=int, default=DEFAULT_REPEATS,
                        help=f"timed runs per algorithm (default {DEFAULT_REPEATS})")
    parser.add_argument("--markdown", action="store_true", help="print a Markdown table")
    args = parser.parse_args()

    graph = generate_network()
    setup = statistics.median(heuristic_setup_ms(graph) for _ in range(5))
    comparisons = run_benchmark(graph, repeats=args.repeats)
    rows = comparison_table(comparisons)
    summary = summarize(comparisons)

    print(f"A* vs Dijkstra on {graph.number_of_nodes():,} nodes / "
          f"{graph.number_of_edges():,} links (seed {graph.graph['seed']})")
    print(f"Python {platform.python_version()} on {platform.system()} {platform.release()}; "
          f"{args.repeats} timed runs per algorithm after 1 warm-up, median reported")
    print()
    if args.markdown:
        print(format_markdown(rows))
    else:
        print_text_table(rows)
    print()
    print(f"All costs match:            {summary['all_costs_match']}")
    print(f"A* faster / Dijkstra faster / tie: "
          f"{summary['astar_faster']} / {summary['dijkstra_faster']} / {summary['ties']}")
    print(f"Median A*/Dijkstra explored: {summary['median_explored_ratio']:.2f}")
    print(f"Total median time:          A* {summary['total_astar_ms']:.1f} ms, "
          f"Dijkstra {summary['total_dijkstra_ms']:.1f} ms")
    print(f"A* heuristic setup (once per graph, not in per-route times): {setup:.1f} ms")


if __name__ == "__main__":
    main()
