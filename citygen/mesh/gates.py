"""The old town's ramparts, their towers and the city gates, as they are drawn (the style's `[gates]` table).

The plan (`city/medina.py ramparts`) lays the wall, its square towers and an opening of `gate_width` at each city
gate. This module gives them their shape on the plan's own footprints, without a word to the plan:

  walls    cut into level runs that follow the ground, a run where possible from tower to tower, and never under
           the wall's height; a walk, and on its outer side a parapet with merlons over one projecting course
  towers   two projecting courses, a deck, a parapet with merlons all round; the two of a gate stand level and
           carry a wider head. Where a street took one of a gate's two towers out of the plan, the end of the
           wall itself rises in its place (a turret on the wall's own footprint, so it takes no ground)
  gates    one of three designs in each opening, set back between the towers: "arch" (one framed horseshoe arch),
           "gallery" (a pointed arch under an open gallery) and, before the gate a boulevard leads to, "free" (a
           pale arch standing on its own in front of the towers, after Bab el Bhar)

Levels of walls and towers are whole courses of the ramparts' stone over 0 m, so the joints of wall, tower and
parapet run on. A gate has its own frame: x along the wall, y out of the town from the wall line, z over the street
at its highest point under the arch. Everything below is a pure function of the plan, the ground and the style, so
any tile (and `mesh/lod.py`) may ask first.
"""
from __future__ import annotations

import math
from functools import cached_property
from typing import NamedTuple

import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon
from shapely.geometry.polygon import orient
from shapely.ops import polygonize, unary_union

from ..city.geo import largest, polygons, tangent_angle
from ..city.ground import STREET_LIFT
from ..rng import stream
from .builder import MeshBuilder, add_boxes, add_cap, add_triangles, extrude, round_head, triangulate
from .station import keep_off

KINDS = frozenset({"wall", "tower"})
_NEAR = 1e-4                      # meters: a point this close to a line lies on it
_HAIR = 0.04                      # meters: half the width of the slivers a bent wall leaves along a tower, left out
_SHIFTS = (0, 1, 2, 0, 2, 1)      # blocks the stone's picture is moved by, from stage to stage up a wall


class Run(NamedTuple):
    """A level stretch of the wall."""
    poly: Polygon
    walk: float                   # height of the walk
    foot: float                   # where its faces start, under the ground
    cuts: tuple                   # ((line across the wall, height of the walk beyond it), ...)


class Tower(NamedTuple):
    poly: Polygon
    deck: float
    foot: float
    gate: bool                    # one of a gate's two: it gets the wider head
    ends: tuple | None = None     # a turret: (walk of the wall it ends, that wall's gate), else None


class Gate(NamedTuple):
    x: float
    y: float
    u: tuple                      # along the wall (x) ...
    n: tuple                      # ... and out of the town (y)
    design: str
    sides: tuple                  # what stands at x < 0 and at x > 0: "tower", "turret" or ""


def ramparts_of(world, plan, ground):
    """The `Ramparts` of a city, or None: no wall, or a style without `[gates]` (they stay plain boxes)."""
    if "gates" not in world.style or not any(b.kind == "wall" for b in plan.buildings):
        return None
    return Ramparts(world, plan, ground)


def gate_axes(plan) -> list:
    """[(landmark, direction along the wall, direction out of the town)] of the gates that stand in a wall, in the
    plan's order (a village's gates have none)."""
    walls = [b.footprint for b in plan.buildings if b.kind == "wall"]
    out = []
    for m in plan.landmarks if walls else ():
        at = Point(m.x, m.y)
        if m.kind == "gate" and float(shapely.distance(walls, at).min()) < 5.0:
            a = tangent_angle(plan.medina.exterior, at)
            n = np.array([-math.sin(a), math.cos(a)])
            n = -n if plan.medina.contains(Point(m.x + n[0], m.y + n[1])) else n
            out.append((m, np.array([n[1], -n[0]]), n))
    return out


def gate_view(plan, ground, style: dict) -> dict | None:
    """The "gate" camera: at eye level on the axis of the city gate with the longest free view of its front (houses
    and trees stand in the way), as far out as `[gates] view` says, or None where no gate can be seen."""
    axes = gate_axes(plan) if "gates" in style else []
    if not axes:
        return None
    far, near, eye, aim = (float(v) for v in style["gates"]["view"])
    others = [b.footprint for b in plan.buildings if b.kind not in KINDS]
    others += [Point(t.x, t.y).buffer(3.0) for t in plan.trees]
    tree = shapely.STRtree(others)
    best = (near, None, None)
    for m, _, n in axes:
        o = np.array([m.x, m.y])
        ray = LineString([o + 8.0 * n, o + far * n])
        met = [others[int(k)] for k in tree.query(ray, predicate="intersects")]
        free = min([far] + [Point(m.x, m.y).distance(q.intersection(ray)) - 2.0 for q in met])
        if free > best[0] + 0.5:
            best = (free, o, n)
    if best[1] is None:
        return None
    free, o, n = best
    cam = o + free * n
    return {"cam": [round(float(v), 1) for v in (*cam, float(ground.surface(*cam)) + eye)],
            "look": [round(float(v), 1) for v in (*o, float(ground.surface(*o)) + aim)]}


# --- lines and levels -------------------------------------------------------------------------------------

class _Ring:
    """The wall line, counter-clockwise, with points and outward normals at any distance along it."""

    def __init__(self, line):
        p = np.asarray(line.coords)[:, :2]
        p = p[np.concatenate([[True], np.hypot(*np.diff(p, axis=0).T) > 1e-6])]
        d = np.diff(p, axis=0)
        seg = np.hypot(d[:, 0], d[:, 1])
        self.line, self.p, self.t = line, p, d / seg[:, None]
        self.cum = np.concatenate([[0.0], np.cumsum(seg)])
        self.length = float(self.cum[-1])

    def at(self, s) -> tuple:
        """(points, outward normals, distance to the next bend) at distances s, any number of times round."""
        s = np.mod(np.atleast_1d(np.asarray(s, dtype=np.float64)), self.length)
        k = np.clip(np.searchsorted(self.cum, s, side="right") - 1, 0, len(self.t) - 1)
        t = self.t[k]
        return (self.p[k] + t * (s - self.cum[k])[:, None], np.column_stack([t[:, 1], -t[:, 0]]),
                np.minimum(s - self.cum[k], self.cum[k + 1] - s))

    def along(self, a: np.ndarray, b: np.ndarray) -> np.ndarray:
        """Where on the line the texture of the faces a -> b starts, so that it runs on from face to face."""
        s = shapely.line_locate_point(self.line, shapely.points(a))
        d = b - a
        t = self.t[np.clip(np.searchsorted(self.cum, s, side="right") - 1, 0, len(self.t) - 1)]
        return np.where((t * d).sum(axis=1) >= 0.0, s, -s)

    def stretch(self, s0: float, s1: float, reach: float) -> Polygon:
        """The band `reach` m to each side of the line from s0 to s1, cut square at both ends."""
        inner = np.mod(self.cum[:-1] - s0, self.length)
        s = s0 + np.concatenate([[0.0], np.sort(inner[(inner > 0.01) & (inner < s1 - s0 - 0.01)]), [s1 - s0]])
        p = self.at(s)[0]
        m = _mitre(p, False) * reach
        return Polygon(np.vstack([p + m, (p - m)[::-1]]))


def _mitre(chain: np.ndarray, closed: bool) -> np.ndarray:
    """Per point of a line whose outside is on its right: the move that shifts both its sides 1 m outward."""
    d = np.diff(np.vstack([chain, chain[:1]]) if closed else chain, axis=0)
    d /= np.maximum(np.hypot(d[:, 0], d[:, 1]), 1e-12)[:, None]
    n = np.column_stack([d[:, 1], -d[:, 0]])
    a, b = (np.roll(n, 1, axis=0), n) if closed else (np.vstack([n[:1], n]), np.vstack([n, n[-1:]]))
    return (a + b) / np.maximum(1.0 + (a * b).sum(axis=1), 0.5)[:, None]


