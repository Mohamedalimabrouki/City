"""The coppersmiths' souk (Souk en Nhas): a stocked wooden niche and a wall of trays. The street lies along +y."""
from __future__ import annotations

import math

import numpy as np

from ..rng import stream
from .builder import MeshBuilder, add_triangles
from .props import _bar, _faces, _flat, _front, _side

UP = ((1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0))      # turn axes of a standing pot
OUT = ((0.0, 0.0, 1.0), (1.0, 0.0, 0.0), (0.0, 1.0, 0.0))     # turn axes of a disc facing the street


def pieces(seed: int, cfg: dict) -> dict:
    return {
        "shop_front_copper": _shop(cfg, stream(seed, "piece", "shop_front_copper")),
        "copper_display": _display(cfg, stream(seed, "piece", "copper_display")),
    }


def _turned(mb, centre, axes, profile, sides: int) -> None:
    """A lathe shape: `profile` is (radius, height, material) steps; the material paints the band ending there."""
    u, v, w = (np.array(a) for a in axes)
    t = np.arange(sides + 1) * 2 * math.pi / sides
    ring = np.cos(t)[:, None] * u + np.sin(t)[:, None] * v
    for (r0, h0, _), (r1, h1, mat) in zip(profile, profile[1:]):
        a, b = centre + ring * r0 + w * h0, centre + ring * r1 + w * h1
        tris = []
        for k in range(sides):
            if r0 > 0:
                tris.append([a[k], a[k + 1], b[k + 1]])
            if r1 > 0:
                tris.append([a[k], b[k + 1], b[k]])
        add_triangles(mb, tris, mat)


def _tray(mb, cfg, x, y, z, r, metal, sides) -> None:
    """A round engraved tray: raised rim, a dark chased ring and a bright boss."""
    dark = cfg["dark"]
    _turned(mb, np.array([x, y, z]), OUT,
            [(r, 0.0, metal), (r, 0.03, metal), (0.82 * r, 0.018, metal), (0.55 * r, 0.018, dark),
             (0.0, 0.034, cfg["brass"] if metal == cfg["copper"] else cfg["copper"])], sides)


def _coffee_pot(mb, cfg, x, y, z, h, metal, turn: float) -> None:
    """A coffee pot: round belly, narrow neck, pointed lid and a long straight handle."""
    r = 0.3 * h
    _turned(mb, np.array([x, y, z]), UP,
            [(0.7 * r, 0.0, metal), (r, 0.3 * h, metal), (0.5 * r, 0.62 * h, metal), (0.68 * r, 0.76 * h, cfg["brass"]),
             (0.0, h, metal)], 6)
    d = np.array([math.cos(turn), math.sin(turn), 0.0])
    _bar(mb, np.array([x, y, z + 0.58 * h]) + d * 0.5 * r, np.array([x, y, z + 0.82 * h]) + d * 2.5 * r,
         0.009, cfg["dark"])


def _stack(mb, cfg, x, y, z, r) -> None:
    """A cauldron with a couscous steamer on it and a domed lid."""
    c, b, d = cfg["copper"], cfg["brass"], cfg["dark"]
    _turned(mb, np.array([x, y, z]), UP,
            [(0.72 * r, 0.0, c), (r, 0.6 * r, c), (0.85 * r, 1.15 * r, c), (0.96 * r, 1.22 * r, b),
             (0.66 * r, 1.25 * r, d), (0.8 * r, 1.85 * r, b), (0.85 * r, 1.93 * r, d), (0.4 * r, 2.3 * r, c),
             (0.0, 2.45 * r, b)], 6)


def _lamp(mb, cfg, x, y, low: float, top: float) -> None:
    """A pierced brass lamp on its chain; the dark band reads as the cut-outs."""
    b, d = cfg["brass"], cfg["dark"]
    _turned(mb, np.array([x, y, low]), UP,
            [(0.0, 0.0, b), (0.06, 0.07, b), (0.095, 0.12, b), (0.095, 0.21, d), (0.11, 0.23, b), (0.0, 0.34, b)], 6)
    _bar(mb, (x, y, low + 0.33), (x, y, top), 0.006, d)


