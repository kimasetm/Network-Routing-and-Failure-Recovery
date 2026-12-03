"""End-to-end tests of the Streamlit dashboard using Streamlit's AppTest.

AppTest runs the real app script headlessly with the full 10,000-router
network, clicks buttons, and exposes any exception raised while rendering.
"""

from pathlib import Path

import pytest

pytest.importorskip("streamlit")
from streamlit.testing.v1 import AppTest  # noqa: E402

APP = str(Path(__file__).resolve().parents[1] / "app" / "streamlit_app.py")
TIMEOUT = 120


def button(at, label):
    matches = [b for b in at.button if b.label == label]
    assert matches, f"button {label!r} not found"
    return matches[0]


def click(at, label):
    button(at, label).click().run(timeout=TIMEOUT)
    assert not at.exception, at.exception
    return at


@pytest.fixture
def app():
    at = AppTest.from_file(APP, default_timeout=TIMEOUT)
    at.run()
    assert not at.exception, at.exception
    return at


def all_text(at):
    parts = [m.value for m in at.markdown] + [m.value for m in at.success] + \
            [m.value for m in at.error] + [m.value for m in at.info]
    return "\n".join(str(p) for p in parts)


def metric(at, label):
    for m in at.metric:
        if m.label == label:
            return m.value
    raise AssertionError(f"metric {label!r} not found")


def test_loads_full_network(app):
    assert metric(app, "Total nodes") == "10,000"
    assert metric(app, "Total connections") == "19,800"
    assert metric(app, "Active nodes") == "10,000"
    assert metric(app, "Network status") == "Healthy"
    assert "Full network loaded successfully" in all_text(app)
    tabs = [t.label for t in app.tabs]
    assert tabs == ["Network Overview", "AI Pathfinding", "Failure Recovery",
                    "Algorithm Comparison", "Performance"]


def test_network_seed_is_fixed_and_hidden(app):
    # The seed control was removed: the dashboard always uses seed 42.
    assert not [n for n in app.number_input if n.label == "Network seed"]
    assert app.session_state["seed"] == 42
    assert "seed 42" in all_text(app)


def test_find_route_astar(app):
    sim = app.session_state["sim"]
    click(app, "Find Best Route")
    route = app.session_state["route"]
    assert route.found and route.algorithm == "A*"
    assert route.cost == sim.find_route((0, 0), (99, 99)).cost
    assert metric(app, "Total path cost") == str(route.cost)


def test_find_route_dijkstra_and_custom_endpoints(app):
    app.session_state["algorithm"] = "Dijkstra"
    app.session_state["start_r"] = 10
    app.session_state["start_c"] = 5
    app.session_state["dest_r"] = 30
    app.session_state["dest_c"] = 40
    app.run(timeout=TIMEOUT)
    click(app, "Find Best Route")
    route = app.session_state["route"]
    assert route.algorithm == "Dijkstra"
    assert route.start == (10, 5) and route.destination == (30, 40)
    assert route.cost == 114


def test_same_start_and_destination_shows_error(app):
    app.session_state["dest_r"] = 0
    app.session_state["dest_c"] = 0
    app.run(timeout=TIMEOUT)
    click(app, "Find Best Route")
    assert not app.session_state["route"].found
    assert any("different" in e.value for e in app.error)


