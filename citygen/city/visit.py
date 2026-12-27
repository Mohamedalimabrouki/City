"""The visit: one walk through the old town that anybody can take, from a city gate into the court of the Great Mosque.

The viewer walks a guest along it (tools/viewer/visit.mjs). It is read off the finished plan: along the street graph
(export/streets.py), from every gate in the town wall, the way where a meter costs least, and a meter of souk costs less
than a meter of lane, one under a souk's roof less still (`[visit]` in defaults.toml). Of these ways the one that shows
most is taken: souks, roofs, the gate that faces the new town. In a big old town, where every gate is far from the
mosque, one walks for three minutes and is lifted over the roofs for the rest. Nothing in the plan or in a tile
depends on it.
"""
from __future__ import annotations

import heapq
import math

import numpy as np
import shapely
from shapely.geometry import LineString, Point
from shapely.ops import substring

from ..export.streets import street_graph
from ..mesh.gates import gate_axes
from ..mesh.mosque import mosque_table, ways_in
from .covered import Covers


def visit(world, plan, ground) -> dict | None:
    """The walk for the viewer, or None without a town wall, a great mosque with a court or a way between them:
    {"city", "city_ar", "gate", "mosque", "length", "line": [[x, y], ...], "roofs": [[from, to], ...] in meters along the line, "court":
    [x, y] in the mosque's court, "look": what one sees there, "above": {"cam", "look"}, the last picture over the roofs, "tower":
    [x, y, z] near the top of its minaret, "flight": None, or where the line ends before the mosque `flight`}."""
    cfg = world.cfg.get("visit")
    mosque = next((m for m in plan.landmarks if m.kind == "mosque"), None)
    if cfg is None or mosque is None or plan.medina is None or not plan.medina.contains(Point(mosque.x, mosque.y)):
        return None
    ends = ways_in(plan, ground.height, mosque_table(world.style))
    ways = _Ways(plan, float(world.cfg["street_graph"]["grid"]), Covers(world, plan, ground), cfg)
    found = []
    for m, _u, n in gate_axes(plan):
        outside = (m.x + float(cfg["before"]) * n[0], m.y + float(cfg["before"]) * n[1])
        for points, look in ends:
            way = ways.best(ways.node(m.x, m.y), Point(points[0]))
            if way is not None and way.length <= float(cfg["most"]):
                line = LineString([outside] + ways.through(m) + list(way.coords) + points[1:])
                found.append((round(ways.worth(way, m, n), 3), m.name, line, look))
    if not found:
        return None
    _, gate, line, look = max(found, key=lambda f: f[:2])
    court, end = line.coords[-1], _early(line.length, ways.roofs(line), cfg)
    line, above = line if end is None else substring(line, 0.0, end), _above(plan, ground, cfg["above"])
    return {"city": plan.settlement.name, "city_ar": getattr(plan.settlement, "name_ar", "") or "", "gate": gate,
            "mosque": mosque.name, "length": round(line.length, 1),
            "line": np.round(np.asarray(line.coords), 1).tolist(), "roofs": ways.roofs(line),
            "court": [round(float(v), 1) for v in court], "look": [round(v, 1) for v in look], "above": above,
            "tower": _tower(plan, ground, cfg["flight"]) if above else None,
            "flight": flight(plan, ground, line.coords[-1], above["cam"], cfg) if end is not None and above else None}


def _early(length: float, roofs: list, cfg: dict) -> float | None:
    """Meters along a long way where the walk ends: `out` m behind the last roof that ends before `walk` m, and before
    the next one; at `walk` m without such a roof. None for a way that is short enough to walk all of it."""
    walk = float(cfg["worth"]["walk"])
    if length <= float(cfg["whole"]):
        return None
    ends = [b for _, b in roofs if b + float(cfg["out"]) <= walk]
    if not ends:
        return walk
    after = min((a for a, _ in roofs if a >= ends[-1]), default=math.inf)
    return min(ends[-1] + float(cfg["out"]), (ends[-1] + after) / 2)


def _minaret(plan):
    """The highest minaret of a city, or None."""
    return max((b for b in plan.buildings if b.kind == "minaret"), key=lambda b: b.height, default=None)


def _tower(plan, ground, cfg: dict) -> list:
    """[x, y, z] in that minaret, at the share `top` of its height."""
    b = _minaret(plan)
    x, y = b.footprint.centroid.coords[0]
    return [round(float(v), 1) for v in (x, y, float(ground.height(x, y)) + float(cfg["top"]) * b.height)]


