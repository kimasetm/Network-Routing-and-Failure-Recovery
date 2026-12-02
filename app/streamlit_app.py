"""Streamlit dashboard for the AI-Powered Network Routing and Failure Recovery Simulator.

Run from the project root:
    streamlit run app/streamlit_app.py

The network is generated once per server process (``st.cache_resource``) and
shared read-only. Each browser session gets its own ``FailureSimulator`` in
``st.session_state``, so failures in one session never affect another and no
button click regenerates the network. All button actions run as ``on_click``
callbacks, so every tab shows the updated state on the same rerun.
"""

from __future__ import annotations

import random
import sys
import time
from pathlib import Path

import networkx as nx
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from routing_sim.comparison import (  # noqa: E402
    comparison_table,
    default_scenarios,
    run_benchmark,
    summarize,
)
from routing_sim.failure import FailureSimulator  # noqa: E402
from routing_sim.topology import generate_network, is_connected  # noqa: E402
from routing_sim.visualization import (  # noqa: E402
    COLORS,
    bounds_around,
    bounds_for_nodes,
    comparison_bar,
    latency_grid,
    network_detail,
    network_map,
)

ROWS = COLS = 100
DEFAULT_SEED = 42
PLOTLY_CONFIG = {"displaylogo": False, "scrollZoom": True}
PRESETS = {
    "Corner to corner": ((0, 0), (99, 99)),
    "Centre to corner": ((50, 50), (99, 99)),
    "Straight across": ((50, 0), (50, 99)),
    "Short hop": ((50, 50), (53, 54)),
    "Custom": None,
}