def _carpentry(mb, cfg) -> None:
    """The niche: dark back, wooden jambs and lintel, one shelf and the panelled counter."""
    wood, shelf = cfg["wood"], cfg["shop"]["shelf_z"]
    _faces(mb, [_front(-1.18, 1.18, 0.85, 2.38, 0.03)], cfg["back"])
    _faces(mb, [_front(-1.3, -1.18, 0.0, 2.38, 0.1), _front(1.18, 1.3, 0.0, 2.38, 0.1),
                _front(-1.3, 1.3, 2.38, 2.5, 0.1), _flat(-1.18, 1.18, 0.0, 0.1, 2.38, down=True),
                _flat(-1.3, 1.3, 0.0, 0.1, 2.5),
                _side(-1.18, 0.0, 0.1, 0.0, 2.38), _side(1.18, 0.0, 0.1, 0.0, 2.38, left=True),
                _side(-1.3, 0.0, 0.1, 0.0, 2.5, left=True), _side(1.3, 0.0, 0.1, 0.0, 2.5),
                _front(-1.18, 1.18, shelf - 0.05, shelf, 0.28), _flat(-1.18, 1.18, 0.03, 0.28, shelf),
                _flat(-1.18, 1.18, 0.03, 0.28, shelf - 0.05, down=True),
                _front(-1.18, 1.18, 0.0, 0.85, 0.53), _side(1.18, 0.03, 0.53, 0.0, 0.85),
                _side(-1.18, 0.03, 0.53, 0.0, 0.85, left=True), _flat(-1.18, 1.18, 0.03, 0.55, 0.85),
                _front(-1.18, 1.18, 0.79, 0.85, 0.55), _flat(-1.18, 1.18, 0.53, 0.55, 0.79, down=True)], wood)
    _faces(mb, [_front(x - 0.3, x + 0.3, 0.14, 0.66, 0.536) for x in (-0.74, 0.0, 0.74)], cfg["back"])
    _faces(mb, [_front(-1.18, 1.18, 0.73, 0.76, 0.536)], cfg["brass"])


def _shop(cfg: dict, rng) -> MeshBuilder:
    """Trays on the back wall, coffee pots on the shelf, steamers on the counter, two hanging lamps."""
    mb, spec = MeshBuilder(), cfg["shop"]
    metals = (cfg["brass"], cfg["copper"])
    _carpentry(mb, cfg)
    for k, (x, z, r) in enumerate(spec["trays"]):
        _tray(mb, cfg, x, 0.035 + 0.012 * (k % 2 == 0), z, r, metals[k % 2], spec["tray_sides"])
    for k, x in enumerate(spec["pots"]):
        _coffee_pot(mb, cfg, x, 0.17, spec["shelf_z"], 0.27 + 0.05 * (k % 2), metals[(k + 1) % 2],
                    float(rng.uniform(-0.2, 0.5)))
    for x, r in spec["stacks"]:
        _stack(mb, cfg, x, 0.3, 0.85, r)
    for k, r in enumerate((0.15, 0.11)):     # two nested-size basins in the middle of the counter
        x = -0.24 + 0.42 * k
        _turned(mb, np.array([x, 0.32, 0.85]), UP,
                [(0.65 * r, 0.0, metals[1 - k]), (r, 0.8 * r, metals[1 - k]), (0.86 * r, 0.8 * r, metals[0]),
                 (0.0, 0.35 * r, cfg["dark"])], 8)
    for x, low in spec["lamps"]:
        _lamp(mb, cfg, x, 0.43, low, 2.38)
    _faces(mb, [_flat(-1.18, 1.18, 0.4, 0.46, 2.38, down=True), _front(-1.18, 1.18, 2.38, 2.42, 0.46),
                _flat(-1.18, 1.18, 0.1, 0.46, 2.42)], cfg["wood"])     # the beam the lamps hang from
    return mb


def _display(cfg: dict, rng) -> MeshBuilder:
    """Trays and pans of different sizes on hooks, cauldrons and steamers standing below."""
    mb, spec = MeshBuilder(), cfg["display"]
    metals = (cfg["brass"], cfg["copper"])
    for z in (1.58, 2.08):      # two wooden hanging rails
        _faces(mb, [_front(-0.92, 0.92, z, z + 0.05, 0.028), _flat(-0.92, 0.92, 0.02, 0.028, z + 0.05)], cfg["wood"])
    for k, (x, z, r) in enumerate(spec["trays"]):
        _tray(mb, cfg, x, 0.02 if k < 3 else 0.03, z, r, metals[k % 2], spec["tray_sides"])
    for k, (x, z, r) in enumerate(spec["pans"]):
        _turned(mb, np.array([x, 0.035, z]), OUT,
                [(r, 0.0, metals[1]), (r, 0.045, metals[1]), (0.8 * r, 0.045, metals[0]), (0.0, 0.015, cfg["dark"])], 8)
        _bar(mb, (x, 0.05, z + 0.9 * r), (x + float(rng.uniform(-0.03, 0.03)), 0.05, z + r + 0.24), 0.012, cfg["dark"])
    for x, r, metal in ((-0.6, 0.2, 1), (0.0, 0.2, 0), (0.6, 0.2, 1)):
        _turned(mb, np.array([x, 0.45, 0.0]), UP,
                [(0.7 * r, 0.0, metals[metal]), (r, 0.13, metals[metal]), (0.82 * r, 0.27, metals[metal]),
                 (0.94 * r, 0.3, cfg["brass"]), (0.0, 0.41, metals[metal])], 10)
    _stack(mb, cfg, 0.0, 0.45, 0.39, 0.13)
    _coffee_pot(mb, cfg, -0.6, 0.45, 0.39, 0.34, metals[0], float(rng.uniform(-0.3, 0.3)))
    _coffee_pot(mb, cfg, 0.6, 0.45, 0.39, 0.26, metals[0], math.pi + float(rng.uniform(-0.3, 0.3)))
    return mb
