"""A* Search routing.

A* expands nodes in order of

    f(n) = g(n) + h(n)

where ``g(n)`` is the cost of the cheapest path found so far from the start to
``n`` and ``h(n)`` is a heuristic estimate of the remaining cost from ``n`` to
the destination.

Heuristic
---------
Nodes in the simulated network are ``(row, col)`` grid coordinates, so we use a
scaled Manhattan distance::

    h(n) = scale * (|row_n - row_goal| + |col_n - col_goal|)

``scale`` is not assumed. It is computed from the actual graph as the smallest
cost per unit of Manhattan distance over every edge::

    scale = min over edges (u, v) of  weight(u, v) / manhattan(u, v)

Why this is admissible (never overestimates) and consistent:

* For every edge, ``weight(u, v) >= scale * manhattan(u, v)`` by definition of
  ``scale``.
* Summing over any path P from n to the goal and using the triangle inequality
  for Manhattan distance gives
  ``cost(P) >= scale * sum manhattan(edge) >= scale * manhattan(n, goal) = h(n)``.
* The same per-edge inequality gives ``h(u) <= weight(u, v) + h(v)``
  (consistency), so a node never needs to be re-expanded once closed.

On the default 100x100 grid every edge joins neighbours one step apart
(Manhattan distance 1) with weights 1-5, so ``scale`` equals the minimum edge
weight, 1. Removing routers or links (failures) can only make paths longer, so
the heuristic stays admissible on a damaged network. If a graph ever contained
"shortcut" links between distant nodes, ``scale`` would shrink automatically to
keep the guarantee.

For graphs whose nodes are not grid coordinates the heuristic falls back to
``h(n) = 0``, which is always admissible (A* then behaves like Dijkstra).

This module has no user-interface dependencies.
"""

from __future__ import annotations

import heapq
import itertools
import math
import time
from dataclasses import dataclass, field
from typing import Callable, Hashable

import networkx as nx

from routing_sim.topology import validate_route_endpoints

Heuristic = Callable[[Hashable], float]


@dataclass
class RouteResult:
    """Outcome of a routing request.

    Attributes:
        start: Starting node.
        destination: Destination node.
        path: Nodes from start to destination (empty if no route was found).
        cost: Total path cost (``math.inf`` if no route was found).
        nodes_explored: Number of nodes expanded (removed from the frontier
            and had their neighbours examined).
        execution_time_ms: Wall-clock time of the search in milliseconds.
        found: True if a route was found.
        message: Human-readable status or error message.
        algorithm: Name of the algorithm that produced the result.
    """

    start: Hashable
    destination: Hashable
    path: list = field(default_factory=list)
    cost: float = math.inf
    nodes_explored: int = 0
    execution_time_ms: float = 0.0
    found: bool = False
    message: str = ""
    algorithm: str = "A*"


# --- heuristic ---------------------------------------------------------------


def _is_grid_node(node) -> bool:
    return (
        isinstance(node, tuple)
        and len(node) == 2
        and all(isinstance(x, int) and not isinstance(x, bool) for x in node)
    )


def manhattan(a: tuple[int, int], b: tuple[int, int]) -> int:
    """Manhattan (grid) distance between two ``(row, col)`` nodes."""
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def heuristic_scale(graph: nx.Graph, weight: str = "weight") -> float:
    """Return the largest factor that keeps scaled Manhattan distance admissible.

    This is ``min(weight(u, v) / manhattan(u, v))`` over all edges. Returns 0.0
    (the always-admissible zero heuristic) if the graph has no edges, if any
    node is not a ``(row, col)`` grid coordinate, or if any edge weight is not
    positive.
    """
    # Check node types once per node rather than twice per edge.
    if not all(_is_grid_node(n) for n in graph.nodes):
        return 0.0
    scale = math.inf
    for (r1, c1), (r2, c2), w in graph.edges(data=weight, default=1):
        dist = abs(r1 - r2) + abs(c1 - c2)
        if dist == 0 or w <= 0:
            return 0.0
        ratio = w / dist
        if ratio < scale:
            scale = ratio
    return 0.0 if scale == math.inf else scale


def make_heuristic(
    graph: nx.Graph, destination, weight: str = "weight", scale: float | None = None
) -> Heuristic:
    """Build the admissible scaled-Manhattan heuristic for ``destination``.

    Args:
        scale: Precomputed :func:`heuristic_scale` for ``graph``. Pass it when
            routing many times on the same graph to avoid recomputing it.
    """
    if scale is None:
        scale = heuristic_scale(graph, weight)
    if scale == 0.0:
        return lambda node: 0.0
    goal_row, goal_col = destination
    return lambda node: scale * (abs(node[0] - goal_row) + abs(node[1] - goal_col))


