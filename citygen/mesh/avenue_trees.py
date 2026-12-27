"""Street ficus of the avenues: clipped into a dense, almost square crown of leaves with air between them.

Only the trees people walk under take these crowns (`city/avenue_trees.py`); the thousands of others keep the light
model. A finer tree is put together from kit pieces, so that a tile pays for few leaves and still shows no two equal
trees: one piece of wood (roots, trunk, limbs) for each plain tree, standing foot for foot where that one stands, and
four boughs, one in each quarter of the crown, turned by quarter turns and drawn from a handful of shapes. Together they
stay in the plain tree's box, so nobody who keeps a distance from it has to move.

A bough carries sprigs of three leaves, spread evenly over the clipped surface with a few hollows, their tips hanging
down the sides, and darker leaves that fill the inside and keep the shade. A leaf is a pointed blade folded along its
midrib: two triangles, the smallest ones low, where people look up at them. Colors sit on the corners: dark inside and
below, light outside and on top. Some leaves are thin: lighter and greener, as if the sun came through them.
Sizes: `[dressing.avenue_trees]`, meters on the 8 m tree.
"""
from __future__ import annotations

import math

import numpy as np

from ..rng import stream
from .builder import MeshBuilder
from .plants import smooth_normals

GOLDEN = math.pi * (3.0 - math.sqrt(5.0))
UP = np.array([0.0, 0.0, 1.0])
QUARTER = np.array([[0.0, 1.0, 0.0], [-1.0, 0.0, 0.0], [0.0, 0.0, 1.0]])   # for row vectors: a quarter turn to the left


def pieces(seed: int, cfg: dict | None, plain: dict) -> dict:
    """{kit piece: (mesh, category)}: the wood for each plain tree (`plain`: {kit piece: its parts}) and the boughs they
    all share. Nothing without the style's table."""
    if not cfg:
        return {}
    out = {name: (wood(seed, name, cfg, *stand(cfg, plain[old])), "tree") for old, name in cfg["wood"].items() if old in plain}
    return {**out, **{name: (bough(seed, name, cfg), "plant") for name in cfg["boughs"]}}


def stand(cfg: dict, parts: dict) -> tuple:
    """How a plain tree (its parts, glTF axes) stands, measured from its origin: (the middle of its trunk at the ground,
    which is not the origin; where its boughs have theirs: on the axis of its crown, as much above or below the ground
    as it is taller or smaller than they are)."""
    pos = np.concatenate([part["pos"] for part in parts.values()])
    foot, crown = ((v.min(axis=0) + v.max(axis=0)) / 2.0 for v in (pos[pos[:, 1] < 0.0], pos))
    return np.array([foot[0], -foot[2], 0.0]), np.array([crown[0], -crown[2], pos[:, 1].max() - cfg["crown_top"]])


def _unit(v) -> np.ndarray:
    v = np.asarray(v, dtype=float)
    return v / np.maximum(np.sqrt((v * v).sum(axis=-1, keepdims=True)), 1e-9)


def _dot(a, b) -> np.ndarray:
    return (a * b).sum(axis=-1, keepdims=True)


def _square_to(axis: np.ndarray, angle) -> np.ndarray:
    """A direction square to each `axis`, turned about it by `angle`."""
    u = _unit(np.cross(axis, np.where(np.abs(axis[..., 2:]) < 0.9, UP, np.array([1.0, 0.0, 0.0]))))
    a = np.asarray(angle)[..., None]
    return u * np.cos(a) + np.cross(axis, u) * np.sin(a)