def _corners(poly: Polygon) -> np.ndarray:
    """The corners of a polygon, counter-clockwise, without repeated points and points on a straight side."""
    p = np.asarray(orient(poly, 1.0).exterior.coords)[:-1, :2]
    p = p[np.hypot(*(p - np.roll(p, 1, axis=0)).T) > 0.02]
    a, b = p - np.roll(p, 1, axis=0), np.roll(p, -1, axis=0) - p
    turn = (a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]) / (np.hypot(*a.T) * np.hypot(*b.T))
    return p[np.abs(turn) > 0.01]


def _level_runs(rise: np.ndarray, ds: float, step: float, least: float, may: np.ndarray) -> list:
    """Where to cut a wall whose ground is `rise` in cells of ds m, so that a level top costs the least: each
    run costs `step` square meters plus the wall standing over the height it needs. `may[j]`: a cut is allowed
    before cell j. Returns the first cell of each run."""
    n = len(rise)
    best, start = np.full(n + 1, np.inf), np.zeros(n + 1, dtype=np.int64)
    best[0] = 0.0
    for j in range(1, n + 1):
        if j < n and not may[j]:
            continue
        top, area = -np.inf, 0.0
        for i in range(j - 1, -1, -1):
            top, area = max(top, rise[i]), area + rise[i]
            if (j - i) * ds >= least or i == 0 and j == n:
                cost = best[i] + step + (top * (j - i) - area) * ds
                if cost < best[j] - 1e-9:
                    best[j], start[j] = cost, i
    out, j = [], n
    while j > 0:
        j = int(start[j])
        out.append(j)
    return out[::-1]


