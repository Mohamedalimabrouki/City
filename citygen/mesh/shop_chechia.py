"""The shop of the Souk des Chechias: dark turned wood and red felt caps. The street lies along +y."""
from __future__ import annotations

import math

import numpy as np

from ..rng import stream
from .builder import MeshBuilder, add_triangles
from .plants import tube
from .props import _box, _faces, _flat, _front


def pieces(seed: int, cfg: dict) -> dict:
    """The stocked shop front and the wall shelf, each with its own draws."""
    return {"shop_front_chechia": _shop(cfg, stream(seed, "piece", "shop_front_chechia")),
            "chechia_shelf": _wall_shelf(cfg, stream(seed, "piece", "chechia_shelf"))}


def _lathe(mb, x, y, profile, mat, sides=8, lid=True):
    """A turned shape from (z, radius) pairs, a flat face toward the street, with an optional top."""
    turn = math.pi / sides
    for (z0, r0), (z1, r1) in zip(profile, profile[1:]):
        tube(mb, (x, y, z0), (x, y, z1), r0, r1, sides, mat, turn=turn)
    if lid:
        z, r = profile[-1]
        t = turn + np.arange(sides) * 2 * math.pi / sides
        ring = np.stack([x - r * np.sin(t), y + r * np.cos(t), np.full(sides, z)], axis=1)
        add_triangles(mb, [(ring[0], ring[k], ring[k + 1]) for k in range(1, sides - 1)], mat)


def _cap(mb, cfg, x, y, z, height, tassel=True):
    """One chechia: a slightly tapered felt drum, its tassel falling over the front."""
    r = cfg["cap_radius"]
    _lathe(mb, x, y, [(z, r), (z + height, 0.88 * r)], cfg["felt"], sides=6)
    if tassel:
        front = y + 0.866 * r
        add_triangles(mb, [((x, front - 0.008, z + height), (x + 0.028, front + 0.006, z + height - 0.085),
                            (x - 0.028, front + 0.006, z + height - 0.085))][::1], cfg["tassel"])


def _plank(mb, x, y1, z0, z1, mat):
    """A shelf from the wall to y1: only the front, the top and the underside ever show."""
    _faces(mb, [_front(-x, x, z0, z1, y1), _flat(-x, x, 0.03, y1, z1), _flat(-x, x, 0.03, y1, z0, down=True)], mat)


def _teapot(mb, cfg, x, y, z):
    """A small brass teapot: belly, pointed lid and spout."""
    mat = cfg["brass"]
    _lathe(mb, x, y, [(z, 0.045), (z + 0.055, 0.085), (z + 0.12, 0.05), (z + 0.19, 0.008)], mat, lid=False)
    tube(mb, (x + 0.06, y, z + 0.045), (x + 0.17, y, z + 0.14), 0.018, 0.008, 4, mat)


def _cupboards(mb, cfg):
    """The open frames of the glazed cupboards at both ends (mullions only, no new night lights)."""
    z0, z1 = cfg["shelves"][0], 2.3
    for side in (-1, 1):
        for x in (side * 0.62, side * 1.14):
            _faces(mb, [_front(x - 0.022, x + 0.022, z0 - 0.2, z1, 0.3)], cfg["trim"])
        a, b = sorted((side * 0.62, side * 1.14))
        _faces(mb, [_front(a, b, 2.22, 2.3, 0.301)], cfg["trim"])
        _faces(mb, [_front((a + b) / 2 - 0.008, (a + b) / 2 + 0.008, z0 - 0.2, 2.22, 0.299)], cfg["brass"])


def _shop(cfg, rng) -> MeshBuilder:
    """Carved front: cornice, turned columns, cupboards, shelves of caps and a low counter."""
    mb = MeshBuilder()
    wood, brass, high = cfg["wood"], cfg["brass"], cfg["cap_height"]
    _box(mb, -1.3, 1.3, 0.0, 0.03, 0.0, 2.5, cfg["back"])
    _box(mb, -1.3, 1.3, 0.0, 0.55, 2.34, 2.5, wood)
    _faces(mb, [_flat(-1.3, 1.3, 0.03, 0.55, 2.34, down=True)], wood)
    _faces(mb, [_front(-1.3, 1.3, 2.39, 2.41, 0.5495)], brass)
    for x in (-1.21, 1.21):
        _box(mb, x - 0.09, x + 0.09, 0.37, 0.55, 0.0, 0.12, wood)
        _lathe(mb, x, 0.46, cfg["column"] + [[2.34, 0.08]], wood, lid=False)
    _cupboards(mb, cfg)
    count = cfg["per_shelf"]
    for row, z in enumerate(cfg["shelves"]):
        _plank(mb, 1.18, 0.29, z - 0.045, z, wood)
        for k in range(count):
            x = -0.99 + 1.98 * k / (count - 1)
            _cap(mb, cfg, x, 0.16, z, high * float(rng.uniform(0.95, 1.12)), tassel=(k + row) % 2 == 0)
    _box(mb, -0.92, 0.92, 0.03, 0.5, 0.0, 0.74, wood)
    _box(mb, -1.0, 1.0, 0.03, 0.55, 0.74, 0.8, cfg["trim"])
    for x in (-0.6, 0.0, 0.6):
        _faces(mb, [_front(x - 0.23, x + 0.23, 0.14, 0.62, 0.501)], cfg["trim"])
        _faces(mb, [_front(x - 0.18, x + 0.18, 0.19, 0.57, 0.502)], wood)
    for x in (-0.76, -0.48):                      # caps drying on wooden head blocks
        _lathe(mb, x, 0.33, [(0.8, 0.07), (0.9, 0.045)], cfg["trim"], sides=6, lid=False)
        _cap(mb, cfg, x, 0.33, 0.9, high)
    for x, tiers in ((0.5, 3), (0.76, 2)):        # stacks fresh from the finisher
        for k in range(tiers):
            _cap(mb, cfg, x, 0.33, 0.8 + k * 0.085, 0.085, tassel=k == tiers - 1)
    _teapot(mb, cfg, 0.02, 0.36, 0.8)
    return mb


def _wall_shelf(cfg, rng) -> MeshBuilder:
    """Three planks of caps hung on the wall; two tall stacks close the top row."""
    mb = MeshBuilder()
    for row, z in enumerate(cfg["shelf_rows"]):
        _box(mb, -1.1, 1.1, 0.0, 0.32, z - 0.04, z, cfg["wood"])
        for k in range(7):
            tall = row == 2 and k in (1, 5)
            high = 0.28 if tall else cfg["cap_height"] * float(rng.uniform(0.92, 1.1))
            _cap(mb, cfg, -0.96 + 0.32 * k, 0.17, z, high)
    return mb
