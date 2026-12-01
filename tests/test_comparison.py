"""Tests for routing_sim.comparison (A* vs Dijkstra)."""

import math
import random

import pytest

from routing_sim.astar import astar_search
from routing_sim.comparison import (
    AlgorithmStats,
    Comparison,
    compare_algorithms,
    comparison_table,
    default_scenarios,
    format_markdown,
    heuristic_setup_ms,
    run_benchmark,
    summarize,
)
from routing_sim.dijkstra import dijkstra_search
from routing_sim.topology import generate_network


@pytest.fixture(scope="module")
def network():
    return generate_network()


@pytest.fixture(scope="module")
def benchmark(network):
    return run_benchmark(network, repeats=3)


# --- both algorithms agree on the minimum cost ---------------------------------


def test_same_cost_on_many_pairs(network):
    rng = random.Random(42)
    nodes = list(network.nodes)
    pairs = [((0, 0), (99, 99)), ((0, 99), (99, 0)), ((99, 0), (0, 99)), ((0, 0), (0, 1))]
    pairs += [tuple(rng.sample(nodes, 2)) for _ in range(40)]
    for start, goal in pairs:
        a = astar_search(network, start, goal)
        d = dijkstra_search(network, start, goal)
        assert a.found and d.found
        assert a.cost == d.cost, (start, goal)


def test_astar_never_explores_more_than_dijkstra(network):
    # With a consistent heuristic that is positive away from the goal, every node
    # A* expands has true cost < optimum, so Dijkstra must expand it too.
    rng = random.Random(7)
    nodes = list(network.nodes)
    for _ in range(30):
        start, goal = rng.sample(nodes, 2)
        a = astar_search(network, start, goal)
        d = dijkstra_search(network, start, goal)
        assert a.nodes_explored <= d.nodes_explored


def test_both_report_unreachable(network):
    damaged = network.copy()
    damaged.remove_edges_from([((98, 99), (99, 99)), ((99, 98), (99, 99))])
    c = compare_algorithms(damaged, (0, 0), (99, 99), repeats=1)
    assert not c.astar.found and not c.dijkstra.found
    assert c.costs_match
    assert math.isinf(c.astar.cost) and math.isinf(c.dijkstra.cost)


def test_invalid_nodes_do_not_crash(network):
    c = compare_algorithms(network, (0, 0), (500, 500), repeats=1)
    assert not c.astar.found and not c.dijkstra.found
    assert c.costs_match


# --- compare_algorithms --------------------------------------------------------


def test_compare_algorithms_collects_repeats(network):
    c = compare_algorithms(network, (10, 10), (40, 70), repeats=5, label="test")
    assert c.label == "test"
    assert c.start == (10, 10) and c.destination == (40, 70)
    for s in (c.astar, c.dijkstra):
        assert s.found
        assert len(s.times_ms) == 5
        assert all(t >= 0 for t in s.times_ms)
        assert s.min_ms <= s.median_ms <= s.max_ms
    assert c.astar.algorithm == "A*" and c.dijkstra.algorithm == "Dijkstra"
    assert c.costs_match
    assert c.astar.cost == c.dijkstra.cost


def test_compare_rejects_zero_repeats(network):
    with pytest.raises(ValueError):
        compare_algorithms(network, (0, 0), (1, 1), repeats=0)


def test_compare_accepts_list_nodes(network):
    c = compare_algorithms(network, [0, 0], [5, 5], repeats=1)
    assert c.start == (0, 0) and c.costs_match


def test_compare_does_not_modify_graph(network):
    before = (network.number_of_nodes(), network.number_of_edges())
    compare_algorithms(network, (0, 0), (20, 20), repeats=1)
    assert (network.number_of_nodes(), network.number_of_edges()) == before


# --- Comparison properties -----------------------------------------------------


def _stats(name, ms, explored=10, cost=5, found=True):
    return AlgorithmStats(name, found, cost, explored, 3, times_ms=[ms, ms, ms])