st.set_page_config(
    page_title="AI Network Routing Simulator",
    page_icon="🛰️",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
      .block-container {padding-top: 2.2rem; padding-bottom: 2rem;}
      div[data-testid="stMetricValue"] {font-size: 1.55rem;}
      .legend-chip {display:inline-block; padding:2px 10px; margin:2px 4px 2px 0;
                    border-radius:999px; font-size:0.8rem; color:white;}
      .muted {color:#64748b; font-size:0.9rem;}
    </style>
    """,
    unsafe_allow_html=True,
)


# --- cached network ---------------------------------------------------------------


@st.cache_resource(show_spinner="Generating the 10,000-router network...")
def load_network(seed: int) -> dict:
    """Generate the network once per seed and precompute map colours."""
    t0 = time.perf_counter()
    graph = generate_network(rows=ROWS, cols=COLS, seed=seed)
    generation_ms = (time.perf_counter() - t0) * 1000
    t0 = time.perf_counter()
    latency = latency_grid(graph)
    latency_ms = (time.perf_counter() - t0) * 1000
    return {
        "graph": graph,
        "latency": latency,
        "generation_ms": generation_ms,
        "latency_ms": latency_ms,
        "connected": is_connected(graph),
    }


# --- session state -------------------------------------------------------------------


def init_state(seed: int) -> None:
    ss = st.session_state
    if ss.get("seed") == seed and "sim" in ss:
        return
    net = load_network(seed)
    t0 = time.perf_counter()
    ss.sim = FailureSimulator(net["graph"])
    ss.seed = seed
    ss.version = 0              # bumped whenever routes or failures change
    ss.route = None             # RouteResult currently shown
    ss.recovery = None          # RecoveryResult of the last failure
    ss.events = []              # failure / restore log
    ss.comparison = None        # list[Comparison]
    ss.flash = None             # (level, message) shown once
    ss.perf = {"sim_setup_ms": (time.perf_counter() - t0) * 1000}
    ss.status_cache = None
    for key, value in {"start_r": 0, "start_c": 0, "dest_r": 99, "dest_c": 99,
                       "algorithm": "A*", "preset": "Corner to corner"}.items():
        ss.setdefault(key, value)


def endpoints() -> tuple[tuple[int, int], tuple[int, int]]:
    ss = st.session_state
    return (int(ss.start_r), int(ss.start_c)), (int(ss.dest_r), int(ss.dest_c))


def flash(level: str, message: str) -> None:
    st.session_state.flash = (level, message)


def bump() -> None:
    st.session_state.version += 1
    st.session_state.status_cache = None


def current_path() -> list:
    route = st.session_state.route
    return route.path if route is not None and route.found else []


def network_status() -> dict:
    """Connectivity summary of the current network, cached per state version."""
    ss = st.session_state
    if ss.status_cache and ss.status_cache["version"] == ss.version:
        return ss.status_cache
    sim = ss.sim
    components = nx.number_connected_components(sim.network) if sim.network else 0
    largest = max((len(c) for c in nx.connected_components(sim.network)), default=0)
    if not sim.has_failures():
        label, level = "Healthy", "success"
    elif components <= 1:
        label, level = "Degraded", "warning"
    else:
        label, level = "Partitioned", "error"
    ss.status_cache = {"version": ss.version, "label": label, "level": level,
                       "components": components, "largest": largest}
    return ss.status_cache


# --- callbacks (run before the page re-renders) --------------------------------------------


def on_preset() -> None:
    pair = PRESETS.get(st.session_state.preset)
    if pair:
        (st.session_state.start_r, st.session_state.start_c), \
            (st.session_state.dest_r, st.session_state.dest_c) = pair


def on_endpoint_edit() -> None:
    st.session_state.preset = "Custom"


def on_find_route() -> None:
    ss = st.session_state
    start, dest = endpoints()
    try:
        result = ss.sim.find_route(start, dest, ss.algorithm)
    except Exception as exc:  # never crash the dashboard
        flash("error", f"Routing failed: {exc}")
        return
    ss.route = result
    ss.recovery = None
    ss.perf["route_ms"] = result.execution_time_ms
    ss.perf["route_algorithm"] = result.algorithm
    bump()
    if result.found:
        flash("success", f"{result.algorithm} found a route from {start} to {dest} "
                         f"with cost {result.cost}.")
    else:
        flash("error", result.message)


def _selected_failure() -> tuple[list, list, str]:
    """Translate the failure controls into routers / connections to fail."""
    ss = st.session_state
    path = current_path()
    kind = ss.get("fail_type", "Router")
    use_route = len(path) > 1 and ss.get("fail_pick", "On current route") == "On current route"
    if kind == "Router":
        if use_route:
            node = path[ss.get(f"fail_router_idx_{ss.version}", len(path) // 2)]
        else:
            node = (int(ss.get("fail_r", 50)), int(ss.get("fail_c", 50)))
        return [node], [], f"Router {node}"
    if kind == "Connection":
        if use_route:
            i = ss.get(f"fail_link_idx_{ss.version}", (len(path) - 1) // 2)
            u, v = path[i], path[i + 1]
        else:
            u = (int(ss.get("fail_r", 50)), int(ss.get("fail_c", 50)))
            dr, dc = (0, 1) if ss.get("link_dir", "Right") == "Right" else (1, 0)
            v = (u[0] + dr, u[1] + dc)
        return [], [(u, v)], f"Connection {u}–{v}"
    # Random routers (multiple simultaneous failures).
    start, dest = endpoints()
    rng = random.Random(int(ss.get("rand_seed", 1)))
    candidates = [n for n in ss.sim.network.nodes if n not in (start, dest)]
    count = min(int(ss.get("rand_count", 100)), len(candidates))
    return rng.sample(candidates, count), [], f"{count} random routers"


def on_simulate_failure() -> None:
    ss = st.session_state
    start, dest = endpoints()
    try:
        routers, connections, label = _selected_failure()
        rec = ss.sim.simulate_failure(start, dest, routers=routers,
                                      connections=connections, algorithm=ss.algorithm)
    except ValueError as exc:
        flash("error", f"Could not simulate failure: {exc}")
        return
    except Exception as exc:
        flash("error", f"Unexpected error while simulating failure: {exc}")
        return

    ss.recovery = rec
    ss.route = rec.recovered
    if rec.recalculated:
        ss.perf["recalc_ms"] = rec.recalculation_time_ms
    ss.events.append({
        "Step": len(ss.events) + 1,
        "Action": "Failure",
        "Component": label,
        "Route affected": "Yes" if rec.route_affected else "No",
        "Original cost": rec.original.cost if rec.original.found else None,
        "New cost": rec.recovered.cost if rec.recovered.found else None,
        "Cost change": rec.summary()["Cost change"],
        "Recalculation ms": round(rec.recalculation_time_ms, 2),
        "Result": rec.message,
    })
    # Remember where the failure happened so the zoomed view can centre on it.
    ss.last_failure = list(rec.failed_routers) + [u for u, _ in rec.failed_connections]
    bump()
    # The outcome is shown in the Failure Recovery panel; only flash the no-op case.
    if not (rec.failed_routers or rec.failed_connections):
        flash("info", f"{label} had already failed; nothing changed.")


def _restore_route() -> None:
    """Recompute the route after a restore so the map shows the healthy path."""
    ss = st.session_state
    if ss.route is not None:
        start, dest = endpoints()
        ss.route = ss.sim.find_route(start, dest, ss.algorithm)
    ss.recovery = None


def on_restore_all() -> None:
    ss = st.session_state
    n_r, n_c = len(ss.sim.failed_routers), len(ss.sim.failed_connections)
    ss.sim.restore_all()
    _restore_route()
    ss.events.append({"Step": len(ss.events) + 1, "Action": "Restore",
                      "Component": f"All ({n_r} routers, {n_c} connections)",
                      "Result": "Network fully restored"})
    bump()
    flash("success", f"Network restored: {n_r} routers and {n_c} connections are back online.")


def on_restore_selected() -> None:
    ss = st.session_state
    routers = ss.get("restore_routers", [])
    links = ss.get("restore_links", [])
    for r in routers:
        ss.sim.restore_router(r)
    for u, v in links:
        ss.sim.restore_connection(u, v)
    if not (routers or links):
        flash("info", "Select routers or connections to restore first.")
        return
    _restore_route()
    ss.events.append({"Step": len(ss.events) + 1, "Action": "Restore",
                      "Component": f"{len(routers)} routers, {len(links)} connections",
                      "Result": "Selected components restored"})
    bump()
    flash("success", f"Restored {len(routers)} routers and {len(links)} connections.")


def on_run_comparison() -> None:
    ss = st.session_state
    graph = ss.sim.network if ss.get("cmp_damaged") else ss.sim.base
    if ss.get("cmp_scope") == "Current start → destination":
        start, dest = endpoints()
        scenarios = [("Current route", start, dest)]
    else:
        scenarios = default_scenarios(graph)
    t0 = time.perf_counter()
    try:
        ss.comparison = run_benchmark(graph, scenarios, repeats=int(ss.get("cmp_repeats", 5)))
    except Exception as exc:
        flash("error", f"Comparison failed: {exc}")
        return
    ss.perf["comparison_s"] = time.perf_counter() - t0
    flash("success", f"Compared A* and Dijkstra on {len(scenarios)} route(s) "
                     f"in {ss.perf['comparison_s']:.1f} s.")


# --- rendering helpers ------------------------------------------------------------------------


def show_flash() -> None:
    # Always create the same container, even with no message, so the tabs below
    # keep their position in the page. If elements above st.tabs appear and
    # disappear between reruns, Streamlit remounts the tabs and the selected tab
    # jumps back to the first one.
    box = st.container()
    msg = st.session_state.get("flash")
    if msg:
        level, text = msg
        {"success": box.success, "error": box.error, "info": box.info,
         "warning": box.warning}[level](text)
        st.session_state.flash = None


def legend() -> None:
    chips = [
        ("Start", COLORS["start"]), ("Destination", COLORS["destination"]),
        ("Best route", COLORS["route"]), ("Original route", COLORS["original"]),
        ("Recovered route", COLORS["recovered"]), ("Failed", COLORS["failed"]),
    ]
    st.markdown(" ".join(
        f'<span class="legend-chip" style="background:{c}">{name}</span>' for name, c in chips
    ), unsafe_allow_html=True)


def route_overlays() -> dict:
    """Which routes to draw, based on the latest action."""
    ss = st.session_state
    rec = ss.recovery
    if rec is not None and rec.route_affected:
        return {"original_route": rec.original.path or None,
                "recovered_route": rec.recovered.path or None}
    return {"route": current_path() or None}


def draw_map(key: str, title: str, highlight=None) -> None:
    ss = st.session_state
    net = load_network(ss.seed)
    start, dest = endpoints()
    t0 = time.perf_counter()
    fig = network_map(
        net["graph"], ss.sim.failed_routers, ss.sim.failed_connections, start, dest,
        latency=net["latency"], highlight=highlight, title=title, **route_overlays(),
    )
    ss.perf["map_ms"] = (time.perf_counter() - t0) * 1000
    ss.perf["map_traces"] = len(fig.data)
    st.plotly_chart(fig, key=key, config=PLOTLY_CONFIG)


def zoom_bounds(prefix: str, default_center: str) -> tuple:
    """Controls for the zoomed view; returns the window to draw."""
    ss = st.session_state
    start, dest = endpoints()
    path = current_path()
    rec = ss.recovery
    old_seg, new_seg = rec.rerouted_segment() if rec else ([], [])
    failure_spot = [n for n in ss.get("last_failure", []) if n in ss.sim.base]
    if not ss.sim.has_failures():
        failure_spot = []
    options = (["Latest failure"] if failure_spot else []) + \
              (["Rerouted section"] if old_seg else []) + \
              ["Start", "Destination", "Route midpoint"]
    index = options.index(default_center) if default_center in options else 0
    c1, c2 = st.columns([2, 1])
    focus = c1.selectbox("Zoom on", options, index=index, key=f"{prefix}_focus_{ss.version}")
    radius = c2.slider("Zoom radius (routers)", 4, 15, 6, key=f"{prefix}_radius",
                       help="Link weights are labelled when the window is small enough to read.")
    if focus == "Rerouted section":
        return bounds_for_nodes(old_seg + new_seg, ROWS, COLS, margin=2, max_span=2 * radius) \
            or bounds_around(start, radius, ROWS, COLS)
    if focus == "Latest failure" and failure_spot:
        return bounds_around(failure_spot[0], radius, ROWS, COLS)
    if focus == "Destination":
        return bounds_around(dest, radius, ROWS, COLS)
    if focus == "Route midpoint" and path:
        return bounds_around(path[len(path) // 2], radius, ROWS, COLS)
    return bounds_around(start, radius, ROWS, COLS)


def draw_detail(key: str, bounds) -> None:
    ss = st.session_state
    start, dest = endpoints()
    fig = network_detail(
        ss.sim.network, ss.sim.base, bounds, ss.sim.failed_routers, ss.sim.failed_connections,
        start, dest, title=f"Zoomed view: rows {bounds[0]}–{bounds[1]}, "
                           f"columns {bounds[2]}–{bounds[3]}",
        **route_overlays(),
    )
    st.plotly_chart(fig, key=key, config=PLOTLY_CONFIG)


def path_table(graph: nx.Graph, path: list) -> list[dict]:
    rows, total = [], 0
    for i, node in enumerate(path):
        w = graph[path[i - 1]][node]["weight"] if i else 0
        total += w
        rows.append({"Hop": i, "Router": str(node), "Link cost": w if i else None,
                     "Cumulative cost": total})
    return rows


def fmt_path(path: list, head: int = 6, tail: int = 4) -> str:
    if len(path) <= head + tail:
        return " → ".join(map(str, path))
    return " → ".join(map(str, path[:head])) + " → … → " + " → ".join(map(str, path[-tail:]))


# --- page ----------------------------------------------------------------------------------------

with st.sidebar:
    st.header("Route settings")
    with st.expander("Network", expanded=False):
        seed = st.number_input("Network seed", 0, 10_000, DEFAULT_SEED, step=1,
                               help="Same seed → same network. Changing it builds a new network "
                                    "(cached, so switching back is instant).")
init_state(int(seed))
ss = st.session_state
net = load_network(ss.seed)
sim: FailureSimulator = ss.sim

with st.sidebar:
    st.selectbox("Preset route", list(PRESETS), key="preset", on_change=on_preset)
    st.caption("Start router")
    c1, c2 = st.columns(2)
    c1.number_input("Row", 0, ROWS - 1, step=1, key="start_r", on_change=on_endpoint_edit)
    c2.number_input("Column", 0, COLS - 1, step=1, key="start_c", on_change=on_endpoint_edit)
    st.caption("Destination router")
    c1, c2 = st.columns(2)
    c1.number_input("Row ", 0, ROWS - 1, step=1, key="dest_r", on_change=on_endpoint_edit)
    c2.number_input("Column ", 0, COLS - 1, step=1, key="dest_c", on_change=on_endpoint_edit)
    st.segmented_control("Algorithm", ["A*", "Dijkstra"], key="algorithm", required=True)
    st.button("Find Best Route", type="primary", on_click=on_find_route,
              width="stretch", key="find_sidebar")
    st.divider()
    st.caption("Map legend")
    legend()
    st.caption("Map background: one cell per router; darker grey = higher average link "
               "latency. Drag on a map to zoom, double-click to reset.")

st.title("AI-Powered Network Routing & Failure Recovery")
status = network_status()
st.markdown(
    f'<span class="muted">{ROWS}×{COLS} grid · {net["graph"].number_of_nodes():,} routers · '
    f'{net["graph"].number_of_edges():,} links · seed {ss.seed} · status: '
    f'<b>{status["label"]}</b></span>',
    unsafe_allow_html=True,
)
show_flash()

tab_overview, tab_path, tab_fail, tab_cmp, tab_perf = st.tabs(
    ["Network Overview", "AI Pathfinding", "Failure Recovery", "Algorithm Comparison",
     "Performance"]
)

# A. Network overview ---------------------------------------------------------------------------
with tab_overview:
    base = sim.base
    n_failed_r, n_failed_c = len(sim.failed_routers), len(sim.failed_connections)
    cols = st.columns(6)
    cols[0].metric("Total nodes", f"{base.number_of_nodes():,}", border=True)
    cols[1].metric("Total connections", f"{base.number_of_edges():,}", border=True)
    cols[2].metric("Active nodes", f"{sim.network.number_of_nodes():,}", border=True)
    cols[3].metric("Failed nodes", n_failed_r, border=True)
    cols[4].metric("Failed connections", n_failed_c, border=True)
    cols[5].metric("Network status", status["label"], border=True,
                   help="Healthy: no failures. Degraded: failures but every active router can "
                        "still reach every other. Partitioned: failures split the network.")
    partition_box = st.container()  # fixed slot (see show_flash)
    if status["level"] == "error":
        partition_box.error(f"The network is split into {status['components']} parts; the "
                            f"largest contains {status['largest']:,} routers. Some routes are "
                            "impossible.")
    st.caption(f"Active connections: {sim.network.number_of_edges():,} of "
               f"{base.number_of_edges():,}. Each cell is one router; darker cells have "
               f"higher average link latency.")
    draw_map("map_overview", "Full network: all 10,000 routers")

# B. AI pathfinding --------------------------------------------------------------------------------
with tab_path:
    start, dest = endpoints()
    c1, c2 = st.columns([3, 1])
    c1.markdown(f"**Route:** {start} → {dest} using **{ss.algorithm}**  "
                f"<span class='muted'>(change in the sidebar)</span>", unsafe_allow_html=True)
    c2.button("Find Best Route", type="primary", on_click=on_find_route, width="stretch",
              key="find_tab")
    route = ss.route
    if route is None:
        st.info("Choose a start and destination in the sidebar, then click **Find Best Route**.")
    elif not route.found:
        st.error(route.message)
    else:
        m = st.columns(5)
        m[0].metric("Total path cost", route.cost, border=True)
        m[1].metric("Hops", len(route.path) - 1, border=True)
        m[2].metric("Nodes explored", f"{route.nodes_explored:,}", border=True)
        m[3].metric("Execution time", f"{route.execution_time_ms:.2f} ms", border=True)
        m[4].metric("Algorithm", route.algorithm, border=True)
        st.markdown(f"**Path:** {fmt_path(route.path)}")
        with st.expander(f"Full path ({len(route.path)} routers)"):
            st.dataframe(path_table(sim.network, route.path), hide_index=True, height=300)
    left, right = st.columns([1.15, 1])
    with left:
        draw_map("map_path", "Network map")
    with right:
        bounds = zoom_bounds("path", "Start")
        draw_detail("detail_path", bounds)

# C. Failure recovery ------------------------------------------------------------------------------
with tab_fail:
    path = current_path()
    st.markdown("Disable a router or connection, then the simulator recalculates the best "
                "available route around it. Failures are simulated in memory only.")
    ctrl, result_col = st.columns([1, 2.2])
    with ctrl:
        st.segmented_control("Failure type", ["Router", "Connection", "Random routers"],
                             key="fail_type", default="Router", required=True)
        kind = ss.get("fail_type") or "Router"
        if kind in ("Router", "Connection"):
            if len(path) > 1:
                # Only shown once a route exists, so it defaults to "On current route"
                # instead of remembering a forced "Custom" choice from before.
                pick = st.radio("Choose component", ["On current route", "Custom"],
                                key="fail_pick", horizontal=True)
            else:
                pick = "Custom"
                st.caption("Enter a router below, or find a route first to pick "
                           "components on it.")
            if pick == "On current route" and len(path) > 1:
                if kind == "Router":
                    st.selectbox("Router on route", list(range(len(path))),
                                 index=len(path) // 2, key=f"fail_router_idx_{ss.version}",
                                 format_func=lambda i: f"Hop {i}: {path[i]}"
                                 + (" (start)" if i == 0 else " (destination)"
                                    if i == len(path) - 1 else ""))
                else:
                    st.selectbox("Connection on route", list(range(len(path) - 1)),
                                 index=(len(path) - 1) // 2, key=f"fail_link_idx_{ss.version}",
                                 format_func=lambda i: f"Hop {i}→{i + 1}: {path[i]} – {path[i + 1]}")
            else:
                c1, c2 = st.columns(2)
                c1.number_input("Router row", 0, ROWS - 1, 50, key="fail_r")
                c2.number_input("Router column", 0, COLS - 1, 50, key="fail_c")
                if kind == "Connection":
                    st.radio("Link direction", ["Right", "Down"], key="link_dir", horizontal=True,
                             help="The connection from this router to its right or lower neighbour.")
        else:
            st.slider("Number of routers to fail", 10, 2000, 200, step=10, key="rand_count")
            st.number_input("Random seed", 0, 9999, 1, key="rand_seed")
            st.caption("Start and destination are never chosen. Failures add to existing ones.")
        st.button("Simulate Failure", type="primary", on_click=on_simulate_failure,
                  width="stretch")
        st.button("Restore Network", on_click=on_restore_all, width="stretch",
                  disabled=not sim.has_failures())
        if sim.has_failures():
            with st.expander("Restore individual components"):
                st.multiselect("Routers", sim.failed_routers, key="restore_routers",
                               format_func=str)
                st.multiselect("Connections", sim.failed_connections, key="restore_links",
                               format_func=lambda e: f"{e[0]} – {e[1]}")
                st.button("Restore selected", on_click=on_restore_selected, width="stretch")

    with result_col:
        rec = ss.recovery
        if rec is None:
            st.info("No failure simulated yet. Pick a component and click **Simulate Failure**."
                    if not sim.has_failures() else
                    f"{len(sim.failed_routers)} routers and {len(sim.failed_connections)} "
                    "connections are currently down.")
        else:
            o, r = rec.original, rec.recovered
            m = st.columns(4)
            m[0].metric("Original cost", o.cost if o.found else "—", border=True)
            if r.found:
                change = rec.cost_change
                m[1].metric("Recovered cost", r.cost, border=True,
                            delta=f"{change:+g} ({rec.cost_change_percent:+.1f}%)" if change else "no change",
                            delta_color="inverse")
            else:
                m[1].metric("Recovered cost", "No route", border=True)
            m[2].metric("Hops (original → new)",
                        f"{len(o.path) - 1 if o.found else '—'} → {len(r.path) - 1 if r.found else '—'}",
                        border=True)
            m[3].metric("Recalculation time",
                        f"{rec.recalculation_time_ms:.2f} ms" if rec.recalculated else "not needed",
                        border=True)
            if not r.found:
                st.error(r.message)
            elif rec.route_affected:
                st.success(rec.message)
            else:
                st.info(rec.message)
            if o.found:
                st.markdown(f"**Original route:** {fmt_path(o.path)}")
            if r.found and rec.route_affected:
                st.markdown(f"**Recovered route:** {fmt_path(r.path)}")
                old_seg, new_seg = rec.rerouted_segment()
                if old_seg:
                    st.markdown(f"**Rerouted section:** {len(old_seg) - 1} hops replaced by "
                                f"{len(new_seg) - 1} hops between {old_seg[0]} and {old_seg[-1]}.")

    left, right = st.columns([1.15, 1])
    with left:
        draw_map("map_fail", "Failures and recovered route")
    with right:
        bounds = zoom_bounds("fail", "Latest failure")
        draw_detail("detail_fail", bounds)
    if ss.events:
        st.subheader("Failure log")
        st.dataframe(ss.events, hide_index=True)

# D. Algorithm comparison ---------------------------------------------------------------------------
with tab_cmp:
    st.markdown("Run A* and Dijkstra on identical routes and link weights. Each algorithm runs "
                "once to warm up, then the selected number of timed runs; the median time is shown.")
    c1, c2, c3, c4 = st.columns([1.6, 1, 1.2, 1])
    c1.radio("Routes", ["Standard benchmark (9 routes)", "Current start → destination"],
             key="cmp_scope")
    c2.slider("Timed runs", 1, 15, 5, key="cmp_repeats")
    c3.checkbox("Include current failures", key="cmp_damaged", disabled=not sim.has_failures(),
                help="Benchmark on the damaged network instead of the healthy one.")
    c4.button("Run Comparison", type="primary", on_click=on_run_comparison, width="stretch")

    comps = ss.comparison
    if not comps:
        st.info("Click **Run Comparison** to benchmark both algorithms (about 2-5 seconds).")
    else:
        rows = comparison_table(comps)
        summary = summarize(comps)
        m = st.columns(4)
        m[0].metric("Same minimum cost", "Yes" if summary.get("all_costs_match") else "No",
                    border=True)
        m[1].metric("A* faster", f"{summary.get('astar_faster', 0)} of {summary['with_path']}",
                    border=True)
        m[2].metric("Dijkstra faster",
                    f"{summary.get('dijkstra_faster', 0)} of {summary['with_path']}", border=True)
        ratio = summary.get("median_explored_ratio")
        m[3].metric("A* explores (median)", f"{ratio:.0%} of Dijkstra" if ratio else "—",
                    border=True)
        st.dataframe(rows, hide_index=True)
        found_rows = [r for r in rows if r["A* cost"] is not None]
        if found_rows:
            g1, g2 = st.columns(2)
            g1.plotly_chart(comparison_bar(found_rows, "A* median ms", "Dijkstra median ms",
                                           "Execution time (median)", "milliseconds"),
                            key="cmp_time", config=PLOTLY_CONFIG)
            g2.plotly_chart(comparison_bar(found_rows, "A* explored", "Dijkstra explored",
                                           "Nodes explored", "nodes"),
                            key="cmp_explored", config=PLOTLY_CONFIG)
            st.plotly_chart(comparison_bar(found_rows, "A* cost", "Dijkstra cost",
                                           "Path cost (identical when both are optimal)", "cost",
                                           height=320),
                            key="cmp_cost", config=PLOTLY_CONFIG)
        with st.expander("What do these results mean?", expanded=True):
            st.markdown(
                "- **Path cost** is identical: both algorithms are exact, and A*'s heuristic "
                "never overestimates.\n"
                "- **Nodes explored:** Dijkstra spreads out evenly in all directions; A* leans "
                "toward the destination, so it usually examines far fewer routers.\n"
                "- **Execution time:** A* does a little extra work per router (computing the "
                "heuristic). When it skips many routers it is faster. On long corner-to-corner "
                "routes its estimate (1 per step, while links average about 3) prunes almost "
                "nothing, so **Dijkstra can be faster there**. A* is not automatically faster.\n"
                "- Times vary slightly between runs with computer load; compare within a row."
            )

# E. Performance ----------------------------------------------------------------------------------------
with tab_perf:
    graph = net["graph"]
    loaded = graph.number_of_nodes() >= 10_000 and net["connected"]
    if loaded:
        st.success(f"Full network loaded successfully: {graph.number_of_nodes():,} routers and "
                   f"{graph.number_of_edges():,} connections, fully connected.")
    else:
        st.error("The network did not load as expected (fewer than 10,000 routers or "
                 "not connected).")
    perf = ss.perf
    m = st.columns(4)
    m[0].metric("Network generation", f"{net['generation_ms']:.0f} ms", border=True,
                help="Measured once when the network was first built; reused afterwards.")
    m[1].metric("Last route search",
                f"{perf['route_ms']:.2f} ms" if "route_ms" in perf else "—", border=True,
                help=perf.get("route_algorithm"))
    m[2].metric("Last recovery recalculation",
                f"{perf['recalc_ms']:.2f} ms" if "recalc_ms" in perf else "—", border=True)
    m[3].metric("Last comparison run",
                f"{perf['comparison_s']:.1f} s" if "comparison_s" in perf else "—", border=True)
    st.subheader("Details")
    st.dataframe([
        {"Measurement": "Network generation (10,000 routers, cached)",
         "Value": f"{net['generation_ms']:.1f} ms"},
        {"Measurement": "Map colour precomputation (cached)", "Value": f"{net['latency_ms']:.1f} ms"},
        {"Measurement": "Session simulator setup (network copy)",
         "Value": f"{perf.get('sim_setup_ms', 0):.1f} ms"},
        {"Measurement": "Network map figure build", "Value": f"{perf.get('map_ms', 0):.1f} ms"},
        {"Measurement": "Plotly traces on the network map",
         "Value": f"{perf.get('map_traces', 0)} (constant, regardless of failures)"},
        {"Measurement": "Last route search",
         "Value": f"{perf['route_ms']:.2f} ms ({perf.get('route_algorithm')})"
         if "route_ms" in perf else "not run yet"},
        {"Measurement": "Last recovery recalculation",
         "Value": f"{perf['recalc_ms']:.2f} ms" if "recalc_ms" in perf else "not run yet"},
    ], hide_index=True)
    st.markdown(
        "**How the dashboard stays responsive**\n"
        "- The network is generated **once** per server and cached; buttons never rebuild it.\n"
        "- The full map is a **single heatmap** (one cell per router) plus a fixed handful of "
        "overlay traces, instead of 10,000 markers and 19,800 line shapes.\n"
        "- The zoomed view only draws the few hundred routers inside its window.\n"
        "- Each browser session has its own failure simulator, so demos in different tabs "
        "do not interfere."
    )