def flight(plan, ground, start, cam, cfg: dict) -> list:
    """The way of the eyes from the end of a walk, out of the lane and over the roofs to the last picture at `cam`: [[x, y, z], ...],
    while they look at the minaret. It goes straight up between the walls, then toward the minaret and round it, on the side
    where it stands before the evening sky if that is not much longer."""
    c, m = cfg["flight"], np.array(_minaret(plan).footprint.centroid.coords[0])
    (ra, a), (rb, b) = ((math.hypot(*v), math.atan2(v[1], v[0])) for v in (np.asarray(start) - m, np.asarray(cam[:2]) - m))
    turn = (b - a + math.pi) % (2 * math.pi) - math.pi
    shade = math.radians(270.0 - float(cfg["above"]["sunset"]))             # from the minaret, away from the evening sun
    if abs(turn) > math.radians(float(c["either"])) and math.cos(a + turn / 2 - shade) < 0.0:
        turn -= math.copysign(2 * math.pi, turn)
    u = np.linspace(0.0, 1.0, 400)
    r, t = rb + (ra - rb) * (1.0 - u) ** 1.6, a + turn * (u * u * (3.0 - 2.0 * u)) ** 1.2
    way = LineString(np.column_stack([m[0] + r * np.cos(t), m[1] + r * np.sin(t)]))
    foot = float(ground.height(*start)) + float(c["eye"])
    clear, high = foot + float(c["clear"]), max(float(cam[2]), foot + float(c["clear"]))
    s = np.linspace(0.0, way.length, max(int(round(way.length / float(c["step"]))), 2) + 1)
    xy = shapely.get_coordinates(shapely.line_interpolate_point(way, s))
    z = clear + (high - clear) * (1.0 - np.exp(-s / float(c["climb"]))) / (1.0 - math.exp(-way.length / float(c["climb"])))
    up = np.arange(foot, clear, float(c["step"]))
    path = np.vstack([np.column_stack([np.tile(xy[0], (len(up), 1)), up]), np.column_stack([xy, z])])
    return np.round(path, 1).tolist()


def _above(plan, ground, cfg: dict) -> dict | None:
    """The last picture: over the roofs, past the minaret and out to sea; without a sea, to where the sun goes down."""
    tower = _minaret(plan)
    if tower is None:
        return None
    x, y = tower.footprint.centroid.x, tower.footprint.centroid.y
    far = np.linspace(*cfg["far"], 12)

    def sea(bearing: float) -> float:
        a = math.radians(bearing)
        return float((np.asarray(ground.height(x + far * math.sin(a), y + far * math.cos(a))) < 0.0).mean())

    aside = lambda bearing: abs((bearing - float(cfg["sunset"]) + 180.0) % 360.0 - 180.0)
    bearing = max((float(b) for b in range(0, 360, 15)), key=lambda b: (sea(b) - aside(b) / 600.0, -b))
    a, foot = math.radians(bearing), float(ground.height(x, y))
    turn = math.radians(bearing + float(cfg["aside"]))
    spot = lambda d, up, at: [round(x + d * math.sin(at), 1), round(y + d * math.cos(at), 1), round(foot + up * tower.height, 1)]
    return {"cam": spot(-float(cfg["back"]) * tower.height, float(cfg["up"]), turn), "look": spot(60.0, float(cfg["aim"]), a)}


class _Ways:
    """The street graph of the old town with a price on every edge."""

    def __init__(self, plan, grid: float, covers: Covers, cfg: dict):
        self.plan, self.covers, self.cfg = plan, covers, cfg
        nodes, edges = street_graph(plan.streets, grid)
        self.xy = np.asarray(nodes, dtype=float).reshape(-1, 2)
        self.next: dict = {}
        self.edges: list = []                    # (node, node, price, points)
        self._near: dict = {}
        town = plan.medina.buffer(3.0)
        for k, line, a, b in edges:
            if not town.contains(line.interpolate(0.5, normalized=True)):
                continue
            meter = float(cfg["price"].get(plan.streets[k].kind, 1.0))
            under = self._under(line) if k in covers.streets else 0.0
            price = line.length * meter - under * (meter - float(cfg["price"]["roof"]))
            points = [tuple(p) for p in line.coords]
            self.edges.append((a, b, price, points))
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

    def best(self, start: int, goal: Point) -> LineString | None:
        """The cheapest way to the point of a street nearest to `goal`, and on to it."""
        price, came = self._from(start)
        found = []
        for a, b, cost, points in self.edges:
            line = LineString(points)
            if line.distance(goal) > self.near(goal) + 0.05:
                continue
            d = line.project(goal)
            for node, part in ((a, substring(line, 0.0, d)), (b, substring(line, line.length, d))):
                if node in price:
                    found.append((round(price[node] + cost * part.length / line.length, 6), node, list(part.coords)))
        if not found:
            return None
        _, node, last = min(found)
        points = []
        while node != start:
            node, line = came[node]
            points = list(line) + points[1:]
        points = points + (last[1:] if points else last) + [(goal.x, goal.y)]
        return LineString(points)

    def near(self, goal: Point) -> float:
        """Meters from `goal` to the nearest street that a way goes along."""
        key = (goal.x, goal.y)
        if key not in self._near:
            self._near[key] = min(LineString(points).distance(goal) for _a, _b, _c, points in self.edges)
        return self._near[key]

    def _from(self, start: int) -> tuple:
        """{node: price}, {node: (the node before, the points between)} of every node (Dijkstra; at a tie the lower node
        goes first, so it is the same every time)."""
        price, came, todo = {start: 0.0}, {}, [(0.0, start)]
        while todo:
            cost, a = heapq.heappop(todo)
            if cost > price[a]:
                continue
            for b, more, line in self.next.get(a, ()):
                if cost + more < price.get(b, math.inf) - 1e-9:
                    price[b], came[b] = cost + more, (a, line)
                    heapq.heappush(todo, (cost + more, b))
        return price, came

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
