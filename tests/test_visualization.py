"""Tests for routing_sim.visualization (Plotly figure builders)."""

import random

import networkx as nx
import pytest

pytest.importorskip("plotly")

from routing_sim.comparison import comparison_table, run_benchmark  # noqa: E402
from routing_sim.failure import FailureSimulator  # noqa: E402
from routing_sim.topology import generate_network  # noqa: E402
from routing_sim.visualization import (  # noqa: E402
    bounds_around,
    bounds_for_nodes,
    comparison_bar,
    grid_shape,
    latency_grid,
    network_detail,
    network_map,
)

START, GOAL = (0, 0), (99, 99)


@pytest.fixture(scope="module")
def network():
    return generate_network()


@pytest.fixture(scope="module")
def latency(network):
    return latency_grid(network)


@pytest.fixture
def recovered(network):
    sim = FailureSimulator(network)
    route = sim.find_route(START, GOAL)
    rec = sim.simulate_failure(START, GOAL, routers=[route.path[100]],
                               connections=[(route.path[50], route.path[51])])
    return sim, rec


def names(fig):
    return [t.name for t in fig.data]


# --- data helpers -------------------------------------------------------------


def test_grid_shape(network):
    assert grid_shape(network) == (100, 100)
    g = nx.grid_2d_graph(3, 4)  # no metadata: inferred from coordinates
    assert grid_shape(g) == (3, 4)


def test_latency_grid_covers_every_router(network, latency):
    assert len(latency) == 100 and all(len(row) == 100 for row in latency)
    corner = sum(network[(0, 0)][n]["weight"] for n in network[(0, 0)]) / 2
    assert latency[0][0] == round(corner, 2)
    assert all(1 <= v <= 5 for row in latency for v in row)


def test_latency_grid_gaps_for_missing_routers(network):
    damaged = network.copy()
    damaged.remove_node((5, 5))
    assert latency_grid(damaged)[5][5] is None


def test_bounds_around_stays_inside_grid():
    assert bounds_around((50, 50), 8, 100, 100) == (42, 58, 42, 58)
    assert bounds_around((0, 0), 8, 100, 100) == (0, 16, 0, 16)
    assert bounds_around((99, 99), 8, 100, 100) == (83, 99, 83, 99)


def test_bounds_for_nodes():
    assert bounds_for_nodes([(10, 10), (12, 15)], 100, 100, margin=2) == (8, 14, 8, 17)
    assert bounds_for_nodes([], 100, 100) is None
    r0, r1, c0, c1 = bounds_for_nodes([(0, 0), (99, 99)], 100, 100, max_span=30)
    assert r1 - r0 <= 30 and c1 - c0 <= 30


# --- network map ------------------------------------------------------------------


def test_map_shows_all_10000_routers_in_one_heatmap(network, latency):
    fig = network_map(network, latency=latency)
    heatmaps = [t for t in fig.data if t.type == "heatmap"]
    assert len(heatmaps) == 1
    assert len(heatmaps[0].z) * len(heatmaps[0].z[0]) == 10_000
    assert len(fig.data) == 1


def test_map_highlights_route_and_endpoints(network, latency):
    route = FailureSimulator(network).find_route(START, GOAL)
    fig = network_map(network, start=START, destination=GOAL, route=route.path, latency=latency)
    assert "Best route" in names(fig)
    assert f"Start {START}" in names(fig) and f"Destination {GOAL}" in names(fig)
    trace = next(t for t in fig.data if t.name == "Best route")
    assert len(trace.x) == len(route.path)
    assert (trace.y[0], trace.x[0]) == START and (trace.y[-1], trace.x[-1]) == GOAL


def test_map_highlights_failures_and_recovery(network, latency, recovered):
    sim, rec = recovered
    fig = network_map(network, sim.failed_routers, sim.failed_connections, START, GOAL,
                      original_route=rec.original.path, recovered_route=rec.recovered.path,
                      latency=latency)
    n = names(fig)
    assert "Original route" in n and "Recovered route" in n
    assert "Best route" not in n  # replaced by original + recovered
    assert "Failed routers (1)" in n and "Failed connections (1)" in n


