"""Plotly figures for the network dashboard.

Drawing 10,000 routers and 19,800 links as individual Plotly shapes or traces
would freeze the browser. Instead:

* **Network map** — the whole grid is a single ``Heatmap`` trace (one cell per
  router, coloured by average link latency). Routes, failures and endpoints are
  drawn on top as a *fixed* number of ``Scatter`` traces; each trace holds many
  line segments separated by ``None``. The map therefore has at most 7 traces
  no matter how many components have failed.
* **Detail view** — a zoomed window (a few hundred routers) where real links
  are drawn, grouped into one trace per weight value, with weight labels.

The functions take plain data (graphs, node lists, failure sets) and return
``plotly.graph_objects.Figure`` objects. They have no Streamlit dependency.
"""

from __future__ import annotations

from typing import Iterable, Sequence

import networkx as nx
import plotly.graph_objects as go

Node = tuple[int, int]
Bounds = tuple[int, int, int, int]  # row_min, row_max, col_min, col_max (inclusive)

COLORS = {
    "route": "#2563eb",        # blue: selected / current best route
    "original": "#94a3b8",     # slate: original route after a failure
    "recovered": "#10b981",    # emerald: recovered alternative route
    "failed": "#dc2626",       # red: failed routers and connections
    "start": "#f59e0b",        # amber
    "destination": "#7c3aed",  # violet
    "astar": "#2563eb",
    "dijkstra": "#f97316",
    "node": "#64748b",
}
LATENCY_SCALE = [[0.0, "#f1f5f9"], [1.0, "#94a3b8"]]  # light slate, keeps overlays readable
LINK_COLORS = {1: "#cbd5e1", 2: "#a5b4c8", 3: "#7f93ad", 4: "#5b7193", 5: "#334e77"}


# --- data helpers ------------------------------------------------------------


def grid_shape(graph: nx.Graph) -> tuple[int, int]:
    """Return ``(rows, cols)`` from graph metadata or the node coordinates."""
    rows, cols = graph.graph.get("rows"), graph.graph.get("cols")
    if rows is None or cols is None:
        rows = max(r for r, _ in graph.nodes) + 1
        cols = max(c for _, c in graph.nodes) + 1
    return rows, cols


def latency_grid(graph: nx.Graph, weight: str = "weight") -> list[list[float | None]]:
    """Average weight of each router's links, as a ``rows x cols`` matrix.

    Routers missing from ``graph`` get ``None`` (drawn as a gap).
    """
    rows, cols = grid_shape(graph)
    grid: list[list[float | None]] = [[None] * cols for _ in range(rows)]
    for node in graph.nodes:
        links = graph[node]
        if links:
            r, c = node
            grid[r][c] = round(sum(a.get(weight, 1) for a in links.values()) / len(links), 2)
    return grid


def _path_xy(path: Sequence[Node]) -> tuple[list, list]:
    """Column (x) and row (y) coordinates of a path."""
    return [c for _, c in path], [r for r, _ in path]


def _segments_xy(pairs: Iterable[tuple[Node, Node]]) -> tuple[list, list]:
    """Coordinates of many separate line segments, joined with ``None`` breaks."""
    xs: list = []
    ys: list = []
    for (r1, c1), (r2, c2) in pairs:
        xs += [c1, c2, None]
        ys += [r1, r2, None]
    return xs, ys


def _in_bounds(node: Node, bounds: Bounds) -> bool:
    r0, r1, c0, c1 = bounds
    return r0 <= node[0] <= r1 and c0 <= node[1] <= c1


def _clip_path(path: Sequence[Node], bounds: Bounds) -> tuple[list, list]:
    """Path coordinates inside ``bounds``; leaving the window breaks the line."""
    xs: list = []
    ys: list = []
    for i, node in enumerate(path):
        inside = _in_bounds(node, bounds)
        # Keep one point either side of the window so lines reach the edge.
        near = inside or any(
            0 <= j < len(path) and _in_bounds(path[j], bounds) for j in (i - 1, i + 1)
        )
        if near:
            xs.append(node[1])
            ys.append(node[0])
        elif xs and xs[-1] is not None:
            xs.append(None)
            ys.append(None)
    return xs, ys


def clamp_bounds(bounds: Bounds, rows: int, cols: int) -> Bounds:
    r0, r1, c0, c1 = bounds
    return max(r0, 0), min(r1, rows - 1), max(c0, 0), min(c1, cols - 1)


