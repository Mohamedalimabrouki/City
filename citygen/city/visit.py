"""The visit: one walk through the old town that anybody can take, from a city gate to the Great Mosque.

The viewer walks a guest along it (tools/viewer/visit.mjs). It is read off the finished plan: along the street graph
(export/streets.py), from every gate in the town wall, the way where a meter costs least, and a meter of souk costs less
than a meter of lane, one under a souk's roof less still (`[visit]` in defaults.toml). Of these ways the one that shows
most is taken: souks, roofs, the gate that faces the new town. Nothing in the plan or in a tile depends on it.
"""
from __future__ import annotations

import heapq
import math

import numpy as np
from shapely.geometry import LineString, Point

from ..export.streets import street_graph
from ..mesh.gates import gate_axes
from .covered import Covers


def visit(world, plan, ground) -> dict | None:
    """{"gate", "mosque", "length", "line": [[x, y], ...], "roofs": [[from, to], ...]} in meters along the line, or None:
    no town wall, no great mosque, or no way between them."""
    cfg = world.cfg.get("visit")
    mosque = next((m for m in plan.landmarks if m.kind == "mosque"), None)
    if cfg is None or mosque is None or plan.medina is None or not plan.medina.contains(Point(mosque.x, mosque.y)):
        return None
    ways = _Ways(plan, float(world.cfg["street_graph"]["grid"]), Covers(world, plan, ground), cfg)
    end = ways.node(mosque.x, mosque.y)
    found = []
    for m, _u, n in gate_axes(plan):
        way = ways.best(ways.node(m.x, m.y), end)
        if way is not None and way.length <= float(cfg["most"]):
            outside = [(m.x + float(cfg["before"]) * n[0], m.y + float(cfg["before"]) * n[1])]
            found.append((ways.worth(way, m, n), m, LineString(outside + ways.through(m) + list(way.coords))))
    if not found:
        return None
    _, gate, line = max(found, key=lambda f: (round(f[0], 3), f[1].name))
    return {"gate": gate.name, "mosque": mosque.name, "length": round(line.length, 1),
            "line": np.round(np.asarray(line.coords), 1).tolist(), "roofs": ways.roofs(line)}


class _Ways:
    """The street graph of the old town with a price on every edge."""

    def __init__(self, plan, grid: float, covers: Covers, cfg: dict):
        self.plan, self.covers, self.cfg = plan, covers, cfg
        nodes, edges = street_graph(plan.streets, grid)
        self.xy = np.asarray(nodes, dtype=float).reshape(-1, 2)
        self.next: dict = {}
        town = plan.medina.buffer(3.0)
        for k, line, a, b in edges:
            if not town.contains(line.interpolate(0.5, normalized=True)):
                continue
            meter = float(cfg["price"].get(plan.streets[k].kind, 1.0))
            under = self._under(line) if k in covers.streets else 0.0
            price = line.length * meter - under * (meter - float(cfg["price"]["roof"]))
            points = [tuple(p) for p in line.coords]
            self.next.setdefault(a, []).append((b, price, points))
            self.next.setdefault(b, []).append((a, price, points[::-1]))

    def _under(self, line: LineString) -> float:
        return sum(b - a for a, b in self.roofs(line))

    def roofs(self, line: LineString) -> list:
        """[[from, to], ...]: where the line runs under a souk's roof."""
        d = np.arange(0.5, line.length, 1.0)
        spots = [line.interpolate(float(v)) for v in d]
        on = [self._roof(p) for p in spots] + [False]
        out, start = [], None
        for k, under in enumerate(on):
            if under and start is None:
                start = k
            elif not under and start is not None:
                out.append([float(start), float(min(k, line.length))])
                start = None
        return [r for r in out if r[1] - r[0] >= 3.0]

    def _roof(self, p: Point) -> bool:
        for k in self.covers.streets:
            st = self.plan.streets[k].line
            if st.distance(p) < 1.5 and self.covers.covered(k, st.project(p)):
                return True
        return False

    def node(self, x: float, y: float) -> int:
        """The nearest node that a way goes through."""
        ids = np.array(sorted(self.next))
        return int(ids[np.argmin(np.hypot(self.xy[ids, 0] - x, self.xy[ids, 1] - y))])

    def through(self, gate) -> list:
        """The gate's own point, where the street runs through its arch, unless the way begins right there."""
        x, y = self.xy[self.node(gate.x, gate.y)]
        return [(gate.x, gate.y)] if math.hypot(x - gate.x, y - gate.y) > 0.5 else []

    def best(self, start: int, end: int) -> LineString | None:
        """The cheapest way (Dijkstra; at a tie the lower node wins, so it is the same every time)."""
        price, came, todo = {start: 0.0}, {}, [(0.0, start)]
        while todo:
            cost, a = heapq.heappop(todo)
            if a == end:
                break
            if cost > price[a]:
                continue
            for b, more, line in self.next.get(a, ()):
                if cost + more < price.get(b, math.inf) - 1e-9:
                    price[b], came[b] = cost + more, (a, line)
                    heapq.heappush(todo, (cost + more, b))
        if end not in came:
            return None
        points: list = []
        while end != start:
            end, line = came[end]
            points = list(line) + points[1:]
        return LineString(points)

    def worth(self, way: LineString, gate, out) -> float:
        """How much a way shows: meters of souk and of roof, a gate that faces a big street, less its length."""
        souks = [s.line.buffer(2.0) for s in self.plan.streets if s.kind == "souk"]
        souk = sum(way.intersection(s).length for s in souks)
        big = [s.line for s in self.plan.streets if s.kind in ("boulevard", "arterial")]
        ahead = Point(gate.x + 40.0 * out[0], gate.y + 40.0 * out[1])
        faces = any(s.distance(ahead) < 45.0 for s in big)
        w = self.cfg["worth"]
        return (min(souk, way.length, w["walk"]) * w["souk"] + min(self._under(way), w["enough"]) * w["roof"]
                + faces * w["new_town"] - way.length * w["length"] - max(way.length - w["walk"], 0.0) * w["long"])
