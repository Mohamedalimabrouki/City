"""The mosques, drawn from their plan records with the style's `[mosque]` table.

A great mosque (a city's or a village's, and the kasbah's: `city.medina.mosque_complex`) is three buildings in a
row: a prayer hall, a court behind it and a minaret in the middle of the court's entrance side, where the souks
arrive. The small ones of the quarters are a hall with a minaret in one corner. The plan gives footprints and
heights; this module gives them the language of the great mosques of Tunis and Kairouan (none of them copied, and
nothing written on them): calm lime-washed walls, and a few rich places where one goes in or looks up.

  court     open portals on both sides of the minaret with steps up to the court's floor, galleries of horseshoe
            arches on old columns round it, a basin or a sundial, a wide high arch before the hall's door
  hall      studded doors under arch stones of two tones, buttresses, small high windows closed by pierced
            stucco, merlons, vaulted naves, ribbed domes on drums before the mihrab and over the court's great arch
  minaret   a calm shaft, a net of diamonds (or blind arches) in relief, a gallery with open arches, a lantern
            under a green pyramid or ribbed dome

Each building is drawn by the tile holding its center, so the three may be drawn apart: `Site` works out their
common frame and levels from the whole group every time, and they meet. The court's floor lies just over the
highest ground under it, the walls go down to 0.6 m under the lowest. Nothing stands more than 0.6 m out of a
footprint. `mosque_far` draws the same outline with few faces for the lod1 tiles. UVs are meters.
"""
from __future__ import annotations

import math
from typing import NamedTuple

import numpy as np
import shapely
from shapely.geometry import Point, Polygon, box
from shapely.geometry.polygon import orient

from ..city.geo import polygons
from ..city.landmarks import Frame
from ..rng import stream, weighted
from .builder import MeshBuilder, add_arch, add_dome, add_quads, add_walls, extrude, regular_polygon
from .landmarks import _box, _cap, _face, _plane, _pyramid

KINDS = frozenset({"mosque_hall", "mosque_court", "minaret"})
TILT = math.radians(22.0)     # a horseshoe arch goes on this far below its center on each side
SWELL = 0.06                  # meters a minaret stands proud of its footprint: never in one plane with a wall beside it
LOW = 1.9                     # meters from a court's floor to the springing of its arches, at least
CORE = 4.4                    # a minaret wider than this has the core of its stair in the middle of its gallery
OPEN = (None, None)           # a stretch of a wall from corner to corner


class Wall(NamedTuple):
    """One wall of an outline: its frame (origin at the middle of its outer face), half its length, and the tangent
    of half the turn at its start and end, by which a line d m inside the wall is shorter there."""
    fr: Frame
    half: float
    m0: float
    m1: float


def mosque_table(style: dict) -> dict:
    """The style's `[mosque]` table with the bearing the mosques face, or {} (then the plain shapes stay)."""
    return {**style["mosque"], "qibla": style.get("qibla_bearing", 90.0)} if style.get("mosque") else {}


def mosque_group(buildings: list, k: int) -> tuple:
    """(hall, court or None, minaret or None) of the mosque building k belongs to: the planner lists them one after
    the other. A building of these kinds without a hall before it gives (None, None, None)."""
    first = k
    while first > 0 and buildings[first].kind in KINDS and buildings[first].kind != "mosque_hall":
        first -= 1
    if buildings[first].kind != "mosque_hall":
        return None, None, None
    parts = {"mosque_hall": buildings[first]}
    for b in buildings[first + 1:first + 3]:
        if b.kind not in KINDS or b.kind in parts:
            break
        parts[b.kind] = b
    return parts["mosque_hall"], parts.get("mosque_court"), parts.get("minaret")


def mosque_mesh(mb: MeshBuilder, b, group: tuple, height_fn, cfg: dict, seed: int = 0, kept=(), streets=None) -> None:
    """Building b of a mosque's `group`. `kept`: what hangs or stands on its walls (`kept_spots`), clear of which every
    gate, window and buttress stays; `streets`: an STRtree of street lines, for a small one's door."""
    site = Site(group, height_fn, cfg, seed, kept)
    if b.kind == "minaret":
        _minaret(mb, site)
    elif b.kind == "mosque_court":
        _court(mb, site, kept)
    elif site.court is not None:
        _hall(mb, site, kept)
    else:
        _small_hall(mb, site, kept, streets)


def kept_spots(dresser, street_tree, group: tuple) -> list:
    """[(x, y, reach, height)] of the wall fountains, ropes and rooms over the alleys that the dressing puts at a
    mosque's walls (the same calls the tile makes, so the same places); `height`: how high the wall must be for it,
    -inf for a fountain, which stands on the ground."""
    if dresser is None:
        return []
    outline = shapely.union_all([b.footprint for b in group if b is not None])
    near = outline.buffer(2.0)
    out = [(float(p.x), float(p.y), dresser.kit.pieces[p.piece].width / 2 + 0.35, -math.inf)
           for p in dresser.squares().items() if near.contains(Point(p.x, p.y))]
    for k in street_tree.query(outline, predicate="dwithin", distance=9.0) if street_tree is not None else ():
        for span in dresser.spans(int(k), outline.buffer(9.0)):
            room = span.kind == "sabat"
            reach = span.depth / 2 + 0.3 if room else 0.6
            out += [(float(x), float(y), reach, float(span.top if room else z + 0.6)) for x, y, z in (span.a, span.b)
                    if near.contains(Point(x, y))]
    return sorted(set(out))


def mosque_view(plan, height_fn, cfg: dict) -> dict | None:
    """The viewer's camera spot in the court of a city's largest mosque: from beside the minaret, the arcades and the
    prayer hall's front with its great arch and dome ahead. None without a court or without the table."""
    courts = [k for k, b in enumerate(plan.buildings) if b.kind == "mosque_court"]
    if not courts or not cfg:
        return None
    k = max(courts, key=lambda k: (plan.buildings[k].footprint.area, -k))
    site = Site(mosque_group(plan.buildings, k), height_fn, cfg)
    eye, look = site.fr.xy(-0.3 * site.w, site.gallery + 1.0), site.fr.xy(0.05 * site.w, site.front)
    return {name: [round(float(p[0]), 1), round(float(p[1]), 1), round(site.floor + up, 1)]
            for name, p, up in (("cam", eye, 1.7), ("look", look, 4.8))}


def mosque_lamps(b, group: tuple, height_fn, cfg: dict, seed: int = 0, kept=()) -> list:
    """[(x, y, z, yaw, scale)] of the hooks of the glass lamps in building b of a mosque's `group`: the court's and those in
    the gallery of a minaret."""
    lamps = {"mosque_court": _court_lamps, "minaret": _gallery_lamps}.get(b.kind)
    if lamps is None or not cfg.get("lamp"):
        return []
    return [(float(x), float(y), float(z), math.atan2(-fr.n[1], -fr.n[0]), float(k))
            for fr, s, d, z, k in lamps(Site(group, height_fn, cfg, seed, kept)) for x, y in fr.xy(np.atleast_1d(s), d)]


def _court_lamps(site: Site) -> list:
    """[(frame, s, d, z, scale)]: in the crown of every `every`th arch of the arcades, counted from the middle of each
    side, and of the great arch before the hall's door, a large one."""
    lamp, out = site.cfg["lamp"], []
    sides, spring, impost = _arcades(site)
    rise, (wide, most) = (1.0 + math.sin(TILT)) / (2.0 * math.cos(TILT)), (float(v) for v in lamp["scale"])
    for fr, _half, _gap, runs in sides:
        s, w = np.concatenate([run[2] for run in runs]), runs[0][3]
        nth = np.round((np.abs(s) - np.abs(s).min()) / (w + impost)).astype(int)
        out.append((fr, s[nth % int(lamp["every"]) == 0], site.arcade / 2, spring + rise * w, min(max(w / wide, 1.0), most)))
    front = _frame(site.fr.xy(0.0, site.front - site.gallery), -site.fr.n)
    middle = 0.5 * (site.arcade - float(site.cfg["hall"]["porch_proud"]))
    return out + [(front, 0.0, middle, site.floor + _great_arch(site)[1], lamp["great"])]


