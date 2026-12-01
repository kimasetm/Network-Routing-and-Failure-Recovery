"""Tests for routing_sim.dijkstra."""

import math
import random

import networkx as nx
import pytest

from routing_sim.dijkstra import dijkstra_search
from routing_sim.topology import generate_network


@pytest.fixture(scope="module")
def network():
    return generate_network()


def path_cost(graph, path):
    return sum(graph[u][v]["weight"] for u, v in zip(path, path[1:]))


def test_known_small_graph():
    g = nx.Graph()
    g.add_weighted_edges_from(
        [("A", "B", 4), ("A", "C", 1), ("C", "B", 1), ("B", "D", 5), ("C", "D", 8)]
    )
    result = dijkstra_search(g, "A", "D")
    assert result.found
    assert result.algorithm == "Dijkstra"
    assert result.path == ["A", "C", "B", "D"]
    assert result.cost == 7


def test_known_grid_detour():
    g = generate_network(rows=2, cols=3)
    for u, v in g.edges:
        g[u][v]["weight"] = 1
    g[(0, 0)][(0, 1)]["weight"] = 10  # force the route through the bottom row
    result = dijkstra_search(g, (0, 0), (0, 2))
    assert result.cost == 4
    # Two routes tie at cost 4; both avoid the expensive (0,0)-(0,1) link.
    assert result.path in (
        [(0, 0), (1, 0), (1, 1), (1, 2), (0, 2)],
        [(0, 0), (1, 0), (1, 1), (0, 1), (0, 2)],
    )


def test_matches_networkx_on_full_network(network):
    rng = random.Random(3)
    nodes = list(network.nodes)
    for start, goal in [((0, 0), (99, 99)), ((0, 99), (99, 0))] + [
        tuple(rng.sample(nodes, 2)) for _ in range(20)
    ]:
        result = dijkstra_search(network, start, goal)
        assert result.found
        assert result.path[0] == start and result.path[-1] == goal
        assert result.cost == path_cost(network, result.path)
        assert result.cost == nx.dijkstra_path_length(network, start, goal)


def test_result_fields(network):
    result = dijkstra_search(network, [10, 10], (20, 30))
    assert result.start == (10, 10)
    assert result.destination == (20, 30)
    assert 0 < result.nodes_explored <= network.number_of_nodes()
    assert result.execution_time_ms >= 0
    assert result.message == "Route found"


@pytest.mark.parametrize("start, goal", [((0, 0), (100, 0)), ("x", (1, 1)), ((2, 2), (2, 2))])
def test_invalid_requests(network, start, goal):
    result = dijkstra_search(network, start, goal)
    assert not result.found
    assert result.algorithm == "Dijkstra"
    assert math.isinf(result.cost)
    assert result.message.startswith("Invalid request")


def test_unreachable_destination(network):
    damaged = network.copy()
    damaged.remove_edges_from([((98, 99), (99, 99)), ((99, 98), (99, 99))])
    result = dijkstra_search(damaged, (0, 0), (99, 99))
    assert not result.found
    assert "unreachable" in result.message
    assert result.nodes_explored == network.number_of_nodes() - 1