class _Crown:
    """The clipped shape round the crown's own axis: a rounded box (a superellipsoid)."""

    def __init__(self, cfg: dict):
        low, high, w = cfg["crown_base"], cfg["crown_top"], cfg["crown_half"]
        self.center, self.half = np.array([0.0, 0.0, (low + high) / 2.0]), np.array([w, w, (high - low) / 2.0])
        self.power, self.growth = cfg["square"], cfg["leaf_growth"]

    def depth(self, p) -> np.ndarray:
        """0 in the middle, 1 on the clipped surface."""
        return (np.abs((p - self.center) / self.half) ** self.power).sum(axis=-1) ** (1.0 / self.power)

    def grown(self, p) -> np.ndarray:
        """How large the leaves are at p: 1 at the bottom, seen from right below, up to `leaf_growth` at the top."""
        return 1.0 + (self.growth - 1.0) * np.clip((p[:, 2] - self.center[2]) / self.half[2] / 2.0 + 0.5, 0.0, 1.0) ** 0.8

    def out(self, p) -> np.ndarray:
        """The direction the clipped side faces at p."""
        q = (p - self.center) / self.half
        return _unit(np.sign(q) * np.abs(q) ** (self.power - 1.0) / self.half + 1e-6 * q)

    def surface(self, count: int) -> np.ndarray:
        """Points spread over the clipped surface of the first quarter (x and y above 0)."""
        z = 1.0 - 2.0 * (np.arange(4 * count) + 0.5) / (4 * count)
        a, r = np.arange(4 * count) * GOLDEN, np.sqrt(1.0 - z * z)
        d = np.stack([r * np.cos(a), r * np.sin(a), z], axis=1)
        d = d[(d[:, 0] >= 0.0) & (d[:, 1] >= 0.0)]
        return self.center + d * self.half / ((d ** 2) ** (self.power / 2.0)).sum(axis=1)[:, None] ** (1.0 / self.power)


# --- wood -------------------------------------------------------------------------------------------------------------

def _band(low: np.ndarray, high: np.ndarray) -> np.ndarray:
    """The faces between two closed rings of corner numbers, counter-clockwise seen from outside."""
    a, b, c, d = low, np.roll(low, -1), np.roll(high, -1), high
    return np.concatenate([np.stack([a, b, c], axis=1), np.stack([a, c, d], axis=1)])


def _trunk(cfg: dict, rng, foot, lean, bearing) -> tuple:
    """Rings of a fluted trunk from under the paving to the fork: (points (rings, 8, 3), shades). Every second corner is
    a flute: it runs out of a root, up the trunk and into the limb that leaves in its direction (`bearing`). Between the
    roots the skin dives under the paving, so each root shows as a ridge; its end goes straight down (sloping streets)."""
    after = np.roll(bearing, -1) + np.where(np.arange(4) == 3, 2 * math.pi, 0.0)
    angle = np.stack([bearing, (bearing + after) / 2.0], axis=1).ravel()
    flute = np.tile([True, False], 4)

    def ring(turn, size, z):
        up = np.zeros(8) + z
        return foot + lean * up[:, None] / cfg["fork"] + np.stack([np.cos(turn) * size, np.sin(turn) * size, up], axis=1)

    bend = angle + np.where(flute, rng.uniform(-cfg["root_bend"], cfg["root_bend"], 8), 0.0)
    reach = np.where(flute, rng.uniform(*cfg["root_reach"], 8), cfg["trunk_radius"])
    end, between, deep = cfg["root_level"]
    rings = [ring(bend, reach, deep), ring(bend, reach, np.where(flute, end, between))]
    shades = [np.full(8, cfg["root_shade"])] * 2
    for z, out, valley, shade in cfg["trunk"]:
        size = np.where(flute, out, valley) * cfg["trunk_radius"] * rng.uniform(0.95, 1.05, 8)
        rings.append(ring(angle + rng.uniform(-0.05, 0.05, 8), size, z))
        shades.append(np.where(flute, shade, shade * 0.82))
    return np.array(rings), np.array(shades)


