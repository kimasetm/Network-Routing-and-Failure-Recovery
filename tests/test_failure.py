"""Tests for routing_sim.failure (simulated failures and route recovery)."""

import math
import random

import networkx as nx
import pytest

from routing_sim.failure import NO_ROUTE, FailureSimulator, connection_key
from routing_sim.topology import generate_network

START, GOAL = (0, 0), (99, 99)


@pytest.fixture(scope="module")
def network():
    return generate_network()


@pytest.fixture
def sim(network):
    return FailureSimulator(network)


@pytest.fixture
def small():
    """3x3 grid with all weights 1 except a cheap middle row.

    (0,0)-(0,1)-(0,2)
      |     |     |
    (1,0)-(1,1)-(1,2)
      |     |     |
    (2,0)-(2,1)-(2,2)
    """
    g = generate_network(rows=3, cols=3)
    for u, v in g.edges:
        g[u][v]["weight"] = 2
    g[(1, 0)][(1, 1)]["weight"] = 1
    g[(1, 1)][(1, 2)]["weight"] = 1
    return g


def assert_avoids_failures(sim, path):
    assert sim.path_is_valid(path)
    for node in path:
        assert node not in sim.failed_routers
    for u, v in zip(path, path[1:]):
        assert connection_key(u, v) not in sim.failed_connections


def true_cost(sim, start, goal):
    return nx.dijkstra_path_length(sim.network, start, goal)


# --- single router failure ---------------------------------------------------


def test_single_router_failure_on_small_graph(small):
    sim = FailureSimulator(small)
    # Best (1,0)->(1,2) is straight through (1,1) at cost 2.
    rec = sim.simulate_failure((1, 0), (1, 2), routers=[(1, 1)])
    assert rec.original.path == [(1, 0), (1, 1), (1, 2)]
    assert rec.original.cost == 2
    assert rec.route_affected and rec.recalculated
    assert rec.recovered_successfully
    assert (1, 1) not in rec.recovered.path
    assert rec.recovered.cost == 8  # around the top or bottom: 4 links of weight 2
    assert rec.cost_change == 6
    assert rec.cost_change_percent == 300