def bounds_around(center: Node, radius: int, rows: int, cols: int) -> Bounds:
    """Square window of ``radius`` routers around ``center``, kept inside the grid."""
    r, c = center
    size = 2 * radius
    r0 = min(max(r - radius, 0), max(rows - 1 - size, 0))
    c0 = min(max(c - radius, 0), max(cols - 1 - size, 0))
    return clamp_bounds((r0, r0 + size, c0, c0 + size), rows, cols)


def bounds_for_nodes(nodes: Iterable[Node], rows: int, cols: int,
                     margin: int = 2, max_span: int = 30) -> Bounds | None:
    """Window covering ``nodes`` plus a margin, at most ``max_span`` routers wide.

    If the nodes span more than ``max_span``, the window is centred on their
    midpoint. Returns None if ``nodes`` is empty.
    """
    nodes = list(nodes)
    if not nodes:
        return None
    r0, r1 = min(n[0] for n in nodes) - margin, max(n[0] for n in nodes) + margin
    c0, c1 = min(n[1] for n in nodes) - margin, max(n[1] for n in nodes) + margin
    if r1 - r0 > max_span:
        mid = (r0 + r1) // 2
        r0, r1 = mid - max_span // 2, mid + max_span // 2
    if c1 - c0 > max_span:
        mid = (c0 + c1) // 2
        c0, c1 = mid - max_span // 2, mid + max_span // 2
    return clamp_bounds((r0, r1, c0, c1), rows, cols)


# --- shared trace builders ------------------------------------------------------


def _route_trace(path, name, color, dash="solid", width=3.5, bounds=None) -> go.Scatter:
    xs, ys = _clip_path(path, bounds) if bounds else _path_xy(path)
    return go.Scatter(
        x=xs, y=ys, mode="lines", name=name,
        line=dict(color=color, width=width, dash=dash),
        hoverinfo="skip",
    )


def _failed_router_trace(routers, size=9) -> go.Scatter:
    return go.Scatter(
        x=[c for _, c in routers], y=[r for r, _ in routers],
        mode="markers", name=f"Failed routers ({len(routers)})",
        marker=dict(symbol="x", size=size, color=COLORS["failed"],
                    line=dict(width=1.5, color="#7f1d1d")),
        text=[f"FAILED router {n}" for n in routers], hoverinfo="text",
    )


def _failed_link_trace(connections, width=4, label="Failed connections") -> go.Scatter:
    xs, ys = _segments_xy(connections)
    return go.Scatter(
        x=xs, y=ys, mode="lines", name=f"{label} ({len(connections)})",
        line=dict(color=COLORS["failed"], width=width, dash="dot"),
        hoverinfo="skip",
    )


def _endpoint_traces(start, destination, size=16) -> list[go.Scatter]:
    traces = []
    for node, label, symbol, color in (
        (start, "Start", "circle", COLORS["start"]),
        (destination, "Destination", "star", COLORS["destination"]),
    ):
        if node is None:
            continue
        traces.append(go.Scatter(
            x=[node[1]], y=[node[0]], mode="markers", name=f"{label} {node}",
            marker=dict(symbol=symbol, size=size if symbol == "circle" else size + 6,
                        color=color, line=dict(width=2, color="white")),
            text=[f"{label} router {node}"], hoverinfo="text",
        ))
    return traces


def _grid_layout(fig: go.Figure, title: str, height: int, x_range=None, y_range=None) -> None:
    # Title pinned to the top of the figure; the legend sits in its own band
    # underneath, so a legend that wraps onto several lines in a narrow column
    # never overlaps the title.
    fig.update_layout(
        title=dict(text=title, x=0, xanchor="left", y=0.99, yanchor="top", yref="container",
                   font=dict(size=16)),
        height=height,
        margin=dict(l=10, r=10, t=115, b=10),
        legend=dict(orientation="h", yanchor="bottom", y=1.01, xanchor="left", x=0,
                    font=dict(size=11)),
        plot_bgcolor="#ffffff",
        hovermode="closest",
        dragmode="zoom",
    )
    fig.update_xaxes(title_text="Column", range=x_range, showgrid=False, zeroline=False,
                     constrain="domain")
    fig.update_yaxes(title_text="Row", range=y_range, autorange="reversed" if y_range is None else None,
                     showgrid=False, zeroline=False, scaleanchor="x", scaleratio=1,
                     constrain="domain")