def test_map_trace_count_constant_with_many_failures(network, latency):
    sim = FailureSimulator(network)
    rng = random.Random(0)
    for node in rng.sample(list(network.nodes), 2_000):
        if node not in (START, GOAL):
            sim.fail_router(node)
    for u, v in rng.sample(list(sim.network.edges), 500):
        sim.fail_connection(u, v)
    route = sim.find_route(START, GOAL)
    fig = network_map(network, sim.failed_routers, sim.failed_connections, START, GOAL,
                      route=route.path or None, latency=latency)
    assert len(fig.data) <= 8
    failed = next(t for t in fig.data if t.name.startswith("Failed routers"))
    assert len(failed.x) == len(sim.failed_routers)


def test_map_is_lightweight(network, latency, recovered):
    sim, rec = recovered
    fig = network_map(network, sim.failed_routers, sim.failed_connections, START, GOAL,
                      original_route=rec.original.path, recovered_route=rec.recovered.path,
                      latency=latency)
    assert len(fig.to_json()) < 300_000  # well under a megabyte for 10,000 routers


def test_map_highlight_rectangle(network, latency):
    fig = network_map(network, latency=latency, highlight=(10, 20, 30, 40))
    assert len(fig.layout.shapes) == 1


# --- detail view ---------------------------------------------------------------------


def test_detail_draws_routers_and_links_in_window(network):
    bounds = (0, 9, 0, 9)
    fig = network_detail(network, network, bounds)
    routers = next(t for t in fig.data if t.name == "Routers")
    assert len(routers.x) == 100
    link_traces = [t for t in fig.data if t.legendgroup == "links"]
    assert sum(t.showlegend is not False for t in link_traces) == 1  # one legend entry
    assert 1 <= len(link_traces) <= 5
    segments = sum(t.x.count(None) for t in link_traces)
    assert segments == 2 * 10 * 9  # every link inside a 10x10 window
    assert any(t.mode == "text" for t in fig.data)  # weight labels


def test_detail_shows_failures_and_both_routes(network, recovered):
    sim, rec = recovered
    old_seg, new_seg = rec.rerouted_segment()
    bounds = bounds_for_nodes(old_seg + new_seg, 100, 100, max_span=40)
    fig = network_detail(sim.network, sim.base, bounds, sim.failed_routers,
                         sim.failed_connections, START, GOAL,
                         original_route=rec.original.path, recovered_route=rec.recovered.path)
    n = names(fig)
    assert "Original route" in n and "Recovered route" in n
    assert any(name.startswith("Failed routers") for name in n)
    assert any(name.startswith("Links down") for name in n)
    routers = next(t for t in fig.data if t.name == "Routers")
    assert sim.failed_routers[0] not in zip(routers.y, routers.x)


def test_detail_clips_route_to_window(network):
    route = FailureSimulator(network).find_route(START, GOAL).path
    bounds = (40, 60, 40, 60)
    fig = network_detail(network, network, bounds, route=route)
    trace = next(t for t in fig.data if t.name == "Best route")
    points = [(y, x) for x, y in zip(trace.x, trace.y) if x is not None]
    assert points and len(points) < len(route)
    # Only routers inside the window, plus at most one step outside at each crossing.
    assert all(39 <= r <= 61 and 39 <= c <= 61 for r, c in points)


def test_detail_hides_weights_for_large_windows(network):
    fig = network_detail(network, network, (0, 16, 0, 16))  # 289 routers
    assert not any(t.mode == "text" for t in fig.data)


# --- comparison charts ------------------------------------------------------------------


def test_comparison_bar(network):
    rows = comparison_table(run_benchmark(network, [("a", (0, 0), (5, 5)), ("b", (0, 0), (9, 9))],
                                          repeats=1))
    fig = comparison_bar(rows, "A* explored", "Dijkstra explored", "Nodes explored", "nodes")
    assert [t.name for t in fig.data] == ["A*", "Dijkstra"]
    assert list(fig.data[0].x) == ["a", "b"]
    assert list(fig.data[1].y) == [r["Dijkstra explored"] for r in rows]