@pytest.mark.parametrize("algorithm", ["A*", "Dijkstra"])
def test_single_router_failure_on_full_network(sim, algorithm):
    original = sim.find_route(START, GOAL, algorithm)
    failed = original.path[len(original.path) // 2]
    rec = sim.simulate_failure(START, GOAL, routers=[failed], algorithm=algorithm)
    assert rec.original.path == original.path
    assert rec.route_affected
    assert rec.recovered_successfully
    assert failed not in rec.recovered.path
    assert_avoids_failures(sim, rec.recovered.path)
    assert rec.recovered.cost >= rec.original.cost
    assert rec.recovered.cost == true_cost(sim, START, GOAL)
    assert rec.recalculation_time_ms > 0
    assert rec.recovered.algorithm == algorithm


def test_router_failure_removes_its_connections(sim):
    sim.fail_router((50, 50))
    assert not sim.is_router_active((50, 50))
    assert not sim.is_connection_active((50, 50), (50, 51))
    assert sim.network.number_of_nodes() == 9_999
    assert sim.network.number_of_edges() == 19_800 - 4


# --- single connection failure -----------------------------------------------


def test_single_connection_failure_on_small_graph(small):
    sim = FailureSimulator(small)
    rec = sim.simulate_failure((1, 0), (1, 2), connections=[((1, 1), (1, 2))])
    assert rec.route_affected
    assert rec.recovered_successfully
    # Best alternative still uses the cheap (1,0)-(1,1) link: 1 + 2 + 2 + 2 = 7.
    assert rec.recovered.cost == 7
    assert rec.recovered.path[:2] == [(1, 0), (1, 1)]
    assert not any({u, v} == {(1, 1), (1, 2)} for u, v in zip(rec.recovered.path, rec.recovered.path[1:]))


@pytest.mark.parametrize("algorithm", ["A*", "Dijkstra"])
def test_single_connection_failure_on_full_network(sim, algorithm):
    original = sim.find_route(START, GOAL, algorithm)
    i = len(original.path) // 3
    u, v = original.path[i], original.path[i + 1]
    rec = sim.simulate_failure(START, GOAL, connections=[(u, v)], algorithm=algorithm)
    assert rec.route_affected and rec.recovered_successfully
    assert rec.failed_connections == [connection_key(u, v)]
    assert_avoids_failures(sim, rec.recovered.path)
    assert rec.recovered.cost == true_cost(sim, START, GOAL)
    # Both routers stay up; only the link between them is down.
    assert sim.is_router_active(u) and sim.is_router_active(v)
    assert not sim.is_connection_active(u, v)


def test_connection_order_does_not_matter(sim):
    sim.fail_connection((5, 6), (5, 5))
    assert sim.failed_connections == [((5, 5), (5, 6))]
    assert not sim.fail_connection((5, 5), (5, 6))  # already failed


# --- multiple failures ----------------------------------------------------------


def test_multiple_failures_in_one_step(sim):
    original = sim.find_route(START, GOAL)
    routers = [original.path[40], original.path[120]]
    connections = [(original.path[80], original.path[81]), (original.path[160], original.path[161])]
    rec = sim.simulate_failure(START, GOAL, routers=routers, connections=connections)
    assert rec.failed_routers == routers
    assert len(rec.failed_connections) == 2
    assert rec.recovered_successfully
    assert_avoids_failures(sim, rec.recovered.path)
    assert rec.recovered.cost == true_cost(sim, START, GOAL)


def test_repeated_failures_accumulate(sim):
    current = sim.find_route(START, GOAL)
    costs = [current.cost]
    for step in range(5):
        target = current.path[len(current.path) // 2]
        rec = sim.simulate_failure(START, GOAL, routers=[target])
        assert rec.route_affected and rec.recovered_successfully
        assert_avoids_failures(sim, rec.recovered.path)
        current = rec.recovered
        costs.append(current.cost)
    assert len(sim.failed_routers) == 5
    assert costs == sorted(costs)  # each failure can only keep or raise the cost


def test_many_random_failures_on_full_network(sim, network):
    rng = random.Random(5)
    candidates = [n for n in network.nodes if n not in (START, GOAL)]
    routers = rng.sample(candidates, 1_000)
    edges = rng.sample(list(network.edges), 1_000)
    rec = sim.simulate_failure(START, GOAL, routers=routers, connections=edges)
    assert len(sim.failed_routers) == 1_000
    for algorithm in ("A*", "Dijkstra"):
        result = sim.find_route(START, GOAL, algorithm)
        if nx.has_path(sim.network, START, GOAL):
            assert result.found
            assert_avoids_failures(sim, result.path)
            assert result.cost == true_cost(sim, START, GOAL)
        else:
            assert result.message.startswith(NO_ROUTE)
    assert rec.recovered.found == nx.has_path(sim.network, START, GOAL)


def test_astar_and_dijkstra_agree_after_failures(sim, network):
    rng = random.Random(9)
    sim.simulate_failure(START, GOAL, routers=rng.sample(list(network.nodes), 300))
    nodes = list(sim.network.nodes)
    for _ in range(15):
        s, d = rng.sample(nodes, 2)
        a = sim.find_route(s, d, "A*")
        k = sim.find_route(s, d, "Dijkstra")
        assert a.found == k.found
        if a.found:
            assert a.cost == k.cost
            assert_avoids_failures(sim, a.path)
            assert_avoids_failures(sim, k.path)


# --- failures that do not affect the route --------------------------------------


def test_failure_off_route_keeps_original(sim):
    original = sim.find_route((0, 0), (0, 10))
    off_route = (90, 90)
    assert off_route not in original.path
    rec = sim.simulate_failure((0, 0), (0, 10), routers=[off_route])
    assert not rec.route_affected and not rec.recalculated
    assert rec.recovered is rec.original
    assert rec.cost_change == 0
    assert rec.recalculation_time_ms == 0
    assert "do not affect" in rec.message


# --- no available route -----------------------------------------------------------


def test_no_route_when_destination_isolated(sim):
    neighbours = [(98, 99), (99, 98)]
    rec = sim.simulate_failure(START, GOAL, routers=neighbours)
    assert rec.route_affected
    assert not rec.recovered_successfully
    assert rec.recovered.message.startswith(NO_ROUTE)
    assert rec.message.startswith(NO_ROUTE)
    assert rec.recovered.path == []
    assert math.isinf(rec.cost_change)
    assert rec.summary()["Alternative cost"] is None


def test_no_route_when_network_cut_by_connections(sim):
    # Cut every vertical link between rows 49 and 50: the grid splits in two.
    cut = [((49, c), (50, c)) for c in range(100)]
    rec = sim.simulate_failure((10, 10), (90, 90), connections=cut)
    assert not rec.recovered_successfully
    assert "disconnected" in rec.recovered.message
    for algorithm in ("A*", "Dijkstra"):
        assert sim.find_route((10, 10), (90, 90), algorithm).message.startswith(NO_ROUTE)
    # Routes within one half still work.
    assert sim.find_route((10, 10), (40, 40)).found


# --- start / destination failures ---------------------------------------------------


def test_destination_router_failure(sim):
    rec = sim.simulate_failure(START, GOAL, routers=[GOAL])
    assert rec.original.found
    assert rec.route_affected
    assert not rec.recovered_successfully
    assert rec.recovered.message == f"{NO_ROUTE}: Destination router {GOAL} has failed"


def test_start_router_failure(sim):
    rec = sim.simulate_failure(START, GOAL, routers=[START], algorithm="Dijkstra")
    assert not rec.recovered_successfully
    assert "Start router (0, 0) has failed" in rec.recovered.message


def test_both_endpoints_failed(sim):
    sim.fail_router(START)
    sim.fail_router(GOAL)
    result = sim.find_route(START, GOAL)
    assert result.message == (f"{NO_ROUTE}: Start router {START} has failed and "
                              f"Destination router {GOAL} has failed")


def test_route_from_previously_failed_start(sim):
    sim.fail_router(START)
    rec = sim.simulate_failure(START, GOAL, routers=[(50, 50)])
    assert not rec.original.found and not rec.recovered.found
    assert "No original route" in rec.message


# --- restoration ---------------------------------------------------------------------


def test_restore_router_returns_original_route(sim):
    original = sim.find_route(START, GOAL)
    failed = original.path[100]
    sim.simulate_failure(START, GOAL, routers=[failed])
    assert sim.restore_router(failed)
    assert sim.is_router_active(failed)
    assert not sim.has_failures()
    restored = sim.find_route(START, GOAL)
    assert restored.cost == original.cost
    assert restored.path == original.path


def test_restore_connection(sim):
    original = sim.find_route(START, GOAL)
    u, v = original.path[10], original.path[11]
    sim.simulate_failure(START, GOAL, connections=[(u, v)])
    assert sim.restore_connection(v, u)  # reverse order works too
    assert sim.is_connection_active(u, v)
    assert sim.network[u][v]["weight"] == sim.base[u][v]["weight"]
    assert sim.find_route(START, GOAL).cost == original.cost


def test_restore_router_keeps_individually_failed_connection_down(sim):
    sim.fail_connection((10, 10), (10, 11))
    sim.fail_router((10, 10))
    sim.restore_router((10, 10))
    assert sim.is_router_active((10, 10))
    assert sim.is_connection_active((10, 10), (9, 10))
    assert not sim.is_connection_active((10, 10), (10, 11))
    assert sim.failed_connections == [((10, 10), (10, 11))]


def test_restore_connection_waits_for_failed_router(sim):
    sim.fail_connection((20, 20), (20, 21))
    sim.fail_router((20, 21))
    sim.restore_connection((20, 20), (20, 21))
    assert not sim.is_connection_active((20, 20), (20, 21))  # router still down
    sim.restore_router((20, 21))
    assert sim.is_connection_active((20, 20), (20, 21))


def test_restore_router_does_not_reconnect_to_failed_neighbour(sim):
    sim.fail_router((30, 30))
    sim.fail_router((30, 31))
    sim.restore_router((30, 30))
    assert not sim.is_router_active((30, 31))
    assert sim.network.degree((30, 30)) == 3


def test_restore_all(sim, network):
    rec = sim.simulate_failure(START, GOAL, routers=[(1, 1), (2, 2)],
                               connections=[((5, 5), (5, 6))])
    assert sim.has_failures()
    sim.restore_all()
    assert not sim.has_failures()
    assert sim.failed_routers == [] and sim.failed_connections == []
    assert sim.network.number_of_nodes() == 10_000
    assert sim.network.number_of_edges() == 19_800
    assert nx.utils.graphs_equal(sim.network, network)
    assert sim.find_route(START, GOAL).cost == rec.original.cost


def test_restoring_active_component_returns_false(sim):
    assert not sim.restore_router((3, 3))
    assert not sim.restore_connection((3, 3), (3, 4))


def test_full_restoration_after_many_failures(sim, network):
    rng = random.Random(11)
    routers = rng.sample(list(network.nodes), 200)
    edges = rng.sample(list(network.edges), 200)
    for r in routers:
        sim.fail_router(r)
    for u, v in edges:
        sim.fail_connection(u, v)
    for r in routers:
        sim.restore_router(r)
    for u, v in edges:
        sim.restore_connection(u, v)
    assert not sim.has_failures()
    assert nx.utils.graphs_equal(sim.network, network)
    for u, v, w in sim.network.edges(data="weight"):
        assert w == network[u][v]["weight"]


# --- base network and input validation ---------------------------------------------


def test_base_network_never_modified(network):
    before = (network.number_of_nodes(), network.number_of_edges())
    sim = FailureSimulator(network)
    sim.simulate_failure(START, GOAL, routers=[(1, 0), (50, 50)], connections=[((0, 0), (0, 1))])
    assert (network.number_of_nodes(), network.number_of_edges()) == before
    assert network.has_edge((0, 0), (0, 1))


def test_unknown_router_raises_and_applies_nothing(sim):
    with pytest.raises(ValueError, match="not in the network"):
        sim.simulate_failure(START, GOAL, routers=[(5, 5), (500, 500)])
    assert not sim.has_failures()  # (5, 5) was not failed either


def test_unknown_connection_raises(sim):
    with pytest.raises(ValueError, match="no connection"):
        sim.fail_connection((0, 0), (5, 5))


def test_unknown_algorithm_raises(sim):
    with pytest.raises(ValueError, match="Unknown algorithm"):
        sim.find_route(START, GOAL, algorithm="BFS")


def test_invalid_route_request(sim):
    result = sim.find_route(START, (100, 100))
    assert not result.found
    assert result.message.startswith("Invalid request")


def test_accepts_list_nodes(sim):
    rec = sim.simulate_failure([0, 0], [10, 10], routers=[[0, 1]], connections=[([0, 0], [1, 0])])
    assert rec.failed_routers == [(0, 1)]
    assert not rec.recovered_successfully  # both links out of (0, 0) are down


def test_duplicate_failures_counted_once(sim):
    rec = sim.simulate_failure(START, GOAL, routers=[(7, 7), (7, 7)])
    assert rec.failed_routers == [(7, 7)]
    assert sim.failed_routers == [(7, 7)]


def test_rerouted_segment_on_small_graph(small):
    sim = FailureSimulator(small)
    rec = sim.simulate_failure((1, 0), (1, 2), routers=[(1, 1)])
    old_seg, new_seg = rec.rerouted_segment()
    assert old_seg == [(1, 0), (1, 1), (1, 2)]
    assert new_seg[0] == (1, 0) and new_seg[-1] == (1, 2)
    assert (1, 1) not in new_seg


def test_rerouted_segment_on_full_network(sim):
    original = sim.find_route(START, GOAL)
    failed = original.path[100]
    rec = sim.simulate_failure(START, GOAL, routers=[failed])
    old_seg, new_seg = rec.rerouted_segment()
    assert failed in old_seg and failed not in new_seg
    assert old_seg[0] == new_seg[0] and old_seg[-1] == new_seg[-1]
    # Splicing the new segment into the original path reproduces the recovered path.
    i = original.path.index(old_seg[0])
    j = len(original.path) - original.path[::-1].index(old_seg[-1])
    assert original.path[:i] + new_seg + original.path[j:] == rec.recovered.path


def test_rerouted_segment_empty_when_unchanged(sim):
    rec = sim.simulate_failure((0, 0), (0, 10), routers=[(90, 90)])
    assert rec.rerouted_segment() == ([], [])


def test_summary_fields(sim):
    original = sim.find_route(START, GOAL)
    rec = sim.simulate_failure(START, GOAL, routers=[original.path[50]])
    s = rec.summary()
    assert s["Algorithm"] == "A*"
    assert s["Original cost"] == original.cost
    assert s["Alternative cost"] == rec.recovered.cost
    assert s["Cost change"] == rec.recovered.cost - original.cost
    assert s["Route affected"] is True and s["Recovered"] is True
    assert s["Failed routers"] == str(original.path[50])