def _limb(cfg: dict, rng, start, low, high) -> tuple:
    """Rings of a limb that leaves the fork, bends up into its quarter and ends in a point: (points (3, 4, 3), end).
    The four corners of a ring: outer side, left, inner side, right."""
    r = cfg["trunk_radius"]
    out = _unit((low - start) * [1.0, 1.0, 0.0])
    elbow = start + out * r * 0.95 + UP * 0.32
    knee = elbow + (low - elbow) * [0.55, 0.55, 0.6] + [*rng.uniform(-0.07, 0.07, 2), 0.0]
    line = np.array([start, elbow, knee, low, high])
    way = _unit(line[2:] - line[:-2])
    left = np.tile(np.cross(UP, out), (3, 1))
    outer, thick = np.cross(left, way), np.array(cfg["limb"])[:, None] * r * rng.uniform(0.92, 1.08, (3, 1))
    return np.stack([line[1:4] + side * thick for side in (outer, left, -outer, -left)], axis=1), high


def wood(seed: int, name: str, cfg: dict, foot: np.ndarray, crown: np.ndarray) -> MeshBuilder:
    """Roots, a short trunk on its `foot` and a limb into each quarter of the crown (`crown`: the boughs' origin): one
    skin, whose rings are shared where the trunk divides."""
    rng = stream(seed, "piece", name)
    lean = np.array([*rng.uniform(-0.06, 0.06, 2), 0.0])
    fork = foot + lean + UP * cfg["fork"]
    lows, highs = (np.array([crown + cfg["nodes"][i] @ np.linalg.matrix_power(QUARTER, k) for k in range(4)]) for i in (0, 1))
    bearing = np.unwrap(np.arctan2(lows[:, 1] - fork[1], lows[:, 0] - fork[0]))
    rings, shades = _trunk(cfg, rng, foot, lean, bearing)
    n, top = len(rings) * 8, len(rings) * 8 - 8
    pos, tone = [rings.reshape(-1, 3), (fork - UP * 0.08)[None]], [shades.ravel(), [0.4]]    # corner n: the crotch
    faces = [_band(k + np.arange(8), k + 8 + np.arange(8)) for k in range(0, top, 8)]
    for k in range(4):
        limb, end = _limb(cfg, rng, fork, lows[k], highs[k])
        first = n + 1 + 13 * k
        base = np.array([top + 2 * k, top + 2 * k + 1, n, top + (2 * k - 1) % 8])             # flute, valley, crotch, valley
        loops = [base] + [first + 4 * i + np.arange(4) for i in range(3)]
        faces += [_band(a, b) for a, b in zip(loops, loops[1:])]
        faces.append(np.stack([loops[3], np.roll(loops[3], -1), np.full(4, first + 12)], axis=1))
        pos += [limb.reshape(-1, 3), end[None]]
        tone += [np.repeat(cfg["limb_shade"], 4) * np.tile([1.0, 0.95, 0.75, 0.95], 3), [0.4]]
    pos, faces, tone = np.concatenate(pos), np.concatenate(faces), np.concatenate(tone)
    mb = MeshBuilder()
    mb.add(cfg["bark"], pos, smooth_normals(pos, faces), np.zeros((len(pos), 2)), faces, tone[:, None] * np.ones(3))
    return mb


def _twig(start, end, r: float) -> tuple:
    """A three-sided twig that ends in a point: (points, faces)."""
    way = _unit(end - start)
    ring = [start + _square_to(way, k * 2 * math.pi / 3) * r for k in range(3)]
    return np.array([*ring, end]), np.array([[0, 1, 3], [1, 2, 3], [2, 0, 3]])


# --- leaves -----------------------------------------------------------------------------------------------------------

def _waves(rng, size) -> callable:
    """A smooth bumpy field over space, 0 to 1; its bumps are `size` m long."""
    k = _unit(rng.normal(size=(5, 3))) * (2 * math.pi / rng.uniform(*size, 5))[:, None]
    phase = rng.uniform(0.0, 2 * math.pi, 5)
    return lambda p: np.clip(0.5 + sum(np.cos(_dot(p, k[i])[..., 0] + phase[i]) for i in range(5)) / 5.0, 0.0, 1.0)


