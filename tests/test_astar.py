"""Tests for routing_sim.astar."""

import math
import random

import networkx as nx
import pytest

from routing_sim.astar import (
    RouteResult,
    astar_search,
    heuristic_scale,
    make_heuristic,
    manhattan,
)
from routing_sim.topology import generate_network


@pytest.fixture(scope="module")
def network():
    return generate_network()


def path_cost(graph, path):
    return sum(graph[u][v]["weight"] for u, v in zip(path, path[1:]))


def assert_valid_route(graph, result):
    assert result.found
    assert result.path[0] == result.start
    assert result.path[-1] == result.destination
    for u, v in zip(result.path, result.path[1:]):
        assert graph.has_edge(u, v)
    assert len(set(result.path)) == len(result.path)  # no loops
    assert result.cost == path_cost(graph, result.path)


# --- small graphs with known solutions --------------------------------------


@pytest.fixture
def detour_grid():
    """3x3 grid where the straight route along the top row is expensive.

        (0,0) -9- (0,1) -9- (0,2)
          |1        |1        |1
        (1,0) -1- (1,1) -1- (1,2)
          |5        |5        |5
        (2,0) -5- (2,1) -5- (2,2)

    Cheapest (0,0) -> (0,2): down, across the middle row, up = 1+1+1+1 = 4.
    """
    g = generate_network(rows=3, cols=3)
    weights = {
        ((0, 0), (0, 1)): 9, ((0, 1), (0, 2)): 9,
        ((1, 0), (1, 1)): 1, ((1, 1), (1, 2)): 1,
        ((2, 0), (2, 1)): 5, ((2, 1), (2, 2)): 5,
        ((0, 0), (1, 0)): 1, ((0, 1), (1, 1)): 1, ((0, 2), (1, 2)): 1,
        ((1, 0), (2, 0)): 5, ((1, 1), (2, 1)): 5, ((1, 2), (2, 2)): 5,
    }
    for (u, v), w in weights.items():
        g[u][v]["weight"] = w
    return g


def test_known_detour_is_chosen(detour_grid):
    result = astar_search(detour_grid, (0, 0), (0, 2))
    assert_valid_route(detour_grid, result)
    assert result.cost == 4
    assert result.path == [(0, 0), (1, 0), (1, 1), (1, 2), (0, 2)]


def test_known_path_to_far_corner(detour_grid):
    # Best: (0,0)-(1,0)-(1,1)-(1,2)-(2,2) = 1+1+1+5 = 8
    result = astar_search(detour_grid, (0, 0), (2, 2))
    assert result.cost == 8
    assert result.path == [(0, 0), (1, 0), (1, 1), (1, 2), (2, 2)]


def test_adjacent_nodes():
    g = generate_network(rows=2, cols=2)
    g[(0, 0)][(0, 1)]["weight"] = 3
    result = astar_search(g, (0, 0), (0, 1))
    assert result.found
    assert result.path in ([(0, 0), (0, 1)], [(0, 0), (1, 0), (1, 1), (0, 1)])
    assert result.cost == min(3, path_cost(g, [(0, 0), (1, 0), (1, 1), (0, 1)]))


def test_non_grid_graph_uses_zero_heuristic():
    g = nx.Graph()
    g.add_weighted_edges_from(
        [("A", "B", 4), ("A", "C", 1), ("C", "B", 1), ("B", "D", 5), ("C", "D", 8)]
    )
    result = astar_search(g, "A", "D")
    assert result.path == ["A", "C", "B", "D"]
    assert result.cost == 7


def test_custom_heuristic_is_used():
    g = generate_network(rows=5, cols=5)
    calls = []

    def h(node):
        calls.append(node)
        return 0

    result = astar_search(g, (0, 0), (4, 4), heuristic=h)
    assert result.found
    assert calls


# --- full 10,000-node network ------------------------------------------------


def test_corner_to_corner_on_full_network(network):
    result = astar_search(network, (0, 0), (99, 99))
    assert_valid_route(network, result)
    assert result.cost == nx.dijkstra_path_length(network, (0, 0), (99, 99))
    assert len(result.path) >= 199  # at least the Manhattan distance + 1


def test_matches_networkx_on_random_pairs(network):
    rng = random.Random(0)
    nodes = list(network.nodes)
    for _ in range(25):
        start, goal = rng.sample(nodes, 2)
        result = astar_search(network, start, goal)
        assert_valid_route(network, result)
        assert result.cost == nx.dijkstra_path_length(network, start, goal)


