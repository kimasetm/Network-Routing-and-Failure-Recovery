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

from typing import Hashable

import networkx as nx

from routing_sim.astar import prepare_endpoints

Connection = tuple[Hashable, Hashable]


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
