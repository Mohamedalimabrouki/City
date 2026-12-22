"""The Tunis cafe set: a marble table on a cast-iron foot, two bentwood chairs, a tray with mint tea.
Chairs, seat height, table centre and top are where people and parasols expect them; sizes are in the
style table `[dressing.models.cafe_set]`."""

import math

import numpy as np
from shapely.geometry import Polygon

from .builder import MeshBuilder, add_cap, add_triangles, extrude
from .plants import tube


def _oval(x, y, rx, ry, sides):
    a = np.arange(sides) * math.tau / sides
    return Polygon(np.stack([x + rx * np.cos(a), y + ry * np.sin(a)], 1))


def _disc(mb, x, y, rx, ry, z0, z1, sides, side, top, under=True):
    ring = _oval(x, y, rx, ry, sides)
    extrude(mb, ring, z0, z1, side, top)
    if under:
        add_cap(mb, ring, z0, side, up=False)


def _sweep(mb, path, across, up, mat):
    """A four-sided strip along `path`; `across` and `up` are half vectors, one pair or one per point."""
    p = np.asarray(path, dtype=np.float64)
    a, b = np.broadcast_to(across, p.shape), np.broadcast_to(up, p.shape)
    if np.dot(np.cross(a[0], b[0]), p[1] - p[0]) < 0:
        a, b = b, a
    ring = np.stack([p + a + b, p - a + b, p - a - b, p + a - b], 1)
    tris = []
    for i in range(len(p) - 1):
        for k in range(4):
            j = (k + 1) % 4
            tris += [[ring[i, k], ring[i + 1, j], ring[i + 1, k]], [ring[i, k], ring[i, j], ring[i + 1, j]]]
    add_triangles(mb, tris, mat)


def _hoop(mb, cfg, side, half, foot, apex, width, segments):
    """A bent back rail: two posts and an arch, leaning back as it rises."""
    x, seat = side * cfg["chair_x"], cfg["seat"]
    u0, u1 = cfg["back_lean"]
    t = np.linspace(math.pi, 0.0, segments + 1)
    y = half * np.concatenate([[-1.0], np.cos(t), [1.0]])
    z = np.concatenate([[foot], cfg["spring"] + (apex - cfg["spring"]) * np.sin(t), [foot]])
    u = u0 + (u1 - u0) * (z - seat) / (cfg["top"] - width / 2 - seat)
    path = np.stack([x + side * u, y, z], 1)
    d = np.gradient(path, axis=0)
    wide = np.cross(d, [1.0, 0.0, 0.0])
    wide *= width / 2 / np.linalg.norm(wide, axis=1)[:, None]
    _sweep(mb, path, [cfg["back_thick"] / 2, 0.0, 0.0], wide, cfg["wood"])


def _chair(mb, cfg, side):
    x, seat, wood = side * cfg["chair_x"], cfg["seat"], cfg["wood"]
    r, leg = cfg["seat_radius"], cfg["leg"]
    _disc(mb, x, 0.0, r, r, seat - cfg["seat_thick"], seat, cfg["seat_sides"], wood, cfg["cane"])
    (near, far), low = cfg["legs"], seat - cfg["seat_thick"]
    for sx in (-1, 1):
        for sy in (-1, 1):
            path = [(x + sx * far, sy * far, 0.0), (x + sx * near, sy * near, low)]
            _sweep(mb, path, [leg, 0.0, 0.0], [0.0, leg, 0.0], wood)
    a = np.linspace(0.0, math.tau, 5) + math.pi / 4
    ring = np.stack([x + cfg["stretcher"] * np.cos(a), cfg["stretcher"] * np.sin(a), np.full(5, 0.18)], 1)
    _sweep(mb, ring, ring * 0.0 + [0.0, 0.0, leg * 0.7], (ring - [x, 0.0, 0.18]) * (leg * 0.7 / cfg["stretcher"]), wood)
    top = cfg["top"] - cfg["back_width"] / 2
    _hoop(mb, cfg, side, cfg["back_half"], low, top, cfg["back_width"], 8)
    _hoop(mb, cfg, side, cfg["back_half"] * 0.5, seat, top - 0.09, cfg["back_width"] * 0.6, 4)


def _table(mb, cfg):
    top, (rx, ry) = cfg["table"], cfg["table_radius"]
    under = top - cfg["table_thick"]
    _disc(mb, 0.0, 0.0, rx, ry, under, top, cfg["table_sides"], cfg["rim"], cfg["stone"])
    iron = cfg["iron"]
    for z0, z1, r0, r1 in ((0.07, 0.17, 0.055, 0.025), (0.17, under - 0.07, 0.025, 0.025),
                           (under - 0.07, under, 0.025, 0.09)):
        tube(mb, (0.0, 0.0, z0), (0.0, 0.0, z1), r0, r1, 8, iron)
    for k in range(4):
        a = math.tau * k / 4 + math.pi / 4
        d, n = np.array([math.cos(a), math.sin(a), 0.0]), np.array([-math.sin(a), math.cos(a), 0.0])
        path = [d * u + [0.0, 0.0, z] for u, z in ((0.02, 0.14), (0.12, 0.1), (0.19, 0.012), (0.25, 0.012))]
        _sweep(mb, path, n * 0.016, [0.0, 0.0, 0.012], iron)


def _teapot(mb, cfg, x, y, z):
    """A small round-bellied pot with its domed lid, spout and handle."""
    mat = cfg["pot"]
    rings = ((0.0, 0.03), (0.025, 0.055), (0.062, 0.048), (0.082, 0.024), (0.112, 0.006))
    for (h0, r0), (h1, r1) in zip(rings, rings[1:]):
        tube(mb, (x, y, z + h0), (x, y, z + h1), r0, r1, 8, mat)
    tube(mb, (x + 0.04, y, z + 0.035), (x + 0.105, y, z + 0.09), 0.012, 0.005, 5, mat)
    handle = [(x + u, y, z + h) for u, h in ((-0.045, 0.07), (-0.09, 0.068), (-0.09, 0.03), (-0.048, 0.022))]
    _sweep(mb, handle, [0.0, 0.007, 0.0], np.cross(np.gradient(np.array(handle), axis=0), [0.0, 1.0, 0.0]) * 0.12, mat)


def _glass(mb, cfg, x, y, z):
    """A small tea glass: amber tea, mint on top, a gilt lip."""
    r, h = cfg["glass"]
    tube(mb, (x, y, z), (x, y, z + h * 0.72), r * 0.75, r * 0.93, 6, cfg["tea"])
    _disc(mb, x, y, r * 0.93, r * 0.93, z + h * 0.70, z + h * 0.74, 6, cfg["mint"], cfg["mint"], under=False)
    tube(mb, (x, y, z + h * 0.74), (x, y, z + h), r * 0.93, r, 6, cfg["gilt"])


def pieces(seed: int, cfg: dict) -> dict[str, MeshBuilder]:
    mb = MeshBuilder()
    _table(mb, cfg)
    for side in (-1, 1):
        _chair(mb, cfg, side)
    tx, ty, tr = cfg["tray"]
    z = cfg["table"] + 0.01
    _disc(mb, tx, ty, tr, tr, cfg["table"], z, 12, cfg["gilt"], cfg["pot"], under=False)
    _teapot(mb, cfg, tx - 0.01, ty + 0.04, z)
    for gx, gy in cfg["glasses"]:
        _glass(mb, cfg, gx, gy, z)
    return {"cafe_set": mb}
