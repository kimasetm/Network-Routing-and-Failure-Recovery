"""Benchmark A* Search against Dijkstra's algorithm.

Both algorithms run on the *same* graph object, with the same start node,
destination node and edge weights. For each scenario:

* each algorithm runs once untimed (warm-up), then ``repeats`` timed runs;
* the order of the two algorithms alternates between runs so neither one
  always benefits from a warm CPU cache;
* the **median** execution time is reported (robust to occasional slow runs
  caused by the operating system), along with the minimum and maximum;
* route cost, nodes explored and whether a path was found come from the
  search itself and are identical on every run, because both algorithms are
  deterministic.

Execution times are measured inside each search with ``time.perf_counter``.
A*'s heuristic scale is a property of the graph, not of a single route, so it is
computed once per graph before benchmarking and is not counted in per-route
times. :func:`heuristic_setup_ms` reports that one-off cost separately.

The table returned by :func:`comparison_table` is a list of plain dicts, which
Streamlit (``st.dataframe``) and pandas can display directly.

This module has no user-interface dependencies.
"""

from __future__ import annotations

import math
import random
import statistics
import time
from dataclasses import dataclass, field

import networkx as nx

from routing_sim.astar import RouteResult, astar_search, heuristic_scale, make_heuristic
from routing_sim.dijkstra import dijkstra_search

DEFAULT_REPEATS = 7


@dataclass
class AlgorithmStats:
    """Benchmark statistics for one algorithm on one scenario."""

    algorithm: str
    found: bool
    cost: float
    nodes_explored: int
    path_length: int
    times_ms: list[float] = field(default_factory=list)

    @property
    def median_ms(self) -> float:
        return statistics.median(self.times_ms)

    @property
    def min_ms(self) -> float:
        return min(self.times_ms)

    @property
    def max_ms(self) -> float:
        return max(self.times_ms)


@dataclass
class Comparison:
    """A* vs Dijkstra on a single start/destination pair."""

    label: str
    start: object
    destination: object
    astar: AlgorithmStats
    dijkstra: AlgorithmStats

    @property
    def costs_match(self) -> bool:
        """True if both found the same minimum cost, or both found no path."""
        if self.astar.found != self.dijkstra.found:
            return False
        return not self.astar.found or self.astar.cost == self.dijkstra.cost

    @property
    def explored_ratio(self) -> float:
        """A* nodes explored as a fraction of Dijkstra's (lower favours A*)."""
        if self.dijkstra.nodes_explored == 0:
            return math.nan
        return self.astar.nodes_explored / self.dijkstra.nodes_explored

    @property
    def speedup(self) -> float:
        """Dijkstra median time / A* median time (>1 means A* was faster)."""
        if self.astar.median_ms == 0:
            return math.nan
        return self.dijkstra.median_ms / self.astar.median_ms

    @property
    def faster(self) -> str:
        if math.isnan(self.speedup):
            return "n/a"
        if 0.95 <= self.speedup <= 1.05:
            return "Tie (within 5%)"
        return "A*" if self.speedup > 1 else "Dijkstra"


def heuristic_setup_ms(graph: nx.Graph, weight: str = "weight") -> float:
    """Time (ms) to compute A*'s heuristic scale once for ``graph``."""
    started = time.perf_counter()
    heuristic_scale(graph, weight)
    return (time.perf_counter() - started) * 1000


def compare_algorithms(
    graph: nx.Graph,
    start,
    destination,
    repeats: int = DEFAULT_REPEATS,
    label: str = "",
    scale: float | None = None,
    weight: str = "weight",
) -> Comparison:
    """Run A* and Dijkstra on the same request and collect statistics.

    Args:
        graph: Network to route on (not modified).
        start: Starting node.
        destination: Destination node.
        repeats: Number of timed runs per algorithm (>= 1).
        label: Name for this scenario in the comparison table.
        scale: Precomputed A* heuristic scale for ``graph`` (computed if None).
        weight: Edge attribute holding the connection cost.
    """
    if repeats < 1:
        raise ValueError("repeats must be at least 1")
    if scale is None:
        scale = heuristic_scale(graph, weight)

    def run_astar() -> RouteResult:
        try:
            h = make_heuristic(graph, destination, weight, scale=scale)
        except (TypeError, ValueError, IndexError, KeyError):
            h = None  # invalid destination: let astar_search report it
        return astar_search(graph, start, destination, heuristic=h, weight=weight)

    def run_dijkstra() -> RouteResult:
        return dijkstra_search(graph, start, destination, weight=weight)

    runners = {"A*": run_astar, "Dijkstra": run_dijkstra}
    first = {name: run() for name, run in runners.items()}  # warm-up, untimed
    times: dict[str, list[float]] = {name: [] for name in runners}

    for i in range(repeats):
        order = ["A*", "Dijkstra"] if i % 2 == 0 else ["Dijkstra", "A*"]
        for name in order:
            result = runners[name]()
            times[name].append(result.execution_time_ms)

    def stats(name: str) -> AlgorithmStats:
        r = first[name]
        return AlgorithmStats(
            algorithm=name,
            found=r.found,
            cost=r.cost,
            nodes_explored=r.nodes_explored,
            path_length=max(len(r.path) - 1, 0),
            times_ms=times[name],
        )

    return Comparison(
        label=label or f"{first['A*'].start} -> {first['A*'].destination}",
        start=first["A*"].start,
        destination=first["A*"].destination,
        astar=stats("A*"),
        dijkstra=stats("Dijkstra"),
    )


