"""Print a summary of the generated network.

Run from the project root:
    python scripts/demo_topology.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from routing_sim.topology import (  # noqa: E402
    generate_network,
    get_neighbors,
    get_weight,
    is_connected,
    network_size,
)

EXAMPLE_NODES = [(0, 0), (0, 50), (50, 50), (99, 99)]


def main() -> None:
    graph = generate_network()
    size = network_size(graph)

    print("AI Network Routing Simulator - topology demo")
    print("=" * 46)
    print(f"Grid:              {graph.graph['rows']} x {graph.graph['cols']}")
    print(f"Seed:              {graph.graph['seed']}")
    print(f"Total nodes:       {size.nodes:,}")
    print(f"Total connections: {size.connections:,}")
    print(f"Connected:         {'yes' if is_connected(graph) else 'no'}")
    print()
    print("Example node connections (neighbour: weight)")
    for node in EXAMPLE_NODES:
        links = ", ".join(
            f"{nbr}: {get_weight(graph, node, nbr)}" for nbr in get_neighbors(graph, node)
        )
        print(f"  {str(node):<10} -> {links}")


if __name__ == "__main__":
    main()