def test_router_failure_and_recovery(app):
    click(app, "Find Best Route")
    original = app.session_state["route"]
    click(app, "Simulate Failure")  # default: router in the middle of the route
    rec = app.session_state["recovery"]
    failed = original.path[len(original.path) // 2]
    assert rec.failed_routers == [failed]
    assert rec.route_affected and rec.recovered.found
    assert failed not in rec.recovered.path
    assert metric(app, "Failed nodes") == "1"
    assert metric(app, "Network status") == "Degraded"
    assert metric(app, "Original cost") == str(original.cost)
    assert len(app.session_state["events"]) == 1


def test_connection_failure(app):
    click(app, "Find Best Route")
    path = app.session_state["route"].path
    app.session_state["fail_type"] = "Connection"
    app.run(timeout=TIMEOUT)
    click(app, "Simulate Failure")
    rec = app.session_state["recovery"]
    i = (len(path) - 1) // 2
    assert len(rec.failed_connections) == 1
    assert set(rec.failed_connections[0]) == {path[i], path[i + 1]}
    assert rec.recovered.found
    assert metric(app, "Failed connections") == "1"


def test_custom_connection_failure_off_route(app):
    click(app, "Find Best Route")
    app.session_state["fail_type"] = "Connection"
    app.run(timeout=TIMEOUT)
    app.session_state["fail_pick"] = "Custom"
    app.session_state["fail_r"] = 0
    app.session_state["fail_c"] = 90
    app.session_state["link_dir"] = "Right"
    app.run(timeout=TIMEOUT)
    click(app, "Simulate Failure")
    rec = app.session_state["recovery"]
    assert rec.failed_connections == [((0, 90), (0, 91))]
    assert not rec.route_affected
    assert rec.recalculation_time_ms == 0


def test_invalid_custom_connection_does_not_crash(app):
    app.session_state["fail_type"] = "Connection"
    app.run(timeout=TIMEOUT)
    app.session_state["fail_pick"] = "Custom"
    app.session_state["fail_r"] = 5
    app.session_state["fail_c"] = 99  # no neighbour to the right
    app.session_state["link_dir"] = "Right"
    app.run(timeout=TIMEOUT)
    click(app, "Simulate Failure")
    assert any("Could not simulate failure" in e.value for e in app.error)
    assert not app.session_state["sim"].has_failures()


def test_multiple_random_failures_and_restore(app):
    click(app, "Find Best Route")
    app.session_state["fail_type"] = "Random routers"
    app.run(timeout=TIMEOUT)
    app.session_state["rand_count"] = 500
    app.run(timeout=TIMEOUT)
    click(app, "Simulate Failure")
    sim = app.session_state["sim"]
    assert len(sim.failed_routers) == 500
    assert (0, 0) not in sim.failed_routers and (99, 99) not in sim.failed_routers
    assert metric(app, "Active nodes") == "9,500"

    click(app, "Restore Network")
    assert not sim.has_failures()
    assert metric(app, "Active nodes") == "10,000"
    assert metric(app, "Network status") == "Healthy"
    assert app.session_state["route"].found
    assert app.session_state["recovery"] is None


def test_no_available_route(app):
    app.session_state["fail_type"] = "Router"
    app.run(timeout=TIMEOUT)
    for node in [(98, 99), (99, 98)]:
        app.session_state["fail_pick"] = "Custom"
        app.session_state["fail_r"], app.session_state["fail_c"] = node
        app.run(timeout=TIMEOUT)
        click(app, "Simulate Failure")
    rec = app.session_state["recovery"]
    assert not rec.recovered.found
    assert "No available route" in rec.recovered.message
    assert metric(app, "Recovered cost") == "No route"
    assert metric(app, "Network status") == "Partitioned"


def test_destination_failure(app):
    app.session_state["fail_pick"] = "Custom"
    app.session_state["fail_r"] = 99
    app.session_state["fail_c"] = 99
    app.run(timeout=TIMEOUT)
    click(app, "Simulate Failure")
    assert "Destination router (99, 99) has failed" in app.session_state["recovery"].recovered.message


def test_comparison_current_route(app):
    app.session_state["cmp_scope"] = "Current start → destination"
    app.session_state["cmp_repeats"] = 1
    app.run(timeout=TIMEOUT)
    click(app, "Run Comparison")
    comps = app.session_state["comparison"]
    assert len(comps) == 1 and comps[0].costs_match
    assert metric(app, "Same minimum cost") == "Yes"


def test_comparison_standard_benchmark(app):
    app.session_state["cmp_repeats"] = 1
    app.run(timeout=TIMEOUT)
    click(app, "Run Comparison")
    comps = app.session_state["comparison"]
    assert len(comps) == 9
    assert all(c.costs_match for c in comps)


def test_network_not_regenerated_between_clicks(app):
    graph_before = app.session_state["sim"].base
    click(app, "Find Best Route")
    click(app, "Simulate Failure")
    click(app, "Restore Network")
    assert app.session_state["sim"].base is graph_before


def test_preset_changes_endpoints(app):
    app.selectbox(key="preset").select("Straight across").run(timeout=TIMEOUT)
    assert not app.exception
    assert (app.session_state["start_r"], app.session_state["start_c"]) == (50, 0)
    assert (app.session_state["dest_r"], app.session_state["dest_c"]) == (50, 99)
