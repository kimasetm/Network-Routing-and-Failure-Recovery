"""Network topology generation and inspection.

The simulated network is a rows x cols grid (100 x 100 by default, i.e. 10,000
routers). Each node is identified by its ``(row, col)`` coordinate and is linked
to its immediate horizontal and vertical neighbours. Every link carries a
positive integer ``weight`` that models latency / routing cost.

The network is always generated programmatically from a seed, so the same
seed produces exactly the same graph and nothing large has to be stored on disk.

This module has no user-interface dependencies.
"""

from __future__ import annotations

import random
from typing import NamedTuple

import networkx as nx

Node = tuple[int, int]

DEFAULT_ROWS = 100
DEFAULT_COLS = 100
DEFAULT_SEED = 42
MIN_WEIGHT = 1
MAX_WEIGHT = 5


class NetworkSize(NamedTuple):
    """Number of nodes (routers) and edges (connections) in a network."""

    nodes: int
    connections: int


def generate_network(
    rows: int = DEFAULT_ROWS,
    cols: int = DEFAULT_COLS,
    seed: int | None = DEFAULT_SEED,
    min_weight: int = MIN_WEIGHT,
    max_weight: int = MAX_WEIGHT,
) -> nx.Graph:
    """Build a weighted grid network.

    Args:
        rows: Number of grid rows.
        cols: Number of grid columns.
        seed: Random seed for the link weights. The same seed always yields
            the same network. ``None`` gives a non-reproducible network.
        min_weight: Smallest link weight (inclusive, must be >= 1).
        max_weight: Largest link weight (inclusive).

    Returns:
        An undirected ``networkx.Graph`` whose nodes are ``(row, col)`` tuples
        and whose edges have an integer ``weight`` attribute. Grid dimensions
        and the seed are stored in ``graph.graph``.
    """
    if rows < 1 or cols < 1:
        raise ValueError("rows and cols must be at least 1")
    if min_weight < 1:
        raise ValueError("min_weight must be a positive integer")
    if max_weight < min_weight:
        raise ValueError("max_weight must be >= min_weight")

    graph = nx.grid_2d_graph(rows, cols)
    rng = random.Random(seed)
    # Sort edges so weight assignment does not depend on insertion order.
    for u, v in sorted(graph.edges()):
        graph[u][v]["weight"] = rng.randint(min_weight, max_weight)

    graph.graph.update(rows=rows, cols=cols, seed=seed)
    return graph


def network_size(graph: nx.Graph) -> NetworkSize:
    """Return the number of nodes and connections in ``graph``."""
    return NetworkSize(graph.number_of_nodes(), graph.number_of_edges())


def get_neighbors(graph: nx.Graph, node: Node) -> list[Node]:
    """Return the sorted list of nodes directly connected to ``node``."""
    node = validate_node(graph, node)
    return sorted(graph.neighbors(node))


def get_weight(graph: nx.Graph, u: Node, v: Node) -> int:
    """Return the weight of the connection between ``u`` and ``v``.

    Raises:
        ValueError: If either node is missing or they are not connected.
    """
    u = validate_node(graph, u)
    v = validate_node(graph, v)
    if not graph.has_edge(u, v):
        raise ValueError(f"No connection between {u} and {v}")
    return graph[u][v]["weight"]


def is_connected(graph: nx.Graph) -> bool:
    """Return True if every node can reach every other node."""
    return graph.number_of_nodes() > 0 and nx.is_connected(graph)


def validate_node(graph: nx.Graph, node) -> Node:
    """Check that ``node`` exists in ``graph`` and return it as a tuple.

    Lists such as ``[3, 4]`` (common from UI widgets or JSON) are accepted
    and converted to ``(3, 4)``.

    Raises:
        ValueError: If the node is malformed or not in the network.
    """
    try:
        row, col = node
        normalized = (int(row), int(col))
    except (TypeError, ValueError):
        raise ValueError(f"Node must be a (row, col) pair, got {node!r}") from None
    if normalized not in graph:
        raise ValueError(f"Node {normalized} is not in the network")
    return normalized


def validate_route_endpoints(graph: nx.Graph, start, destination) -> tuple[Node, Node]:
    """Validate a start and destination node pair for routing.

    Returns:
        The ``(start, destination)`` pair as tuples.

    Raises:
        ValueError: If either node is invalid or both are the same node.
    """
    start = validate_node(graph, start)
    destination = validate_node(graph, destination)
    if start == destination:
        raise ValueError("Start and destination must be different nodes")
    return start, destination