def default_scenarios(graph: nx.Graph, random_pairs: int = 3, seed: int = 0) -> list[tuple]:
    """Representative ``(label, start, destination)`` scenarios for a grid network.

    Includes short, medium and long routes, both diagonals, a straight
    edge-to-edge route, and a few seeded random pairs.
    """
    rows = graph.graph.get("rows", 100)
    cols = graph.graph.get("cols", 100)
    mid_r, mid_c = rows // 2, cols // 2
    scenarios = [
        ("Short (neighbourhood)", (mid_r, mid_c), (mid_r + 3, mid_c + 4)),
        ("Medium (quarter grid)", (rows // 4, cols // 4), (rows // 2, cols // 2)),
        ("Straight across (row)", (mid_r, 0), (mid_r, cols - 1)),
        ("Long diagonal (corner to corner)", (0, 0), (rows - 1, cols - 1)),
        ("Long anti-diagonal", (0, cols - 1), (rows - 1, 0)),
        ("Centre to corner", (mid_r, mid_c), (rows - 1, cols - 1)),
    ]
    rng = random.Random(seed)
    nodes = sorted(graph.nodes)
    for i in range(random_pairs):
        start, destination = rng.sample(nodes, 2)
        scenarios.append((f"Random pair {i + 1}", start, destination))
    return scenarios


def run_benchmark(
    graph: nx.Graph,
    scenarios: list[tuple] | None = None,
    repeats: int = DEFAULT_REPEATS,
    weight: str = "weight",
) -> list[Comparison]:
    """Compare A* and Dijkstra on every ``(label, start, destination)`` scenario."""
    if scenarios is None:
        scenarios = default_scenarios(graph)
    scale = heuristic_scale(graph, weight)
    return [
        compare_algorithms(graph, start, destination, repeats=repeats, label=label,
                           scale=scale, weight=weight)
        for label, start, destination in scenarios
    ]


def comparison_table(comparisons: list[Comparison]) -> list[dict]:
    """Flatten comparisons into rows for a dashboard table (one row per scenario)."""
    rows = []
    for c in comparisons:
        rows.append({
            "Scenario": c.label,
            "Start": str(c.start),
            "Destination": str(c.destination),
            "Path found": "Yes" if c.astar.found and c.dijkstra.found else
                          ("No" if not (c.astar.found or c.dijkstra.found) else "Mismatch"),
            "A* cost": c.astar.cost if c.astar.found else None,
            "Dijkstra cost": c.dijkstra.cost if c.dijkstra.found else None,
            "Same cost": c.costs_match,
            "Hops": c.astar.path_length,
            "A* explored": c.astar.nodes_explored,
            "Dijkstra explored": c.dijkstra.nodes_explored,
            "A* / Dijkstra explored": round(c.explored_ratio, 3),
            "A* median ms": round(c.astar.median_ms, 3),
            "Dijkstra median ms": round(c.dijkstra.median_ms, 3),
            "Faster": c.faster,
        })
    return rows


def summarize(comparisons: list[Comparison]) -> dict:
    """Aggregate statistics across all scenarios with a path."""
    found = [c for c in comparisons if c.astar.found and c.dijkstra.found]
    if not found:
        return {"scenarios": len(comparisons), "with_path": 0}
    return {
        "scenarios": len(comparisons),
        "with_path": len(found),
        "all_costs_match": all(c.costs_match for c in comparisons),
        "astar_faster": sum(c.faster == "A*" for c in found),
        "dijkstra_faster": sum(c.faster == "Dijkstra" for c in found),
        "ties": sum(c.faster.startswith("Tie") for c in found),
        "median_explored_ratio": statistics.median(c.explored_ratio for c in found),
        "total_astar_ms": sum(c.astar.median_ms for c in found),
        "total_dijkstra_ms": sum(c.dijkstra.median_ms for c in found),
    }


def format_markdown(rows: list[dict]) -> str:
    """Render comparison-table rows as a Markdown table."""
    if not rows:
        return ""
    headers = list(rows[0])
    lines = ["| " + " | ".join(headers) + " |", "|" + "---|" * len(headers)]
    for row in rows:
        lines.append("| " + " | ".join("" if row[h] is None else str(row[h]) for h in headers) + " |")
    return "\n".join(lines)
