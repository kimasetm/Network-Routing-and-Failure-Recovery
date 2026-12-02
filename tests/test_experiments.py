"""Tests for routing_sim.experiments (large-scale failure experiment)."""

import random

import pytest

from routing_sim.experiments import run_failure_experiment, run_trial
from routing_sim.topology import generate_network


@pytest.fixture(scope="module")
def network():
    return generate_network()


def test_trial_measurements(network):
    r = run_trial(network, 0.10, random.Random(1), min_distance=100)
    assert r["failed_routers"] == 1_000
    assert abs(r["start"][0] - r["destination"][0]) + abs(r["start"][1] - r["destination"][1]) >= 100
    assert r["algorithms_agree"] and r["valid_path"]
    assert r["recovered"] == r["connected"]
    if r["recovered"]:
        assert r["new_cost"] >= r["original_cost"]


def test_experiment_rows(network):
    rows = run_failure_experiment(network, rates=(0.01, 0.3), trials=3, seed=2)
    assert [r["Failure rate"] for r in rows] == ["1%", "30%"]
    for row in rows:
        assert row["Trials"] == 3
        assert row["Recovered"] + row["No available route"] == 3
        assert row["A* = Dijkstra cost"] is True
        assert row["Paths avoid failures"] is True
        assert row["Recovered = still connected"] is True
    assert rows[0]["Failed routers"] == 100 and rows[1]["Failed routers"] == 3_000


def test_experiment_is_reproducible(network):
    a = run_failure_experiment(network, rates=(0.05,), trials=2, seed=7)
    b = run_failure_experiment(network, rates=(0.05,), trials=2, seed=7)
    keys = ["Route hit", "Recovered", "Median cost increase %", "A* median explored"]
    assert [a[0][k] for k in keys] == [b[0][k] for k in keys]


def test_heavy_failures_can_leave_no_route(network):
    rows = run_failure_experiment(network, rates=(0.45,), trials=5, seed=3)
    assert rows[0]["No available route"] >= 1  # near the grid's percolation threshold
    assert rows[0]["Recovered = still connected"] is True
