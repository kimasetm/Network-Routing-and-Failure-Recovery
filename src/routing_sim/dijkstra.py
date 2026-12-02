"""Dijkstra's shortest-path algorithm.

Dijkstra always expands the frontier node with the smallest known cost from
the start, ``g(n)``. It uses no heuristic, so it searches outward evenly in all
directions until the destination is expanded.

The implementation mirrors :func:`routing_sim.astar.astar_search` so the two can
be compared fairly:

* Same input validation (:func:`routing_sim.astar.prepare_endpoints`).
* Same result type (:class:`routing_sim.astar.RouteResult`).
* Same definition of "nodes explored": nodes removed from the frontier and
  expanded, including the destination.
* Same data structures (binary heap with lazy deletion), and the search stops
  as soon as the destination is expanded.

This module has no user-interface dependencies.
"""

from __future__ import annotations

import heapq
import itertools
import math
import time

import networkx as nx

from routing_sim.astar import RouteResult, _reconstruct, prepare_endpoints


def dijkstra_search(graph: nx.Graph, start, destination, weight: str = "weight") -> RouteResult:
    """Find the minimum-cost path from ``start`` to ``destination`` with Dijkstra.

    Args:
        graph: Network with positive edge weights.
        start: Starting node, e.g. ``(0, 0)``. Lists like ``[0, 0]`` are accepted.
        destination: Destination node.
        weight: Name of the edge attribute holding the connection cost.

    Returns:
        A :class:`RouteResult` with ``algorithm="Dijkstra"``. Invalid nodes or an
        unreachable destination return ``found=False`` with a ``message``.
    """
    try:
        start, destination = prepare_endpoints(graph, start, destination)
    except ValueError as exc:
        return RouteResult(start, destination, message=f"Invalid request: {exc}",
                           algorithm="Dijkstra")

    started = time.perf_counter()
    path, cost, explored = _dijkstra(graph, start, destination, weight)
    elapsed_ms = (time.perf_counter() - started) * 1000

    if path is None:
        return RouteResult(
            start,
            destination,
            nodes_explored=explored,
            execution_time_ms=elapsed_ms,
            message=f"Destination {destination} is unreachable from {start}",
            algorithm="Dijkstra",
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
        algorithm="Dijkstra",
    )


def _dijkstra(graph, start, goal, weight):
    """Core Dijkstra loop. Returns ``(path, cost, nodes_explored)``; path is None if unreachable."""
    counter = itertools.count()  # tie-breaker so nodes themselves are never compared
    dist = {start: 0}
    parent = {start: None}
    closed: set = set()
    frontier = [(0, next(counter), start)]

    while frontier:
        d, _, node = heapq.heappop(frontier)
        if node in closed:
            continue  # stale entry
        closed.add(node)

        if node == goal:
            return _reconstruct(parent, goal), d, len(closed)

        for neighbor, attrs in graph[node].items():
            if neighbor in closed:
                continue
            new_dist = d + attrs.get(weight, 1)
            if new_dist < dist.get(neighbor, math.inf):
                dist[neighbor] = new_dist
                parent[neighbor] = node
                heapq.heappush(frontier, (new_dist, next(counter), neighbor))

    return None, math.inf, len(closed)