def test_result_fields(network):
    result = astar_search(network, (10, 10), (20, 30))
    assert isinstance(result, RouteResult)
    assert result.start == (10, 10)
    assert result.destination == (20, 30)
    assert result.algorithm == "A*"
    assert result.message == "Route found"
    assert 0 < result.nodes_explored <= network.number_of_nodes()
    assert result.nodes_explored >= len(result.path)
    assert result.execution_time_ms >= 0


def test_accepts_list_nodes(network):
    result = astar_search(network, [0, 0], [3, 3])
    assert result.found
    assert result.start == (0, 0)


def test_heuristic_reduces_exploration(network):
    informed = astar_search(network, (50, 0), (50, 99))
    uninformed = astar_search(network, (50, 0), (50, 99), heuristic=lambda n: 0)
    assert informed.cost == uninformed.cost
    assert informed.nodes_explored < uninformed.nodes_explored


# --- heuristic admissibility ---------------------------------------------------


def test_scale_equals_min_weight_on_grid(network):
    min_weight = min(w for _, _, w in network.edges(data="weight"))
    assert heuristic_scale(network) == min_weight == 1


def test_scale_shrinks_for_shortcut_edges():
    g = generate_network(rows=5, cols=5)
    for u, v in g.edges:
        g[u][v]["weight"] = 2
    g.add_edge((0, 0), (4, 4), weight=4)  # Manhattan distance 8, cost per unit 0.5
    assert heuristic_scale(g) == 0.5
    result = astar_search(g, (0, 0), (4, 4))
    assert result.cost == 4
    assert result.path == [(0, 0), (4, 4)]


def test_scale_is_zero_for_non_grid_graph():
    g = nx.Graph()
    g.add_edge("A", "B", weight=1)
    assert heuristic_scale(g) == 0.0


@pytest.mark.parametrize("goal", [(0, 0), (99, 99), (50, 50), (0, 99)])
def test_heuristic_never_overestimates_on_full_network(network, goal):
    true_cost = nx.single_source_dijkstra_path_length(network, goal)
    h = make_heuristic(network, goal)
    for node, cost in true_cost.items():
        assert h(node) <= cost


def test_heuristic_is_consistent(network):
    goal = (37, 64)
    h = make_heuristic(network, goal)
    for u, v, w in network.edges(data="weight"):
        assert h(u) <= w + h(v)
        assert h(v) <= w + h(u)


def test_heuristic_still_admissible_after_failures(network):
    damaged = network.copy()
    rng = random.Random(1)
    damaged.remove_nodes_from(rng.sample([n for n in damaged if n not in {(0, 0), (99, 99)}], 500))
    goal = (99, 99)
    h = make_heuristic(damaged, goal)
    for node, cost in nx.single_source_dijkstra_path_length(damaged, goal).items():
        assert h(node) <= cost


def test_manhattan():
    assert manhattan((0, 0), (3, 4)) == 7
    assert manhattan((5, 5), (5, 5)) == 0


# --- invalid input and unreachable destinations --------------------------------


@pytest.mark.parametrize(
    "start, goal",
    [((0, 0), (100, 100)), ((-1, 0), (5, 5)), ("router", (5, 5)), (None, (1, 1)), ((1, 2, 3), (0, 0))],
)
def test_invalid_nodes_do_not_crash(network, start, goal):
    result = astar_search(network, start, goal)
    assert not result.found
    assert result.path == []
    assert math.isinf(result.cost)
    assert result.message.startswith("Invalid request")


def test_same_start_and_destination(network):
    result = astar_search(network, (5, 5), (5, 5))
    assert not result.found
    assert "different" in result.message


def test_unhashable_node_on_generic_graph():
    g = nx.Graph()
    g.add_edge("A", "B", weight=1)
    result = astar_search(g, {"bad": 1}, "B")
    assert not result.found
    assert "not in the network" in result.message


def test_unreachable_destination(network):
    damaged = network.copy()
    # Cut off the corner router (99, 99) by failing both of its links.
    damaged.remove_edges_from([((98, 99), (99, 99)), ((99, 98), (99, 99))])
    result = astar_search(damaged, (0, 0), (99, 99))
    assert not result.found
    assert result.path == []
    assert math.isinf(result.cost)
    assert "unreachable" in result.message
    # Every node except the isolated one was explored before giving up.
    assert result.nodes_explored == network.number_of_nodes() - 1


def test_does_not_modify_graph(network):
    before = network.number_of_edges(), network.number_of_nodes()
    astar_search(network, (0, 0), (10, 10))
    assert (network.number_of_edges(), network.number_of_nodes()) == before
