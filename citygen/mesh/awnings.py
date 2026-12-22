"""Striped canvas shop awnings on folding iron arms. The wall is at y = 0, the street along +y."""
from __future__ import annotations

import math

import numpy as np

from .builder import MeshBuilder, add_triangles
from .plants import tube
from .props import _bar


def pieces(seed: int, cfg: dict) -> dict:
    """One awning per color; nothing here is random, so `seed` is not used."""
    return {color: awning(cfg, color) for color in cfg["colors"]}


def awning(cfg: dict, color: str) -> MeshBuilder:
    """Sagging striped cloth, scalloped valance, roller, front bar, end brackets and two folding arms."""
    mb = MeshBuilder()
    half, count = cfg["cloth_half"], cfg["stripes"]
    edges = np.linspace(-half, half, count + 1)
    for k, (x0, x1) in enumerate(zip(edges, edges[1:])):
        mat = color if k % 2 == 0 else cfg["cream"]
        _cloth(mb, cfg, x0, x1, mat)
        _valance(mb, cfg, x0, x1, mat)
    _rods(mb, cfg, color)
    for side in (-1, 1):
        _end(mb, cfg, side)
    return mb


def _two_faced(mb, tris, back, mat):
    """The triangles and their reversed twins moved by `back`: cloth seen from both sides."""
    was, mb.fine = mb.fine, True
    tris = np.asarray(tris, dtype=np.float64)
    add_triangles(mb, tris, mat)
    add_triangles(mb, tris[:, ::-1] + back, mat)
    mb.fine = was


def _cloth(mb, cfg, x0, x1, mat):
    """One stripe from the roller to the front bar, hanging lower away from the arms."""
    half = cfg["cloth_half"]

    def at(x, point):
        y, z, sag = point
        return [x, y, z - sag * (1.0 - (x / half) ** 2)]

    tris = []
    for p, q in zip(cfg["profile"], cfg["profile"][1:]):
        a, b, c, d = at(x0, p), at(x1, p), at(x1, q), at(x0, q)
        tris += [[a, b, c], [a, c, d]]
    _two_faced(mb, tris, [0.0, 0.0, -cfg["cloth_gap"]], mat)


def _valance(mb, cfg, x0, x1, mat):
    """The hanging front edge of one stripe, cut in a round scallop."""
    y, top, _ = cfg["profile"][-1]
    low, mid = cfg["bottom"], top - cfg["valance_drop"]
    cx, r = (x0 + x1) / 2, (x1 - x0) / 2
    arc = [[cx + r * math.cos(a), y, mid - (mid - low) * math.sin(a)] for a in np.linspace(0, math.pi, 5)]
    outline = [[x0, y, top], [x1, y, top], *arc]
    tris = [[outline[0], outline[i], outline[i + 1]] for i in range(1, len(outline) - 1)]
    _two_faced(mb, tris, [0.0, -cfg["cloth_gap"], 0.0], mat)


def _rods(mb, cfg, color):
    """The roller tube wound with cloth at the wall and the iron bar at the front."""
    half = cfg["cloth_half"]
    y, z, r = cfg["roller"]
    tube(mb, [-half, y, z], [half, y, z], r, r, 8, color)
    y, z, r = cfg["front_bar"]
    tube(mb, [-half - 0.02, y, z], [half + 0.02, y, z], r, r, 6, cfg["metal"], turn=math.pi)


def _block(mb, x0, x1, part, mat):
    """A box on the wall without its hidden back face."""
    y0, y1, z0, z1 = part
    v = np.array([[x, y, z] for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)])
    faces = ((0, 2, 3, 1), (4, 5, 7, 6), (2, 6, 7, 3), (1, 3, 7, 5), (0, 4, 6, 2))
    add_triangles(mb, [v[[f[i] for i in t]] for f in faces for t in ((0, 1, 2), (0, 2, 3))], mat)


def _end(mb, cfg, side):
    """The roller bracket, the wall shoe of the arm and the two links of the folding arm."""
    metal = cfg["metal"]
    for part, inner in ((cfg["bracket"], cfg["cloth_half"]), (cfg["shoe"], cfg["arm_x"] - 0.035)):
        outer = cfg["half_width"] if part is cfg["bracket"] else cfg["arm_x"] + 0.035
        _block(mb, *sorted((side * inner, side * outer)), part, metal)
    points = [(side * cfg["arm_x"], y, z) for y, z in cfg["arm"]]
    for p, q in zip(points, points[1:]):
        _bar(mb, p, q, cfg["arm_r"], metal)