@pytest.mark.parametrize(
    "astar_ms, dijkstra_ms, expected",
    [(1.0, 2.0, "A*"), (2.0, 1.0, "Dijkstra"), (1.0, 1.02, "Tie (within 5%)")],
)
def test_faster_label(astar_ms, dijkstra_ms, expected):
    c = Comparison("x", (0, 0), (1, 1), _stats("A*", astar_ms), _stats("Dijkstra", dijkstra_ms))
    assert c.faster == expected


def test_cost_mismatch_detected():
    c = Comparison("x", (0, 0), (1, 1), _stats("A*", 1, cost=5), _stats("Dijkstra", 1, cost=6))
    assert not c.costs_match


def test_found_mismatch_detected():
    c = Comparison("x", (0, 0), (1, 1), _stats("A*", 1), _stats("Dijkstra", 1, found=False))
    assert not c.costs_match


def test_explored_ratio():
    c = Comparison("x", (0, 0), (1, 1), _stats("A*", 1, explored=25),
                   _stats("Dijkstra", 1, explored=100))
    assert c.explored_ratio == 0.25


# --- benchmark, table and summary ---------------------------------------------


def test_default_scenarios_include_distant_nodes(network):
    scenarios = default_scenarios(network)
    endpoints = {(s, d) for _, s, d in scenarios}
    assert ((0, 0), (99, 99)) in endpoints
    assert ((0, 99), (99, 0)) in endpoints
    assert len(scenarios) == 9
    for _, s, d in scenarios:
        assert s in network and d in network and s != d


def test_default_scenarios_are_reproducible(network):
    assert default_scenarios(network) == default_scenarios(network)


def test_benchmark_all_costs_match(benchmark):
    assert len(benchmark) == 9
    assert all(c.costs_match for c in benchmark)
    assert all(c.astar.found for c in benchmark)


def test_benchmark_distant_routes_explore_most_of_network(benchmark, network):
    corner = next(c for c in benchmark if c.start == (0, 0) and c.destination == (99, 99))
    assert corner.dijkstra.nodes_explored > 0.9 * network.number_of_nodes()
    assert corner.astar.path_length >= 198


def test_comparison_table_rows(benchmark):
    rows = comparison_table(benchmark)
    assert len(rows) == len(benchmark)
    expected_keys = {
        "Scenario", "Start", "Destination", "Path found", "A* cost", "Dijkstra cost",
        "Same cost", "Hops", "A* explored", "Dijkstra explored", "A* / Dijkstra explored",
        "A* median ms", "Dijkstra median ms", "Faster",
    }
    for row in rows:
        assert set(row) == expected_keys
        assert row["Path found"] == "Yes"
        assert row["A* cost"] == row["Dijkstra cost"]
        assert row["Same cost"] is True


def test_comparison_table_for_unreachable(network):
    damaged = network.copy()
    damaged.remove_edges_from([((0, 1), (0, 0)), ((1, 0), (0, 0))])
    rows = comparison_table(run_benchmark(damaged, [("cut", (0, 0), (5, 5))], repeats=1))
    assert rows[0]["Path found"] == "No"
    assert rows[0]["A* cost"] is None and rows[0]["Dijkstra cost"] is None


def test_summary(benchmark):
    s = summarize(benchmark)
    assert s["scenarios"] == s["with_path"] == 9
    assert s["all_costs_match"] is True
    assert s["astar_faster"] + s["dijkstra_faster"] + s["ties"] == 9
    assert 0 < s["median_explored_ratio"] <= 1


def test_summary_without_paths():
    c = Comparison("x", (0, 0), (1, 1), _stats("A*", 1, found=False),
                   _stats("Dijkstra", 1, found=False))
    assert summarize([c]) == {"scenarios": 1, "with_path": 0}


def test_format_markdown(benchmark):
    md = format_markdown(comparison_table(benchmark))
    lines = md.splitlines()
    assert lines[0].startswith("| Scenario |")
    assert len(lines) == 2 + len(benchmark)
    assert format_markdown([]) == ""


def test_heuristic_setup_ms(network):
    assert heuristic_setup_ms(network) >= 0