# --- figures ----------------------------------------------------------------------


def network_map(
    base: nx.Graph,
    failed_routers: Sequence[Node] = (),
    failed_connections: Sequence[tuple[Node, Node]] = (),
    start: Node | None = None,
    destination: Node | None = None,
    route: Sequence[Node] | None = None,
    original_route: Sequence[Node] | None = None,
    recovered_route: Sequence[Node] | None = None,
    latency: list[list[float | None]] | None = None,
    highlight: Bounds | None = None,
    title: str = "Network map",
    height: int = 640,
) -> go.Figure:
    """Whole-network map: every router as a heatmap cell, with overlays.

    Args:
        base: The healthy network (used for grid size and latency colours).
        failed_routers: Routers currently down.
        failed_connections: Connections currently down (individually).
        start, destination: Route endpoints to mark.
        route: Current best route (drawn in blue).
        original_route: Route before a failure (drawn dashed grey).
        recovered_route: Alternative route after a failure (drawn in green).
        latency: Precomputed :func:`latency_grid` of ``base`` (computed if None).
        highlight: Optional window to outline (e.g. the detail view's area).
    """
    rows, cols = grid_shape(base)
    if latency is None:
        latency = latency_grid(base)

    fig = go.Figure()
    fig.add_trace(go.Heatmap(
        z=latency, x=list(range(cols)), y=list(range(rows)),
        colorscale=LATENCY_SCALE, zmin=1, zmax=5, xgap=0, ygap=0,
        # The square map leaves a wide gap before a colour bar, so the scale is
        # explained in the dashboard text instead (darker = higher latency).
        showscale=False,
        hovertemplate="Router (%{y}, %{x})<br>Avg link latency: %{z}<extra></extra>",
        name="Routers",
    ))
    if failed_connections:
        fig.add_trace(_failed_link_trace(failed_connections, width=3))
    if original_route:
        fig.add_trace(_route_trace(original_route, "Original route", COLORS["original"],
                                   dash="dash", width=3))
    if route and not recovered_route:
        fig.add_trace(_route_trace(route, "Best route", COLORS["route"]))
    if recovered_route:
        fig.add_trace(_route_trace(recovered_route, "Recovered route", COLORS["recovered"]))
    if failed_routers:
        fig.add_trace(_failed_router_trace(failed_routers, size=8 if len(failed_routers) < 200 else 5))
    for trace in _endpoint_traces(start, destination):
        fig.add_trace(trace)

    _grid_layout(fig, title, height)
    if highlight:
        r0, r1, c0, c1 = highlight
        fig.add_shape(type="rect", x0=c0 - 0.5, x1=c1 + 0.5, y0=r0 - 0.5, y1=r1 + 0.5,
                      line=dict(color="#0f172a", width=1.5, dash="dot"))
    return fig