# --- search ------------------------------------------------------------------


def astar_search(
    graph: nx.Graph,
    start,
    destination,
    heuristic: Heuristic | None = None,
    weight: str = "weight",
) -> RouteResult:
    """Find the minimum-cost path from ``start`` to ``destination`` with A*.

    Args:
        graph: Network with positive edge weights.
        start: Starting node, e.g. ``(0, 0)``. Lists like ``[0, 0]`` are accepted.
        destination: Destination node.
        heuristic: Optional ``h(n)`` function. It must be admissible for the
            result to be optimal. Defaults to the scaled Manhattan distance
            described in the module docstring.
        weight: Name of the edge attribute holding the connection cost.

    Returns:
        A :class:`RouteResult`. Invalid nodes or an unreachable destination do
        not raise; they return ``found=False`` with an explanatory ``message``.
    """
    try:
        start, destination = prepare_endpoints(graph, start, destination)
    except ValueError as exc:
        return RouteResult(start, destination, message=f"Invalid request: {exc}")

    if heuristic is None:
        # Graph preprocessing (one pass over edges) happens before timing starts.
        heuristic = make_heuristic(graph, destination, weight)

    started = time.perf_counter()
    path, cost, explored = _astar(graph, start, destination, heuristic, weight)
    elapsed_ms = (time.perf_counter() - started) * 1000

    if path is None:
        return RouteResult(
            start,
            destination,
            nodes_explored=explored,
            execution_time_ms=elapsed_ms,
            message=f"Destination {destination} is unreachable from {start}",
        )
    return RouteResult(
        start,
        destination,
        path=path,
        cost=cost,
        nodes_explored=explored,
        execution_time_ms=elapsed_ms,
        found=True,
        message="Route found",
    )


def prepare_endpoints(graph: nx.Graph, start, destination) -> tuple:
    """Normalize and validate a start/destination pair for any routing algorithm.

    Lists such as ``[3, 4]`` (from UI widgets or JSON) are treated as ``(3, 4)``.

    Raises:
        ValueError: If a node is missing or both nodes are the same.
    """
    start, destination = (tuple(n) if isinstance(n, list) else n for n in (start, destination))
    if _is_grid_node(start) and _is_grid_node(destination):
        return validate_route_endpoints(graph, start, destination)
    _validate_generic(graph, start, destination)
    return start, destination


def _validate_generic(graph: nx.Graph, start, destination) -> None:
    for label, node in (("Start", start), ("Destination", destination)):
        try:
            present = node in graph
        except TypeError:  # unhashable input
            present = False
        if not present:
            raise ValueError(f"{label} node {node!r} is not in the network")
    if start == destination:
        raise ValueError("Start and destination must be different nodes")


def _astar(graph, start, goal, heuristic, weight):
    """Core A* loop. Returns ``(path, cost, nodes_explored)``; path is None if unreachable."""
    counter = itertools.count()  # tie-breaker so nodes themselves are never compared
    g_score = {start: 0}
    parent = {start: None}
    closed: set = set()
    h_start = heuristic(start)
    # Heap entries: (f, h, insertion order, node). On equal f, prefer smaller h
    # (nodes closer to the goal), which reduces the number of expansions.
    frontier = [(h_start, h_start, next(counter), start)]

    while frontier:
        _, _, _, node = heapq.heappop(frontier)
        if node in closed:
            continue  # stale entry: a cheaper route to this node was already expanded
        closed.add(node)

        if node == goal:
            return _reconstruct(parent, goal), g_score[goal], len(closed)

        g_node = g_score[node]
        for neighbor, attrs in graph[node].items():
            if neighbor in closed:
                continue
            tentative_g = g_node + attrs.get(weight, 1)
            if tentative_g < g_score.get(neighbor, math.inf):
                g_score[neighbor] = tentative_g
                parent[neighbor] = node
                h = heuristic(neighbor)
                heapq.heappush(frontier, (tentative_g + h, h, next(counter), neighbor))

    return None, math.inf, len(closed)


def _reconstruct(parent: dict, goal) -> list:
    path = [goal]
    while parent[path[-1]] is not None:
        path.append(parent[path[-1]])
    path.reverse()
    return path