def _spread(p: np.ndarray, want: np.ndarray, count: int) -> np.ndarray:
    """`count` of the points p, evenly apart: always the emptiest place next. The quarters beside this one count too,
    so two boughs that meet leave neither a seam nor a crowd."""
    gap, chosen = np.full(len(p), 9.0), [int(np.argmax(want))]
    while len(chosen) < count:
        for q in (p[chosen[-1]], p[chosen[-1]] @ QUARTER, p[chosen[-1]] @ QUARTER.T):
            gap = np.minimum(gap, np.sqrt(((p - q) ** 2).sum(axis=1)))
        chosen.append(int(np.argmax(gap * want)))
    return np.array(chosen)


def _sprigs(cfg: dict, crown: _Crown, rng) -> dict:
    """The leaves of the clipped surface: left and right of short twigs, the last one at the twig's end."""
    p = crown.surface(420)
    under = p[:, 2] < crown.center[2] - 0.85 * crown.half[2]
    want = np.where(under, cfg["underside"], 1.0) * (1.0 - cfg["gaps"] * _waves(rng, cfg["gap_size"])(p)) / crown.grown(p)
    want[under & (p[:, 0] ** 2 + p[:, 1] ** 2 < cfg["open_middle"] ** 2)] = 0.0      # below, one looks up into the limbs
    spot = p[_spread(p, want, int(cfg["sprigs"]))]
    out = crown.out(spot)
    spot = crown.center + (spot - crown.center) * (1.0 - cfg["relief"] * _waves(rng, cfg["relief_size"])(spot))[:, None]
    s, each = len(spot), int(cfg["sprig_leaves"])
    flow = _unit((spot - crown.center) * [1.0, 1.0, 0.0]) - UP * cfg["droop"]        # outward on top, down the sides
    flow = _unit(flow - out * _dot(flow, out))
    a = rng.uniform(-cfg["scatter"], cfg["scatter"], (s, 1))
    twig = _unit(flow * np.cos(a) + np.cross(out, flow) * np.sin(a) + out * cfg["stand"])
    side = _unit(np.cross(out, twig) + _square_to(twig, 0.0) * rng.uniform(-0.6, 0.6, (s, 1)))
    who, i = np.divmod(np.arange(s * each), each)
    n, t = len(who), i / (each - 1.0)
    turn = (1.0 - t) ** 0.6 * rng.uniform(0.75, 1.15, n) * cfg["spread"] * np.where(i % 2, 1.0, -1.0)
    along = _unit(twig[who] * np.cos(turn)[:, None] + side[who] * np.sin(turn)[:, None] - UP * cfg["hang"] * rng.uniform(0.4, 1.6, (n, 1)))
    face = out[who] * 0.75 + UP * cfg["face_up"] + rng.normal(0.0, cfg["loose"], (n, 3))
    grown = crown.grown(spot)
    length = cfg["sprig"] * rng.uniform(0.85, 1.15, s) * grown
    long = rng.uniform(*cfg["leaf_length"], n) * (1.0 - 0.18 * t) * grown[who]
    tone = rng.uniform(*cfg["tone"], s)[who] * rng.uniform(0.88, 1.1, n) * (0.86 + 0.24 * t)
    return {"at": spot[who] + twig[who] * ((t - 0.55) * length[who])[:, None], "along": along, "face": face, "long": long,
            "wide": long * cfg["leaf_width"], "belly": rng.uniform(*cfg["belly"], (n, 2)),
            "tint": tone[:, None] * np.where(rng.random((n, 1)) < cfg["thin"], cfg["thin_tint"], 1.0)}


def _filling(cfg: dict, crown: _Crown, rng) -> dict:
    """The darker leaves inside, every way round: they close the crown, so the shade under it stays."""
    p = rng.uniform(-1.0, 1.0, (900, 3))
    p[:, :2] = np.abs(p[:, :2])
    p = crown.center + p * crown.half
    lo, hi = cfg["inner_depth"]
    p = p[(crown.depth(p) > lo) & (crown.depth(p) < hi) & (p[:, 2] > cfg["crown_base"] + cfg["inner_base"])]
    p = p[_spread(p, 1.0 / crown.grown(p), int(cfg["inner"]))]
    n = len(p)
    face = _unit(_unit(rng.normal(size=(n, 3))) + crown.out(p) * 0.4 + UP * 0.3)
    along = _square_to(face, rng.uniform(0.0, 2 * math.pi, n))
    long = rng.uniform(*cfg["inner_length"], n) * crown.grown(p)
    return {"at": p - along * long[:, None] * 0.5, "along": along, "face": face, "long": long, "wide": long * cfg["inner_width"],
            "belly": rng.uniform(*cfg["belly"], (n, 2)), "tint": rng.uniform(0.75, 1.0, (n, 1)) * np.ones(3)}


