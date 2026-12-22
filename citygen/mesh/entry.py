"""A studded medina gate and its pierced wall lamp. The street lies along +y."""
from __future__ import annotations

import math

import numpy as np
from shapely.geometry import box

from ..rng import stream
from .boats import prisms
from .builder import MeshBuilder, add_triangles
from .canopy import canopy, landing
from .entry_garden import bougainvillea, window_garden
from .geranium import geranium
from .prickly_pear import prickly_pear
from .plants import tube
from .props import _faces, _front, _slab

BRASS, BRONZE = "entry_brass", "entry_bronze"
MARBLE, SLATE = "entry_marble", "entry_slate"


ADDITIONS = {
    "pot_prickly_pear": ("pot", "ground"),
    "hood_ceramic": ("wall_prop", "wall"),
    "entry_landing": ("wall_prop", "wall"),
    "entry_bell": ("wall_prop", "wall"),
    "entry_course": ("wall_prop", "wall"),
    "climber_entry": ("plant", "wall"),
    "window_jasmine": ("wall_prop", "wall"),
}


def entry_pieces(seed: int, cfg: dict) -> dict:
    """Each model owns its draws, including those that replace an existing piece."""
    return {
        "pot_prickly_pear": prickly_pear(cfg["pear"], stream(seed, "piece", "pot_prickly_pear")),
        "hood_ceramic": canopy(cfg["hood"], stream(seed, "piece", "hood_ceramic")),
        "climber_entry": bougainvillea(cfg["vine"], stream(seed, "piece", "climber_entry")),
        "entry_landing": landing(cfg["door"]),
        "entry_bell": _bell(cfg["finish"]),
        "entry_course": _course(cfg["finish"]),
        "window_jasmine": window_garden(cfg["sill"], stream(seed, "piece", "window_jasmine")),
        **{name: painted_gate(cfg["door"], stream(seed, "piece", name), *paint)
           for name, paint in cfg["colors"].items()},
        "lantern": wall_lantern(cfg["lantern"]),
        "pot_plant_b": geranium(cfg["geranium"], stream(seed, "piece", "pot_plant_b")),
    }