class Ramparts:
    """One city's walls, towers and gates as drawn."""

    def __init__(self, world, plan, ground):
        dc = world.style["district"]["medina"]
        self.cfg, self.seed, self.plan, self.ground = world.style["gates"], world.seed, plan, ground
        self.thick, self.wall_height = float(dc["wall_thickness"]), float(dc["wall_height"])
        self.gap, self.course = 0.5 * float(dc["gate_width"]), float(self.cfg["course"])
        self.town = orient(Polygon(plan.medina.exterior), 1.0)
        self.ring = _Ring(self.town.exterior)
        depth = float(self.cfg["parapet"][1])
        self.inside = self.town.buffer(0.5 * self.thick - depth, join_style="mitre")   # the parapet stands beyond it
        self.walls = {k: b.footprint for k, b in enumerate(plan.buildings) if b.kind == "wall"}
        self.stand = {k: b for k, b in enumerate(plan.buildings) if b.kind == "tower"}

    # --- the plan read again --------------------------------------------------------------------------

    def up(self, z: float) -> float:
        """The first whole course at or over z."""
        return math.ceil(z / self.course - 1e-6) * self.course

    def heights(self, pts) -> np.ndarray:
        pts = np.asarray(pts, dtype=np.float64)
        return np.asarray(self.ground.height(pts[:, 0], pts[:, 1]), dtype=np.float64).reshape(-1)

    @cached_property
    def gates(self) -> list:
        """[Gate] of the openings, in the plan's order."""
        axes = gate_axes(self.plan)
        out = []
        for (m, u, n), design in zip(axes, self._designs([m for m, _, _ in axes])):
            sides = tuple("tower" if self._tower_at(m, u, n, side) is not None else
                          "turret" if self._turret_at(m, side) is not None else "" for side in (-1, 1))
            out.append(Gate(m.x, m.y, tuple(u.tolist()), tuple(n.tolist()), design, sides))
        return out

    def _designs(self, marks: list) -> list:
        """The free arch for the gate nearest the head of a boulevard; the two others shared out evenly by chance."""
        lines = [s.line for s in self.plan.streets if s.kind == "boulevard"]
        reach = [min((float(q.distance(Point(m.x, m.y))) for q in lines), default=math.inf) for m in marks]
        free = int(np.argmin(reach)) if reach and min(reach) <= float(self.cfg["free"]["reach"]) else -1
        order = stream(self.seed, "city gates", self.plan.settlement.key).permutation(len(marks)).tolist()
        order = [k for k in order if k != free]
        return ["free" if k == free else ("arch", "gallery")[order.index(k) % 2] for k in range(len(marks))]

    def _tower_at(self, m, u, n, side: int):
        """The index of the tower the plan stood at this side of a gate, or None."""
        c = Point(np.array([m.x, m.y]) + u * side * (self.gap + 1.1 * self.thick) + n * 0.5 * self.thick)
        return next((k for k, b in self.stand.items() if b.footprint.centroid.distance(c) < 1.0), None)

    def _turret_at(self, m, side: int):
        """(index of the wall, polygon, band across the wall): the end of the wall beside a gate, as long as a tower
        is wide, or None where too little of it is left."""
        s = self.ring.line.project(Point(m.x, m.y))
        a, b = sorted((-side * self.gap, -side * (self.gap + 2.2 * self.thick)))     # x runs against the ring
        band = self.ring.stretch(s + a, s + b, self.thick)
        for k, wall in self.walls.items():
            p = largest(wall.intersection(band))
            if p is not None and p.area >= float(self.cfg["turret"]) * 2.2 * self.thick * self.thick:
                return k, p, band
        return None

    @cached_property
    def _works(self) -> tuple:
        """({wall: [Run]}, {tower: Tower}, {wall: [Tower]}): the runs, the plan's towers and the turrets."""
        shapes = {("tower", k): (b.footprint, b.height) for k, b in self.stand.items()}      # (footprint, height)
        turrets, bands, gate_of, pairs = {}, [], {}, []
        for g in self.gates:
            u, n = np.array(g.u), np.array(g.n)
            pair = [("tower", self._tower_at(g, u, n, side)) for side, kind in zip((-1, 1), g.sides) if kind == "tower"]
            tall = max([self.wall_height + 4.0] + [shapes[key][1] for key in pair])
            for side, kind in zip((-1, 1), g.sides):
                if kind == "turret":
                    k, p, band = self._turret_at(g, side)
                    key = ("turret", k, len(turrets.setdefault(k, [])))
                    turrets[k].append(key)
                    bands.append(band)
                    shapes[key], gate_of[key] = (p, tall), Point(g.x, g.y)
                    pair.append(key)
            pairs.append(pair)
        self.deep = unary_union([b.footprint for b in self.stand.values()])      # what stands out of the wall's face
        self.solid = unary_union([self.deep, *bands])                            # and the turrets, which lie in it
        runs = {k: self._runs(p) for k, p in self.walls.items()}
        every = [r for rs in runs.values() for r in rs]
        tree = shapely.STRtree([r.poly for r in every])
        deck, foot, walk = {}, {}, {}
        for key, (p, height) in shapes.items():                 # over the ground, and always over the walks beside it
            z = self.heights(np.asarray(p.exterior.coords)[:, :2])
            beside = [every[int(i)].walk for i in tree.query(p.buffer(0.1), predicate="intersects")]
            walk[key] = max(beside, default=float(z.max()) + self.wall_height)
            deck[key] = self.up(max(self.up(float(z.max()) + height), walk[key] + float(self.cfg["over"])))
            foot[key] = float(z.min()) - 0.6
        for pair in pairs:                                      # a gate's two stand level
            for key in pair:
                deck[key] = max(deck[k] for k in pair)
        twins = {key for pair in pairs for key in pair}
        made = {key: Tower(p, deck[key], foot[key], key in twins, (walk[key], gate_of[key]) if key in gate_of else None)
                for key, (p, _) in shapes.items()}
        return (runs, {key[1]: t for key, t in made.items() if key[0] == "tower"},
                {k: [made[key] for key in keys] for k, keys in turrets.items()})

    def _runs(self, wall: Polygon) -> list:
        """The wall between its towers, cut into level runs."""
        c, out = self.cfg["run"], []
        rest = wall.difference(self.solid).buffer(-_HAIR, join_style="mitre").buffer(_HAIR, join_style="mitre")
        for q in polygons(rest):
            chain = max(self._outer_chains(orient(q, 1.0)), key=lambda p: LineString(p).length, default=None)
            corners = np.asarray(q.exterior.coords)[:, :2]
            if chain is None:                              # a stub with no outer face: level, over its own ground
                z = self.heights(corners)
                out.append(Run(q, self.up(float(z.max()) + self.wall_height), float(z.min()) - 0.6, ()))
                continue
            s0 = self.ring.line.project(Point(chain[0]))
            span = float(np.mod(self.ring.line.project(Point(chain[-1])) - s0, self.ring.length))
            m = max(1, int(round(span / float(c["cell"]))))
            rel = np.linspace(0.0, span, m + 1)
            p, n, bend = self.ring.at(s0 + rel)
            z = np.stack([self.heights(p + n * 0.5 * self.thick), self.heights(p - n * 0.5 * self.thick)])
            high = np.maximum(z.max(axis=0)[:-1], z.max(axis=0)[1:])
            first = _level_runs(high, span / m, float(c["step"]), float(c["least"]), bend > 2.0)
            tops = [self.up(float(high[i:j].max()) + self.wall_height) for i, j in zip(first, first[1:] + [m])]
            keep = [k for k in range(len(tops)) if k == 0 or tops[k] != tops[k - 1]]
            first, tops = [first[k] for k in keep], [tops[k] for k in keep]
            across = [LineString([p[i] + n[i] * self.thick, p[i] - n[i] * self.thick]) for i in first[1:]]
            parts = list(polygonize(unary_union([q.boundary, *across]))) if across else [q]
            for part in parts:
                rep = part.representative_point()
                if across and not q.contains(rep):
                    continue
                s = float(np.mod(self.ring.line.project(rep) - s0, self.ring.length))
                s = s - self.ring.length if s > span + 50.0 else s
                i = int(np.searchsorted(rel[first[1:]], s)) if across else 0
                low = np.concatenate([z.min(axis=0)[first[i]:(first + [m])[i + 1] + 1],
                                      self.heights(np.asarray(part.exterior.coords)[:, :2])])
                cuts = [(across[j], tops[j + d]) for j, d in ((i - 1, 0), (i, 1)) if 0 <= j < len(across)]
                out.append(Run(part, tops[i], float(low.min()) - 0.6, tuple(cuts)))
        return out

    def _outer_chains(self, q: Polygon, gate: Point | None = None) -> list:
        """[(k, 2) points] of the outer faces of a piece of wall, each a line with the outside on its right; those of
        a turret run on over the face it turns to its `gate`."""
        p = np.asarray(q.exterior.coords)[:, :2]
        mid = 0.5 * (p[:-1] + p[1:])
        off = shapely.distance(self.ring.line, shapely.points(mid))
        on = (np.abs(off - 0.5 * self.thick) < 0.02) & ~shapely.contains_xy(self.town, mid[:, 0], mid[:, 1])
        if gate is not None:
            on |= (off < 0.4 * self.thick) & (shapely.distance(gate, shapely.points(mid)) < self.gap + 1.1 * self.thick)
        on &= np.hypot(*(p[1:] - p[:-1]).T) > 0.02
        if not on.any() or on.all():
            return [p] if on.all() else []
        k = int(np.nonzero(~on)[0][0]) + 1                  # start after a side that is not one
        order = [(k + i) % len(on) for i in range(len(on))]
        out, chain = [], []
        for i in order:
            if on[i]:
                chain = chain or [p[i]]
                chain.append(p[i + 1])
            elif chain:
                out.append(np.array(chain))
                chain = []
        return out + ([np.array(chain)] if chain else [])

    # --- walls and towers -------------------------------------------------------------------------------

    def building(self, mb: MeshBuilder, k: int) -> None:
        """Building k of the plan, a wall (with the turrets on it) or a tower."""
        runs, towers, turrets = self._works
        if k in towers:
            self._tower(mb, towers[k])
            return
        ends = turrets.get(k, [])
        for r in runs[k]:
            self._run(mb, r, [t.poly for t in ends if t.ends[0] == r.walk])
        for t in ends:
            self._tower(mb, t)

    def _run(self, mb: MeshBuilder, r: Run, ends: list) -> None:
        """A level run: outer face up to the parapet, inner face up to the walk, the steps to its neighbours."""
        stone, walk = str(self.cfg["stone"]), str(self.cfg["walk"])
        breast = float(self.cfg["parapet"][0])
        for part, rise in ((r.poly.intersection(self.inside), 0.0), (r.poly.difference(self.inside), breast)):
            for p in polygons(part):
                if p.area < 0.05:
                    continue
                p = orient(p, 1.0)
                xy = np.asarray(p.exterior.coords)[:, :2]
                mid = shapely.points(0.5 * (xy[:-1] + xy[1:]))
                low = np.full(len(mid), r.foot)
                low[shapely.distance(self.inside.exterior, mid) < _NEAR] = r.walk if rise else np.inf   # their own edge
                for line, beyond in r.cuts:
                    low[shapely.distance(line, mid) < _NEAR] = beyond + rise
                low[shapely.distance(self.solid, mid) < _NEAR] = np.inf        # against a tower
                top = r.walk + rise
                for z in np.unique(low[low < top - 1e-6]):
                    a, b = xy[:-1][low == z], xy[1:][low == z]
                    _masonry(mb, a, b, self.ring.along(a, b), float(z), top, stone, self.cfg["stage"])
                add_cap(mb, p, top, stone if rise else walk)
                if rise:
                    for chain in self._outer_chains(p):
                        self._string(mb, chain, r.walk, ends)
                        self._teeth(mb, chain, top)

    def _band(self, z: float) -> list:
        """The profile of a projecting course with its top at z."""
        out, high = (float(v) for v in self.cfg["string"])
        return [(0.0, z - high), (out, z - 0.8 * high), (out, z - 0.25 * high), (0.0, z)]

    def _string(self, mb: MeshBuilder, chain: np.ndarray, z: float, ends: list) -> None:
        """The projecting course under a parapet, run a little into a tower it ends against; a turret of `ends`
        carries it on."""
        chain, shut = chain.copy(), [True, True]
        for i, j in ((0, 1), (-1, -2)):
            at = Point(chain[i])
            shut[i] = shut[i] and all(at.distance(t) > _NEAR for t in ends)
            if self.deep.distance(at) < _NEAR:
                chain[i] += 0.05 * (chain[i] - chain[j]) / math.hypot(*(chain[i] - chain[j]))
                shut[i] = False
        _moulding(mb, chain, False, self._band(z), str(self.cfg["band"]), shut)

    def _teeth(self, mb: MeshBuilder, chain: np.ndarray, z: float) -> None:
        """Merlons along an open line of parapet, evenly spread over its length."""
        w, gap, _ = (float(v) for v in self.cfg["merlon"])
        length = float(np.hypot(*np.diff(chain, axis=0).T).sum())
        count = int(round(length / (w + gap))) if length > w + 0.2 else 0
        middle = [(i + 0.5) * length / count for i in range(count)]
        self._merlons(mb, chain, [(v - 0.5 * w, v + 0.5 * w) for v in middle], z)

    def _merlons(self, mb: MeshBuilder, line: np.ndarray, spans: list, z: float) -> None:
        """The merlons standing at `spans` (from, to) of the length of a parapet whose outside is on its right. One
        that meets a bend goes round it, unless the bend is at its very end: there it stops."""
        depth, high, stone = float(self.cfg["parapet"][1]), float(self.cfg["merlon"][2]), str(self.cfg["stone"])
        d = np.diff(line, axis=0)
        size = np.hypot(d[:, 0], d[:, 1])
        t, cum = d / size[:, None], np.concatenate([[0.0], np.cumsum(size)])
        a, u, s0, s1 = [], [], [], []                          # the straight ones
        for lo, hi in spans:
            near = cum[(np.abs(cum - lo) < 0.1) & (cum > lo)], cum[(np.abs(cum - hi) < 0.1) & (cum < hi)]
            lo, hi = float(max(near[0], default=lo)), float(min(near[1], default=hi))
            i, j = (int(np.searchsorted(cum, v, side=side)) for v, side in ((lo + 1e-6, "right"), (hi - 1e-6, "left")))
            if i == j:                                         # no bend between its ends
                a.append(line[i - 1]), u.append(t[i - 1]), s0.append(lo - cum[i - 1]), s1.append(hi - cum[i - 1])
                continue
            ends = [line[k] + t[k] * (v - cum[k]) for k, v in ((i - 1, lo), (j - 1, hi))]
            p = np.vstack([ends[0], line[i:j], ends[1]])
            q = p - _mitre(p, False) * depth
            ring = np.vstack([p, q[::-1]])
            _masonry(mb, ring, np.roll(ring, -1, axis=0), np.zeros(len(ring)), z, z + high, stone)
            top = np.concatenate([np.stack([p[:-1], p[1:], q[1:]], axis=1), np.stack([p[:-1], q[1:], q[:-1]], axis=1)])
            add_triangles(mb, np.concatenate([top, np.full((len(top), 3, 1), z + high)], axis=2), stone)
        add_boxes(mb, a, u, s0, s1, depth, z, z + high, stone)

    def _tower(self, mb: MeshBuilder, t: Tower) -> None:
        """A tower: its shaft with projecting courses, the head (wider at a gate), deck, parapet and merlons."""
        c = self.cfg["tower"]
        stone, band = str(self.cfg["stone"]), str(self.cfg["band"])
        breast, depth = (float(v) for v in self.cfg["parapet"])
        ring, top = _corners(t.poly), t.deck + breast
        head = float(c["head"]) if t.gate else 0.0
        neck = t.deck - (2 * self.course if head else 0.0)
        ends = np.roll(ring, -1, axis=0)
        along = np.concatenate([[0.0], np.cumsum(np.hypot(*(ends - ring).T))[:-1]])
        _masonry(mb, ring, ends, along, t.foot, neck, stone, self.cfg["stage"])
        if head:
            _moulding(mb, ring, True, [(0.0, neck), (head, neck + self.course)], band)
        rail = _rail(head, depth, t.deck, breast)
        _moulding(mb, ring, True, [(head, neck + (self.course if head else 0.0)), *rail[1:]], stone)
        if t.ends:                                             # its wall's course, over to the face at the gate
            walk, gate = t.ends
            for chain in self._outer_chains(orient(t.poly, 1.0), gate):
                shut = [gate.distance(Point(q)) < self.gap + 1.1 * self.thick for q in (chain[0], chain[-1])]
                _moulding(mb, chain, False, self._band(walk), band, shut)
        for down in c["courses"] if not t.ends else ():
            if t.deck - float(down) < neck + 0.01:
                _moulding(mb, ring, True, self._band(t.deck - float(down)), band)
        m = _mitre(ring, True)
        add_cap(mb, Polygon(ring + m * (head - depth)), t.deck, str(self.cfg["walk"]))
        self._crown(mb, ring + m * head, top)

    def _crown(self, mb: MeshBuilder, ring: np.ndarray, z: float) -> None:
        """Merlons round a closed parapet: one round every sharp corner, the others evenly between."""
        w, gap, _ = (float(v) for v in self.cfg["merlon"])
        d = np.roll(ring, -1, axis=0) - ring
        t = d / np.hypot(d[:, 0], d[:, 1])[:, None]
        turn = np.roll(t, 1, axis=0)
        sharp = np.nonzero(np.abs(turn[:, 0] * t[:, 1] - turn[:, 1] * t[:, 0]) > 0.5)[0]
        line = np.roll(ring, -sharp[0], axis=0)
        line = np.vstack([line, line, line[:1]])               # two rounds from a corner, whose merlon starts before it
        cum = np.concatenate([[0.0], np.cumsum(np.hypot(*np.diff(line, axis=0).T))])
        at = cum[[*(sharp - sharp[0]), len(ring)]]
        spans, arms = [], []
        for start, size in zip(at, np.diff(at)):
            arm = w if size > 2 * w + 0.3 else 0.5 * size - 0.25 if size > 1.3 else 0.5 * size
            count = max(0, int(round((size - 2 * arm - gap) / (w + gap))))
            space = (size - 2 * arm - count * w) / (count + 1)
            first = start + arm + space
            spans += [(first + i * (w + space), first + i * (w + space) + w) for i in range(count)]
            arms.append(arm)
        spans += [(v - before, v + after) for v, before, after in zip(at[1:], arms, arms[1:] + arms[:1])]
        self._merlons(mb, line, spans, z)

    # --- gates ------------------------------------------------------------------------------------------

    def gatehouses(self, mb: MeshBuilder, x0: float, y0: float, x1: float, y1: float) -> None:
        """The gates whose point on the wall line lies in the tile [x0, x1) x [y0, y1)."""
        for g in self.gates:
            if x0 <= g.x < x1 and y0 <= g.y < y1:
                self.gatehouse(mb, g)

    def _place(self, mb: MeshBuilder, g: Gate, under: float = 0.6) -> tuple:
        """(numbers of a gate: what all share and its design's own, its frame, the foot of its walls `under` m below
        the lowest ground they stand on)."""
        c = {**self.cfg["house"], **self.cfg[g.design]}
        (ya, yb), wide = (float(v) for v in c["depth"]), float(c.get("wide", self.gap))
        at = _Local(mb, g, 0.0)
        x, y = np.meshgrid((-2.5, 0.0, 2.5), np.linspace(ya - 0.5, yb + 0.5, 7))
        at.street = float(self.heights(at.xy(x.ravel(), y.ravel())).max()) + STREET_LIFT["souk"]   # its highest point
        x, y = np.meshgrid(np.linspace(-wide, wide, 5), np.linspace(ya, yb, 4))
        return c, at, float(self.heights(at.xy(x.ravel(), y.ravel())).min()) - under - at.street

    def gatehouse(self, mb: MeshBuilder, g: Gate) -> None:
        c, at, foot = self._place(mb, g)
        a = arch_of(float(c["clear"]), *(float(v) for v in c["arc"]), float(c["ring"]), float(c["hall"]),
                    int(c["stones"]))
        (self._free if g.design == "free" else self._walled)(at, g, c, a, foot)
        self._kerbs(at, c, a, *(float(v) for v in c["depth"]))

    def piers(self) -> list:
        """The ground the gates take on both sides of their free ways, leaves and kerbs with it, as polygons:
        nothing else has room there."""
        out = []
        for g in self.gates:
            c, at, _ = self._place(MeshBuilder(), g)
            grow = float(c["pier"][1]) + 0.08 if "pier" in c else 0.0
            (ya, yb), x1 = (float(v) for v in c["depth"]), float(c.get("wide", self.gap)) + grow
            x0 = 0.5 * float(c["clear"]) - 0.05
            y0, y1 = ya - grow, yb + grow
            out += [Polygon(at.chain([(s * x0, y0), (s * x1, y0), (s * x1, y1), (s * x0, y1)])) for s in (-1.0, 1.0)]
        return out

    @cached_property
    def axis(self):
        """The strip before each arch that lamps and trees leave free, so that one sees through it from afar."""
        far, half = (float(v) for v in self.cfg["axis"])
        return unary_union([LineString([(g.x, g.y), (g.x + far * g.n[0], g.y + far * g.n[1])]).buffer(half, cap_style="flat") for g in self.gates])

    @cached_property
    def stone(self):
        """The `piers` as one shape: fountains, people and things keep out of it."""
        return unary_union(self.piers())

    def opened(self, placements: list, kit, tile) -> list:
        """The placements of a tile without what stands in a gate's stone, and without the lamps and trees before its
        arch."""
        if not self.stone.disjoint(tile):
            placements = keep_off(placements, self.stone.intersection(tile), kit)
        if self.axis.disjoint(tile):
            return placements
        tall = [p for p in placements if p.piece.startswith("street_lamp") or getattr(kit.pieces.get(p.piece), "category", "") == "tree"]
        free = {id(p) for p in keep_off(tall, self.axis.intersection(tile), kit)}
        gone = {id(p) for p in tall} - free
        return [p for p in placements if id(p) not in gone]

    def _kerbs(self, at: _Local, c: dict, a: Arch, ya: float, yb: float) -> None:
        """A low stone kerb along both walls of the passage, a little past its two faces: it follows the street and
        closes the strip beside it."""
        way, high, x, trim = float(c["way"]), float(c["kerb"]), a.hall[0, 0] + 0.03, str(c["trim"])
        y = np.linspace(ya - 0.05, yb + 0.05, 5)
        for side in (1.0, -1.0):
            z = self.heights(at.xy(np.full(5, side * way), y)) - at.street
            low, top = z - 0.4, z + STREET_LIFT["souk"] + high
            edge = [np.column_stack([np.full(5, side * u), y, v])
                    for u, v in ((way, low), (way, top), (x, top), (x, low))]
            for e, f, toward in ((edge[0], edge[1], (-side, 0.0, 0.0)), (edge[1], edge[2], (0.0, 0.0, 1.0))):
                at.faces(trim, np.stack([e[:-1], e[1:], f[1:], f[:-1]], axis=1), toward)
            for k, out in ((0, -1.0), (4, 1.0)):
                at.faces(trim, [[e[k] for e in edge]], (0.0, out, 0.0))

    def _walled(self, at: _Local, g: Gate, c: dict, a: Arch, foot: float) -> None:
        """A gatehouse between its towers: an arch on each face, the vaulted hall with the leaves between them, a
        deck behind a parapet with merlons; with `gallery`, an open row of small arches over the outer arch."""
        stone, trim, tones = str(c["stone"]), str(c["trim"]), tuple(c["tones"])
        (ya, yb), (ta, tb) = ((float(v) for v in c[k]) for k in ("depth", "walls"))
        x, proud, deck = self.gap + 0.06, float(c["proud"]), float(c["deck"])
        ha, hb, brow = ya + ta, yb - tb, deck - 0.35
        bare = "".join(name for name, kind in zip("we", g.sides) if kind != "tower")      # flanks no tower covers
        holes = {1.0: self._gallery_holes(c, 6), -1.0: self._gallery_holes(c, 4)}    # the town's row a little simpler
        for y, out, back in ((yb, 1.0, hb), (ya, -1.0, ha)):
            at.face(stone, Polygon(_pierced(x, foot, brow, a), holes[out]), y, out)
            _stones(at, a, y, out, proud, back, tones)
            _jambs(at, a, min(y, back), max(y, back), foot, stone)
            _imposts(at, a, *sorted((y + out * (proud + 0.05), back - out * 0.05)), trim)
            at.between(stone, _footed(a.inner, foot), _footed(a.hall, foot), back, -out)
        at.tube(stone, _footed(a.hall, foot), ha, hb)
        _leaves(at, c, a.hall[0, 0], ha + 0.08, float(c["kerb"]) + 0.05)
        _lantern(at, c, 0.5 * (ha + hb), float(a.hall[:, 1].max()))
        _label(at, c, x, yb, foot, bare)
        if "gallery" in c:
            self._gallery(at, c, x, ya, yb, holes, bare)
        # the deck behind its parapets: over a corbelled brow in front (and round a bare flank), plain to the town
        at.flat(str(c["walk"]), -x, x, ya, yb, deck)
        over, (breast, depth) = float(c["brow"]), (float(v) for v in self.cfg["parapet"])
        start = {"turret": 0.5 * self.thick - 0.1, "": ya}              # where a bare flank begins
        line = [(-x, yb), (x, yb)]
        for side, kind in zip((-1.0, 1.0), g.sides):
            if kind != "tower":
                y0 = start[kind]
                at.side(stone, Polygon([(y0, foot), (yb, foot), (yb, brow), (y0, brow)]), side * x, side)
                line = [(-x, y0)] + line if side < 0 else line + [(x, y0)]
        front, town = at.chain(line[::-1]), at.chain([(-x, ya), (x, ya)])
        for chain, out in ((front, over), (town, 0.0)):
            sweep = [(0.0, brow), (out + 0.08, brow), (out + 0.08, deck - 0.1), (out, deck)]
            _moulding(at.mb, chain, False, at.lift(sweep), trim)
            _moulding(at.mb, chain, False, at.lift(_rail(out, depth, deck, breast)), stone)
        _crest(at.mb, front, over, depth, at.street + deck + breast, tuple(c["merlon"]), str(c["crest"]), trim)
        n, w, high = int(c["corbels"][0]), float(c["corbels"][1]), float(c["corbels"][2])
        xs = ((np.arange(n) + 0.5) / max(n, 1) - 0.5) * 2.0 * self.gap
        at.boxes(trim, [(v - 0.5 * w, v + 0.5 * w, yb - 0.02, yb + over + 0.02, brow - high, brow + 0.02) for v in xs],
                 "newu")

    def _gallery_holes(self, c: dict, steps: int) -> list:
        """The outlines (x, z) of the gallery's openings, their heads in so many steps, or none."""
        if "gallery" not in c:
            return []
        n, w, high, sill, pier = (float(v) for v in c["gallery"])
        xs = (np.arange(int(n)) - 0.5 * (int(n) - 1)) * (w + pier)
        return [round_head(w, high, steps) + [x, sill] for x in xs]

    def _gallery(self, at: _Local, c: dict, x: float, ya: float, yb: float, holes: dict, bare: str) -> None:
        """The open gallery over the outer arch: a room between two rows of small arches, the sky behind them, with
        a small column before each pier of the outer row."""
        stone, trim, light = str(c["stone"]), str(c["trim"]), str(c["column"])
        n, w, high, sill, pier = (float(v) for v in c["gallery"])
        at.boxes(trim, [(-x, x, yb, yb + 0.18, sill - 0.25, sill)], "ntu" + bare)
        thick, x = float(c["walls"][0]), x - 0.1
        floor, ceiling = sill - 0.35, float(c["deck"]) - self.course - 0.05
        for y, out in ((yb, 1.0), (ya, -1.0)):
            room = Polygon([(-x, floor), (x, floor), (x, ceiling), (-x, ceiling)], holes[out])
            at.face(stone, room, y - out * thick, -out)
            for h in holes[out]:
                middle = float(h[:, 0].mean()), sill + 0.5 * high
                at.tube(trim, np.vstack([h, h[:1]]), y, y - out * thick, middle=middle)
        y0, y1 = ya + thick, yb - thick
        at.flat(str(c["walk"]), -x, x, y0, y1, floor)
        at.flat(stone, -x, x, y0, y1, ceiling, -1.0)
        at.boxes(stone, [(x, x + 0.1, y0, y1, floor, ceiling)], "w")
        at.boxes(stone, [(-x - 0.1, -x, y0, y1, floor, ceiling)], "e")
        xs = (np.arange(int(n) + 1) - 0.5 * int(n)) * (w + pier)
        neck = sill + high - 0.5 * w                                    # where the small arches begin
        at.boxes(light, [(v - 0.09, v + 0.09, yb - 0.02, yb + 0.12, sill + 0.12, neck - 0.14) for v in xs], "new")
        for r, z0, z1, faces in ((0.15, sill, sill + 0.12, "newt"), (0.17, neck - 0.14, neck, "newtu")):
            at.boxes(light, [(v - r, v + r, yb - 0.02, yb + 0.02 + r, z0, z1) for v in xs], faces)

    def _free(self, at: _Local, g: Gate, c: dict, a: Arch, foot: float) -> None:
        """The arch on its own before the towers: one deep horseshoe arch in a pale block with a pier at each corner,
        an entablature and a cornice round it, a low parapet with merlons."""
        stone, trim, tones = str(c["stone"]), str(c["trim"]), tuple(c["tones"])
        (ya, yb), x, proud = (float(v) for v in c["depth"]), float(c["wide"]), float(c["proud"])
        beam, deck, deep = float(c["beam"]), float(c["deck"]), 0.4
        for y, out in ((yb, 1.0), (ya, -1.0)):
            at.face(stone, Polygon(_pierced(x, foot, beam, a)), y, out)
            _stones(at, a, y, out, proud, y - out * deep, tones)
        at.boxes(stone, [(-x, x, ya, yb, foot, beam)], "ew")
        at.tube(stone, a.inner, ya + deep, yb - deep)
        _jambs(at, a, ya, yb, foot, stone)
        _imposts(at, a, ya - proud - 0.05, yb + proud + 0.05, trim)
        _label(at, c, float(c["label"][0]) + 0.28, yb, foot, "we")
        w, out, base = (float(v) for v in c["pier"])                    # the piers at the four corners, on their bases
        for grow, z0, z1, mat, faces in ((out, base, beam, stone, "nsew"), (out + 0.08, foot, base, trim, "nsewt")):
            sides = [sorted((v * (x + grow), v * (x - w - grow + out))) for v in (-1.0, 1.0)]
            ends = [(ya - grow, ya + 0.5 * w), (yb - 0.5 * w, yb + grow)]
            at.boxes(mat, [(*q, *e, z0, z1) for q in sides for e in ends], faces)
        block = at.chain([(-x - out, ya - out), (x + out, ya - out), (x + out, yb + out), (-x - out, yb + out)])
        k = (deck - beam) / 1.2                                         # the entablature's courses, for 1.2 m of height
        beam_, frieze, cornice = ([(d, beam + z * k) for d, z in v] for v in (
            ((-out, 0.0), (0.06, 0.0), (0.06, 0.28), (-0.02, 0.30)), ((-0.02, 0.30), (-0.02, 0.74)),
            ((-0.02, 0.74), (0.10, 0.82), (0.32, 0.98), (0.32, 1.14), (0.0, 1.2))))
        breast, depth = float(c["breast"]), float(self.cfg["parapet"][1])
        for sweep, mat in ((beam_, trim), (frieze, stone), (cornice, trim), (_rail(0.0, depth, deck, breast), stone)):
            _moulding(at.mb, block, True, at.lift(sweep), mat)
        at.flat(str(c["walk"]), -x - out, x + out, ya - out, yb + out, deck)
        _crest(at.mb, block, 0.0, depth, at.street + deck + breast, tuple(c["merlon"]), str(c["crest"]), trim, True)

    # --- seen from afar (mesh/lod.py) -------------------------------------------------------------------

    def far_building(self, mb: MeshBuilder, k: int, sink: float) -> None:
        """Building k as prisms, the battlements a band up to the middle of the merlons."""
        runs, towers, turrets = self._works
        band = float(self.cfg["parapet"][0]) + 0.5 * float(self.cfg["merlon"][2])
        parts = [(r.poly, r.walk, r.foot) for r in runs.get(k, ())]
        parts += [(t.poly, t.deck, t.foot) for t in ([towers[k]] if k in towers else turrets.get(k, ()))]
        for poly, z, foot in parts:
            extrude(mb, orient(poly.simplify(0.05), 1.0), foot + 0.6 - sink, z + band, str(self.cfg["stone"]),
                    str(self.cfg["walk"]))

    def far_gatehouses(self, mb: MeshBuilder, x0: float, y0: float, x1: float, y1: float, sink: float) -> None:
        """The gates of a tile as blocks with their arch open through them."""
        for g in self.gates:
            if x0 <= g.x < x1 and y0 <= g.y < y1:
                c, at, foot = self._place(mb, g, sink)
                a = arch_of(float(c["clear"]), *(float(v) for v in c["arc"]), 0.1, 0.0, 7)
                (ya, yb), x, stone = (float(v) for v in c["depth"]), float(c.get("wide", self.gap)), str(c["stone"])
                top = float(c["deck"]) + float(c.get("breast", self.cfg["parapet"][0])) + 0.5 * float(c["merlon"][2])
                way = _footed(a.inner, foot)
                for y, out in ((yb, 1.0), (ya, -1.0)):
                    at.face(stone, Polygon([(x, foot), (x, top), (-x, top), (-x, foot), *way[::-1].tolist()]), y, out)
                at.tube(stone, way, ya, yb)
                at.flat(stone, -x, x, ya, yb, top)
                at.boxes(stone, [(-x, x, ya, yb, foot, top)], "ew")