def _blades(cfg: dict, crown: _Crown, leaf: dict) -> tuple:
    """(corners (N, 4, 3), faces they show) of folded leaves: base, one edge, tip, other edge. The shears push a leaf
    that stands out of the clipped shape back inside, whole."""
    along, long, wide = leaf["along"], leaf["long"][:, None], leaf["wide"][:, None]
    face = _unit(leaf["face"] - along * _dot(leaf["face"], along))
    side, fold = np.cross(face, along) * wide / 2.0, face * cfg["fold"] * wide
    left, right = (leaf["at"] + along * long * leaf["belly"][:, k:k + 1] + fold for k in (0, 1))
    pos = np.stack([leaf["at"], left + side, leaf["at"] + along * long - fold * 0.6, right - side], axis=1)
    worst = np.take_along_axis(pos, crown.depth(pos).argmax(axis=1)[:, None, None], axis=1)
    over = np.maximum(crown.depth(worst), 1.0)[..., None]
    return pos - (worst - crown.center) * (1.0 - 1.0 / over), face


def _colors(cfg: dict, crown: _Crown, pos: np.ndarray, tint: np.ndarray) -> np.ndarray:
    """Dark inside and below, light outside and on top; the brightest leaves are young and yellower."""
    s = np.clip((crown.depth(pos) - cfg["dark_depth"]) / (1.0 - cfg["dark_depth"]), 0.0, 1.0) ** 1.4
    high = np.clip((pos[:, 2] - crown.center[2]) / crown.half[2], -1.0, 1.0)
    light = ((cfg["dark"] + (1.0 - cfg["dark"]) * s) * (1.0 + cfg["top_light"] * high))[:, None] * tint
    return np.clip(cfg["full_light"] * (light + np.clip(light - 0.6, 0.0, 1.0) * np.array(cfg["young"])), 0.01, 1.0)


def bough(seed: int, name: str, cfg: dict) -> MeshBuilder:
    """The leaves and twigs of one quarter of a crown (x and y above 0), its origin on the crown's axis."""
    rng = stream(seed, "piece", name)
    crown, mb = _Crown(cfg), MeshBuilder()
    kinds = [_sprigs(cfg, crown, rng), _filling(cfg, crown, rng)]
    leaf = {key: np.concatenate([k[key] for k in kinds]) for key in kinds[0]}
    pos, face = _blades(cfg, crown, leaf)
    n, pos = len(pos), pos.reshape(-1, 3)
    nrm = _unit(np.repeat(face, 4, axis=0) + crown.out(pos) * cfg["soft"])       # lit as a part of the crown, not each alone
    faces = np.array([[0, 2, 1], [0, 3, 2]]) + 4 * np.arange(n)[:, None, None]
    tint = np.repeat(leaf["tint"], 4, axis=0) * np.tile(cfg["blade_tones"], n)[:, None]
    mb.add(cfg["leaf"], pos, nrm, np.zeros((len(pos), 2)), faces, _colors(cfg, crown, pos, tint))
    low, high = np.array(cfg["nodes"])
    for x, y, z, k in cfg["twigs"]:
        end = crown.center + crown.half * [x, y, z] + rng.uniform(-0.15, 0.15, 3)
        pos, faces = _twig(low * (1.0 - k) + high * k, end, cfg["twig_radius"])
        mb.add(cfg["leaf"], pos, smooth_normals(pos, faces), np.zeros((4, 2)), faces, np.tile(cfg["twig_tint"], (4, 1)))
    return mb
