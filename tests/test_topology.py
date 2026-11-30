"""Tests for routing_sim.topology."""

import pytest

from routing_sim.topology import (
    MAX_WEIGHT,
    MIN_WEIGHT,
    generate_network,
    get_neighbors,
    get_weight,
    is_connected,
    network_size,
    validate_node,
    validate_route_endpoints,
)

ROWS = COLS = 100


@pytest.fixture(scope="module")
def network():
    return generate_network()


# --- size and structure ----------------------------------------------------


def test_exactly_10000_nodes(network):
    assert network.number_of_nodes() == 10_000
    assert network_size(network).nodes == 10_000


def test_nodes_are_grid_coordinates(network):
    expected = {(r, c) for r in range(ROWS) for c in range(COLS)}
    assert set(network.nodes) == expected


def test_expected_number_of_connections(network):
    # Each row has COLS-1 horizontal links, each column ROWS-1 vertical links.
    expected = ROWS * (COLS - 1) + COLS * (ROWS - 1)
    assert expected == 19_800
    assert network.number_of_edges() == expected
    assert network_size(network).connections == expected


def test_connections_are_only_horizontal_or_vertical_neighbours(network):
    for (r1, c1), (r2, c2) in network.edges:
        assert abs(r1 - r2) + abs(c1 - c2) == 1


@pytest.mark.parametrize(
    "node, expected_degree",
    [((0, 0), 2), ((0, 50), 3), ((50, 0), 3), ((99, 99), 2), ((50, 50), 4)],
)
def test_node_degrees(network, node, expected_degree):
    assert network.degree(node) == expected_degree


def test_get_neighbors(network):
    assert get_neighbors(network, (0, 0)) == [(0, 1), (1, 0)]
    assert get_neighbors(network, (5, 5)) == [(4, 5), (5, 4), (5, 6), (6, 5)]


# --- weights ---------------------------------------------------------------


def test_every_connection_has_positive_integer_weight(network):
    for _, _, weight in network.edges(data="weight"):
        assert isinstance(weight, int)
        assert MIN_WEIGHT <= weight <= MAX_WEIGHT
        assert weight > 0


def test_weights_use_full_range(network):
    weights = {w for _, _, w in network.edges(data="weight")}
    assert weights == set(range(MIN_WEIGHT, MAX_WEIGHT + 1))


def test_get_weight_is_symmetric(network):
    assert get_weight(network, (0, 0), (0, 1)) == get_weight(network, (0, 1), (0, 0))
    assert get_weight(network, (0, 0), (0, 1)) == network[(0, 0)][(0, 1)]["weight"]


def test_get_weight_rejects_unconnected_nodes(network):
    with pytest.raises(ValueError, match="No connection"):
        get_weight(network, (0, 0), (5, 5))


# --- connectivity ----------------------------------------------------------


def test_initial_graph_is_connected(network):
    assert is_connected(network)


def test_disconnected_graph_detected():
    graph = generate_network(rows=3, cols=3)
    graph.remove_edges_from([((0, 0), (0, 1)), ((0, 0), (1, 0))])
    assert not is_connected(graph)


# --- reproducibility -------------------------------------------------------


def _weights(graph):
    return {tuple(sorted((u, v))): w for u, v, w in graph.edges(data="weight")}


def test_same_seed_produces_same_network(network):
    again = generate_network(seed=42)
    assert set(again.nodes) == set(network.nodes)
    assert _weights(again) == _weights(network)


def test_different_seed_produces_different_weights(network):
    other = generate_network(seed=7)
    assert _weights(other) != _weights(network)


def test_graph_metadata(network):
    assert network.graph == {"rows": 100, "cols": 100, "seed": 42}


# --- validation ------------------------------------------------------------


def test_validate_node_accepts_list(network):
    assert validate_node(network, [3, 4]) == (3, 4)


@pytest.mark.parametrize("bad", [(100, 0), (-1, 5), (0, 100), "ab", 5, None, (1, 2, 3)])
def test_validate_node_rejects_invalid(network, bad):
    with pytest.raises(ValueError):
        validate_node(network, bad)


def test_validate_route_endpoints(network):
    assert validate_route_endpoints(network, (0, 0), (99, 99)) == ((0, 0), (99, 99))


def test_validate_route_endpoints_rejects_same_node(network):
    with pytest.raises(ValueError, match="different"):
        validate_route_endpoints(network, (1, 1), (1, 1))


def test_validate_route_endpoints_rejects_missing_node(network):
    with pytest.raises(ValueError, match="not in the network"):
        validate_route_endpoints(network, (0, 0), (100, 100))


@pytest.mark.parametrize(
    "kwargs", [{"rows": 0}, {"cols": 0}, {"min_weight": 0}, {"min_weight": 5, "max_weight": 2}]
)
def test_generate_network_rejects_bad_arguments(kwargs):
    with pytest.raises(ValueError):
        generate_network(**kwargs)
