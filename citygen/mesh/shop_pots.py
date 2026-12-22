"""A Nabeul pottery shop: a whitewashed niche with blue shutters, glazed plates, bowls, tagines and jars."""
import math

import numpy as np

from citygen.mesh.builder import MeshBuilder, add_triangles
from citygen.mesh.props import _faces, _flat, _front, _side
from citygen.rng import stream

NAME = "shop_front_pots"


def _quads(mb: MeshBuilder, quads: list, mat: str) -> None:
    """Quads that may collapse to triangles at a point of the axis (degenerate halves are dropped)."""
    q = np.asarray(quads, dtype=np.float64)
    add_triangles(mb, np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]]), mat)


def _turned(mb: MeshBuilder, cx: float, cy: float, z: float, profile: list, sides: int) -> None:
    """A pot turned on the wheel: profile rows (radius, height, material of the band below), bottom up."""
    t = np.linspace(0.0, 2 * math.pi, sides + 1) + math.pi / sides
    unit = np.stack([np.cos(t), np.sin(t)], 1)
    for (r0, h0, _), (r1, h1, mat) in zip(profile, profile[1:]):
        _quads(mb, [[(cx + r0 * unit[k][0], cy + r0 * unit[k][1], z + h0),
                     (cx + r0 * unit[k + 1][0], cy + r0 * unit[k + 1][1], z + h0),
                     (cx + r1 * unit[k + 1][0], cy + r1 * unit[k + 1][1], z + h1),
                     (cx + r1 * unit[k][0], cy + r1 * unit[k][1], z + h1)] for k in range(sides)], mat)


def _plate(mb: MeshBuilder, x: float, y: float, z: float, r: float, mats: tuple, sides: int) -> None:
    """A dish standing on edge, centre (x, z): painted rim, white well and a colored heart, leaning back."""
    t = np.linspace(0.0, 2 * math.pi, sides + 1)

    def ring(f: float, out: float) -> list:
        return [(x - r * f * math.cos(a), y + out - 0.12 * r * f * math.sin(a), z + r * f * math.sin(a)) for a in t]

    rows = [ring(1.0, 0.035), ring(0.74, 0.012), ring(0.4, 0.014), ring(0.0, 0.016)]
    for (a, b), mat in zip(zip(rows, rows[1:]), mats):
        _quads(mb, [[a[k], a[k + 1], b[k + 1], b[k]] for k in range(sides)], mat)


def _frame(mb: MeshBuilder, c: dict) -> None:
    """The niche: whitewashed back, lintel with a tile line, two open blue shutters, shelves and step."""
    w, h, d, sh, top = c["width"] / 2, c["height"], c["depth"], c["shutter"], c["lintel"]
    inner = w - sh
    _faces(mb, [_front(-w, w, 0.0, top, 0.0)], c["wall"])
    _faces(mb, [_front(-w, w, top, h, 0.18), _flat(-w, w, 0.0, 0.18, top, down=True), _flat(-w, w, 0.0, 0.18, h),
                _side(w, 0.0, 0.18, top, h), _side(-w, 0.0, 0.18, top, h, left=True)], c["wall"])
    _faces(mb, [_front(-inner, inner, top + 0.03, top + 0.08, 0.184)], c["paint_dark"])
    for s in (-1.0, 1.0):
        x0, x1 = sorted((s * inner, s * (w - 0.02)))
        _faces(mb, [_front(x0, x1, 0.05, top, 0.07), _side(x0, 0.0, 0.07, 0.05, top, left=True),
                    _side(x1, 0.0, 0.07, 0.05, top)], c["paint"])
        _faces(mb, [_front(x0 + 0.06, x1 - 0.06, a, b, 0.076) for a, b in ((0.18, 0.95), (1.1, 1.62))], c["paint_dark"])
    for z in c["shelves"]:
        _faces(mb, [_front(-inner, inner, z - 0.045, z, 0.24), _flat(-inner, inner, 0.0, 0.24, z),
                    _flat(-inner, inner, 0.0, 0.24, z - 0.045, down=True)], c["shelf"])
    # the whitewashed bench under the shelves and the tiled step that closes the front
    _faces(mb, [_front(-inner, inner, 0.05, 0.62, 0.26)], c["wall"])
    _faces(mb, [_flat(-inner, inner, 0.0, 0.3, 0.62), _front(-inner, inner, 0.57, 0.62, 0.3)], c["shelf"])
    _faces(mb, [_flat(-w, w, 0.0, d, 0.05), _front(-w, w, 0.0, 0.05, d),
                _side(w, 0.0, d, 0.0, 0.05), _side(-w, 0.0, d, 0.0, 0.05, left=True)], c["clay"])


def _wares(mb: MeshBuilder, c: dict, rng) -> None:
    """Plates on the top shelf, nested bowls below, tagines on the bench and jars at its foot."""
    glazes, white, clay = c["glazes"], c["glaze_white"], c["clay"]
    n, m, r = c["plate_sides"], c["pot_sides"], c["plate_radius"]
    low, mid, high = c["shelves"]
    turn = int(rng.integers(len(glazes)))
    for i, x in enumerate(c["plates_x"]):
        a, b = glazes[(turn + i) % len(glazes)], glazes[(turn + i + 1) % len(glazes)]
        _plate(mb, x, 0.07, high + r, r, (a, white, b), n)
    _plate(mb, 0.0, 0.07, mid + r * 0.95, r * 0.95, (glazes[turn], white, clay), n)
    for i, x in enumerate(c["stacks_x"]):
        a, b = glazes[(turn + 2 * i) % len(glazes)], glazes[(turn + 2 * i + 1) % len(glazes)]
        _turned(mb, x, 0.13, mid, [(0.07, 0.0, a), (0.135, 0.09, a), (0.092, 0.09, white), (0.11, 0.16, b),
                                  (0.07, 0.16, white), (0.085, 0.22, a), (0.0, 0.2, white)], m)
    for x, radius, dish, lid in c["tagines"]:
        _turned(mb, x, 0.16, 0.62, [(radius * 0.7, 0.0, dish), (radius, 0.07, dish), (radius * 0.82, 0.08, white),
                                   (radius * 0.2, 0.27, lid), (radius * 0.27, 0.32, dish), (0.0, 0.34, dish)], m)
    for x, radius, height, mat, kind in c["jars"]:
        height *= float(rng.uniform(0.96, 1.04))
        neck = 0.32 if kind == "amphora" else 0.55
        foot = 0.38 if kind == "amphora" else 0.65
        band = white if mat == clay else mat
        _turned(mb, x, c["depth"] - radius - 0.005, 0.05, [
            (radius * foot, 0.0, mat), (radius, height * 0.42, mat), (radius * 0.93, height * 0.55, band),
            (radius * neck, height * 0.8, mat), (radius * neck * 1.3, height, mat), (0.0, height * 0.96, "shop_dark")], m)


def pieces(seed: int, cfg: dict) -> dict:
    """The pottery shop front, with two dishes hung on its frame."""
    mb = MeshBuilder()
    rng = stream(seed, "piece", NAME)
    _frame(mb, cfg)
    _wares(mb, cfg, rng)
    x = cfg["width"] / 2 - cfg["shutter"] / 2 - 0.01
    for s, mats in ((-1.0, ("pear_turquoise", cfg["glaze_white"], "pear_cobalt")),
                    (1.0, ("spice_yellow", cfg["glaze_white"], "pear_turquoise"))):
        _plate(mb, s * x, 0.08, 1.95, 0.13, mats, cfg["pot_sides"])
    return {NAME: mb}
