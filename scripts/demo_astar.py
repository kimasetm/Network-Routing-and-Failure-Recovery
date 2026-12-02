"""Find a route across the 10,000-node network with A* Search.

Run from the project root:
    python scripts/demo_astar.py                    # (0, 0) -> (99, 99)
    python scripts/demo_astar.py 10 5 80 90         # (10, 5) -> (80, 90)
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from routing_sim.astar import astar_search, heuristic_scale  # noqa: E402
from routing_sim.topology import generate_network  # noqa: E402


def parse_args(argv):
    if len(argv) == 0:
        return (0, 0), (99, 99)
    if len(argv) == 4:
        try:
            r1, c1, r2, c2 = map(int, argv)
        except ValueError:
            sys.exit("Coordinates must be integers.")
        return (r1, c1), (r2, c2)
    sys.exit("Usage: python scripts/demo_astar.py [start_row start_col dest_row dest_col]")


def main() -> None:
    start, destination = parse_args(sys.argv[1:])
    graph = generate_network()
    result = astar_search(graph, start, destination)

    print("A* Search routing demo")
    print("=" * 40)
    print(f"Network:           {graph.number_of_nodes():,} nodes")
    print(f"Heuristic:         {heuristic_scale(graph):g} x Manhattan distance")
    print(f"Start node:        {result.start}")
    print(f"Destination node:  {result.destination}")
    if not result.found:
        print(f"Result:            {result.message}")
        return
    shown = result.path if len(result.path) <= 8 else (
        result.path[:4] + ["..."] + result.path[-3:]
    )
    print(f"Path:              {' -> '.join(map(str, shown))}")
    print(f"Hops:              {len(result.path) - 1}")
    print(f"Total path cost:   {result.cost}")
    print(f"Nodes explored:    {result.nodes_explored:,}")
    print(f"Execution time:    {result.execution_time_ms:.2f} ms")


if __name__ == "__main__":
    main()