# --- the gates --------------------------------------------------------------------------------------------

class _Local:
    """Flat faces given in a gate's own frame (x along the wall, y out of the town, z over the street), written
    into the tile with their texture in meters: along the face and down, so courses run on round a corner."""

    def __init__(self, mb: MeshBuilder, g: Gate, street: float):
        self.mb, self.street = mb, street
        self.o, self.u, self.n = np.array([g.x, g.y]), np.array(g.u), np.array(g.n)

    def xy(self, x, y) -> np.ndarray:
        x, y = np.broadcast_arrays(np.asarray(x, dtype=np.float64), np.asarray(y, dtype=np.float64))
        return self.o + x[..., None] * self.u + y[..., None] * self.n

    def chain(self, points) -> np.ndarray:
        """A line of (x, y) points in the world."""
        p = np.asarray(points, dtype=np.float64)
        return self.xy(p[:, 0], p[:, 1])

    def lift(self, profile: list) -> list:
        """A profile over the street in heights of the world."""
        return [(d, z + self.street) for d, z in profile]

    def faces(self, mat: str, q, toward, uv=None) -> None:
        """Faces (k, 3 or 4, 3), each turned to look along `toward` ((3,) or (k, 3)); `uv` (k, corners, 2) in
        place of the planar one."""
        q = np.asarray(q, dtype=np.float64)
        c = q.shape[1]
        n = np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]) if c == 3 else np.cross(q[:, 2] - q[:, 0], q[:, 3] - q[:, 1])
        size = np.linalg.norm(n, axis=1)
        keep = size > 1e-9
        q, n = q[keep], n[keep] / size[keep, None]
        if not len(q):
            return
        flip = (n * np.broadcast_to(np.asarray(toward, dtype=np.float64), (len(keep), 3))[keep]).sum(axis=1) < 0
        if uv is None:
            flat, front = np.abs(n[:, 2:3]) > 0.7, np.abs(n[:, 1:2]) >= np.abs(n[:, 0:1])
            uv = np.stack([np.where(flat | front, q[:, :, 0], q[:, :, 1]),
                           np.where(flat, -q[:, :, 1], -q[:, :, 2])], axis=2)
        else:
            uv = np.asarray(uv, dtype=np.float64)[keep].copy()
        q[flip], uv[flip], n[flip] = q[flip][:, ::-1], uv[flip][:, ::-1], -n[flip]
        pos = np.concatenate([self.xy(q[:, :, 0], q[:, :, 1]), q[:, :, 2:] + self.street], axis=2)
        nrm = np.column_stack([n[:, :1] * self.u + n[:, 1:2] * self.n, n[:, 2]])
        fan = np.array([[0, i, i + 1] for i in range(1, c - 1)])
        tris = (np.arange(len(q)) * c)[:, None, None] + fan[None]
        self.mb.add(mat, pos.reshape(-1, 3), np.repeat(nrm, c, axis=0), uv.reshape(-1, 2), tris)

    def face(self, mat: str, poly: Polygon, y: float, out: float) -> None:
        """A face in the plane y = const, its outline in (x, z); `out` 1 looks out of the town, -1 into it."""
        t = triangulate(poly)
        self.faces(mat, np.stack([t[:, :, 0], np.full(t.shape[:2], y), t[:, :, 1]], axis=2), (0.0, out, 0.0))

    def side(self, mat: str, poly: Polygon, x: float, out: float) -> None:
        """A face in the plane x = const, its outline in (y, z)."""
        t = triangulate(poly)
        self.faces(mat, np.stack([np.full(t.shape[:2], x), t[:, :, 0], t[:, :, 1]], axis=2), (out, 0.0, 0.0))

    def flat(self, mat: str, x0, x1, y0, y1, z, up: float = 1.0) -> None:
        self.faces(mat, [[(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)]], (0.0, 0.0, up))

    def boxes(self, mat: str, b, sides: str = "nsewtu") -> None:
        """Boxes (k, 6) = x0, x1, y0, y1, z0, z1 with the named faces: n out of the town, s into it, e and w along
        +x and -x, t top, u underside."""
        b = np.asarray(b, dtype=np.float64).reshape(-1, 6)
        lo, hi = b[:, 0::2], b[:, 1::2]
        for name in sides:
            axis, d = {"e": (0, 1), "w": (0, -1), "n": (1, 1), "s": (1, -1), "t": (2, 1), "u": (2, -1)}[name]
            i, j = [k for k in range(3) if k != axis]
            q = np.empty((len(b), 4, 3))
            q[:, :, axis] = (hi if d > 0 else lo)[:, axis:axis + 1]
            q[:, :, i] = np.stack([lo[:, i], hi[:, i], hi[:, i], lo[:, i]], axis=1)
            q[:, :, j] = np.stack([lo[:, j], lo[:, j], hi[:, j], hi[:, j]], axis=1)
            self.faces(mat, q, np.eye(3)[axis] * d)

    def tube(self, mats, line: np.ndarray, y0: float, y1: float, out: bool = False, middle=None) -> None:
        """The strip a line of points (x, z) sweeps from y0 to y1, looking at `middle` (that of the passage), or
        away from it with `out`; `mats`: one material, or one per side of the line."""
        a, b = line[:-1], line[1:]
        s = np.concatenate([[0.0], np.cumsum(np.hypot(*(b - a).T))])
        k = len(a)
        q, uv = np.empty((k, 4, 3)), np.empty((k, 4, 2))
        for c, (p, y, along) in enumerate(((a, y0, s[:-1]), (b, y0, s[1:]), (b, y1, s[1:]), (a, y1, s[:-1]))):
            q[:, c] = np.column_stack([p[:, 0], np.full(k, y), p[:, 1]])
            uv[:, c] = np.column_stack([np.full(k, y), -along])
        x, z = (0.0, float(np.median(line[:, 1]))) if middle is None else middle
        mid = q.mean(axis=1)
        toward = np.column_stack([x - mid[:, 0], np.zeros(k), z - mid[:, 2]]) * (-1.0 if out else 1.0)
        for mat in [mats] if isinstance(mats, str) else sorted(set(mats)):
            on = np.ones(k, dtype=bool) if isinstance(mats, str) else np.asarray(mats) == mat
            self.faces(mat, q[on], toward[on], uv[on])

    def between(self, mats, inner: np.ndarray, outer: np.ndarray, y: float, out: float) -> None:
        """The flat ring between two lines (x, z) of as many points, in the plane y = const."""
        q = np.stack([inner[:-1], inner[1:], outer[1:], outer[:-1]], axis=1)
        q = np.stack([q[:, :, 0], np.full(q.shape[:2], y), q[:, :, 1]], axis=2)
        for mat in [mats] if isinstance(mats, str) else sorted(set(mats)):
            on = np.ones(len(q), dtype=bool) if isinstance(mats, str) else np.asarray(mats) == mat
            self.faces(mat, q[on], (0.0, out, 0.0))