def network_detail(
    network: nx.Graph,
    base: nx.Graph,
    bounds: Bounds,
    failed_routers: Sequence[Node] = (),
    failed_connections: Sequence[tuple[Node, Node]] = (),
    start: Node | None = None,
    destination: Node | None = None,
    route: Sequence[Node] | None = None,
    original_route: Sequence[Node] | None = None,
    recovered_route: Sequence[Node] | None = None,
    show_weights: bool | None = None,
    title: str = "Zoomed network view",
    height: int = 640,
    weight: str = "weight",
) -> go.Figure:
    """Zoomed view of the routers and real links inside ``bounds``.

    Args:
        network: The current (possibly damaged) network.
        base: The healthy network, used to draw failed links in their place.
        bounds: ``(row_min, row_max, col_min, col_max)`` window, inclusive.
        show_weights: Label links with their weight (default: if the window
            holds at most 400 routers).
    """
    rows, cols = grid_shape(base)
    bounds = clamp_bounds(bounds, rows, cols)
    r0, r1, c0, c1 = bounds
    window = [(r, c) for r in range(r0, r1 + 1) for c in range(c0, c1 + 1)]
    if show_weights is None:
        show_weights = len(window) <= 200  # labels get unreadable beyond ~14x14

    fig = go.Figure()

    # Active links, one trace per weight value (at most 5 traces).
    by_weight: dict[int, list] = {}
    labels_x, labels_y, labels = [], [], []
    for u, v, w in base.subgraph(window).edges(data=weight):
        if network.has_edge(u, v):
            by_weight.setdefault(w, []).append((u, v))
            if show_weights:
                labels_x.append((u[1] + v[1]) / 2)
                labels_y.append((u[0] + v[0]) / 2)
                labels.append(str(w))
    for i, w in enumerate(sorted(by_weight)):
        xs, ys = _segments_xy(by_weight[w])
        fig.add_trace(go.Scatter(
            x=xs, y=ys, mode="lines", name=f"Link weight {w}",
            line=dict(color=LINK_COLORS.get(w, "#64748b"), width=1 + w * 0.6),
            hoverinfo="skip", legendgroup="links",
            # One legend entry for all link traces keeps the legend compact.
            showlegend=i == 0,
        ))
    if by_weight:
        fig.data[0].name = "Links (darker/thicker = higher weight)"

    failed_routers = list(failed_routers)
    failed_set = set(failed_routers)
    in_window_failed_links = [
        (u, v) for u, v in failed_connections if _in_bounds(u, bounds) or _in_bounds(v, bounds)
    ]
    # Links of failed routers are down too; draw them faintly as failed.
    for node in failed_routers:
        if _in_bounds(node, bounds):
            for nbr in base[node]:
                if _in_bounds(nbr, bounds):
                    in_window_failed_links.append((node, nbr))
    if in_window_failed_links:
        # Includes links of failed routers, so call them "links down" rather than
        # "failed connections" (which counts only individually failed links).
        fig.add_trace(_failed_link_trace(in_window_failed_links, width=2.5, label="Links down"))

    if original_route:
        fig.add_trace(_route_trace(original_route, "Original route", COLORS["original"],
                                   dash="dash", width=5, bounds=bounds))
    if route and not recovered_route:
        fig.add_trace(_route_trace(route, "Best route", COLORS["route"], width=6, bounds=bounds))
    if recovered_route:
        fig.add_trace(_route_trace(recovered_route, "Recovered route", COLORS["recovered"],
                                   width=6, bounds=bounds))

    if show_weights and labels:
        fig.add_trace(go.Scatter(
            x=labels_x, y=labels_y, mode="text", text=labels, name="Weights",
            textfont=dict(size=9, color="#0f172a"), hoverinfo="skip", showlegend=False,
        ))

    active = [n for n in window if n not in failed_set]
    fig.add_trace(go.Scatter(
        x=[c for _, c in active], y=[r for r, _ in active], mode="markers", name="Routers",
        marker=dict(size=7 if len(window) <= 400 else 4, color="#ffffff",
                    line=dict(width=1.2, color=COLORS["node"])),
        text=[f"Router {n}<br>Links: {network.degree(n) if n in network else 0}" for n in active],
        hoverinfo="text",
    ))
    window_failed = [n for n in failed_routers if _in_bounds(n, bounds)]
    if window_failed:
        fig.add_trace(_failed_router_trace(window_failed, size=12))
    for trace in _endpoint_traces(
        start if start and _in_bounds(start, bounds) else None,
        destination if destination and _in_bounds(destination, bounds) else None,
    ):
        fig.add_trace(trace)

    _grid_layout(fig, title, height, x_range=[c0 - 0.6, c1 + 0.6], y_range=[r1 + 0.6, r0 - 0.6])
    return fig


def comparison_bar(rows: list[dict], astar_key: str, dijkstra_key: str,
                   title: str, y_title: str, height: int = 380) -> go.Figure:
    """Grouped bar chart comparing an A* and a Dijkstra metric per scenario."""
    scenarios = [r["Scenario"] for r in rows]
    fig = go.Figure([
        go.Bar(name="A*", x=scenarios, y=[r[astar_key] for r in rows],
               marker_color=COLORS["astar"]),
        go.Bar(name="Dijkstra", x=scenarios, y=[r[dijkstra_key] for r in rows],
               marker_color=COLORS["dijkstra"]),
    ])
    fig.update_layout(
        title=dict(text=title, x=0, xanchor="left", font=dict(size=15)),
        barmode="group", height=height, yaxis_title=y_title,
        margin=dict(l=10, r=10, t=50, b=10),
        legend=dict(orientation="h", yanchor="bottom", y=1.0, xanchor="right", x=1),
    )
    fig.update_xaxes(tickangle=-25)
    return fig
