"""Simulated network failures and automatic route recovery.

All failures are simulated in memory; nothing here touches real network devices.

:class:`FailureSimulator` wraps a base network (which it never modifies) and a
working copy from which failed routers (nodes) and connections (edges) are
removed. Because failed components are physically absent from the graph the
routing algorithms search, neither A* nor Dijkstra can ever place them on a
path. Restoring a component puts it back with its original weight.

Multiple failures accumulate until they are restored, either one at a time or
all at once with :meth:`FailureSimulator.restore_all`.

This module has no user-interface dependencies.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Hashable

import networkx as nx

from routing_sim.astar import (
    RouteResult,
    astar_search,
    heuristic_scale,
    make_heuristic,
    prepare_endpoints,
)
from routing_sim.dijkstra import dijkstra_search

Connection = tuple[Hashable, Hashable]
ALGORITHMS = ("A*", "Dijkstra")
NO_ROUTE = "No available route"


@dataclass
class RecoveryResult:
    """Outcome of a failure followed by automatic route recovery.

    Attributes:
        original: Best route before the new failures were applied.
        recovered: Best route after the failures (the original route again if
            the failures did not touch it).
        failed_routers: Routers disabled by this simulation step.
        failed_connections: Connections disabled by this simulation step.
        route_affected: True if a newly failed component was on the original route.
        recalculated: True if a new search was run after the failures.
        recalculation_time_ms: Search time of the recalculation (0 if none was needed).
        message: Human-readable summary.
    """

    original: RouteResult
    recovered: RouteResult
    failed_routers: list = field(default_factory=list)
    failed_connections: list = field(default_factory=list)
    route_affected: bool = False
    recalculated: bool = False
    recalculation_time_ms: float = 0.0
    message: str = ""

    @property
    def recovered_successfully(self) -> bool:
        return self.recovered.found

    @property
    def cost_change(self) -> float:
        """Recovered cost minus original cost (``inf`` if no route remains)."""
        if not self.original.found:
            return math.nan
        if not self.recovered.found:
            return math.inf
        return self.recovered.cost - self.original.cost

    @property
    def cost_change_percent(self) -> float:
        if not (self.original.found and self.recovered.found) or self.original.cost == 0:
            return math.nan
        return 100 * self.cost_change / self.original.cost

    def rerouted_segment(self) -> tuple[list, list]:
        """Return the part of the original and recovered paths that differs.

        Both segments start at the last router the paths share before they
        diverge and end at the first router where they rejoin. Returns two
        empty lists if the route did not change or no route was recovered.
        """
        old, new = self.original.path, self.recovered.path
        if not (old and new) or old == new:
            return [], []
        i = 0  # length of the common prefix
        while i < min(len(old), len(new)) and old[i] == new[i]:
            i += 1
        j = 0  # length of the common suffix (not overlapping the prefix)
        while (j < min(len(old), len(new)) - i and old[-1 - j] == new[-1 - j]):
            j += 1
        lo = max(i - 1, 0)
        return old[lo:len(old) - j + 1], new[lo:len(new) - j + 1]

    def summary(self) -> dict:
        """Flat dict of the key numbers, e.g. for a dashboard table."""
        return {
            "Algorithm": self.recovered.algorithm,
            "Start": str(self.original.start),
            "Destination": str(self.original.destination),
            "Failed routers": ", ".join(map(str, self.failed_routers)) or "-",
            "Failed connections": ", ".join(f"{u}-{v}" for u, v in self.failed_connections) or "-",
            "Route affected": self.route_affected,
            "Original cost": self.original.cost if self.original.found else None,
            "Original hops": len(self.original.path) - 1 if self.original.found else None,
            "Recovered": self.recovered.found,
            "Alternative cost": self.recovered.cost if self.recovered.found else None,
            "Alternative hops": len(self.recovered.path) - 1 if self.recovered.found else None,
            "Cost change": None if math.isnan(self.cost_change) or math.isinf(self.cost_change)
            else self.cost_change,
            "Recalculation ms": round(self.recalculation_time_ms, 3),
            "Message": self.message,
        }


def connection_key(u, v) -> Connection:
    """Canonical, order-independent key for an undirected connection."""
    try:
        return (u, v) if u <= v else (v, u)
    except TypeError:  # nodes that cannot be ordered
        return (u, v) if repr(u) <= repr(v) else (v, u)


def _normalize(node):
    return tuple(node) if isinstance(node, list) else node


class FailureSimulator:
    """Simulate router and connection failures on a copy of a network.

    Args:
        graph: The healthy network. It is never modified.
    """

    def __init__(self, graph: nx.Graph):
        self.base = graph
        self.network = graph.copy()
        self._failed_routers: set = set()
        self._failed_connections: set[Connection] = set()
        # Computed once on the healthy network. Failures only remove links, which
        # can never lower the minimum cost per unit distance, so this scale keeps
        # the A* heuristic admissible on any damaged version of the network.
        self._heuristic_scale = heuristic_scale(graph)

    # --- routing ---------------------------------------------------------------

    def find_route(self, start, destination, algorithm: str = "A*") -> RouteResult:
        """Find the best route on the network as it is now (failures excluded).

        Args:
            algorithm: ``"A*"`` or ``"Dijkstra"``.

        Returns:
            A :class:`RouteResult`. If the start or destination router has
            failed, or the failures leave no path, ``found`` is False and the
            message begins with "No available route".

        Raises:
            ValueError: If ``algorithm`` is not supported.
        """
        if algorithm not in ALGORITHMS:
            raise ValueError(f"Unknown algorithm {algorithm!r}; choose from {ALGORITHMS}")
        start, destination = _normalize(start), _normalize(destination)

        # Distinguish "failed" from "does not exist" for start/destination.
        try:
            start, destination = prepare_endpoints(self.base, start, destination)
        except ValueError as exc:
            return RouteResult(start, destination, message=f"Invalid request: {exc}",
                               algorithm=algorithm)
        down = [f"{label} router {node} has failed"
                for label, node in (("Start", start), ("Destination", destination))
                if node in self._failed_routers]
        if down:
            return RouteResult(start, destination, algorithm=algorithm,
                               message=f"{NO_ROUTE}: " + " and ".join(down))

        if algorithm == "A*":
            h = make_heuristic(self.network, destination, scale=self._heuristic_scale)
            result = astar_search(self.network, start, destination, heuristic=h)
        else:
            result = dijkstra_search(self.network, start, destination)

        if not result.found:
            result.message = (f"{NO_ROUTE}: the failures have disconnected "
                              f"{destination} from {start}")
        elif not self.path_is_valid(result.path):  # defensive; should be impossible
            raise RuntimeError("Routing returned a path through a failed component")
        return result

    def simulate_failure(
        self,
        start,
        destination,
        routers=(),
        connections=(),
        algorithm: str = "A*",
    ) -> RecoveryResult:
        """Fail components and automatically recover the route between two routers.

        1. Compute the best route on the network as it is now.
        2. Apply the new router and connection failures (they accumulate with
           any earlier failures until restored).
        3. If a failed component lies on that route, recalculate a new route that
           avoids every failed component. Otherwise keep the original route.

        Args:
            start: Starting router.
            destination: Destination router.
            routers: Routers to fail, e.g. ``[(10, 12)]``.
            connections: Connections to fail, e.g. ``[((5, 5), (5, 6))]``.
            algorithm: ``"A*"`` or ``"Dijkstra"``.

        Raises:
            ValueError: If a router or connection to fail does not exist, or the
                algorithm is unknown. No failures are applied in that case.
        """
        routers = [_normalize(r) for r in routers]
        connections = [(_normalize(u), _normalize(v)) for u, v in connections]
        for r in routers:  # validate everything before changing any state
            self._check_router(r)
        for u, v in connections:
            self._check_connection(u, v)

        original = self.find_route(start, destination, algorithm)

        newly_failed_routers = [r for r in dict.fromkeys(routers) if self.fail_router(r)]
        newly_failed_connections = [
            connection_key(u, v) for u, v in dict.fromkeys(connections) if self.fail_connection(u, v)
        ]

        if not original.found:
            recovered = self.find_route(start, destination, algorithm)
            return RecoveryResult(
                original, recovered, newly_failed_routers, newly_failed_connections,
                recalculated=True, recalculation_time_ms=recovered.execution_time_ms,
                message=f"No original route to recover. {original.message}",
            )

        affected = not self.path_is_valid(original.path)
        if not affected:
            return RecoveryResult(
                original, original, newly_failed_routers, newly_failed_connections,
                message="The failures do not affect the current route; no recalculation needed",
            )

        recovered = self.find_route(start, destination, algorithm)
        if recovered.found:
            change = recovered.cost - original.cost
            message = (f"Route recovered: alternative path found "
                       f"(cost {original.cost} -> {recovered.cost}, {change:+g})")
        else:
            message = recovered.message
        return RecoveryResult(
            original, recovered, newly_failed_routers, newly_failed_connections,
            route_affected=True, recalculated=True,
            recalculation_time_ms=recovered.execution_time_ms, message=message,
        )

    # --- state ---------------------------------------------------------------

    @property
    def failed_routers(self) -> list:
        """Currently failed routers, sorted."""
        return sorted(self._failed_routers, key=repr)

    @property
    def failed_connections(self) -> list[Connection]:
        """Connections failed individually (not via a failed router), sorted."""
        return sorted(self._failed_connections, key=repr)

    def is_router_active(self, node) -> bool:
        return _normalize(node) in self.network

    def is_connection_active(self, u, v) -> bool:
        return self.network.has_edge(_normalize(u), _normalize(v))

    def has_failures(self) -> bool:
        return bool(self._failed_routers or self._failed_connections)

    # --- failing ---------------------------------------------------------------

    def fail_router(self, node) -> bool:
        """Disable a router and all of its connections.

        Returns:
            True if the router was active and is now failed, False if it had
            already failed.

        Raises:
            ValueError: If the router does not exist in the base network.
        """
        node = self._check_router(node)
        if node in self._failed_routers:
            return False
        self._failed_routers.add(node)
        self.network.remove_node(node)
        return True

    def fail_connection(self, u, v) -> bool:
        """Disable a single connection between two routers.

        Returns:
            True if the connection's state changed to failed, False if it had
            already been failed individually.

        Raises:
            ValueError: If the connection does not exist in the base network.
        """
        u, v = self._check_connection(u, v)
        key = connection_key(u, v)
        if key in self._failed_connections:
            return False
        self._failed_connections.add(key)
        if self.network.has_edge(u, v):
            self.network.remove_edge(u, v)
        return True

    # --- restoring -------------------------------------------------------------

    def restore_router(self, node) -> bool:
        """Bring a failed router back online.

        Its connections are restored too, except those leading to routers that
        are still failed and those that were failed individually.

        Returns:
            True if the router was failed and is now restored.
        """
        node = self._check_router(node)
        if node not in self._failed_routers:
            return False
        self._failed_routers.discard(node)
        self.network.add_node(node, **self.base.nodes[node])
        for neighbor, attrs in self.base[node].items():
            if neighbor in self.network and connection_key(node, neighbor) not in self._failed_connections:
                self.network.add_edge(node, neighbor, **attrs)
        return True

    def restore_connection(self, u, v) -> bool:
        """Bring an individually failed connection back online.

        The link only carries traffic again once both of its routers are active.

        Returns:
            True if the connection was failed and is now restored.
        """
        u, v = self._check_connection(u, v)
        key = connection_key(u, v)
        if key not in self._failed_connections:
            return False
        self._failed_connections.discard(key)
        if u in self.network and v in self.network:
            self.network.add_edge(u, v, **self.base[u][v])
        return True

    def restore_all(self) -> None:
        """Restore every failed router and connection."""
        self.network = self.base.copy()
        self._failed_routers.clear()
        self._failed_connections.clear()

    # --- validation --------------------------------------------------------------

    def path_is_valid(self, path: list) -> bool:
        """True if every router and connection on ``path`` is currently active."""
        if not path:
            return False
        if any(node not in self.network for node in path):
            return False
        return all(self.network.has_edge(u, v) for u, v in zip(path, path[1:]))

    def failures_on_path(self, path: list) -> dict:
        """Return the failed routers and connections that lie on ``path``."""
        routers = [n for n in path if n in self._failed_routers]
        connections = [
            connection_key(u, v)
            for u, v in zip(path, path[1:])
            if u not in self._failed_routers
            and v not in self._failed_routers
            and connection_key(u, v) in self._failed_connections
        ]
        return {"routers": routers, "connections": connections}

    def _check_router(self, node):
        node = _normalize(node)
        try:
            present = node in self.base
        except TypeError:
            present = False
        if not present:
            raise ValueError(f"Router {node!r} is not in the network")
        return node

    def _check_connection(self, u, v):
        u, v = _normalize(u), _normalize(v)
        try:
            present = self.base.has_edge(u, v)
        except TypeError:
            present = False
        if not present:
            raise ValueError(f"There is no connection between {u!r} and {v!r}")
        return u, v