class Arch(NamedTuple):
    """A horseshoe arch as lines of (x, z) from the right springing over the crown to the left one."""
    half: float                   # half its clear width between the jambs
    spring: float                 # height of the springing
    inner: np.ndarray
    outer: np.ndarray             # the back of the arch stones
    hall: np.ndarray              # the vault behind it, a little wider
    dark: np.ndarray              # per side of the lines: is it a stone of the second tone


def arch_of(clear: float, center: float, turn: float, point: float, ring: float, hall: float, stones: int) -> Arch:
    """`clear` wide; the arc's center stands at `center` and it runs on `turn` degrees below it; `point` parts the
    two centers (0 round, more: pointed); `ring` is the length of its `stones` (an odd number: a keystone)."""
    t0 = math.radians(turn)
    r = (0.5 * clear + point) / math.cos(t0)
    f = np.sort(np.append(np.arange(stones + 1) / stones, 0.5))
    g, side = 2.0 * np.minimum(f, 1.0 - f), np.where(f <= 0.5, 1.0, -1.0)
    t = (math.acos(point / r) + t0) * g - t0
    spring = center - r * math.sin(t0)

    def line(reach: float, foot: float) -> np.ndarray:
        a = np.where(g == 1.0, math.acos(point / (r + reach)), np.where(g == 0.0, foot, t))
        return np.column_stack([side * ((r + reach) * np.cos(a) - point) * (g < 1.0), center + (r + reach) * np.sin(a)])

    room = line(hall, 0.0)
    low = t < 0.0                                          # under the center the vault's walls stand straight
    room[low] = np.column_stack([side[low] * (r + hall - point), center + r * np.sin(t[low])])
    dark = np.floor(0.5 * (f[:-1] + f[1:]) * stones).astype(np.int64) % 2 == 1
    return Arch(0.5 * clear, spring, line(0.0, -t0), line(ring, math.asin((spring - center) / (r + ring))), room, dark)


