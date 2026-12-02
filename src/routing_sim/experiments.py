"""Large-scale failure experiment.

For each failure rate (fraction of routers that fail at random) and each trial:

1. Pick a random long route (start and destination at least ``min_distance``
   grid steps apart) on the healthy network and find its best route with A*.
2. Fail that fraction of routers at random (never the start or destination)
   with :meth:`FailureSimulator.simulate_failure`, which recalculates with A*
   if the route was hit.
3. Run Dijkstra on the same damaged network and check both agree.

Results are aggregated per failure rate. Everything is seeded, so the same
arguments always produce the same routes and failures (timings still vary
slightly with computer load).

This module has no user-interface dependencies.
"""

from __future__ import annotations

import random
import statistics

import networkx as nx

from routing_sim.astar import manhattan
from routing_sim.failure import FailureSimulator

DEFAULT_RATES = (0.01, 0.05, 0.10, 0.20, 0.30, 0.40)


def _random_long_pair(nodes, rng, min_distance):
    while True:
        start, dest = rng.sample(nodes, 2)
        if manhattan(start, dest) >= min_distance:
            return start, dest


def run_trial(graph: nx.Graph, rate: float, rng: random.Random, min_distance: int) -> dict:
    """Run one failure trial and return its measurements."""
    nodes = sorted(graph.nodes)
    start, dest = _random_long_pair(nodes, rng, min_distance)
    sim = FailureSimulator(graph)
    candidates = [n for n in nodes if n not in (start, dest)]
    failed = rng.sample(candidates, round(rate * len(nodes)))

    rec = sim.simulate_failure(start, dest, routers=failed, algorithm="A*")
    dijkstra = sim.find_route(start, dest, algorithm="Dijkstra")
    astar = rec.recovered
    if not rec.recalculated:  # route untouched: run A* anyway for a fair comparison
        astar = sim.find_route(start, dest, algorithm="A*")

    return {
        "rate": rate,
        "start": start,
        "destination": dest,
        "failed_routers": len(failed),
        "original_cost": rec.original.cost,
        "route_affected": rec.route_affected,
        "recovered": rec.recovered.found,
        "connected": nx.has_path(sim.network, start, dest),
        "new_cost": rec.recovered.cost if rec.recovered.found else None,
        "cost_increase_pct": rec.cost_change_percent if rec.recovered.found else None,
        "astar_ms": astar.execution_time_ms,
        "dijkstra_ms": dijkstra.execution_time_ms,
        "astar_explored": astar.nodes_explored,
        "dijkstra_explored": dijkstra.nodes_explored,
        "algorithms_agree": astar.found == dijkstra.found
        and (not astar.found or astar.cost == dijkstra.cost),
        "valid_path": not astar.found or sim.path_is_valid(astar.path),
    }


def run_failure_experiment(
    graph: nx.Graph,
    rates=DEFAULT_RATES,
    trials: int = 20,
    seed: int = 0,
    min_distance: int = 100,
) -> list[dict]:
    """Run ``trials`` trials per failure rate and return one summary row per rate."""
    rng = random.Random(seed)
    rows = []
    for rate in rates:
        results = [run_trial(graph, rate, rng, min_distance) for _ in range(trials)]
        recovered = [r for r in results if r["recovered"]]
        increases = [r["cost_increase_pct"] for r in recovered]
        rows.append({
            "Failure rate": f"{rate:.0%}",
            "Failed routers": results[0]["failed_routers"],
            "Trials": trials,
            "Route hit": sum(r["route_affected"] for r in results),
            "Recovered": len(recovered),
            "No available route": trials - len(recovered),
            "Recovered = still connected": all(r["recovered"] == r["connected"] for r in results),
            "Median cost increase %": round(statistics.median(increases), 1) if increases else None,
            "Max cost increase %": round(max(increases), 1) if increases else None,
            "A* median ms": round(statistics.median(r["astar_ms"] for r in results), 2),
            "Dijkstra median ms": round(statistics.median(r["dijkstra_ms"] for r in results), 2),
            "A* median explored": round(statistics.median(r["astar_explored"] for r in results)),
            "Dijkstra median explored": round(statistics.median(r["dijkstra_explored"]
                                                                for r in results)),
            "A* = Dijkstra cost": all(r["algorithms_agree"] for r in results),
            "Paths avoid failures": all(r["valid_path"] for r in results),
        })
    return rows
