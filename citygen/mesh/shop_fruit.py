"""The greengrocer of the Marche Central: tiered slatted crates heaped with fruit, mint bunches,
a hanging scale and a striped valance, and the two fruit crates set on the pavement."""
from __future__ import annotations

import math

import numpy as np

from ..rng import stream
from .builder import MeshBuilder
from .props import _faces, _flat, _front, _side


def _fruit(mb: MeshBuilder, c, r: float, mat: str, turn: float, sides: int = 5) -> None:
    """The top of a round fruit: two rings and an apex, smooth normals, no hidden underside."""
    a = turn + 2 * math.pi * np.arange(sides) / sides
    ring = np.stack([np.cos(a), np.sin(a), np.zeros(sides)], axis=1)
    nrm = np.concatenate([ring, 0.7 * ring + [0.0, 0.0, 0.71], [[0.0, 0.0, 1.0]]])
    pos = np.asarray(c, dtype=float) + r * nrm
    tris = []
    for k in range(sides):
        j = (k + 1) % sides
        tris += [[k, j, sides + j], [k, sides + j, sides + k], [sides + k, sides + j, 2 * sides]]
    mb.add(mat, pos, nrm, pos[:, :2], tris)


def _crate(mb: MeshBuilder, x0, x1, y0, y1, z0, z1, wood: str, slats: int = 2, open_back: bool = True) -> None:
    """A slatted box: separate boards on the visible sides, corner posts, a dark floor under the fruit."""
    h = (z1 - z0) / slats
    quads = []
    for k in range(slats):
        a, b = z0 + h * k + 0.012, z0 + h * (k + 1) - 0.008
        quads += [_front(x0, x1, a, b, y1), _side(x0, y0, y1, a, b, left=True), _side(x1, y0, y1, a, b)]
        if open_back:
            quads.append(_front(x0, x1, a, b, y0, back=True))
    _faces(mb, quads, wood)


def crate(cfg: dict, spec: dict, rng) -> MeshBuilder:
    """A pavement crate, 0.7 x 0.5 m, its fruit heaped in two layers."""
    mb = MeshBuilder()
    w, d, h, top = cfg["crate_w"] / 2, cfg["crate_d"] / 2, cfg["crate_h"], cfg["crate_top"]
    wood = cfg["wood"]
    _crate(mb, -w, w, -d, d, 0.0, h, wood)
    _faces(mb, [_flat(-w, w, -d, d, h - 0.07)], cfg["shade"])
    posts = []
    for x in (-w, w - 0.04):
        for y, back in ((d, False), (-d, True)):
            posts.append(_front(x, x + 0.04, 0.0, h + 0.015, y, back=back))
    _faces(mb, posts, wood)
    r = spec["radius"]
    low = [(x, y, h - 0.02) for x in (-0.24, -0.08, 0.08, 0.24) for y in (-0.145, 0.0, 0.145)]
    high = [(x, y, top - r) for x in (-0.16, 0.0, 0.16) for y in (-0.07, 0.07)]
    for k, p in enumerate(low + high):
        jitter = 0.0 if k >= len(low) else float(rng.uniform(-0.008, 0.008))
        mat = spec["mats"][int(rng.integers(len(spec["mats"])))]
        _fruit(mb, (p[0] + jitter, p[1], p[2]), r, mat, float(rng.uniform(0, 6.3)))
    return mb