def _footed(line: np.ndarray, foot: float) -> np.ndarray:
    """A line of the arch carried down to the foot of the walls on both sides."""
    return np.vstack([[line[0, 0], foot], line, [line[-1, 0], foot]])


def _pierced(x: float, foot: float, top: float, a: Arch) -> list:
    """The outline (x, z) of a wall `x` wide to each side, open between the jambs and round the arch stones."""
    hole = [(-a.half, foot), (-a.half, a.spring), *a.outer[::-1].tolist(), (a.half, a.spring), (a.half, foot)]
    return [(x, foot), (x, top), (-x, top), (-x, foot), *hole]


def _stones(at: _Local, a: Arch, y: float, out: float, proud: float, back: float, tones: tuple) -> None:
    """The arch stones of a face at y, `proud` m in front of it, in two tones, and the arch's underside to `back`."""
    mats = [str(tones[int(d)]) for d in a.dark]
    front = y + out * proud
    at.between(mats, a.inner, a.outer, front, out)
    at.tube(mats, a.outer, y, front, out=True)
    at.tube(mats, a.inner, front, back)


def _imposts(at: _Local, a: Arch, y0: float, y1: float, mat: str, high: float = 0.3, lip: float = 0.05) -> None:
    """The blocks the arch stands on, through the wall from y0 to y1."""
    x = a.outer[0, 0] + 0.06
    z = (y0, y1, a.spring - high, a.spring)
    at.boxes(mat, [(a.half - lip, x, *z), (-x, lip - a.half, *z)])