def _gallery_lamps(site: Site) -> list:
    """The same for a minaret: behind an arch of each side of its gallery, or in the middle of a small one."""
    top, m = site.tower_top, site.cfg["minaret"]
    walls = _walls(_ring(site.tower.footprint.buffer(SWELL, join_style="mitre")))
    middles, w, sill, crown = _arches(walls[0].half, top - float(m["tiers"][2]) * site.tower.height, top, m)
    k = min(w / 0.9, (crown - sill) / 1.5, float(site.cfg["lamp"]["great"]))
    z, side = min(crown - 0.25 * (crown - sill) + 0.85 * k, top - 0.4), 2 * walls[0].half
    if side <= CORE:
        return [(walls[0].fr, 0.0, side / 2, z, k)]
    return [(wall.fr, middles[len(middles) // 2], 0.22 * side, z, k) for wall in walls]


def ways_in(plan, height_fn, cfg: dict) -> list:
    """The ways into the court of a city's largest mosque, one through each portal beside the minaret: [(points, look)],
    points [(x, y)] from the street before the steps to a place in the court with the hall's front ahead, `look` the
    (x, y, z) one looks at there. (Where something hangs at the wall, the tile moves a portal to the next arch.)"""
    courts = [k for k, b in enumerate(plan.buildings) if b.kind == "mosque_court"]
    if not courts or not cfg:
        return []
    k = max(courts, key=lambda k: (plan.buildings[k].footprint.area, -k))
    site = Site(mosque_group(plan.buildings, k), height_fn, cfg)
    look = (*site.fr.xy(0.0, site.front), site.floor + 5.5)
    out = []
    for s, _w in _portals(site):
        spots = [(s, -2.4), (s, 0.5 * site.gallery), (s, site.gallery + 1.6), (0.72 * s, site.gallery + 0.3 * (site.front - site.gallery))]
        out.append(([tuple(float(v) for v in site.fr.xy(*spot)) for spot in spots], tuple(float(v) for v in look)))
    return out


# --- frame, sizes and levels ----------------------------------------------------------------------------

def _fit(spec, w: float) -> float:
    """[share, least, most]: that share of `w`, kept within [least, most]."""
    return float(min(max(float(spec[0]) * w, float(spec[1])), float(spec[2])))


def _frame(o, out) -> Frame:
    """The frame of a wall: `o` a point on its outer face, `out` the direction it faces."""
    return Frame({"x": float(o[0]), "y": float(o[1]), "yaw": math.atan2(out[1], out[0])})


def _ring(poly: Polygon) -> np.ndarray:
    return np.asarray(orient(poly, sign=1.0).exterior.coords)[:-1, :2]


def _walls(ring: np.ndarray) -> list:
    """The walls of a closed counter-clockwise ring."""
    e = np.roll(ring, -1, axis=0) - ring
    size = np.hypot(e[:, 0], e[:, 1])
    e = e / size[:, None]
    before = np.roll(e, 1, axis=0)
    turn = np.arctan2(before[:, 0] * e[:, 1] - before[:, 1] * e[:, 0], (before * e).sum(axis=1))
    m = np.tan(turn / 2)
    mid = (ring + np.roll(ring, -1, axis=0)) / 2
    return [Wall(_frame(mid[i], (e[i, 1], -e[i, 0])), size[i] / 2, m[i], m[(i + 1) % len(m)]) for i in range(len(m))]


class Site:
    """What the buildings of one mosque share: its frame `fr` (s across it, d from the entrance toward the qibla), its
    width `w` and depth `deep`, where the hall begins (`front`), and its levels."""

    def __init__(self, group: tuple, height_fn, cfg: dict, seed: int = 0, kept=()):
        self.hall, self.court, self.tower = group
        self.cfg, self.height, self.seed = cfg, height_fn, seed
        center = np.array(self.hall.footprint.centroid.coords[0])
        self.key = (int(round(center[0])), int(round(center[1])))
        bearing = math.radians(90.0 - float(cfg.get("qibla", 90.0)))
        n = np.array([math.cos(bearing), math.sin(bearing)])
        if self.court is not None:
            n = center - np.array(self.court.footprint.centroid.coords[0])
            n /= np.hypot(*n)
        u = np.array([n[1], -n[0]])
        parts = [b for b in group if b is not None]
        every = np.vstack([_ring(b.footprint) for b in parts]) - center
        s, d = every @ u, every @ n
        self.qibla, self.turn = n, math.atan2(n[1], n[0])
        self.fr = _frame(center + u * (s.min() + s.max()) / 2 + n * d.min(), -n)
        self.w, self.deep = float(np.ptp(s)), float(np.ptp(d))
        self.front = float(((_ring(self.hall.footprint) - center) @ n).min() - d.min())
        self.levels({b.kind: self._spread(b.footprint) for b in parts}, {b.kind: self._least(b, kept) for b in parts})
        self.teeth = [float(v) for v in cfg["teeth" if self.court is not None else "teeth_small"]]
        if self.court is not None:
            self.sizes()
            scale = _fit(cfg["teeth_scale"], self.w)
            self.teeth[:4] = [v * scale for v in self.teeth[:4]]

    def _spread(self, poly: Polygon) -> tuple:
        """(lowest, highest) ground under a footprint: along its outline and on a grid inside it."""
        full = Polygon(poly.exterior)
        x0, y0, x1, y1 = full.bounds
        gx, gy = np.meshgrid(np.arange(x0, x1, 3.0), np.arange(y0, y1, 3.0))
        inside = shapely.contains_xy(full, gx, gy)
        pts = np.vstack([shapely.get_coordinates(shapely.segmentize(full.exterior, 1.0)),
                         np.column_stack([gx[inside], gy[inside]])])
        z = np.asarray(self.height(pts[:, 0], pts[:, 1]), dtype=np.float64)
        return float(z.min()), float(z.max())

    def _least(self, b, kept) -> float:
        """How high the walls of b must be at least, for what hangs on them."""
        return max((z for x, y, _, z in kept if b.footprint.distance(Point(x, y)) < 1.0), default=-math.inf)

    def levels(self, ground: dict, least: dict) -> None:
        """The heights, from `ground` {kind: (lowest, highest) ground} and `least` {kind: `_least`}."""
        cfg, hall = self.cfg, self.hall
        high = ground["mosque_hall"][1]
        self.foot = min(g[0] for g in ground.values()) - 0.6
        self.high = {kind: g[1] for kind, g in ground.items()}
        self.floor = ground["mosque_court" if self.court is not None else "mosque_hall"][1] + float(cfg["floor"])
        self.hall_top = high + hall.height
        if self.court is not None:
            base, share = cfg["court"]["height"]
            self.ring_top = max(self.floor + float(base) + float(share) * self.w, least["mosque_court"])
            self.hall_top = max(self.floor + hall.height, high + min(hall.height, float(cfg["least"])),
                                least["mosque_hall"])
        if self.tower is not None:
            corners = _ring(self.tower.footprint)
            self.tower_top = float(np.max(self.height(corners[:, 0], corners[:, 1]))) + self.tower.height
            t = (corners - self.fr.o) @ np.column_stack([self.fr.u, self.fr.n])
            self.tower_box = box(t[:, 0].min(), t[:, 1].min(), t[:, 0].max(), t[:, 1].max())

    def sizes(self) -> None:
        """The court's parts: galleries, walls, arcades, the porch in the middle of the hall's front."""
        c, h, w = self.cfg["court"], self.cfg["hall"], self.w
        self.gallery = min(_fit(c["depth"], w), 0.35 * self.front)
        self.wall, self.arcade = _fit(c["wall"], w), _fit(c["arcade"], w)
        self.roof = self.ring_top - float(self.cfg["rim"])       # over the galleries
        self.ceiling = self.roof - 0.3
        self.porch = _fit(h["porch"], w) / 2
        self.yard = box(self.gallery - w / 2, self.gallery, w / 2 - self.gallery, self.front - self.gallery)
        self.drawn_tower = self.tower_box.buffer(SWELL, join_style="mitre") if self.tower is not None else Polygon()

    def dome(self, i: int) -> tuple:
        """(radius, material) of a great hall's dome: 0 before the mihrab, -1 over the court's great arch."""
        h, (_, _, r, mat) = self.cfg["hall"], self.hall.domes[i]
        return max(float(h["domes"][i]) * r, float(h["domes_least"][i])), mat

    def rng(self, *purpose) -> np.random.Generator:
        return stream(self.seed, "mosque", *self.key, *purpose)

    def ground(self, fr: Frame, s0: float, s1: float, d0: float, d1: float) -> tuple:
        """(lowest, highest) ground on the rectangle [s0, s1] x [d0, d1] of a wall's frame."""
        s, d = np.meshgrid(np.linspace(s0, s1, 5), np.linspace(d0, d1, 3))
        p = fr.xy(s.ravel(), d.ravel())
        z = np.asarray(self.height(p[:, 0], p[:, 1]), dtype=np.float64)
        return float(z.min()), float(z.max())

    def cap(self, mb: MeshBuilder, plan, z: float, mat: str, up: bool = True) -> None:
        """A level surface: `plan` a polygon in the mosque's own (s, d)."""
        for poly in polygons(shapely.transform(plan, lambda sd: self.fr.xy(sd[:, 0], sd[:, 1]))):
            _cap(mb, orient(poly, sign=1.0), z, mat, up)


# --- shapes on a wall ---------------------------------------------------------------------------------------

def _faces(mb: MeshBuilder, fr: Frame, d: float, shape, mat: str, out: float = -1.0) -> None:
    for poly in polygons(shape):
        _face(mb, fr, d, poly, mat, out)


def _solid(fr: Frame, s, d, z) -> np.ndarray:
    """World points of the frame's (s, d) at heights z."""
    return np.concatenate([fr.xy(s, d), np.asarray(z, dtype=np.float64)[..., None]], axis=-1)


def _soft(n: np.ndarray, least: float = 0.76) -> tuple:
    """The normals at the start and the end of every piece of a line with the piece normals `n`: shared where two
    pieces meet at less than 40 degrees (their cosine above `least`), so that the bend is shaded round."""
    round_ = (n[1:] * n[:-1]).sum(axis=1) > least
    mean = n[1:] + n[:-1]
    mean /= np.maximum(np.hypot(mean[:, 0], mean[:, 1]), 1e-9)[:, None]
    n0, n1 = n.copy(), n.copy()
    n0[1:][round_], n1[:-1][round_] = mean[round_], mean[round_]
    return n0, n1


def _sweep(mb: MeshBuilder, wall: Wall, profile, mat: str, parts=(OPEN,), caps: bool = False) -> None:
    """A moulding along a wall: `profile` [(d, z)] from its foot up, mitred at the wall's corners; `parts`
    [(s0, s1)] the stretches where it runs (None: the wall's own end), their ends closed with `caps`."""
    pro = np.asarray(profile, dtype=np.float64)
    step = np.diff(pro, axis=0)
    quads, toward = [], []
    for a, b in parts:
        s0 = -wall.half + pro[:, 0] * wall.m0 if a is None else np.full(len(pro), float(a))
        s1 = wall.half - pro[:, 0] * wall.m1 if b is None else np.full(len(pro), float(b))
        p, q = _solid(wall.fr, s0, pro[:, 0], pro[:, 1]), _solid(wall.fr, s1, pro[:, 0], pro[:, 1])
        quads.append(np.stack([p[:-1], q[:-1], q[1:], p[1:]], axis=1))
        toward.append(np.column_stack([-step[:, 1:] * wall.fr.n, step[:, 0]]))
        for at, ring, out in ((a, p, -1.0), (b, q, 1.0)):
            if caps and at is not None:
                tris = np.array([[0, i, i + 1] if out < 0 else [0, i + 1, i] for i in range(1, len(pro) - 1)])
                mb.add(mat, ring, np.tile([*(wall.fr.u * out), 0.0], (len(ring), 1)),
                       np.column_stack([pro[:, 0], -pro[:, 1]]), tris)
    add_quads(mb, mat, np.concatenate(quads), np.concatenate(toward))


def _reveal(mb: MeshBuilder, fr: Frame, line, d0: float, d1: float, mat: str) -> None:
    """The faces of a cut from depth d0 to d1 along `line`, (s, z) points with the open side on their left; bends of
    less than 40 degrees are shaded round."""
    p = np.asarray(line, dtype=np.float64)
    e = np.diff(p, axis=0)
    size = np.hypot(e[:, 0], e[:, 1])
    n0, n1 = _soft(np.column_stack([-e[:, 1], e[:, 0]]) / size[:, None])
    k, run = len(e), np.concatenate([[0.0], np.cumsum(size)])
    s = np.stack([p[:-1, 0], p[1:, 0], p[1:, 0], p[:-1, 0]], axis=1)
    z = np.stack([p[:-1, 1], p[1:, 1], p[1:, 1], p[:-1, 1]], axis=1)
    pos = _solid(fr, s, np.tile([d0, d0, d1, d1], (k, 1)), z)
    side = np.stack([n0, n1, n1, n0], axis=1)
    nrm = np.concatenate([side[:, :, :1] * fr.u, side[:, :, 1:]], axis=2)
    along = np.stack([run[:-1], run[1:], run[1:], run[:-1]], axis=1)
    uv = np.stack([np.tile([d0, d0, d1, d1], (k, 1)), -along], axis=2)
    tris = (np.arange(k) * 4)[:, None, None] + np.array([[0, 1, 2], [0, 2, 3]])
    mb.add(mat, pos.reshape(-1, 3), nrm.reshape(-1, 3), uv.reshape(-1, 2), tris)


def _head(w: float, crown: float, segs: int, tilt: float = TILT) -> tuple:
    """(line, center height, radius) of a horseshoe arch `w` m wide between its feet with its crown at `crown`: the
    line runs from the right foot up and over to the left one."""
    r = w / 2 / math.cos(tilt)
    t = np.linspace(-tilt, math.pi + tilt, segs + 1)
    return np.column_stack([r * np.cos(t), crown - r + r * np.sin(t)]), crown - r, r


def _block(mb: MeshBuilder, fr: Frame, a: float, b: float, d0: float, d1: float, z0: float, z1: float,
           mat: str) -> None:
    """The sides and the top of something standing out of a wall, from depth d0 to d1 (its front is drawn apart)."""
    q = [[(a, d0, z0), (a, d1, z0), (a, d1, z1), (a, d0, z1)], [(b, d0, z0), (b, d1, z0), (b, d1, z1), (b, d0, z1)],
         [(a, d0, z1), (b, d0, z1), (b, d1, z1), (a, d1, z1)]]
    q = np.array(q)
    add_quads(mb, mat, _solid(fr, q[..., 0], q[..., 1], q[..., 2]),
              np.array([[*-fr.u, 0.0], [*fr.u, 0.0], [0.0, 0.0, 1.0]]))


def _level(mb: MeshBuilder, fr: Frame, s0: float, s1: float, d0: float, d1: float, z: float, mat: str) -> None:
    """A level rectangle seen from above."""
    q = _solid(fr, np.array([[s0, s1, s1, s0]]), np.array([[d0, d0, d1, d1]]), np.full((1, 4), z))
    add_quads(mb, mat, q, np.array([[0.0, 0.0, 1.0]]))


def _step(mb: MeshBuilder, fr: Frame, s: float, w: float, d0: float, d1: float, foot: float, sill: float,
          mat: str) -> None:
    """The stone step before a gate `w` m wide: its front, its ends and its top."""
    a, b = s - w / 2 - 0.25, s + w / 2 + 0.25
    q = np.array([[(a, d0), (b, d0)], [(a, d0), (a, d1)], [(b, d0), (b, d1)]])
    sd = np.concatenate([q, q[:, ::-1]], axis=1)
    add_quads(mb, mat, _solid(fr, sd[..., 0], sd[..., 1], np.tile([foot, foot, sill, sill], (3, 1))),
              np.array([[*-fr.n, 0.0], [*-fr.u, 0.0], [*fr.u, 0.0]]))
    _level(mb, fr, a, b, d0, d1, sill, mat)


def _studs(mb: MeshBuilder, fr: Frame, at, d: float, r: float, mat: str) -> None:
    """Nail heads on a door at depth d: small pyramids round the (s, z) points `at`."""
    at = np.asarray(at, dtype=np.float64)
    k = len(at)
    shape = np.array([(-r, 0.0, 0.0), (0.0, 0.0, -r), (r, 0.0, 0.0), (0.0, 0.0, r), (0.0, -0.75 * r, 0.0)])
    s, dd, z = at[:, :1] + shape[:, 0], np.tile(d + shape[:, 1], (k, 1)), at[:, 1:] + shape[:, 2]
    lean = shape / r + [0.0, -0.8, 0.0]
    lean /= np.linalg.norm(lean, axis=1)[:, None]
    nrm = np.column_stack([lean[:, :1] * fr.u + lean[:, 1:2] * fr.n, lean[:, 2]])
    tris = np.array([[0, 1, 4], [1, 2, 4], [2, 3, 4], [3, 0, 4]])
    mb.add(mat, _solid(fr, s, dd, z).reshape(-1, 3), np.tile(nrm, (k, 1)), np.stack([s, -z], axis=2).reshape(-1, 2),
           np.arange(k)[:, None, None] * 5 + tris)


def _gate(mb: MeshBuilder, site: Site, fr: Frame, s: float, foot: float, sill: float, size: tuple, depth: float,
          leaf: bool = True, step: bool = True, stones: int = 0) -> Polygon:
    """A gate at `s` in a wall's plane: a stone block standing out round a horseshoe arch of two-tone stones (`size`:
    width, height over the sill), the reveal `depth` m into the wall, a level sill with a step before it, and
    studded leaves (or none: an open passage). Returns the block's outline, which the wall leaves out."""
    cfg = site.cfg
    g, (w, h) = cfg["gate"], size
    jamb, proud, segs = float(g["jamb"]) * w, float(g["proud"]), stones or int(g["stones"])
    head, zc, r = _head(w, h, segs)
    head, c = head + [s, sill], np.array([s, sill + zc])
    band = 0.62 * jamb
    rim = c + (head - c) * (r + band) / r
    block = box(s - w / 2 - jamb, foot, s + w / 2 + jamb, sill + h + band + 0.3 * jamb)
    cut = Polygon(np.vstack([[s + w / 2, sill], head[0], rim, head[-1], [s - w / 2, sill]]))
    _faces(mb, fr, -proud, block.difference(cut), cfg["stone"])
    a, b = _plane(fr, -proud, head), _plane(fr, -proud, rim)
    stones = np.stack([a[:-1], a[1:], b[1:], b[:-1]], axis=1)
    for i, tone in enumerate(cfg["tones"]):
        add_quads(mb, tone, stones[i::2].copy(), np.tile([*-fr.n, 0.0], (len(stones[i::2]), 1)))
    _block(mb, fr, block.bounds[0], block.bounds[2], -proud, 0.0, foot, block.bounds[3], cfg["stone"])
    line = np.vstack([[s + w / 2, sill], head, [s - w / 2, sill]])
    _reveal(mb, fr, line, -proud, depth, cfg["stone"])
    if step:
        reach = proud + float(g["step"])
        _step(mb, fr, s, w, -reach, -proud, foot, sill, cfg["stone"])
        _level(mb, fr, s - w / 2, s + w / 2, -proud, depth, sill, cfg["stone"])
    if leaf:
        _faces(mb, fr, depth, Polygon(line), cfg["door"])
        _leaf_iron(mb, fr, s, sill, w, h - r - 0.1, depth, cfg)
    return block


def _leaf_iron(mb: MeshBuilder, fr: Frame, s: float, sill: float, w: float, high: float, d: float, cfg: dict) -> None:
    """The joint between two leaves and their rows of nails, up to `high` m over the sill."""
    g = cfg["gate"]
    _faces(mb, fr, d - 0.03, box(s - 0.03, sill, s + 0.03, sill + high + 0.35 * w), cfg["stud"])
    rows = max(2, int(round(high / float(g["nails"]))))
    z = sill + high * (np.arange(rows) + 0.6) / rows
    at = np.array([(s + a * w, b) for b in z for a in (-0.38, -0.14, 0.14, 0.38)])
    _studs(mb, fr, at, d, float(g["nail"]), cfg["stud"])


def _window(mb: MeshBuilder, site: Site, fr: Frame, s: float, z: float, size) -> Polygon:
    """A round-headed window with its foot at z (`size`: width, height, depth), closed by a screen of pierced
    stucco. Returns its cut in the wall."""
    w, h, deep = (float(v) for v in size)
    head, _, _ = _head(w, h, 4 if w > 0.85 else 3, 0.0)
    line = np.vstack([[w / 2, 0.0], head, [-w / 2, 0.0], [w / 2, 0.0]]) + [0.0, z]
    mid = _frame(fr.xy(s, 0.0), -fr.n)                       # its own frame: the pattern lies even in it
    _reveal(mb, mid, line, 0.0, deep, site.hall.wall)
    _faces(mb, mid, deep, Polygon(line), site.cfg["screen"])
    return Polygon(line + [s, 0.0])


def _buttress(mb: MeshBuilder, fr: Frame, s: float, spec, foot: float, top: float, mat: str, cap: str) -> None:
    """A pier leaning on a wall, its sloping cap ending at `top`."""
    w, deep = float(spec[0]), float(spec[1])
    a, b, low = s - w / 2, s + w / 2, top - 1.6 * deep
    q = np.array([[(a, -deep, foot), (b, -deep, foot), (b, -deep, low), (a, -deep, low)],
                  [(a, -deep, foot), (a, 0.0, foot), (a, 0.0, top), (a, -deep, low)],
                  [(b, -deep, foot), (b, 0.0, foot), (b, 0.0, top), (b, -deep, low)]])
    add_quads(mb, mat, _solid(fr, q[..., 0], q[..., 1], q[..., 2]),
              np.array([[*-fr.n, 0.0], [*-fr.u, 0.0], [*fr.u, 0.0]]))
    q = np.array([[(a, -deep, low), (b, -deep, low), (b, 0.0, top), (a, 0.0, top)]])
    add_quads(mb, cap, _solid(fr, q[..., 0], q[..., 1], q[..., 2]), np.array([[*-fr.n, 1.0]]))


def _spread(wall: Wall, wide: float, gap: float, thick: float, parts) -> np.ndarray:
    """Where the merlons of a wall stand, evenly spread: the last at the wall's end, the first `thick` m in from a
    corner, where the wall before ends with one."""
    at = [np.zeros(0)]
    for a, b in parts:
        s0 = -wall.half + (thick if wall.m0 > 0.0 else 0.0) if a is None else a
        s1 = wall.half if b is None else b
        k = int((s1 - s0 + gap) // (wide + gap))
        if k > 0:
            at.append(np.linspace(s0 + wide / 2, s1 - wide / 2, k) if k > 1 else np.array([(s0 + s1) / 2]))
    return np.concatenate(at)


def _teeth(mb: MeshBuilder, wall: Wall, z: float, spec, thick: float, mat: str, parts=(OPEN,)) -> None:
    """Merlons on a wall's top (`spec`: width at the foot, gap, height, width at the top, height of the shoulders as a
    share): with shoulders round and soft as under many coats of lime, with 0 plain blocks."""
    wide, gap, high, top, shoulder = (float(v) for v in spec)
    at = _spread(wall, wide, gap, thick, parts)
    if not len(at):
        return
    half = [(wide / 2, 0.0)] + ([(wide / 2, shoulder * high)] if shoulder else []) + [(top / 2, high)]
    p = np.array(half + [(-s, h) for s, h in half[::-1]])           # counter-clockwise, seen from the street
    n, lean = len(p), 0.12 * thick * p[:, 1] / high
    shape = np.concatenate([np.column_stack([p[:, 0], d, p[:, 1]]) for d in (lean, thick - lean)])
    s, d = at[:, None] + shape[:, 0], np.tile(shape[:, 1], (len(at), 1))
    pos = _solid(wall.fr, s, d, np.tile(z + shape[:, 2], (len(at), 1)))
    if not shoulder:
        quads = pos[:, [[0, 1, 2, 3], [4, 5, 6, 7], [0, 4, 5, 1], [1, 5, 6, 2], [2, 6, 7, 3]]].reshape(-1, 4, 3)
        u, m = np.array([*wall.fr.u, 0.0]), np.array([*wall.fr.n, 0.0])
        add_quads(mb, mat, quads, np.tile([-m, m, u, [0.0, 0.0, 1.0], -u], (len(at), 1)))
        return
    out = np.column_stack([0.45 * np.sign(p[:, 0]), 0.1 + 0.75 * (p[:, 1] == high)])
    out = np.concatenate([np.column_stack([out[:, :1] * wall.fr.u + side * wall.fr.n, out[:, 1]]) for side in (-1, 1)])
    out /= np.linalg.norm(out, axis=1)[:, None]
    i = np.arange(n - 1)
    fan = np.column_stack([np.zeros(n - 2, dtype=np.int64), i[1:], i[1:] + 1])
    tris = np.concatenate([fan, fan[:, ::-1] + n, np.column_stack([i, i + n, i + n + 1]),
                           np.column_stack([i, i + n + 1, i + 1])])
    mb.add(mat, pos.reshape(-1, 3), np.tile(out, (len(at), 1)), np.stack([s + d, -pos[..., 2]], axis=2).reshape(-1, 2),
           np.arange(len(at))[:, None, None] * 2 * n + tris)


def _points(mb: MeshBuilder, wall: Wall, z: float, spec, thick: float, mat: str, parts=(OPEN,)) -> None:
    """The pointed merlons of a small mosque, each leaning in from all sides to a short ridge (`spec`: width at the
    foot, gap, height, length of the ridge)."""
    wide, gap, high, ridge = (float(v) for v in spec)
    at = _spread(wall, wide, gap, thick, parts)
    a, b, c = wide / 2, ridge / 2, thick / 2
    foot = [(a, 0.0, 0.0), (-a, 0.0, 0.0), (-a, thick, 0.0), (a, thick, 0.0)]
    tip = [(b, c, high), (-b, c, high)]
    shape = np.array([foot[0], tip[0], tip[1], foot[1], foot[2], tip[1], tip[0], foot[3],         # front and back
                      foot[3], tip[0], foot[0], foot[1], tip[1], foot[2]])                        # its two ends
    face = np.repeat([[0.0, -high, c], [0.0, high, c], [high, 0.0, a - b], [-high, 0.0, a - b]], [4, 4, 3, 3], axis=0)
    face /= np.linalg.norm(face, axis=1)[:, None]
    k = len(at)
    sdz = np.tile(shape, (k, 1)) + np.column_stack([np.repeat(at, 14), np.zeros(14 * k), np.full(14 * k, z)])
    nrm = np.column_stack([face[:, :1] * wall.fr.u + face[:, 1:2] * wall.fr.n, face[:, 2]])
    tris = np.array([[0, 1, 2], [0, 2, 3], [4, 5, 6], [4, 6, 7], [8, 9, 10], [11, 12, 13]])
    mb.add(mat, _solid(wall.fr, sdz[:, 0], sdz[:, 1], sdz[:, 2]), np.tile(nrm, (k, 1)),
           np.column_stack([sdz[:, 0] + sdz[:, 1], -sdz[:, 2]]), np.arange(k)[:, None, None] * 14 + tris)


def _crown(mb: MeshBuilder, wall: Wall, top: float, roof: float, thick: float, mat: str, trim: str,
           parts=(OPEN,)) -> None:
    """The top of an outer wall: the parapet's top and inner side down to the roof, a stone course under it."""
    _sweep(mb, wall, [(0.0, top), (thick, top), (thick, roof)], mat, parts)
    course = [(0.0, top - 0.62), (-0.15, top - 0.47), (-0.15, top - 0.3), (0.0, top - 0.3)]
    _sweep(mb, wall, course, trim, parts, caps=True)


def _plinth(mb: MeshBuilder, wall: Wall, spec, foot: float, high: float, mat: str, taken=(), kept=()) -> None:
    """The stone course at a wall's foot, left out where gates and buttresses stand (`taken`: stretches (s0, s1))
    and, its ends closed, behind what stands at the wall (`kept`)."""
    out, top = float(spec[0]), high + float(spec[1])
    parts, at = [], None
    for a, b in sorted([*taken, *kept]):
        if at is None or a > at:
            parts.append((at, a))
        at = b if at is None else max(at, b)
    parts.append((at, None))
    _sweep(mb, wall, [(-out, foot), (-out, top - 0.12), (0.0, top)], mat, parts)
    ends = [(s, way) for part in parts for s, way in zip(part, (-1.0, 1.0)) if any(s in stretch for stretch in kept)]
    if ends:
        d, z = np.array([-out, 0.0, 0.0, -out]), np.array([foot, foot, top, top - 0.12])
        add_quads(mb, mat, np.array([_solid(wall.fr, np.full(4, s), d, z) for s, _ in ends]),
                  np.array([[*wall.fr.u * way, 0.0] for _, way in ends]))


def _free(s: float, half: float, taken: list, slide: float):
    """`s`, or the nearest place within `slide` m where [s - half, s + half] is clear of the `taken` stretches of the
    wall, or None."""
    for k in range(int(slide / 0.25) + 1):
        for at in (s + 0.25 * k, s - 0.25 * k):
            if all(at + half <= a or at - half >= b for a, b in taken):
                return at
    return None


def _on_wall(wall: Wall, kept, standing: bool = False) -> list:
    """The stretches (s0, s1) of a wall that `kept` spots take, or only those `standing` on the ground."""
    out = []
    for x, y, reach, high in kept:
        p = np.array([x, y]) - wall.fr.o
        s, d = float(p @ wall.fr.u), float(p @ wall.fr.n)
        if -2.0 < d < 0.5 and abs(s) < wall.half + reach and not (standing and math.isfinite(high)):
            out.append((s - reach, s + reach))
    return sorted(out)


# --- round things --------------------------------------------------------------------------------------------

def _lathe(mb: MeshBuilder, x: float, y: float, profile, sides: int, mat: str, turn: float = 0.0,
           least: float = 0.76) -> None:
    """A turned body: `profile` [(radius, z)] from the foot up, round about its axis; bends of the profile whose
    cosine is above `least` (40 degrees) are shaded round too."""
    p = np.asarray(profile, dtype=np.float64)
    e = np.diff(p, axis=0)
    n0, n1 = _soft(np.column_stack([e[:, 1], -e[:, 0]]) / np.maximum(np.hypot(e[:, 0], e[:, 1]), 1e-9)[:, None], least)
    t = turn + np.arange(sides) * math.tau / sides
    ring = np.column_stack([np.cos(t), np.sin(t)])
    u = np.minimum(np.arange(sides), sides - np.arange(sides)) * math.tau / sides * p[:, 0].max()
    i, j = np.arange(sides), (np.arange(sides) + 1) % sides
    for k in range(len(e)):
        pos = np.concatenate([np.column_stack([ring * p[a, 0] + [x, y], np.full(sides, p[a, 1])]) for a in (k, k + 1)])
        nrm = np.concatenate([np.column_stack([ring * m[0], np.full(sides, m[1])]) for m in (n0[k], n1[k])])
        uv = np.column_stack([np.tile(u, 2), -pos[:, 2]])
        tris = [np.column_stack([i, j, j + sides]), np.column_stack([i, j + sides, i + sides])]
        keep = [a for a, r in zip(tris, (p[k, 0], p[k + 1, 0])) if r > 1e-6]
        mb.add(mat, pos, nrm, uv, np.concatenate(keep))


def _ribbed(mb: MeshBuilder, x: float, y: float, z: float, r: float, h: float, ribs: int, rings: int, mat: str,
            turn: float = 0.0, deep: float = 0.07) -> None:
    """A gadrooned dome: `ribs` round lobes from the foot to the top (the first at the angle `turn`), sharp valleys
    between them."""
    half = math.pi / ribs
    t = (turn + np.arange(ribs)[:, None] * 2 * half + np.array([-half, 0.0, half]))[None]
    bend = 1.8 * math.atan(deep / half) * np.array([-1.0, 0.0, 1.0])
    phi = np.linspace(0.0, math.pi / 2, rings + 1)[:, None, None]
    reach = r * np.cos(phi) * np.array([1.0 - deep, 1.0, 1.0 - deep])
    pos = np.stack(np.broadcast_arrays(x + reach * np.cos(t), y + reach * np.sin(t), z + h * np.sin(phi)), axis=-1)
    nrm = np.stack(np.broadcast_arrays(np.cos(phi) * np.cos(t + bend) / r, np.cos(phi) * np.sin(t + bend) / r,
                                       np.sin(phi) / h), axis=-1)
    nrm /= np.linalg.norm(nrm, axis=-1, keepdims=True)
    uv = np.stack(np.broadcast_arrays((t - turn) * r, -phi * h), axis=-1)
    at = np.arange(pos[..., 0].size).reshape(pos.shape[:3])
    a, b, c, d = at[:-1, :, :-1], at[:-1, :, 1:], at[1:, :, 1:], at[1:, :, :-1]
    tris = np.concatenate([np.stack([a, b, c], axis=-1).reshape(-1, 3),
                           np.stack([a, c, d], axis=-1)[:-1].reshape(-1, 3)])
    mb.add(mat, pos.reshape(-1, 3), nrm.reshape(-1, 3), uv.reshape(-1, 2), tris)


def _finial(mb: MeshBuilder, x: float, y: float, z: float, size: float, mat: str) -> None:
    """Three balls on a rod (two on a small one), the largest below: no more than a glint on a dome's top."""
    if size < 1.8:
        profile, sides = [(0.05, -0.06), (0.17, 0.27), (0.04, 0.5), (0.11, 0.68), (0.0, 0.95)], 4
    else:
        profile = [(0.05, -0.06), (0.17, 0.27), (0.04, 0.46), (0.12, 0.58), (0.03, 0.7), (0.08, 0.8), (0.0, 1.02)]
        sides = 5
    _lathe(mb, x, y, [(r * size, z + h * size) for r, h in profile], sides, mat, 0.0, -1.0)


def _dome(mb: MeshBuilder, site: Site, x: float, y: float, z: float, r: float, mat: str, spec: dict) -> None:
    """A ribbed dome on a drum with small windows, one rib on each of the drum's sides (one looks toward Mecca),
    standing on a roof at z."""
    cfg, wall, ribs = site.cfg, site.hall.wall, int(spec["ribs"])
    high, low = float(spec["drum"]) * r, r * math.cos(math.pi / ribs)
    off = site.turn + math.pi / ribs
    w = float(spec["light"]) * r
    for i, side in enumerate(_walls(_ring(regular_polygon(x, y, r, ribs, off)))):
        face = box(-side.half, z, side.half, z + high)
        if spec["every"] and i % int(spec["every"]) == 0:
            face = face.difference(_window(mb, site, side.fr, 0.0, z + 0.22 * high, (w, 0.6 * high, 0.05 * r)))
        _faces(mb, side.fr, 0.0, face, wall)
    foot, rise = z + high + 0.14, float(spec["rise"]) * r
    _lathe(mb, x, y, [(low, foot - 0.38), (r + 0.16, foot), (0.9 * low, foot)], ribs, cfg["stone"], off)
    _ribbed(mb, x, y, foot, r, rise, ribs, int(spec["rings"]), mat, site.turn)
    _finial(mb, x, y, foot + rise, float(spec["finial"]) * r, cfg["finial"])


# --- the court ------------------------------------------------------------------------------------------------

def _runs(half: float, gap: float, pier: float, bay: float, impost: float, widest: float) -> list:
    """The arches of one side of the court, 2 * `half` m long with `gap` m kept free on each side of its middle:
    [(where the stretch starts, where it ends, centers of its arches, their width)]. No arch is wider than `widest`:
    the piers at the ends take the rest."""
    out = []
    for a, b in (((-half, -gap), (gap, half)) if gap > 0.0 else ((-half, half),)):
        a0, b0 = a + (pier if a == -half else 0.6 * pier), b - (pier if b == half else 0.6 * pier)
        n = max(1, int(round((b0 - a0) / bay)))
        w = min((b0 - a0 - (n - 1) * impost) / n, widest)
        out.append((a, b, (a0 + b0) / 2 + (np.arange(n) - (n - 1) / 2) * (w + impost), w))
    return out


def _sides(site: Site) -> list:
    """The four sides of the open court: (frame facing it, half length, half of the gap in its middle)."""
    fr, y = site.fr, site.yard.bounds
    half, mid, deep = y[2], (y[1] + y[3]) / 2, (y[3] - y[1]) / 2
    tower = site.tower_box.bounds[2] if site.tower is not None else 0.0
    return [(_frame(fr.xy(0.0, y[1]), fr.n), half, tower), (_frame(fr.xy(0.0, y[3]), -fr.n), half, site.porch),
            (_frame(fr.xy(half, mid), -fr.u), deep, 0.0), (_frame(fr.xy(-half, mid), fr.u), deep, 0.0)]


def _arcades(site: Site) -> tuple:
    """([(frame, half, gap, runs)] of the court's sides, the springing line of all their arches, the columns'
    impost width). An arch springs at least LOW m over the floor and ends 0.15 m under the ceiling."""
    c = site.cfg["court"]
    bay, impost, pier = _fit(c["bay"], site.w), 1.05 * site.arcade, 1.1 * site.arcade
    rise = (1.0 + math.sin(TILT)) / (2.0 * math.cos(TILT))       # from the springing to the crown, times the width
    room = site.ceiling - 0.15 - site.floor
    limit = (room - LOW) / rise
    sides = [(fr, half, gap, _runs(half, gap, pier, bay, impost, limit)) for fr, half, gap in _sides(site)]
    widest = max(run[3] for side in sides for run in side[3])
    return sides, site.floor + min(room - rise * widest, float(c["spring"])), impost


def _portals(site: Site, kept=()) -> list:
    """[(s, width)] of the open portals beside the minaret, each before the middle of an arch of the court's back
    gallery, so that one looks through both into the court: the nearest arch where nothing of `kept` hangs."""
    c, g = site.cfg["court"], site.cfg["gate"]
    w = _fit(c["portal"], site.w)
    half = w / 2 + float(g["jamb"]) * w
    tower = site.tower_box.bounds[2] if site.tower is not None else 0.0
    runs = _arcades(site)[0][0][3]
    centers = np.concatenate([run[2] for run in runs])
    s = np.sort(-centers[centers < 0.0])                     # the gallery is the same on both sides
    fits = s[(s - half > tower + 0.3) & (s + half < site.w / 2 - site.wall - 0.2)]
    if not len(fits):
        fits = np.array([(tower + 0.3 + site.w / 2 - site.wall - 0.2) / 2])
    taken = _on_wall(Wall(site.fr, site.w / 2, 0.0, 0.0), kept)
    free = [[s for s in way * fits if _free(s, half, taken, 0.0) is not None] or [way * fits[0]] for way in (-1.0, 1.0)]
    return [(float(spots[0]), w) for spots in free]


def _flight(site: Site, s: float, w: float) -> tuple:
    """(sill at the street, risers, riser height, depth where the steps reach the court's floor) of a portal."""
    c = site.cfg["court"]
    sill = min(site.ground(site.fr, s - w / 2, s + w / 2, -0.6, 0.0)[1] + 0.14, site.floor)
    rise = site.floor - sill
    n = int(math.ceil(rise / float(c["riser"]) - 1e-6)) if rise > 0.02 else 0
    room = site.front - site.gallery - 0.8 - 0.35
    tread = min(float(c["tread"]), room / max(n - 1, 1))
    return sill, n, rise / max(n, 1), 0.35 + max(n - 1, 0) * tread


def _court(mb: MeshBuilder, site: Site, kept) -> None:
    """The court: its outer walls with the open portals, the galleries, the paved floor, a basin or a sundial."""
    fr, half, wall = site.fr, site.w / 2, site.court.wall
    ring = fr.xy(np.array([-half, half, half, -half]), np.array([0.0, 0.0, site.front, site.front]))
    back, right, _, left = _walls(ring)
    wells = [_portal(mb, site, s, w) for s, w in _portals(site, kept)]
    tower = site.tower_box.bounds[2] if site.tower is not None else 0.0
    around = [(None, -tower), (tower, None)] if tower else [OPEN]
    holes = [well[0] for well in wells]
    behind = [box(-tower, site.foot - 1, tower, site.ring_top + 1)]                  # the minaret stands there
    _outer(mb, site, back, holes, site.high["mosque_court"], kept, around, behind)
    inner = box(-half + site.wall, site.floor, half - site.wall, site.ceiling).difference(
        shapely.union_all([box(-tower, site.floor - 1, tower, site.ring_top)] + [well[1] for well in wells]))
    _faces(mb, fr, site.wall, inner, wall, 1.0)
    for side in (right._replace(m1=0.0), left._replace(m0=0.0)):
        _outer(mb, site, side, [], site.high["mosque_court"], kept)
        a, b = (site.wall, 0.0) if side.fr.n @ fr.u < 0 else (0.0, site.wall)
        _faces(mb, side.fr, site.wall, box(-side.half + a, site.floor, side.half - b, site.ceiling), wall, 1.0)
    _galleries(mb, site)
    _paving(mb, site, [well[2] for well in wells])
    _center(mb, site)


def _outer(mb: MeshBuilder, site: Site, wall: Wall, holes: list, high: float, kept, parts=(OPEN,), cut=()) -> None:
    """An outer wall of the court from the ground to its merlons."""
    cfg, b = site.cfg, site.court
    top, thick = site.ring_top, float(cfg["thick"])
    full = box(-wall.half, site.foot, wall.half, top)
    _faces(mb, wall.fr, 0.0, full.difference(shapely.union_all([*holes, *cut])), b.wall)
    taken = [(h.bounds[0], h.bounds[2]) for h in [*holes, *cut]]
    _plinth(mb, wall, cfg["plinth"], site.foot, high, cfg["stone"], taken, _on_wall(wall, kept, True))
    _crown(mb, wall, top, site.roof, thick, b.wall, cfg["stone"], parts)
    _teeth(mb, wall, top, site.teeth, thick, b.wall, parts)


def _gate_size(site: Site) -> tuple:
    """(width, height) of a gate's opening in an outer wall."""
    g = site.cfg["gate"]
    w = _fit(g["width"], site.w) if site.court is not None else float(g["small"])
    return w, w * float(g["height"])


def _gate_room(site: Site) -> float:
    """Half the width of a gate's stone block."""
    return _gate_size(site)[0] * (0.5 + float(site.cfg["gate"]["jamb"]))


def _portal(mb: MeshBuilder, site: Site, s: float, w: float) -> tuple:
    """An open portal of the entrance side with its steps up to the court's floor. Returns (the block's outline on
    the wall, the opening's on the wall's inner face, the stairwell in the floor)."""
    cfg, fr = site.cfg, site.fr
    c, t, floor = cfg["court"], site.wall, site.floor
    sill, n, rise, end = _flight(site, s, w)
    h = max(float(c["portal_height"]) * w, floor + float(c["headroom"]) - sill)
    h = min(h, site.ring_top - 1.2 - 0.6 * float(cfg["gate"]["jamb"]) * w - sill)
    block = _gate(mb, site, fr, s, site.foot, sill, (w, h), t, leaf=False, step=False, stones=int(c["stones"]))
    a, b = s - w / 2, s + w / 2
    proud = float(cfg["gate"]["proud"])
    _step(mb, fr, s, w, -proud - float(cfg["gate"]["step"]), -proud, site.foot, sill, cfg["stone"])
    d = np.linspace(0.35, end, max(n, 1))
    _level(mb, fr, a, b, -proud, d[0], sill, cfg["stone"])
    quads, toward, across = [], [], np.array([a, b, b, a])
    for i in range(n):
        z = sill + i * rise
        quads.append(_solid(fr, across, np.full(4, d[i]), np.array([z, z, z + rise, z + rise])))
        toward.append([*-fr.n, 0.0])
        if i < n - 1:
            quads.append(_solid(fr, across, np.array([d[i], d[i], d[i + 1], d[i + 1]]), np.full(4, z + rise)))
            toward.append([0.0, 0.0, 1.0])
    if n:
        add_quads(mb, cfg["stone"], np.array(quads), np.array(toward))
    well = box(a, t, b, end) if end > t + 0.01 else Polygon()
    if end < t:
        _level(mb, fr, a, b, end, t, floor, cfg["stone"])
    if not well.is_empty:                                     # the stairwell's sides, a low wall along a deep one
        q = np.array([[(x, t, sill), (x, end, sill), (x, end, floor), (x, t, floor)] for x in (a, b)])
        add_quads(mb, cfg["stone"], _solid(fr, q[..., 0], q[..., 1], q[..., 2]),
                  np.array([[*fr.u, 0.0], [*-fr.u, 0.0]]))
        if floor - sill > 1.2:
            for x0, x1 in ((a - 0.25, a), (b, b + 0.25)):
                _box(mb, fr, x0, x1, t, end, floor, floor + 0.8, cfg["stone"])
    head = _head(w, h, int(c["stones"]))[0] + [s, sill]
    for x, sign in ((a, 1.0), (b, -1.0)):                     # its leaves, folded back against the passage's sides
        z0 = min(floor, sill + rise * (1 + int((d < t).sum()))) + 0.05
        _box(mb, fr, *sorted((x + sign * 0.04, x + sign * 0.13)), 0.12, t - 0.06, z0, head[0, 1], cfg["door"])
    return block, Polygon(np.vstack([[b, floor - 2.0], head, [a, floor - 2.0]])), well


def _galleries(mb: MeshBuilder, site: Site) -> None:
    """The four arcades with their columns, the ceiling and the roof of the galleries."""
    cfg, wall, t = site.cfg, site.court.wall, site.arcade
    sides, spring, impost = _arcades(site)
    foot = spring - 0.4 * site.arcade                        # the arches stand on short blocks over the capitals
    spots = []
    for fr, half, gap, runs in sides:
        front, behind = [], []
        for a, b, centers, w in runs:
            cuts = []
            for i, s in enumerate(centers):
                head = _head(w, 0.0, int(cfg["court"]["segments"]))[0]
                head += [s, spring - head[0, 1]]
                last = i == len(centers) - 1
                feet = foot if i else site.floor, site.floor if last else foot    # a pier's side goes to the floor
                line = np.vstack([[s + w / 2, feet[1]], head, [s - w / 2, feet[0]]])
                _reveal(mb, fr, line, 0.0, t, wall)
                cuts.append(Polygon(np.vstack([[s + w / 2, site.floor - 1.0], head, [s - w / 2, site.floor - 1.0]])))
                if not last:
                    x = s + w / 2 + impost / 2
                    spots.append((fr, x))
                    cuts.append(box(x - impost / 2, site.floor - 1.0, x + impost / 2, foot))
            cuts = shapely.union_all(cuts)
            for shapes, over, top in ((front, 0.0, site.roof), (behind, t, site.ceiling)):
                ends = a - over if a == -half else a, b + over if b == half else b
                shapes.append(box(ends[0], site.floor, ends[1], top).difference(cuts))
        _faces(mb, fr, 0.0, shapely.union_all(front), wall)
        _faces(mb, fr, t, shapely.union_all(behind), wall, 1.0)
        parts = [(None, -gap), (gap, None)] if gap else [OPEN]
        course = [(0.0, site.roof - 0.42), (-0.16, site.roof - 0.26), (-0.16, site.roof), (0.0, site.roof)]
        _sweep(mb, Wall(fr, half, -1.0, -1.0), course, cfg["stone"], parts)
    rng, r = site.rng("columns"), _fit(cfg["court"]["column"], site.w)
    for fr, s in spots:
        stone = str(weighted(rng, cfg["columns"]))
        _column(mb, fr, s, t / 2, site.floor, foot, r, impost / 2, t / 2, stone, cfg["stone"])
    _over_galleries(mb, site)


def _over_galleries(mb: MeshBuilder, site: Site) -> None:
    """The galleries' ceiling (none under the raised porch) and their flat roof."""
    cfg, half, porch, y = site.cfg, site.w / 2, site.porch, site.yard
    back, edge = site.front - site.gallery, float(cfg["thick"])
    room = box(-half + site.wall, site.wall, half - site.wall, site.front)
    site.cap(mb, room.difference(shapely.union_all([y.buffer(site.arcade, join_style="mitre"), site.drawn_tower,
                                                    box(0.25 - porch, back, porch - 0.25, site.front)])),
             site.ceiling, cfg["ceiling"], up=False)
    site.cap(mb, box(-half + edge, edge, half - edge, site.front).difference(
        shapely.union_all([y, site.drawn_tower, box(-porch, back, porch, site.front)])), site.roof, site.court.roof)


def _column(mb: MeshBuilder, fr: Frame, s: float, d: float, z0: float, z1: float, r: float, a: float, b: float,
            mat: str, stone: str) -> None:
    """An old column under an arcade: a shaft with a spreading foot and a capital opening from round to the square
    (half sizes a along the arcade, b across) that carries the arches."""
    t = np.arange(8) * math.pi / 4
    c, sn = np.cos(t), np.sin(t)
    round_ = np.column_stack([c, sn])
    square = np.column_stack([np.sign(np.round(c, 6)) * a, np.sign(np.round(sn, 6)) * b])
    neck = z1 - 0.42 * min(1.0, (z1 - z0) / 2.6)
    i, j = np.arange(8), (np.arange(8) + 1) % 8
    band = np.concatenate([np.column_stack([i, j, j + 8]), np.column_stack([i, j + 8, i + 8])])
    u = np.minimum(np.arange(8), 8 - np.arange(8)) * math.pi / 4 * r
    shaft = [(round_ * r * 1.45, z0, 0.6), (round_ * r * 1.05, z0 + 0.2, 0.3), (round_ * r * 0.88, neck, 0.0)]
    for rings, name in ((shaft, mat), ([(round_ * r * 0.88, neck, -0.35), (square, z1, -0.55)], stone)):
        pos = np.concatenate([_solid(fr, s + p[:, 0], d + p[:, 1], np.full(8, z)) for p, z, _ in rings])
        side = np.concatenate([np.column_stack([round_, np.full(8, up)]) for _, _, up in rings])
        side /= np.linalg.norm(side, axis=1)[:, None]
        nrm = np.column_stack([side[:, :1] * fr.u + side[:, 1:2] * fr.n, side[:, 2]])
        mb.add(name, pos, nrm, np.column_stack([np.tile(u, len(rings)), -pos[:, 2]]),
               np.concatenate([band + 8 * k for k in range(len(rings) - 1)]))


def _paving(mb: MeshBuilder, site: Site, wells: list) -> None:
    """The floor: the galleries', a stone edge under the arcades, the open court's."""
    cfg, half, y = site.cfg, site.w / 2, site.yard
    edge = y.buffer(site.arcade + 0.15, join_style="mitre")
    out = shapely.union_all([site.drawn_tower, *wells])
    inside = box(-half + site.wall, site.wall, half - site.wall, site.front)
    for plan, mat in ((inside.difference(edge), cfg["gallery_floor"]), (edge.difference(y), cfg["stone"]),
                      (y, cfg["court_floor"])):
        site.cap(mb, plan.difference(out), site.floor, mat)


def _center(mb: MeshBuilder, site: Site) -> None:
    """A basin of water in the middle of the open court, or a sundial on two steps."""
    cfg, y = site.cfg, site.yard.bounds
    near = max(site.tower_box.bounds[3] if site.tower is not None else 0.0, y[1])
    far = y[3] - 0.5
    x, yy = site.fr.xy(0.0, (near + far) / 2)
    r = min(float(cfg["court"]["basin"]), 0.22 * (far - near), 0.2 * (y[2] - y[0]))
    z, turn = site.floor, site.turn + math.pi / 8
    if r < 0.45:
        return
    if site.rng("center").random() < float(cfg["court"]["basin_chance"]):
        _lathe(mb, x, yy, [(r + 0.35, z - 0.1), (r + 0.35, z + 0.15), (r, z + 0.15), (r, z + 0.6), (r - 0.28, z + 0.6),
                           (r - 0.28, z + 0.3)], 8, "marble", turn)
        _cap(mb, regular_polygon(float(x), float(yy), r - 0.27, 8, turn), z + 0.42, "water_pool")
        return
    for size, base, top in ((r, z - 0.1, z + 0.18), (0.62 * r, z + 0.1, z + 0.36)):
        step = regular_polygon(float(x), float(yy), size * math.sqrt(2), 4, turn + math.pi / 8)
        extrude(mb, step, base, top, cfg["stone"], cfg["stone"])
    post = [(0.24, z + 0.3), (0.2, z + 1.15), (0.42, z + 1.3), (0.42, z + 1.38), (0.0, z + 1.38)]
    _lathe(mb, x, yy, post, 8, "marble", turn)
    _lathe(mb, x, yy, [(0.09, z + 1.36), (0.0, z + 1.75)], 3, cfg["finial"], turn)


# --- the prayer hall ----------------------------------------------------------------------------------------------

def _hall(mb: MeshBuilder, site: Site, kept) -> None:
    """The prayer hall of a great mosque: its three outer walls, its front on the court, the naves' roof, the domes."""
    cfg, b, fr = site.cfg, site.hall, site.fr
    half, d0, d1 = site.w / 2, site.front, site.deep
    top, thick = site.hall_top, float(cfg["thick"])
    roof = top - float(cfg["rim"])
    ring = fr.xy(np.array([-half, half, half, -half]), np.array([d0, d0, d1, d1]))
    front, right, qibla, left = _walls(ring)
    for wall, doors in ((right, True), (qibla, False), (left, True)):
        holes, taken = _bays(mb, site, wall, _on_wall(wall, kept), doors)
        full = box(-wall.half, site.foot, wall.half, top)
        _faces(mb, wall.fr, 0.0, full.difference(shapely.union_all(holes)), b.wall)
        ends = wall._replace(m0=0.0 if wall is right else wall.m0, m1=0.0 if wall is left else wall.m1)
        _plinth(mb, ends, cfg["plinth"], site.foot, site.high["mosque_hall"], cfg["stone"], taken,
                _on_wall(wall, kept, True))
        _crown(mb, wall, top, roof, thick, b.wall, cfg["stone"])
        _teeth(mb, wall, top, site.teeth, thick, b.wall)
    _front(mb, site, front, top, roof)
    size = _porch(mb, site, roof)
    _naves(mb, site, roof, size)
    site.cap(mb, box(-half + thick, d0 + thick, half - thick, d1 - thick), roof, b.roof)


def _bays(mb: MeshBuilder, site: Site, wall: Wall, kept: list, doors: bool) -> tuple:
    """The outer wall of a hall, bay by bay: gates and windows in turn, buttresses between them; without `doors` the
    wall toward Mecca, its middle pier the back of the mihrab. Returns (the cuts, the stretches without plinth)."""
    cfg = site.cfg
    h = cfg["hall"]
    bays = wall.half / float(h["bay"])
    n = max(1, int(round(2 * bays))) if doors else 2 * max(1, int(round(0.75 * bays)))
    bay = 2 * wall.half / n
    at = -wall.half + (np.arange(n) + 0.5) * bay
    size, room = _gate_size(site), _gate_room(site) + 0.3
    slide = min(float(cfg["slide"]), max(bay / 2 - room - 0.7, 0.0))
    holes, taken, spots, gates = [], [], list(kept), []
    for i in () if not doors else (1, n - 2) if n > 3 else (n // 2,):
        found = [(j, _free(float(at[j]), room, kept, slide)) for j in (i, i + 1, i - 1) if 0 <= j < n]
        found = [(j, s) for j, s in found if s is not None and j not in gates]      # its own bay, else one beside it
        if not found:
            continue
        gates.append(found[0][0])
        s = found[0][1]
        high = site.ground(wall.fr, s - room, s + room, -0.6, 0.0)[1]
        holes.append(_gate(mb, site, wall.fr, s, site.foot, high + 0.14, size, float(cfg["gate"]["depth"])))
        taken.append((holes[-1].bounds[0], holes[-1].bounds[2]))
        spots.append(taken[-1])
    pier = h["buttress"]
    inset = float(pier[0]) / 2 + 0.05
    low = site.high["mosque_hall"]
    for s in (-wall.half + inset, *(at[:-1] + bay / 2), wall.half - inset):
        spec = pier if doors or abs(s) > 0.5 else h["mihrab"]
        s = _free(float(s), float(spec[0]) / 2 + 0.15, spots, 0.3 * bay if abs(s) < wall.half - 1.0 else 0.0)
        if s is not None:
            _buttress(mb, wall.fr, s, spec, site.foot, low + float(spec[2]) * (site.hall_top - low), site.hall.wall,
                      cfg["stone"])
            spots.append((s - float(spec[0]) / 2, s + float(spec[0]) / 2))
    size = h["window"]
    z = site.hall_top - float(size[3]) - float(size[1])
    for s in [float(at[i]) for i in range(n) if i not in gates]:
        if _free(s, float(size[0]) / 2 + 0.2, kept, 0.0) is not None:
            holes.append(_window(mb, site, wall.fr, s, z, size[:3]))
    return holes, taken


def _front(mb: MeshBuilder, site: Site, wall: Wall, top: float, roof: float) -> None:
    """The hall's side on the court: its great door in the middle and smaller ones under the gallery, windows and a
    stone course above the gallery's roof."""
    cfg, b, half = site.cfg, site.hall, site.w / 2
    h, thick = cfg["hall"], float(cfg["thick"])
    g, sill = cfg["gate"], site.floor + 0.02
    w = min(1.25 * _gate_size(site)[0], 0.9 * site.porch)
    holes = [_gate(mb, site, wall.fr, 0.0, site.floor - 0.1, sill, (w, w * float(g["height"])), float(g["depth"]),
                   step=False)]
    _level(mb, wall.fr, -w / 2, w / 2, -float(g["proud"]), float(g["depth"]), sill, cfg["stone"])
    centers = _arcades(site)[0][1][3][-1][2]                 # the arches right of the porch; the same stand left of it
    w, high = 0.62 * w, 0.62 * w * 1.75
    yaw = math.atan2(-wall.fr.n[1], -wall.fr.n[0])
    for s in [sign * s for s in centers[1::2] for sign in (-1.0, 1.0)]:
        x, y = wall.fr.xy(float(s), 0.0)
        add_arch(mb, float(x), float(y), site.floor, yaw, w, high, 0.22, cfg["door"], cfg["stone"])
    size, z = h["window"], site.ring_top + 0.5
    if top - 1.0 > z + float(size[1]):
        n = max(1, int((half - site.porch) / (1.3 * float(h["bay"]))))
        for s in (site.porch + (half - site.porch) * (np.arange(n) + 0.5) / n):
            holes += [_window(mb, site, wall.fr, sign * float(s), z, size[:3]) for sign in (-1.0, 1.0)]
    _faces(mb, wall.fr, 0.0, box(-half, site.floor, half, top).difference(shapely.union_all(holes)), b.wall)
    _crown(mb, wall, top, roof, thick, b.wall, cfg["stone"], [(None, -site.porch), (site.porch, None)])


def _great_arch(site: Site) -> tuple:
    """(width, height above the floor) of the great arch before the hall's door."""
    h = site.cfg["hall"]
    w = float(h["porch_arch"][0]) * 2 * site.porch
    return w, min(float(h["porch_arch"][1]) * w, site.hall_top + float(h["porch_rise"]) - site.floor - 0.35 * w)


def _porch(mb: MeshBuilder, site: Site, roof: float) -> float:
    """The great arch in the middle of the hall's front: a bay of the gallery raised over the hall's roof, with the
    court's dome on it. Returns the depth where it ends."""
    cfg, wall = site.cfg, site.hall.wall
    h = cfg["hall"]
    half, t, g = site.porch, site.arcade, site.gallery
    fr = _frame(site.fr.xy(0.0, site.front - g), -site.fr.n)
    proud, top = float(h["porch_proud"]), site.hall_top + float(h["porch_rise"])
    w, crown = _great_arch(site)
    segs = int(h["porch_stones"])
    head, zc, r = _head(w, crown, segs)
    head, c = head + [0.0, site.floor], np.array([0.0, site.floor + zc])
    band = 0.16 * w
    rim = c + (head - c) * (r + band) / r
    cut = Polygon(np.vstack([[w / 2, site.floor], head[0], rim, head[-1], [-w / 2, site.floor]]))
    _faces(mb, fr, -proud, box(-half, site.floor, half, top).difference(cut), wall)
    a, b = _plane(fr, -proud, head), _plane(fr, -proud, rim)
    stones = np.stack([a[:-1], a[1:], b[1:], b[:-1]], axis=1)
    for i, tone in enumerate((cfg["tones"][0], cfg["stone"])):
        add_quads(mb, tone, stones[i::2].copy(), np.tile([*-fr.n, 0.0], (len(stones[i::2]), 1)))
    line = np.vstack([[w / 2, site.floor], head, [-w / 2, site.floor]])
    _reveal(mb, fr, line, -proud, t, wall)
    ceiling = max(site.floor + crown + 0.4, site.ceiling + 0.2)
    _faces(mb, fr, t, box(-half, site.floor, half, ceiling).difference(Polygon(line)), wall, 1.0)
    inner = half - 0.25
    low = site.ceiling
    q = np.array([[(x, t, low), (x, g, low), (x, g, ceiling), (x, t, ceiling)] for x in (-inner, inner)])
    add_quads(mb, wall, _solid(fr, q[..., 0], q[..., 1], q[..., 2]), np.array([[*fr.u, 0.0], [*-fr.u, 0.0]]))
    site.cap(mb, box(-inner, site.front - g + t, inner, site.front), ceiling, wall, up=False)
    end = 2 * half - proud
    _block(mb, fr, -half, half, -proud, 0.0, site.floor, top, wall)
    _block(mb, fr, -half, half, 0.0, end, site.roof, top, wall)
    _faces(mb, fr, end, box(-half, roof, half, top), wall, 1.0)
    ring = fr.xy(np.array([-half, half, half, -half]), np.array([-proud, -proud, end, end]))
    for side in _walls(ring):
        _sweep(mb, side, [(0.0, top - 0.5), (-0.16, top - 0.34), (-0.16, top), (0.0, top)], cfg["stone"])
    x, y = fr.xy(0.0, (end - proud) / 2)
    r, mat = site.dome(-1)
    _dome(mb, site, float(x), float(y), top, r, mat, h["dome"])
    return site.front - g + end


def _naves(mb: MeshBuilder, site: Site, roof: float, start: float) -> None:
    """The hall's roof: the low vaults of its naves side by side, a higher one from the court's dome to the
    mihrab's, that dome on its square base."""
    cfg, b, fr = site.cfg, site.hall, site.fr
    h, thick = cfg["hall"], float(cfg["thick"])
    edge = thick + 0.25
    r, mat = site.dome(0)
    side = r + 0.5
    base = roof + float(h["base"])
    mid = site.deep - edge - 0.3 - side
    ring = fr.xy(np.array([-side, side, side, -side]), np.array([mid - side, mid - side, mid + side, mid + side]))
    add_walls(mb, np.vstack([ring, ring[:1]]), roof, base, b.wall, roof)
    for wall in _walls(ring):
        _sweep(mb, wall, [(0.0, base - 0.4), (-0.14, base - 0.26), (-0.14, base), (0.0, base)], cfg["stone"])
    site.cap(mb, box(-side, mid - side, side, mid + side), base, b.roof)
    x, y = fr.xy(0.0, mid)
    _dome(mb, site, float(x), float(y), base, r, mat, h["dome"])
    wide = 0.72 * site.porch
    if mid - side > start + 1.0:
        _vault(mb, fr, 0.0, wide, start - 0.1, mid - side + 0.1, roof, float(h["vault"][2]) * wide, b.roof)
    n = max(1, int(round((site.w / 2 - edge - wide) / float(h["vault"][0]))))
    step = (site.w / 2 - edge - wide) / n
    ends = site.front + thick - 0.1, site.deep - thick + 0.1
    rise = min(float(h["vault"][1]) * step, float(cfg["rim"]) - 0.05)
    for s in [sign * (wide + (i + 0.5) * step) for i in range(n) for sign in (-1.0, 1.0)]:
        _vault(mb, fr, s, 0.46 * step, *ends, roof, rise, b.roof)


def _vault(mb: MeshBuilder, fr: Frame, s: float, half: float, d0: float, d1: float, z: float, rise: float,
           mat: str) -> None:
    """The back of a low vault lying on a roof along d, from wall to wall (its ends stand in them)."""
    r = (half * half + rise * rise) / (2 * rise)
    a = math.asin(min(half / r, 1.0))
    t = np.linspace(-a, a, 5)
    _reveal(mb, fr, np.column_stack([s + r * np.sin(t), z + rise - r + r * np.cos(t)]), d0, d1, mat)


# --- the small mosques ----------------------------------------------------------------------------------------------

def _small_hall(mb: MeshBuilder, site: Site, kept, streets) -> None:
    """The hall of a quarter's mosque: a gate on its street, a few windows, merlons, one ribbed dome."""
    cfg, b = site.cfg, site.hall
    top, thick = site.hall_top, float(cfg["thick"])
    roof = top - float(cfg["rim"])
    body = max(polygons(b.footprint.difference(_corner(b.footprint, site.tower))), key=lambda p: p.area)
    ring = _whole_corners(_ring(shapely.simplify(body, 0.02)).copy(), 0.9)
    walls = _walls(ring)
    edge = None if site.tower is None else site.tower.footprint.buffer(0.02, join_style="mitre")
    outer = [w for w in walls if edge is None or not edge.contains(Point(*w.fr.xy(0.0, -0.01)))]
    entrance, door = _door_spot(site, outer, streets, kept)
    for wall in outer:
        holes, taken = _small_wall(mb, site, wall, _on_wall(wall, kept), door if wall is entrance else None)
        full = box(-wall.half, site.foot, wall.half, top)
        _faces(mb, wall.fr, 0.0, full.difference(shapely.union_all(holes)), b.wall)
        _plinth(mb, wall, cfg["plinth"], site.foot, site.high["mosque_hall"], cfg["stone"], taken,
                _on_wall(wall, kept, True))
        ends = [at if edge is not None and edge.contains(Point(*wall.fr.xy(at, 0.0))) else None
                for at in (-wall.half, wall.half)]
        _crown(mb, wall, top, roof, thick, b.wall, cfg["stone"], [ends])        # its courses end at the minaret
        _points(mb, wall, top, cfg["teeth_small"], thick, b.wall, [ends])
    _cap(mb, Polygon(ring), roof, b.roof)
    x, y, r, mat = b.domes[0]
    r = float(cfg["small"]["dome"]) * r
    spot = body.buffer(-r - 1.0)
    if not spot.is_empty:                                     # clear of the minaret and the walls
        x, y = shapely.shortest_line(spot, Point(x, y)).coords[0]
    _dome(mb, site, x, y, roof, r, mat, cfg["small"]["round"])


def _corner(hall: Polygon, tower) -> Polygon:
    """The corner of a small hall that its minaret takes: its footprint, stretched past every wall it stands at."""
    if tower is None:
        return Polygon()
    walls = _walls(_ring(tower.footprint))
    return shapely.union_all([tower.footprint] + [
        Polygon(w.fr.xy(np.array([-w.half, w.half, w.half, -w.half]), np.array([-1.5, -1.5, 0.1, 0.1])))
        for w in walls if not hall.buffer(-0.9, join_style="mitre").contains(Point(*w.fr.xy(0.0, -0.05)))])


def _whole_corners(ring: np.ndarray, least: float) -> np.ndarray:
    """A ring without its walls shorter than `least` m (a lot's edge clips a hall's corner): their neighbours run on
    until they meet."""
    while len(ring) > 4:
        size = np.hypot(*(np.roll(ring, -1, axis=0) - ring).T)
        i, n = int(size.argmin()), len(ring)
        if size[i] >= least:
            break
        a, b, c, d = (ring[(i + k) % n] for k in (-1, 0, 1, 2))
        u, v = b - a, c - d
        turn = u[0] * v[1] - u[1] * v[0]
        if abs(turn) > 0.1 * np.hypot(*u) * np.hypot(*v):
            ring[i] = a + u * ((d - a)[0] * v[1] - (d - a)[1] * v[0]) / turn
        ring = np.delete(ring, (i + 1) % n, axis=0)
    return ring


def _door_spot(site: Site, walls: list, streets, kept) -> tuple:
    """(wall, s) of a small mosque's gate: in the wall nearest a street, never the one that faces Mecca, where nothing
    of `kept` hangs."""
    fits = [w for w in walls if w.half > 2.6 and -(w.fr.n @ site.qibla) < 0.7]
    if not fits:
        return None, 0.0
    if streets is None or not len(streets.geometries):
        away = [-w.half for w in fits]
    else:
        before = [Point(*w.fr.xy(0.0, -2.0)) for w in fits]
        away = [p.distance(streets.geometries[int(streets.nearest(p))]) for p in before]
    order = [fits[int(i)] for i in np.argsort(np.round(away, 1), kind="stable")]
    room = _gate_room(site) + 0.25
    for wall in order:
        s = _free(0.0, room, _on_wall(wall, kept), min(float(site.cfg["slide"]), wall.half - room - 0.3))
        if s is not None:
            return wall, s
    return order[0], 0.0


def _small_wall(mb: MeshBuilder, site: Site, wall: Wall, kept: list, door) -> tuple:
    """The cuts in a wall of a small hall (its gate at `door`, unless None, and its windows) and the stretches where
    the plinth stops."""
    cfg = site.cfg
    window, room, deep = cfg["small"]["window"], _gate_room(site) + 0.25, float(cfg["gate"]["depth"])
    holes, taken = [], []
    if door is not None:
        sill = site.ground(wall.fr, door - room, door + room, -0.6, 0.0)[1] + 0.14
        holes.append(_gate(mb, site, wall.fr, door, site.foot, sill, _gate_size(site), deep))
        taken.append((holes[-1].bounds[0], holes[-1].bounds[2]))
    n = int(2 * wall.half / float(cfg["small"]["bay"]))
    z = site.high["mosque_hall"] + float(window[3])
    for i in range(n):
        s = -wall.half + (i + 0.5) * 2 * wall.half / n
        if _free(s, float(window[0]) / 2 + 0.25, kept + taken, 0.0) is not None:
            holes.append(_window(mb, site, wall.fr, s, z, window[:3]))
    return holes, taken


# --- the minaret -----------------------------------------------------------------------------------------------------

def _minaret(mb: MeshBuilder, site: Site) -> None:
    """A square minaret in tiers: a calm shaft, relief, a gallery with open arches, the lantern."""
    cfg, b = site.cfg, site.tower
    m = cfg["minaret"]
    ring = _ring(b.footprint.buffer(SWELL, join_style="mitre"))
    walls = _walls(ring)
    side, top = 2 * walls[0].half, site.tower_top
    z1 = top - (float(m["tiers"][1]) + float(m["tiers"][2])) * b.height
    z2 = top - float(m["tiers"][2]) * b.height
    net = site.rng("relief").random() < float(m["net"]) or side > float(m["net_from"])
    floor = site.floor if site.court is not None else None
    for wall in walls:
        inward = float(wall.fr.n @ site.qibla)
        holes = _slits(mb, site, wall, z1, m) if abs(inward) > 0.7 else []
        if floor is not None and inward < -0.7:                     # its own small door, on the court
            x, y = wall.fr.xy(0.0, 0.0)
            w = min(0.24 * side, 1.4)
            yaw = math.atan2(-wall.fr.n[1], -wall.fr.n[0])
            add_arch(mb, float(x), float(y), floor, yaw, w, 1.9 * w, 0.2 * w, cfg["door"], cfg["tones"][0])
        _faces(mb, wall.fr, 0.0, box(-wall.half, site.foot, wall.half, z1).difference(shapely.union_all(holes)), b.wall)
        _plinth(mb, wall, m["plinth"], site.foot, site.high["minaret"], cfg["stone"])
        (_net if net else _blind)(mb, site, wall, z1, z2, m)
        _loggia(mb, site, wall, z2, top, m)
        for z, high in ((z1, 0.5), (z2, 0.5), (top, 0.62)):
            _sweep(mb, wall, [(0.0, z - high), (-0.24, z), (0.0, z)], cfg["stone"])
        if side > 4.4:
            _teeth(mb, wall, top, [*(float(v) * side for v in m["teeth"]), 0.0], 0.09 * side, b.wall)
        else:
            _points(mb, wall, top, [float(v) * side for v in m["teeth_small"]], 0.09 * side, b.wall)
    _loggia_inside(mb, site, ring, z2, top)
    _cap(mb, Polygon(ring), top, b.wall)
    _lantern(mb, site, top)


def _ground(cfg: dict, tower) -> str:
    """The color behind a minaret's relief: warm stone on a white one, pale marble on a stone one."""
    return cfg["stone"] if tower.wall != cfg["stone"] else cfg["tones"][0]


def _slits(mb: MeshBuilder, site: Site, wall: Wall, z1: float, m: dict) -> list:
    """Narrow windows up the middle of the shaft; returns the cuts."""
    w, h, deep = (float(v) for v in m["slit"])
    z0 = site.high["minaret"] if site.court is None else max(site.high["minaret"], site.floor)
    out = []
    for share in m["slits"][int(wall.half < 2.2):]:            # one on a small tower
        z = z0 + float(share) * (z1 - z0)
        line = [(w / 2, z), (w / 2, z + h), (-w / 2, z + h), (-w / 2, z), (w / 2, z)]
        _reveal(mb, wall.fr, line, 0.0, deep, site.cfg["stone"])
        _faces(mb, wall.fr, deep, box(-w / 2, z, w / 2, z + h), site.cfg["screen"])
        out.append(Polygon(line))
    return out


def _net(mb: MeshBuilder, site: Site, wall: Wall, z0: float, z1: float, m: dict) -> None:
    """A tier's face as a net in relief: the wall itself is the net, each mesh a diamond sunk toward its middle."""
    b, half = site.tower, wall.half * (1.0 - 2.0 * float(m["margin"]))
    cols = 3 if wall.half > 2.4 else 2
    a = half / cols
    rows = max(2, int(round((z1 - z0 - 1.0) / (a * float(m["mesh"][cols - 2])) - 1.0)))
    h = (z1 - z0 - 1.0) / (rows + 1)                              # half the height of a mesh
    share = 1.0 - float(m["strap"])
    full, sides = [], []
    for j in range(rows):
        z = z0 + 0.35 + (j + 1) * h
        if j % 2 == 0:
            full += [(-half + (2 * i + 1) * a, z) for i in range(cols)]
        else:
            full += [(-half + 2 * i * a, z) for i in range(1, cols)]
            sides += [(-half, z, 1.0), (half, z, -1.0)]
    da, dh = share * a, share * h
    shapes = [np.array([(s + da, z), (s, z + dh), (s - da, z), (s, z - dh)]) for s, z in full]
    halves = [np.array([(s, z - dh), (s + x * da, z), (s, z + dh)])[::int(x)] for s, z, x in sides]
    cut = shapely.union_all([Polygon(p) for p in shapes + halves])
    _faces(mb, wall.fr, 0.0, box(-wall.half, z0, wall.half, z1).difference(cut), b.wall)
    ground = _ground(site.cfg, b)
    for group, share in ((shapes, (0.25, 0.25, 0.25, 0.25)), (halves, (0.325, 0.35, 0.325))):
        if group:                                                 # a half mesh is deepest a third of the way in
            rims = np.array(group)
            _sunk(mb, wall.fr, rims, np.einsum("kcx,c->kx", rims, share), float(m["deep"]), ground)


def _sunk(mb: MeshBuilder, fr: Frame, rims: np.ndarray, middles: np.ndarray, deep: float, mat: str) -> None:
    """The counter-clockwise rims (k, c, 2) of cuts in a wall's plane, each sunk like a dish to a point `deep` m in."""
    k, c = rims.shape[:2]
    sz = np.concatenate([rims, middles[:, None]], axis=1)
    pos = _solid(fr, sz[..., 0], np.tile([0.0] * c + [deep], (k, 1)), sz[..., 1])
    way = middles[:, None] - rims
    way = np.concatenate([way / np.linalg.norm(way, axis=2, keepdims=True) * 0.55, np.zeros((k, 1, 2))], axis=1)
    nrm = np.concatenate([way[..., :1] * fr.u - fr.n, way[..., 1:]], axis=2)
    nrm /= np.linalg.norm(nrm, axis=2, keepdims=True)
    i = np.arange(c)
    tris = np.column_stack([i, (i + 1) % c, np.full(c, c)])
    uv = np.stack([sz[..., 0], -sz[..., 1]], axis=2)
    mb.add(mat, pos.reshape(-1, 3), nrm.reshape(-1, 3), uv.reshape(-1, 2), np.arange(k)[:, None, None] * (c + 1) + tris)


def _blind(mb: MeshBuilder, site: Site, wall: Wall, z0: float, z1: float, m: dict) -> None:
    """A tier's face with tall blind arches sunk in it."""
    b = site.tower
    n = 1 if wall.half < 2.2 else 2 if wall.half < 3.0 else 3
    half, gap = wall.half * (1.0 - 2.0 * float(m["margin"])), 0.12 * wall.half
    w = (2 * half - (n - 1) * gap) / n if n > 1 else 1.1 * wall.half
    head = _head(w, z1 - 1.0, 8)[0]
    deep, ground = 0.18, _ground(site.cfg, b)
    cuts = []
    for i in range(n):
        s = (i - (n - 1) / 2) * (w + gap)
        line = np.vstack([[s + w / 2, z0 + 0.4], head + [s, 0.0], [s - w / 2, z0 + 0.4], [s + w / 2, z0 + 0.4]])
        _reveal(mb, wall.fr, line, 0.0, deep, b.wall)
        _faces(mb, wall.fr, deep, Polygon(line), ground)
        cuts.append(Polygon(line))
    _faces(mb, wall.fr, 0.0, box(-wall.half, z0, wall.half, z1).difference(shapely.union_all(cuts)), b.wall)


def _arches(half: float, z0: float, z1: float, m: dict) -> tuple:
    """(middles, width, sill, crown) of the gallery's arches on a side of a minaret that is 2 * `half` m wide."""
    side = 2 * half
    n = 3 if side > 5.6 else 2 if side > CORE else 1
    post, room = 0.075 * side, side * (1.0 - 2.0 * float(m["margin"]))
    sill, crown = z0 + 0.22 * (z1 - z0), z1 - 0.2 * (z1 - z0)
    w = min((room - (n - 1) * post) / n, 0.5 * side, 0.8 * (crown - sill))            # never a squat arch
    return [(i - (n - 1) / 2) * (w + post) for i in range(n)], w, sill, crown


def _loggia(mb: MeshBuilder, site: Site, wall: Wall, z0: float, z1: float, m: dict) -> None:
    """One side of the gallery at the top of the shaft: open horseshoe arches over a breast wall."""
    b, t = site.tower, 0.22 * wall.half
    middles, w, sill, crown = _arches(wall.half, z0, z1, m)
    head = _head(w, crown, int(m["segments"]) - (len(middles) == 1))[0]
    cuts = []
    for s in middles:
        line = np.vstack([[s + w / 2, sill], head + [s, 0.0], [s - w / 2, sill], [s + w / 2, sill]])
        _reveal(mb, wall.fr, line, 0.0, t, b.wall)
        cuts.append(Polygon(line))
    cut = shapely.union_all(cuts)
    _faces(mb, wall.fr, 0.0, box(-wall.half, z0, wall.half, z1).difference(cut), b.wall)
    _faces(mb, wall.fr, t, box(t - wall.half, z0 + 0.1, wall.half - t, z1 - 0.4).difference(cut), b.wall, 1.0)


def _loggia_inside(mb: MeshBuilder, site: Site, ring: np.ndarray, z0: float, z1: float) -> None:
    """The gallery's floor and ceiling, and the stair's core in its middle where there is room for one."""
    b = site.tower
    side = float(np.hypot(*(ring[1] - ring[0])))
    room = Polygon(ring).buffer(-0.11 * side, join_style="mitre")
    _cap(mb, room, z0 + 0.1, site.cfg["gallery_floor"])
    _cap(mb, room, z1 - 0.4, b.wall, up=False)
    for fr, s, d, z, _ in _gallery_lamps(site) if site.cfg.get("lamp") else ():      # what its lamps hang from
        if z1 - 0.4 - z > 0.05:
            _box(mb, fr, s - 0.012, s + 0.012, d - 0.012, d + 0.012, z, z1 - 0.4, "iron")
    if side > CORE:
        core = orient(Polygon(ring).buffer(-0.33 * side, join_style="mitre"), sign=1.0)
        add_walls(mb, core.exterior.coords, z0 + 0.1, z1 - 0.4, b.wall, z0)


def _lantern(mb: MeshBuilder, site: Site, z: float) -> None:
    """The small tower on the gallery's roof with a blind arch on each side, under a green pyramid or a ribbed dome."""
    cfg, b = site.cfg, site.tower
    m, side, high = cfg["minaret"], float(b.top["side"]), float(b.top["height"])
    old = _ring(b.footprint)
    center = old.mean(axis=0)
    ring = center + (old - center) * side / float(np.hypot(*(old[1] - old[0])))
    top, w = z + high, 0.5 * side
    head = _head(w, z + 0.74 * high, int(m["segments"]) if w > 1.6 else 4)[0]
    line = np.vstack([[w / 2, z + 0.12 * high], head, [-w / 2, z + 0.12 * high], [w / 2, z + 0.12 * high]])
    ground = _ground(cfg, b)
    for wall in _walls(ring):
        _reveal(mb, wall.fr, line, 0.0, 0.2, b.wall)
        _faces(mb, wall.fr, 0.2, Polygon(line), ground)
        _faces(mb, wall.fr, 0.0, box(-wall.half, z, wall.half, top).difference(Polygon(line)), b.wall)
        _sweep(mb, wall, [(0.0, top - 0.4), (-0.2, top), (0.0, top)], cfg["stone"])
    x, y = float(center[0]), float(center[1])
    if site.rng("cap").random() < float(m["pyramid"]):
        eave = center + (ring - center) * (side + 0.4) / side
        tip = top + float(m["pyramid_height"]) * side
        _pyramid(mb, eave, top, np.array([x, y, tip]), b.top["cap"])
    else:
        _cap(mb, Polygon(ring), top, b.wall)
        tip = top + 0.62 * side
        _ribbed(mb, x, y, top, 0.48 * side, tip - top, int(m["ribs"]), int(m["rings"]), b.top["cap"], 0.0, 0.09)
    _finial(mb, x, y, tip - 0.05, 0.42 * side, cfg["finial"])


# --- seen from afar ---------------------------------------------------------------------------------------------------

def mosque_far(mb: MeshBuilder, b, group: tuple, height_fn, cfg: dict, seed: int = 0, sink: float = 2.0,
               segments: int = 8) -> None:
    """Building b of a mosque's `group` with few faces and the same outline, for the lod1 tiles: merlons as a band,
    smooth domes on their bases, the minaret's tiers."""
    site = Site(group, height_fn, cfg, seed)
    foot, band = site.foot + 0.6 - sink, 0.5 * site.teeth[2]
    if b.kind == "minaret":
        _far_minaret(mb, site, foot, band)
    elif b.kind == "mosque_court":
        ring = box(-site.w / 2, 0.0, site.w / 2, site.front).difference(site.yard)
        for poly in polygons(shapely.transform(ring, lambda sd: site.fr.xy(sd[:, 0], sd[:, 1]))):
            extrude(mb, poly, foot, site.ring_top + band, b.wall, b.roof)
        site.cap(mb, site.yard, site.floor + 0.3, cfg["court_floor"])
    else:
        _far_hall(mb, site, foot, band, segments)


def _far_minaret(mb: MeshBuilder, site: Site, foot: float, band: float) -> None:
    """The tiers one on the other, no face behind another one: at that distance they would flicker."""
    cfg, b, top = site.cfg, site.tower, site.tower_top
    m, side = cfg["minaret"], float(b.top["side"])
    whole = _ring(b.footprint)
    center = whole.mean(axis=0)
    lantern = center + (whole - center) * side / float(np.hypot(*(whole[1] - whole[0])))
    z2 = top - float(m["tiers"][2]) * b.height
    z1 = z2 - float(m["tiers"][1]) * b.height
    extrude(mb, b.footprint, foot, z1, b.wall, None)
    for wall in _walls(whole):                                    # the relief is a panel of its ground's color
        w = wall.half * (1.0 - 2.0 * float(m["margin"]))
        panel = box(-w, z1 + 0.6, w, z2 - 1.0)
        _faces(mb, wall.fr, 0.0, box(-wall.half, z1, wall.half, z2 - 0.5).difference(panel), b.wall)
        _faces(mb, wall.fr, 0.0, panel, _ground(cfg, b))
        _sweep(mb, wall, [(0.0, z2 - 0.5), (-0.24, z2), (0.0, z2)], cfg["stone"])
    extrude(mb, b.footprint, z2, top + band, b.wall, b.wall)
    extrude(mb, Polygon(lantern), top, top + float(b.top["height"]), b.wall, None)
    z = top + float(b.top["height"])
    if site.rng("cap").random() < float(m["pyramid"]):
        _pyramid(mb, lantern, z, np.array([*center, z + float(m["pyramid_height"]) * side]), b.top["cap"])
    else:
        add_dome(mb, *center, z, 0.5 * side, b.top["cap"], height=0.62 * side, segments=8, rings=2)


def _far_hall(mb: MeshBuilder, site: Site, foot: float, band: float, segments: int) -> None:
    cfg, b, top = site.cfg, site.hall, site.hall_top
    h = cfg["hall"]
    extrude(mb, b.footprint, foot, top + band, b.wall, b.roof)

    def dome(x: float, y: float, z: float, r: float, mat: str, spec: dict) -> None:
        high = float(spec["drum"]) * r + 0.12
        extrude(mb, regular_polygon(x, y, r, segments), z, z + high, b.wall, None)
        add_dome(mb, x, y, z + high, r, mat, height=float(spec["rise"]) * r, segments=segments, rings=2)

    if site.court is None:
        x, y, r, mat = b.domes[0]
        dome(x, y, top - float(cfg["rim"]), float(cfg["small"]["dome"]) * r, mat, cfg["small"]["round"])
        return
    fr, half, proud = site.fr, site.porch, float(h["porch_proud"])
    d0 = site.front - site.gallery - proud
    rise = top + float(h["porch_rise"])
    extrude(mb, Polygon(fr.xy(np.array([-half, half, half, -half]), np.array([d0, d0, d0 + 2 * half, d0 + 2 * half]))),
            site.floor, rise, b.wall, b.roof)
    x, y = fr.xy(0.0, d0 + half)
    dome(float(x), float(y), rise, *site.dome(-1), h["dome"])
    r, mat = site.dome(0)
    side = r + 0.5
    mid = site.deep - float(cfg["thick"]) - 0.55 - side
    base = top - float(cfg["rim"]) + float(h["base"])
    ring = fr.xy(np.array([-side, side, side, -side]), np.array([mid - side, mid - side, mid + side, mid + side]))
    extrude(mb, Polygon(ring), top, base, b.wall, b.roof)
    x, y = fr.xy(0.0, mid)
    dome(float(x), float(y), base, r, mat, h["dome"])