def _shop_crates(mb: MeshBuilder, cfg: dict, rng) -> None:
    """Three tiers of three crates, one kind of fruit in each."""
    kinds = iter(cfg["shop_fruit"])
    for tier in cfg["tiers"]:
        y0, y1, z0, z1 = tier
        for i in range(3):
            x0, x1 = -1.2 + 0.81 * i, -1.2 + 0.81 * i + 0.78
            mat, r = next(kinds)
            _crate(mb, x0, x1, y0, y1, z0, z1, cfg["wood"], open_back=False)
            _faces(mb, [_flat(x0, x1, y0, y1, z1 - 0.05)], cfg["shade"])
            xc, yc, deep = (x0 + x1) / 2, (y0 + y1) / 2, (y1 - y0) / 4
            for dx, dy, dz in ((-0.24, -deep, 0.05), (0.0, -deep, 0.06), (0.24, -deep, 0.04),
                               (-0.13, deep * 0.6, 0.02), (0.13, deep * 0.6, 0.01)):
                y = min(max(yc + dy, r), y1 - r)   # never through the wall or past the front
                _fruit(mb, (xc + dx, y, z1 + dz - 0.03), r, mat, float(rng.uniform(0, 6.3)))


def _dressing(mb: MeshBuilder, cfg: dict) -> None:
    """Striped valance, hanging scale and bunches of mint."""
    n, z0 = cfg["stripes"], cfg["valance_z"]
    step = 2.6 / n
    for k in range(n):
        a, b = -1.3 + step * k, -1.3 + step * (k + 1)
        mat = cfg["valance"][k % 2]
        _faces(mb, [_front(a, b, z0, 2.5, 0.3), _flat(a, b, 0.03, 0.3, 2.5)], mat)
        mid = (a + b) / 2
        mb.add(mat, [(b, 0.3, z0), (a, 0.3, z0), (mid, 0.3, z0 - 0.09)], [(0, 1, 0)] * 3,
               [(b, -z0), (a, -z0), (mid, 0.09 - z0)], [[0, 2, 1]])
    y, sx = 0.34, cfg["scale_x"]
    _faces(mb, [_front(sx - 0.008, sx + 0.008, 1.95, z0, y)], "iron")
    _fruit(mb, (sx, y, 1.86), 0.09, cfg["brass"], 0.0, sides=8)
    _faces(mb, [_front(sx + dx - 0.006, sx + dx + 0.006, 1.66, 1.86, y) for dx in (-0.1, 0.1)], "iron")
    _faces(mb, [_front(sx - 0.14, sx + 0.14, 1.62, 1.66, y + 0.06), _flat(sx - 0.14, sx + 0.14, y - 0.08, y + 0.06, 1.66)],
           cfg["brass"])
    for x in cfg["mint_x"]:
        _faces(mb, [_front(x - 0.005, x + 0.005, 2.02, z0, 0.2)], "iron")
        for dx, dz, r in ((-0.06, 0.0, 0.08), (0.06, -0.02, 0.08), (0.0, -0.11, 0.075)):
            _fruit(mb, (x + dx, 0.2, 1.94 + dz), r, cfg["mint"], x, sides=4)


def shop(cfg: dict, rng) -> MeshBuilder:
    """The shop opening, 2.6 x 2.5 m and 0.55 m deep."""
    mb = MeshBuilder()
    _faces(mb, [_front(-1.3, 1.3, 0.0, 2.5, 0.03), _side(-1.3, 0.0, 0.03, 0.0, 2.5, left=True),
                _side(1.3, 0.0, 0.03, 0.0, 2.5)], "shop_dark")
    _shop_crates(mb, cfg, rng)
    stand = [_front(-1.2, 1.2, 0.0, cfg["tiers"][0][2], 0.5)]
    stand += [_front(-1.2, 1.2, t[2] - 0.05, t[2], t[1] - 0.02) for t in cfg["tiers"][1:]]
    _faces(mb, stand, cfg["shade"])
    _dressing(mb, cfg)
    return mb


def pieces(seed: int, cfg: dict) -> dict:
    """{kit piece name: MeshBuilder} for the greengrocer."""
    out = {"shop_front_fruit": shop(cfg, stream(seed, "piece", "shop_front_fruit"))}
    for name in ("fruit_crate", "fruit_crate_b"):
        out[name] = crate(cfg, cfg[name], stream(seed, "piece", name))
    return out