def _jambs(at: _Local, a: Arch, y0: float, y1: float, foot: float, mat: str) -> None:
    at.boxes(mat, [(a.half, a.half + 0.1, y0, y1, foot, a.spring)], "w")
    at.boxes(mat, [(-a.half - 0.1, -a.half, y0, y1, foot, a.spring)], "e")


def _crest(mb: MeshBuilder, chain: np.ndarray, out: float, depth: float, z: float, size: tuple, kind: str, mat: str,
           closed: bool = False) -> None:
    """Shaped merlons along a parapet, `out` m in front of the line `chain` and `depth` m thick, standing at z;
    `size` = width, gap, height; `kind`: "round" heads or "point"."""
    w, gap, high = (float(v) for v in size)
    if kind == "round":
        head = round_head(w, high, 4)
    else:
        head = np.array([[-0.5 * w, 0.0], [0.5 * w, 0.0], [0.5 * w, 0.55 * high], [0.0, high], [-0.5 * w, 0.55 * high]])
    line = chain + _mitre(chain, closed) * out
    line = np.vstack([line, line[:1]]) if closed else line
    p, t = [], []
    for a, b in zip(line[:-1], line[1:]):
        length = math.hypot(*(b - a))
        count = max(int((length - 0.3 + gap) // (w + gap)), 0)
        for i in range(count):
            p.append(a + (b - a) * (i + 0.5) / count), t.append((b - a) / length)
    if not p:
        return
    p, t = np.array(p), np.array(t)
    n, k = np.column_stack([t[:, 1], -t[:, 0]]), len(head)

    def put(shift: float) -> np.ndarray:                       # (merlons, k, 3)
        xy = p[:, None] + t[:, None] * head[None, :, :1] + (n * shift)[:, None]
        return np.concatenate([xy, np.broadcast_to(z + head[None, :, 1:], (len(p), k, 1))], axis=2)

    front, back = put(0.0), put(-depth)
    fan = np.array([[0, i, i + 1] for i in range(1, k - 1)])
    faces = [front[:, fan].reshape(-1, 3, 3), back[:, fan[:, ::-1]].reshape(-1, 3, 3)]
    j = np.arange(1, k)                                       # every side but the foot
    a, b, c, d = front[:, j], back[:, j], back[:, (j + 1) % k], front[:, (j + 1) % k]
    faces += [np.stack([a, b, c], axis=2).reshape(-1, 3, 3), np.stack([a, c, d], axis=2).reshape(-1, 3, 3)]
    add_triangles(mb, np.concatenate(faces), mat)


def _label(at: _Local, c: dict, x: float, y: float, foot: float, bare: str) -> None:
    """The frame round the outer arch, out to x on both sides: two uprights and a lintel, `label` = inner half width,
    foot of the lintel, its height, how far it stands out; a star in each corner over the arch. `bare`: the ends (w,
    e) nothing covers."""
    half, z, high, out = (float(v) for v in c["label"])
    trim = str(c["trim"])
    at.boxes(trim, [(half, x, y, y + out, foot, z)], "wn" + bare.replace("w", ""))
    at.boxes(trim, [(-x, -half, y, y + out, foot, z)], "en" + bare.replace("e", ""))
    at.boxes(trim, [(-x, x, y, y + out, z, z + high)], "ntu" + bare)
    sx, sz, r = (float(v) for v in c["star"])
    t = np.arange(17) * math.pi / 8                                     # two squares laid over each other
    rr = np.where(np.arange(17) % 2 == 0, r, r * math.cos(math.pi / 4) / math.cos(math.pi / 8))
    star = np.column_stack([rr * np.cos(t), rr * np.sin(t)])
    for v in (sx, -sx):
        at.face(str(c["tones"][1]), Polygon(star + [v, sz]), y + 0.07, 1.0)
        at.tube(str(c["tones"][1]), star + [v, sz], y, y + 0.07, out=True, middle=(v, sz))


def _leaves(at: _Local, spec: dict, xh: float, y0: float, z0: float) -> None:
    """The two studded leaves, open against the walls of the hall (x = -xh and xh), from y0 outward: iron straps, and
    on the wood between them rows of big nails, each row shifted by half a step."""
    long, high, thick = (float(v) for v in spec["leaf"])
    wood, iron, stud = (str(spec[k]) for k in ("wood", "iron", "stud"))
    straps, rows, n = (int(v) for v in spec["nails"])
    fine, at.mb.fine = at.mb.fine, True                       # nails of a few centimeters: never on the tile's grid
    level = np.linspace(z0 + 0.25, high - 0.25, straps)
    gaps = np.diff(level)[:, None] * (np.arange(rows) + 1.0) / (rows + 1.0)
    z = np.repeat((level[:-1, None] + gaps).ravel(), n)
    y = y0 + (np.tile(np.arange(n), len(z) // n) + 0.25 + 0.5 * (np.arange(len(z)) // n % 2)) * long / n
    for side, inner in ((1.0, "w"), (-1.0, "e")):
        x = side * (xh - 0.06)
        face = x - side * thick
        at.boxes(wood, [(min(x, face), max(x, face), y0, y0 + long, z0, high)], inner + "nst")
        strap = face - side * 0.03
        at.boxes(iron, [(min(face, strap), max(face, strap), y0 + 0.02, y0 + long - 0.02, v - 0.07, v + 0.07)
                        for v in level], inner + "nsut")
        c = np.column_stack([np.full(len(z), face), y, z])
        r, tip = 0.075, c - [side * 0.06, 0.0, 0.0]
        ring = [c + [0.0, dy * r, dz * r] for dy, dz in ((-1, 0), (0, -1), (1, 0), (0, 1))]
        for a, b in zip(ring, ring[1:] + ring[:1]):
            at.faces(stud, np.stack([a, b, tip], axis=1), 0.5 * (a + b) - c - [side * 0.1, 0.0, 0.0])
    at.mb.fine = fine


def _lantern(at: _Local, spec: dict, y: float, top: float) -> None:
    """A six-sided lantern on a rod under the crown of the vault, clear of the way."""
    glow, iron = str(spec["glow"]), str(spec["iron"])
    z0, r = float(spec["lantern"]), 0.17
    t = np.arange(7) * math.pi / 3
    away = np.column_stack([np.cos(t), np.sin(t), np.zeros(7)])
    ring = lambda k, z: away * k * r + [0.0, y, z]
    out = away[:-1] + away[1:]
    fine, at.mb.fine = at.mb.fine, True
    glass, hood = (ring(1.0, z0), ring(1.0, z0 + 0.5)), ring(1.3, z0 + 0.5)
    at.faces(glow, np.stack([glass[0][:-1], glass[0][1:], glass[1][1:], glass[1][:-1]], axis=1), out)
    for a, z, up in ((hood, z0 + 0.72, 1.0), (hood, z0 + 0.5, -1.0), (glass[0], z0 - 0.1, -1.0)):   # hood, bottom
        at.faces(iron, np.stack([a[:-1], a[1:], np.broadcast_to([0.0, y, z], (6, 3))], axis=1), (0.0, 0.0, up))
    at.boxes(iron, [(-0.012, 0.012, y - 0.012, y + 0.012, z0 + 0.65, top)], "nsew")
    at.mb.fine = fine


def _rail(out: float, depth: float, deck: float, breast: float) -> list:
    """The profile of a parapet `breast` m high and `depth` m thick, its face `out` m before the line."""
    return [(out, deck), (out, deck + breast), (out - depth, deck + breast), (out - depth, deck)]


def _masonry(mb: MeshBuilder, a: np.ndarray, b: np.ndarray, s: np.ndarray, z0: float, z1: float, mat: str,
             stage: tuple | None = None) -> None:
    """Upright faces over the lines a -> b (k, 2), whose outside is on their right, from z0 to z1. The stone's picture
    starts at s along the wall and at 0 m. With `stage` = (height, width of a block) it is moved by some whole blocks
    every so many meters up, so that its darker stones never stand in columns up a tall wall."""
    d = b - a
    length = np.hypot(d[:, 0], d[:, 1])
    n = np.column_stack([d[:, 1], -d[:, 0], np.zeros(len(d))]) / length[:, None]
    tris = (np.arange(len(a)) * 4)[:, None, None] + np.array([[0, 1, 2], [0, 2, 3]])[None]
    high, block = (float(v) for v in stage or (1e6, 0.0))
    for k in range(math.floor(z0 / high + 1e-6), math.ceil(z1 / high - 1e-6)):
        lo, hi, u = max(z0, k * high), min(z1, (k + 1) * high), s + block * _SHIFTS[k % len(_SHIFTS)]
        corners = ((a, u, lo), (b, u + length, lo), (b, u + length, hi), (a, u, hi))
        pos = np.stack([np.column_stack([p, np.full(len(p), z)]) for p, _, z in corners], axis=1)
        uv = np.stack([np.column_stack([v, np.full(len(v), -z)]) for _, v, z in corners], axis=1)
        mb.add(mat, pos.reshape(-1, 3), np.repeat(n, 4, axis=0), uv.reshape(-1, 2), tris)


def _moulding(mb: MeshBuilder, chain: np.ndarray, closed: bool, profile: list, mat: str, ends=(True, True)) -> None:
    """The faces a profile sweeps along a line whose outside is on its right, mitred at its corners. The profile is
    [(meters out of the line, height)] from its lowest point over the front to the back; `ends`: close the two
    ends of an open line."""
    m = _mitre(chain, closed)
    a, m = (np.vstack([v, v[:1]]) if closed else v for v in (chain, m))
    s = np.concatenate([[0.0], np.cumsum(np.hypot(*np.diff(a, axis=0).T))])
    k = len(a) - 1
    for (d0, z0), (d1, z1) in zip(profile, profile[1:]):
        lo, hi = (np.column_stack([a + m * d, np.full(k + 1, z)]) for d, z in ((d0, z0), (d1, z1)))
        q = np.stack([lo[:-1], lo[1:], hi[1:], hi[:-1]], axis=1)
        n = np.cross(q[:, 2] - q[:, 0], q[:, 3] - q[:, 1])
        n /= np.maximum(np.linalg.norm(n, axis=1), 1e-12)[:, None]
        v = -z0 - math.copysign(math.hypot(d1 - d0, z1 - z0), z1 - z0)
        u = np.stack([s[:-1], s[1:], s[1:], s[:-1]], axis=1)
        uv = np.stack([u, np.broadcast_to([-z0, -z0, v, v], (k, 4))], axis=2)
        mb.add(mat, q.reshape(-1, 3), np.repeat(n, 4, axis=0), uv.reshape(-1, 2),
               (np.arange(k) * 4)[:, None, None] + np.array([[0, 1, 2], [0, 2, 3]])[None])
    if closed:
        return
    for i, j, shut in ((0, 1, ends[0]), (-1, -2, ends[1])):
        if shut:
            t = triangulate(Polygon(profile))
            away = np.append(a[i] - a[j], 0.0)
            pos = np.concatenate([a[i] + t[:, :, :1] * m[i], t[:, :, 1:]], axis=2)
            n = away / np.linalg.norm(away)
            if len(t) and np.dot(np.cross(pos[0, 1] - pos[0, 0], pos[0, 2] - pos[0, 0]), n) < 0:
                pos = pos[:, ::-1]
            pos = pos.reshape(-1, 3)
            mb.add(mat, pos, np.tile(n, (len(pos), 1)), np.column_stack([t[:, :, 0].reshape(-1), -pos[:, 2]]),
                   np.arange(len(pos)).reshape(-1, 3))