def _arch(mb, cfg):
    """Sweep the stepped stone profile over the opening. Two chords per wedge of stone."""
    count = cfg["blocks"]
    a = np.linspace(0, math.pi, count * 2 + 1)
    radial = np.stack([np.cos(a), np.zeros_like(a), np.sin(a)], axis=1)
    for offset, y, mat in cfg["moulding"]:
        ring = (cfg["radius"] + offset) * radial + [0, y, cfg["spring"]]
        if mat:
            band = np.stack([prev[:-1], prev[1:], ring[1:], ring[:-1]], axis=1)
            if mat == "blocks":
                dark = (np.arange(2 * count) // 2) % 2 == 1
                _faces(mb, band[dark], SLATE)
                _faces(mb, band[~dark], MARBLE)
            else:
                _faces(mb, band, mat)
        prev = ring


def _pier(mb, cfg, side):
    """A pair of turned collars and step-cut capitals around a slender attached column."""
    centre, r, y = cfg["jamb"]
    x, top = side * centre, cfg["spring"]
    a, b = sorted((side * cfg["radius"], side * (cfg["radius"] + cfg["moulding"][-1][0])))
    _slab(mb, box(a, 0, b, top), -0.008, 0.115, MARBLE)
    cap = cfg["cap"]
    start, band = cap[-1][0], cfg["collar"]
    tube(mb, [x, y, start], [x, y, top - start], r, r, 16, MARBLE)
    for z, direction in ((0, 1), (top, -1)):
        for (low, w, depth), (high, _, _) in zip(cap, cap[1:]):
            lo, hi = sorted((z + low * direction, z + high * direction))
            _slab(mb, box(x - w, lo, x + w, hi), 0.105, depth, "stone_frame" if low else MARBLE)
        for k, mat in enumerate((BRASS, SLATE, BRASS)):
            u = z + direction * (start + k * band)
            end = r if k == 2 else r * 1.08
            tube(mb, [x, y, u], [x, y, u + direction * band], r * 1.08, end, 16, mat)


def _panel(mb, cfg, side):
    """A recessed ceramic panel with a cobalt border, brass fillet and projecting stone sill."""
    cx, z, w, rows = cfg["panel"]
    a, b, top = side * cx - w / 2, side * cx + w / 2, z + rows * w
    for extra, y, mat in cfg["borders"]:
        _slab(mb, box(a - extra, z - extra, b + extra, top + extra), y - 0.05, y, mat)
    _slab(mb, box(a - 0.042, 0, b + 0.042, z - 0.09), -0.005, 0.058, "stone_frame")
    for base in (z - 0.09, top + 0.044):
        _slab(mb, box(a - 0.06, base, b + 0.06, base + 0.046), -0.005, 0.084, MARBLE)
    pos = np.array(_front(a, b, z, top, cfg["borders"][-1][1] + 0.002))
    mb.add("entry_tile", pos, [[0, 1, 0]] * 4, pos[:, [0, 2]] - [a, z], [[0, 1, 2], [0, 2, 3]])


def _boards(mb, cfg, rng):
    """Each board has a bright and a dark bevel. Its top runs into the arch's inner reveal."""
    r, h, y = cfg["radius"], cfg["spring"], cfg["face"]
    n, bevel = cfg["planks"], cfg["bevel"]
    edges = np.linspace(-r, r, n + 1)
    for a, b in zip(edges, edges[1:]):
        x = np.r_[a, np.linspace(a + bevel, b - bevel, 5), b]
        depth = np.full_like(x, y)
        depth[[0, -1]] -= bevel
        bottom = np.stack([x, depth, np.zeros_like(x)], 1)
        top = bottom.copy()
        top[:, 2] = h + np.sqrt(np.maximum(0, (r + bevel) ** 2 - x ** 2))
        q = np.stack([bottom[:-1], top[:-1], top[1:], bottom[1:]], 1)
        # Separate UV starts and a slight tint shift hide the texture repeat across the two leaves.
        p = q.reshape(-1, 3)
        uvs = p[:, [0, 2]] + rng.uniform(0, 1, 2)
        norm = np.cross(q[:, 1] - q[:, 0], q[:, 3] - q[:, 0])
        norm /= np.linalg.norm(norm, axis=1)[:, None]
        faces = np.arange(len(q))[:, None, None] * 4 + np.array([[0, 1, 2], [0, 2, 3]])
        tint = np.full((len(q), 4, 3), rng.uniform(*cfg["paint"]))
        tint[[0, -1]] *= 0.5
        mb.add("entry_cedar", p, np.repeat(norm, 4, axis=0), uvs, faces, col=tint)
    _slab(mb, box(-bevel * 5, 0, bevel * 5, h + r), y - bevel, y + 0.014, "entry_shadow")
    _slab(mb, box(-bevel, 0, bevel, h + r), y + 0.012, y + 0.017, BRASS)
    _slab(mb, box(-r, 0, r, cfg["threshold"]), -0.005, cfg["jamb"][2], "stone_frame")


def _bosses(mb, points, radius, mat):
    """Rounded nail heads. Each hexagonal rim sits on the wood, with one raised centre."""
    points = np.asarray(points)
    a = np.arange(6) * math.tau / 6
    radial = np.stack([np.cos(a), np.zeros_like(a), np.sin(a)], axis=1)
    shape = np.vstack([radial, [0, 0.75, 0]])
    normals = np.vstack([radial * 0.8 + [0, 0.6, 0], [0, 1, 0]])
    pos = (points[:, None, :] + shape * radius).reshape(-1, 3)
    k = np.arange(6)
    faces = np.stack([(k + 1) % 6, k, np.full_like(k, 6)], axis=1)
    idx = np.arange(len(points))[:, None, None] * 7 + faces
    mb.add(mat, pos, np.tile(normals, (len(points), 1)), pos[:, [0, 2]], idx)


def _nails(mb, cfg):
    """Mirror the smith's pattern: borders, diamonds, a pair of curling tendrils and a sunburst."""
    r, h, y = cfg["radius"], cfg["spring"], cfg["face"]
    step, nail = cfg["pitch"], cfg["nail"]
    outer = r - step
    half = [(outer, z) for z in np.arange(3 * step, h, step)]
    half += [(x, z) for x in np.arange(step * 1.5, outer - nail, step) for z in (3 * step, h)]
    for radius in (outer, outer * 0.51):
        arc = np.linspace(0, math.pi / 2, round(math.pi * radius / (2 * step)) + 1)[1:-1]
        half += [(radius * math.cos(t), h + radius * math.sin(t)) for t in arc]
    for a in np.arange(1, 6) * math.pi / 12:
        half += [(d * math.cos(a), h + d * math.sin(a)) for d in np.arange(outer * 0.61, outer - nail, step)]
    for x, z, rx, rz in cfg["diamonds"]:
        n = round(math.hypot(rx, rz) / step)
        corners = [(x, z + rz), (x + rx, z), (x, z - rz), (x - rx, z), (x, z + rz)]
        for a, b in zip(corners, corners[1:]):
            half.extend(np.linspace(a, b, n, endpoint=False))
    cx, cz = cfg["knocker"][:2]
    for side in (-1, 1):
        for t in np.linspace(0, 2 * math.pi, 12, endpoint=False):
            reach = step * (2.35 - 0.24 * t)
            half.append((cx + side * (step * 2 + reach * math.cos(t)), cz + step * 2.7 + reach * math.sin(t)))
    _bosses(mb, [(side * x, y, z) for x, z in half for side in (-1, 1)], nail, "stud_black")


def _knocker(mb, cfg, side):
    """A hanging brass ring, fixed through a raised pin on a scalloped escutcheon."""
    x, z, r, wire = cfg["knocker"]
    x *= side
    y = cfg["face"]
    for scale, mat, depth in ((1.12, "stud_black", wire), (0.88, BRASS, 1.5 * wire)):
        a = np.arange(24) * math.tau / 24
        d = r * scale * np.where(np.arange(24) % 2, 0.72, 1.0)
        _slab(mb, np.stack([x + d * np.cos(a), z + d * np.sin(a)], 1), y, y + depth, mat)
    pivot = y + 4 * wire
    tube(mb, [x, y, z], [x, pivot, z], 3 * wire, 2 * wire, 12, BRONZE)
    _bosses(mb, [(x, pivot, z)], 2.6 * wire, BRASS)
    _bosses(mb, [(x, y, z - 2 * r)], 2.4 * wire, BRONZE)
    # Closed torus: shared vertices all the way around the loop and its cross section.
    n, m = 24, 8
    a, b = np.mgrid[:n, :m] * math.tau / np.array([n, m])[:, None, None]
    radial = np.stack([np.sin(a), np.zeros_like(a), np.cos(a)], 2)
    normal = radial * np.cos(b)[:, :, None] + np.sin(b)[:, :, None] * [0, 1, 0]
    pos = [x, pivot - wire, z - r] + r * radial + wire * normal
    k = np.arange(n * m).reshape(n, m)
    j = np.roll(k, -1, 0)
    q = np.stack([k, j, np.roll(j, -1, 1), np.roll(k, -1, 1)], 2)
    mb.add(BRASS, pos, normal, pos[:, :, [0, 2]], q[:, :, [[0, 1, 2], [0, 2, 3]]])


def _bell(cfg):
    """A brass doorbell set in the palm of a blue glazed khamsa."""
    mb = MeshBuilder()
    r = cfg["bell"][2]
    half = np.array([[0, 1.55], [0.12, 1.52], [0.18, 1.37], [0.18, 0.62], [0.26, 0.64],
                     [0.26, 1.19], [0.34, 1.31], [0.49, 1.31], [0.58, 1.17], [0.58, 0.32],
                     [0.79, 0.63], [0.92, 0.66], [1.02, 0.56], [1.02, 0.34], [0.79, -0.26],
                     [0.46, -0.72], [0.39, -0.88], [0.45, -1.04], [0, -1.04]])
    hand = np.vstack([half, half[-2:0:-1] * [-1, 1]])
    for scale, depth, mat in ((1.08, 0.18, BRONZE), (1., 0.27, BRASS), (0.89, 0.31, "pear_cobalt")):
        _slab(mb, hand * r * scale, 0., r * depth, mat)
    for scale, depth, mat in ((0.54, 0.36, MARBLE), (0.44, 0.41, "pear_turquoise"), (0.34, 0.48, BRASS)):
        a = np.arange(20) * math.tau / 20
        p = np.column_stack([np.cos(a), np.sin(a)]) * scale * r
        _slab(mb, p, r * 0.30, r * depth, mat)
    _bosses(mb, [(0, 0.48 * r, 0)], 0.29 * r, BRONZE)
    _bosses(mb, [(0, 0.31 * r, end * r) for end in (-0.76, 1.19)], r * 0.07, BRASS)
    return mb


def _course(cfg):
    """One metre of the stringcourse. Stretch it to the clear span either side of the arch."""
    mb = MeshBuilder()
    for bottom, top, depth, finish in cfg["course"]:
        _slab(mb, box(-0.5, bottom, 0.5, top), 0., depth, finish)
    return mb


def _lock(mb, cfg):
    """Pierced key plate on the working leaf, secured above and below with domed pins."""
    x, z, r = cfg["key"]
    y = cfg["face"]
    outline = np.array([[0, 1.75], [0.57, 1.19], [0.45, 0.9], [1, 0.45], [1, -0.43],
                        [0.51, -0.92], [0.57, -1.18], [0, -1.75]])
    plate = np.vstack([outline, outline[-2:0:-1] * [-1, 1]])
    for scale, depth, mat in ((1.12, 0.19, "entry_shadow"), (1, 0.26, BRASS)):
        _slab(mb, [x, z] + plate * r * scale, y, y + r * depth, mat)
    a = np.linspace(-0.26 * math.pi, 1.26 * math.pi, 10)
    head = np.column_stack([0.28 * np.cos(a), 0.28 * np.sin(a) + 0.18])
    slot = np.vstack([head, [-0.24, -0.54], [0.24, -0.54]])
    _slab(mb, [x, z] + slot * r, y + 0.25 * r, y + 0.29 * r, "stud_black")
    _bosses(mb, [(x, y + r * 0.26, z + sign * r * 1.13) for sign in (-1, 1)], r * 0.16, BRONZE)


def blue_gate(cfg, rng) -> MeshBuilder:
    mb = MeshBuilder()
    _arch(mb, cfg)
    _boards(mb, cfg, rng)
    _nails(mb, cfg)
    _lock(mb, cfg)
    for side in (-1, 1):
        _pier(mb, cfg, side)
        _panel(mb, cfg, side)
        _knocker(mb, cfg, side)
    return mb


def painted_gate(cfg, rng, board, shadow) -> MeshBuilder:
    """The same gate in another paint: its boards and dark joints take that paint's two materials."""
    mb = blue_gate(cfg, rng)
    for old, new in (("entry_cedar", board), ("entry_shadow", shadow)):
        if new != old:   # the blue gate keeps its part order
            mb._parts[new] = mb._parts.pop(old)
    return mb


def _bracket(mb, cfg):
    """Wall plate, arm and a curved iron brace supporting the lantern at the hook."""
    w, depth, h = cfg["mount"]
    d, r = cfg["reach"], cfg["bracket"]
    _slab(mb, box(-w, -h, w, 0), 0, depth, "iron")
    _bosses(mb, [(0, depth, -h + w / 2), (0, depth, -w)], r, BRASS)
    tube(mb, [0, 0, -r], [0, d, -r], r, r, 8, "iron")
    t = np.linspace(0, math.pi / 2, 10)
    brace = np.stack([np.zeros_like(t), depth + d * 0.75 * (1 - np.cos(t)),
                      -h * 0.8 + (h * 0.8 - r) * np.sin(t)], 1)
    prisms(mb, "iron", brace[:-1], brace[1:], r * 0.7, sides=6)
    _bosses(mb, [(0, d - r, -r)], r * 1.6, BRASS)


def _cage(mb, low, high, wire):
    """Metal uprights with an open lozenge spanning each tapered pane."""
    middle = (low + high) / 2
    top = (high + np.roll(high, -1, axis=0)) / 2
    base = (low + np.roll(low, -1, axis=0)) / 2
    prisms(mb, "iron", low, high, wire * 1.65, sides=6)
    for ends in (middle, np.roll(middle, -1, axis=0)):
        prisms(mb, BRONZE, ends, top, wire, sides=5)
        prisms(mb, BRONZE, ends, base, wire, sides=5)
    # A brass diamond set in each light, tied into the lower end of the lattice.
    heart = base + (top - base) * 0.31
    across = (high - np.roll(high, -1, axis=0)) * 0.14
    crest = base + (top - base) * 0.52
    for sign in (-1, 1):
        corner = heart + across * sign
        prisms(mb, BRASS, base, corner, wire, sides=4)
        prisms(mb, BRASS, corner, crest, wire, sides=4)


def wall_lantern(cfg) -> MeshBuilder:
    """Faceted glass under a bell roof. Real ribs, pierced brasswork, one night-light source."""
    mb = MeshBuilder()
    _bracket(mb, cfg)
    a = (np.arange(cfg["spokes"]) + 0.5) * math.tau / cfg["spokes"]
    radial = np.stack([np.cos(a), np.sin(a), np.zeros_like(a)], 1)
    for radius, drop, mat in cfg["profile"]:
        ring = radius * radial + [0, cfg["reach"], -drop]
        if mat:
            faces = np.stack([prev, np.roll(prev, -1, axis=0), np.roll(ring, -1, axis=0), ring], 1)
            add_triangles(mb, faces[:, [[0, 1, 2], [0, 2, 3]]], mat)
            if mat == "lantern_glow":
                _cage(mb, prev, ring, cfg["wire"])
            elif mat == "iron" and abs(ring[0, 2] - prev[0, 2]) > cfg["bracket"]:
                prisms(mb, BRASS, prev, ring, cfg["wire"], sides=4)
        prev = ring
    return mb
