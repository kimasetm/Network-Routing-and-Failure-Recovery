"""Simulate network failures and automatic route recovery.

All failures are simulated in memory; no real devices are touched.

Run from the project root:
    python scripts/demo_failure.py                     # (0, 0) -> (99, 99) with A*
    python scripts/demo_failure.py --algorithm Dijkstra
    python scripts/demo_failure.py --start 10 10 --destination 80 60
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from routing_sim.failure import FailureSimulator  # noqa: E402
from routing_sim.topology import generate_network  # noqa: E402


def short_path(path, head=4, tail=3):
    if len(path) <= head + tail + 1:
        return " -> ".join(map(str, path))
    return " -> ".join(map(str, path[:head])) + " -> ... -> " + " -> ".join(map(str, path[-tail:]))


def show(rec, title):
    print(f"\n{title}")
    print("-" * len(title))
    failed = [str(r) for r in rec.failed_routers] + [f"{u}-{v}" for u, v in rec.failed_connections]
    print(f"Failed now:        {', '.join(failed) or '-'}")
    print(f"Original path:     {short_path(rec.original.path)}")
    print(f"Original cost:     {rec.original.cost}  ({len(rec.original.path) - 1} hops)")
    if rec.recovered.found:
        print(f"Alternative path:  {short_path(rec.recovered.path)}")
        print(f"Alternative cost:  {rec.recovered.cost}  ({len(rec.recovered.path) - 1} hops)")
        print(f"Cost change:       {rec.cost_change:+g} ({rec.cost_change_percent:+.1f}%)")
        old_seg, new_seg = rec.rerouted_segment()
        if old_seg:
            print("Rerouted section:")
            print(f"  before: {short_path(old_seg, 5, 4)}")
            print(f"  after:  {short_path(new_seg, 5, 4)}")
    print(f"Recalculation:     {rec.recalculation_time_ms:.2f} ms")
    print(f"Result:            {rec.message}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--start", nargs=2, type=int, default=[0, 0], metavar=("ROW", "COL"))
    parser.add_argument("--destination", nargs=2, type=int, default=[99, 99], metavar=("ROW", "COL"))
    parser.add_argument("--algorithm", choices=["A*", "Dijkstra"], default="A*")
    args = parser.parse_args()
    start, dest, algo = tuple(args.start), tuple(args.destination), args.algorithm

    sim = FailureSimulator(generate_network())
    print(f"Network failure recovery demo ({algo}) on {sim.network.number_of_nodes():,} routers")

    route = sim.find_route(start, dest, algo)
    if not route.found:
        sys.exit(route.message)

    # 1. A router in the middle of the current best route fails.
    router = route.path[len(route.path) // 2]
    rec = sim.simulate_failure(start, dest, routers=[router], algorithm=algo)
    show(rec, f"1. Router {router} fails")

    # 2. A connection on the recovered route fails as well (failures accumulate).
    path = rec.recovered.path
    link = (path[len(path) // 4], path[len(path) // 4 + 1])
    rec = sim.simulate_failure(start, dest, connections=[link], algorithm=algo)
    show(rec, f"2. Connection {link[0]}-{link[1]} also fails")

    # 3. A failure away from the route needs no recalculation.
    far = next(n for n in [(start[0], dest[1]), (dest[0], start[1])]
               if n not in rec.recovered.path and n not in (start, dest))
    rec = sim.simulate_failure(start, dest, routers=[far], algorithm=algo)
    show(rec, f"3. Router {far} fails (not on the route)")

    # 4. Every link into the destination fails: no route is possible.
    neighbours = list(sim.network.neighbors(dest))
    rec = sim.simulate_failure(start, dest, routers=neighbours, algorithm=algo)
    show(rec, f"4. All routers next to {dest} fail")

    # 5. Restore everything.
    sim.restore_all()
    restored = sim.find_route(start, dest, algo)
    print("\n5. All routers and connections restored")
    print("---------------------------------------")
    print(f"Route cost:        {restored.cost} (original: {route.cost})")
    print(f"Same as original:  {restored.path == route.path}")


if __name__ == "__main__":
    main()
