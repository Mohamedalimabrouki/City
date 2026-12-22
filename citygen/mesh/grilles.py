"""Sidi Bou Said window grilles: a bellied cage of painted iron over a dark pane. The street lies along +y."""
from __future__ import annotations

import math

import numpy as np

from .builder import MeshBuilder
from .props import _faces, _flat, _front, _side

STONE = "stone_frame"


def _window(mb, cfg):
    """The stone surround, the pane and the sill: only the faces that show."""
    w, h, rim, low = cfg["width"] / 2, cfg["height"], cfg["surround"], cfg["surround_low"]
    back, face = cfg["surround_depth"]
    x, top = w + rim, h + low
    _faces(mb, [_front(-x, -w, 0.0, h, face), _front(w, x, 0.0, h, face), _front(-x, x, h, top, face),
                _side(x, back, face, -low, top), _side(-x, back, face, -low, top, left=True),
                _flat(-x, x, back, face, top)], STONE)
    _faces(mb, [_front(-w, w, 0.0, h, cfg["glass_depth"])], "glass_dark")
    sx, (z0, z1), deep = w + cfg["sill_over"], cfg["sill"], cfg["sill_depth"]
    _faces(mb, [_front(-sx, sx, z0, z1, deep), _flat(-sx, sx, 0.0, deep, z1), _flat(-sx, sx, 0.0, deep, z0, down=True),
                _side(sx, 0.0, deep, z0, z1), _side(-sx, 0.0, deep, z0, z1, left=True)], STONE)


def _upright(x, profile, half, ridge) -> list:
    """A triangular bar up the (height, depth) profile: two faces per length, none toward the wall."""
    out = []
    for (z0, y0), (z1, y1) in zip(profile, profile[1:]):
        for a, b in ((x, x - half), (x + half, x)):
            ya, yb = (ridge, 0.0) if a == x else (0.0, ridge)
            out.append([(a, y0 + ya, z0), (b, y0 + yb, z0), (b, y1 + yb, z1), (a, y1 + ya, z1)])
    return out


def _rail(mb, z, y, cfg, mat):
    """A level bar across the cage, turned back into the frame at both ends."""
    half, ridge = cfg["rail"]
    x, wall = cfg["rail_half"], cfg["surround_depth"][1]
    quads = [[(x, y + ridge, z), (-x, y + ridge, z), (-x, y, z + half), (x, y, z + half)],
             [(x, y, z - half), (-x, y, z - half), (-x, y + ridge, z), (x, y + ridge, z)]]
    for side in (-1, 1):
        x0, x1 = sorted((side * x, side * (x - 2 * half)))
        quads += [_side(side * x, wall, y, z - half, z + half, left=side < 0), _flat(x0, x1, wall, y, z + half)]
    _faces(mb, quads, mat)


def _ring(x, cfg) -> list:
    """A flat iron circle in the band, seen from the street."""
    (big, small), (z, y), sides = cfg["ring"], cfg["ring_at"], cfg["ring_sides"]
    t = [2 * math.pi * k / sides for k in range(sides + 1)]
    outer = [(x - big * math.cos(a), y, z + big * math.sin(a)) for a in t]
    inner = [(x - small * math.cos(a), y, z + small * math.sin(a)) for a in t]
    return [[outer[k], outer[k + 1], inner[k + 1], inner[k]] for k in range(sides)]


def _diamond(x, z, y, half_w, half_h) -> list:
    """A pointed knot facing the street."""
    return [(x, y, z - half_h), (x - half_w, y, z), (x, y, z + half_h), (x + half_w, y, z)]


def _crest(cfg) -> list:
    """Two bars meeting in a point over the top rail, with a spear head on it."""
    (span, foot, point), y, half = cfg["crest"], cfg["crest_depth"], cfg["crest_bar"]
    quads = []
    for x0, z0, x1, z1 in ((span, foot, 0.0, point), (0.0, point, -span, foot)):
        along = np.array([x1 - x0, z1 - z0])
        nx, nz = np.array([-along[1], along[0]]) / np.linalg.norm(along) * half
        quads.append([(x0 + nx, y, z0 + nz), (x0 - nx, y, z0 - nz), (x1 - nx, y, z1 - nz), (x1 + nx, y, z1 + nz)][::-1])
    return quads + [_diamond(0.0, cfg["tip_at"], y + 0.003, *cfg["tip"])]


def window_grille(cfg: dict, mat: str) -> MeshBuilder:
    """One window: stone, pane, then the cage painted in `mat`."""
    mb = MeshBuilder()
    _window(mb, cfg)
    count, spread = cfg["bars"], cfg["spread"]
    xs = [-spread + 2 * spread * k / (count - 1) for k in range(count)]
    _faces(mb, [q for x in xs for q in _upright(x, cfg["profile"], *cfg["bar"])], mat)
    for z, y in cfg["rails"]:
        _rail(mb, z, y, cfg, mat)
    z, y = cfg["collar_at"]
    knots = [_diamond(x, z, y, *cfg["collar"]) for x in xs]
    rings = [q for a, b in zip(xs, xs[1:]) for q in _ring((a + b) / 2, cfg)]
    _faces(mb, rings + knots + _crest(cfg), mat)
    return mb


def pieces(seed: int, cfg: dict) -> dict:
    """{piece name: mesh} for the five paint colors. The shape takes no random draws."""
    return {f"window_grille_{color}": window_grille(cfg, mat) for color, mat in cfg["paint"].items()}
