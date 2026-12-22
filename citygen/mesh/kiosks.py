"""The Belle Epoque kiosks of the boulevard: an octagonal booth of painted panels, a scalloped iron eave,
a small zinc dome with a finial. `kiosk` sells newspapers and postcards, `kiosk_drinks` has a striped
awning, bottles and crates of oranges. Sizes and materials: `[dressing.models.kiosks]`."""
from __future__ import annotations

import math

import numpy as np

from ..rng import stream
from .builder import MeshBuilder, add_cone, add_octahedron, add_sheet, add_triangles
from .props import _bar, _faces, _flat, _front, _side


def _octagon(hx: float, hy: float, c: float) -> list:
    """Corners of a chamfered rectangle, counter-clockwise from above; edge 4 (index 4) is the front."""
    return [(-hx, -hy + c), (-hx + c, -hy), (hx - c, -hy), (hx, -hy + c),
            (hx, hy - c), (hx - c, hy), (-hx + c, hy), (-hx, hy - c)]


def _edges(ring) -> list:
    return [(np.array(ring[k]), np.array(ring[(k + 1) % len(ring)])) for k in range(len(ring))]


def _band(mb, lo, z0: float, hi, z1: float, mat: str, skip=()) -> None:
    """The faces between two rings at two heights, seen from outside."""
    quads = []
    for k, ((a, b), (c, d)) in enumerate(zip(_edges(lo), _edges(hi))):
        if k not in skip:
            quads.append([(*a, z0), (*b, z0), (*d, z1), (*c, z1)])
    _faces(mb, quads, mat)


def _cap(mb, ring, z: float, mat: str, down: bool = False) -> None:
    tris = [[(*ring[0], z), (*ring[k], z), (*ring[k + 1], z)] for k in range(1, len(ring) - 1)]
    add_triangles(mb, [t[::-1] for t in tris] if down else tris, mat)


def _panel(mb, a, b, t0: float, t1: float, z0: float, z1: float, mat: str, off: float) -> None:
    """A flat panel on the wall from a to b, between fractions t0..t1, `off` meters proud of it."""
    u = (b - a) / np.linalg.norm(b - a)
    out = np.array([u[1], -u[0]]) * off
    p, q = a + (b - a) * t0 + out, a + (b - a) * t1 + out
    _faces(mb, [[(*p, z0), (*q, z0), (*q, z1), (*p, z1)]], mat)


def _booth(mb, c: dict, body: str) -> None:
    """Plinth, walls with cream-framed panels, the hatch with its pane, the counter."""
    hx, hy, ch = c["booth"]
    gx, gy, gz0, gz1 = c["glass"]
    ring, foot = _octagon(hx, hy, ch), _octagon(hx + 0.04, hy + 0.04, ch)
    z0, z1 = 0.14, c["eave_z"][0]
    _band(mb, foot, -c["sink"], foot, z0, "concrete_dark")
    _cap(mb, foot, z0, "concrete_dark")
    _band(mb, ring, z0, ring, z1, body, skip=(5,))
    xe = hx - ch
    _faces(mb, [_front(-xe, -gx, z0, z1, hy), _front(gx, xe, z0, z1, hy), _front(-gx, gx, z0, gz0, hy),
                _front(-gx, gx, gz1, z1, hy)], body)
    _faces(mb, [_side(-gx, gy, hy, gz0, gz1), _side(gx, gy, hy, gz0, gz1, left=True),
                _flat(-gx, gx, gy, hy, gz1, down=True)], "kiosk_trim")
    _faces(mb, [_front(-gx, gx, gz0, gz1, gy)], "glass_dark")
    _faces(mb, [_front(x - 0.012, x + 0.012, gz0, gz1, gy + 0.008) for x in (-gx / 3, gx / 3)], "kiosk_trim")
    for k, (a, b) in enumerate(_edges(ring)):
        if k != 5:
            for lo, hi in ((0.24, 0.88), (1.06, 2.04)):
                _panel(mb, a, b, 0.1, 0.9, lo, hi, "kiosk_trim", 0.014)
                _panel(mb, a, b, 0.16, 0.84, lo + 0.05, hi - 0.05, body, 0.028)
    _panel(mb, np.array((gx, hy)), np.array((-gx, hy)), 0.08, 0.92, 0.26, 0.86, "kiosk_trim", 0.014)
    _panel(mb, np.array((gx, hy)), np.array((-gx, hy)), 0.11, 0.89, 0.31, 0.81, body, 0.028)
    y1, x = hy + 0.27, gx + 0.04
    _faces(mb, [_flat(-x, x, gy, y1, gz0 + 0.04), _flat(-x, x, hy, y1, gz0, down=True), _front(-x, x, gz0, gz0 + 0.04, y1),
                _side(x, hy, y1, gz0, gz0 + 0.04), _side(-x, hy, y1, gz0, gz0 + 0.04, left=True)], "wood")


def _scallops(mb, ring, z: float, width: float, mat: str) -> None:
    """A valance of half-round iron scallops hanging under every edge of the ring."""
    tris = []
    for a, b in _edges(ring):
        n = max(1, round(float(np.linalg.norm(b - a)) / width))
        for i in range(n):
            p, q = a + (b - a) * i / n, a + (b - a) * (i + 1) / n
            pts = [(*p, z)] + [(*(p + (q - p) * t), z - d) for t, d in ((0.18, 0.07), (0.5, 0.11), (0.82, 0.07))] + [(*q, z)]
            tris += [[pts[0], pts[j], pts[j + 1]] for j in range(1, 4)]
    add_sheet(mb, tris, mat, 0.005)


def _roof(mb, c: dict, body: str) -> None:
    """The eave with its scallops, then the ribbed zinc dome and the brass finial."""
    ex, ey, ec = c["eave"]
    z0, z1 = c["eave_z"]
    eave = _octagon(ex, ey, ec)
    _cap(mb, eave, z0, "kiosk_trim", down=True)
    _band(mb, eave, z0, eave, z1, body)
    _scallops(mb, eave, z0, c["scallop"], "kiosk_trim")
    steps = [(0.84, z1), (0.76, z1 + 0.14), (0.58, z1 + 0.25), (0.34, z1 + 0.32), (0.08, z1 + 0.35)]
    rings = [(_octagon(ex * s, ey * s, ec * s), z) for s, z in steps]
    _band(mb, eave, z1, rings[0][0], z1 + 0.001, "metal")
    for (lo, a), (hi, b) in zip(rings[:-1], rings[1:]):
        _band(mb, lo, a, hi, b, "metal")
        for p, q in zip(lo[::1], hi[::1]):
            _bar(mb, (*p, a + 0.006), (*q, b + 0.006), 0.012, body)
    _cap(mb, rings[-1][0], rings[-1][1], "metal")
    top = c["top"]
    _bar(mb, (0.0, 0.0, z1 + 0.34), (0.0, 0.0, top - 0.04), 0.014, "entry_brass")
    add_octahedron(mb, 0.0, 0.0, z1 + 0.39, 0.065, 0.045, "entry_brass")
    add_octahedron(mb, 0.0, 0.0, top - 0.04, 0.03, 0.04, "entry_brass")


def _awning(mb, c: dict, mats: list) -> None:
    """A canopy over the hatch on two iron arms, striped where the two materials differ, with a scalloped hem."""
    ya, yb, za, zb = c["booth"][1] + 0.01, c["awning_y"], c["eave_z"][0] - 0.02, c["eave_z"][0] - 0.34
    half, n = 1.12, 8
    for k in range(n):
        a, b = -half + 2 * half * k / n, -half + 2 * half * (k + 1) / n
        hem = [(a, yb, zb), ((a + b) / 2, yb, zb - 0.13), (b, yb, zb)]
        add_sheet(mb, [[(a, ya, za), (a, yb, zb), (b, yb, zb)], [(a, ya, za), (b, yb, zb), (b, ya, za)],
                       [hem[0], hem[1], hem[2]]], mats[k % 2], 0.004)
    for x in (-1.0, 1.0):
        _bar(mb, (x, c["booth"][1] - 0.22, zb - 0.4), (x, yb - 0.04, zb - 0.01), 0.015, "iron")


def _news(mb, c: dict, rng) -> None:
    """Racks of newspapers on both sides, postcards in the front, piles on the counter, the tobacco diamond."""
    hx, hy, _ = c["booth"]
    covers = c["covers"]
    pick = lambda: covers[int(rng.integers(len(covers)))]
    for s in (-1.0, 1.0):
        for z in (1.12, 1.48, 1.84):
            _bar(mb, (s * (hx + 0.055), -0.5, z - 0.02), (s * (hx + 0.055), 0.5, z - 0.02), 0.014, "iron")
            for i in range(4):
                y = -0.36 + i * 0.24
                x = s * (hx + 0.045)
                _faces(mb, [_side(x, y - 0.095, y + 0.095, z, z + 0.28, left=s < 0)], "plastic_white")
                _faces(mb, [_side(x + s * 0.004, y - 0.08, y + 0.08, z + 0.17, z + 0.26, left=s < 0)], pick())
    for i in range(5):
        x, top = -0.6 + i * 0.3, c["glass"][2] + 0.05 + 0.02 * (i % 3)
        _faces(mb, [_flat(x - 0.12, x + 0.12, hy + 0.01, hy + 0.23, top)], "plastic_white")
        _faces(mb, [_flat(x - 0.11, x + 0.11, hy + 0.15, hy + 0.22, top + 0.003)], pick())
    for i in range(7):
        for z in (0.42, 0.62):
            x = -0.54 + i * 0.18
            _faces(mb, [_front(x - 0.06, x + 0.06, z, z + 0.15, hy + 0.045)], pick())
    x, z = c["diamond_x"], 1.95
    _bar(mb, (-hx, 0.3, z), (x + 0.14, 0.3, z), 0.014, "iron")
    pts = [(x, 0.3, z), (x + 0.15, 0.3, z - 0.2), (x + 0.3, 0.3, z), (x + 0.15, 0.3, z + 0.2)]
    add_sheet(mb, [[pts[0], pts[2], pts[1]], [pts[0], pts[3], pts[2]]], "awning_red", 0.02)


def _drinks(mb, c: dict, rng) -> None:
    """Bottles on the counter and on side shelves, two crates of oranges at the foot of the booth."""
    hx, hy, _ = c["booth"]
    mats = c["bottles"]

    def bottle(x, y, z):
        mat = mats[int(rng.integers(len(mats)))]
        add_cone(mb, x, y, z, 0.05, 0.25, mat, segments=5)

    for i in range(6):
        bottle(-0.65 + i * 0.26, hy + 0.15, c["glass"][2] + 0.04)
    for s in (-1.0, 1.0):
        for z in (1.2, 1.62):
            x = s * (hx + 0.07)
            _faces(mb, [_flat(x - 0.07, x + 0.07, -0.45, 0.45, z), _flat(x - 0.07, x + 0.07, -0.45, 0.45, z - 0.001, down=True)], "wood")
            for i in range(4):
                bottle(x, -0.33 + i * 0.22, z)
    for x in (-0.48, 0.48):
        x0, x1, y0, y1, z = x - 0.28, x + 0.28, hy + 0.05, hy + 0.45, 0.3
        _faces(mb, [_front(x0, x1, 0.0, z, y1), _side(x1, y0, y1, 0.0, z), _side(x0, y0, y1, 0.0, z, left=True)], "crate_wood")
        _faces(mb, [_flat(x0, x1, y0, y1, z - 0.04)], "wood")
        for i in range(4):
            for j in range(3):
                add_cone(mb, x0 + 0.07 + i * 0.14, y0 + 0.07 + j * 0.13, z - 0.04, 0.085, 0.11, "orange_fruit",
                         segments=4 + int(rng.integers(2)))


def pieces(seed: int, cfg: dict) -> dict:
    """{name: parts or MeshBuilder} of the two kiosks; the drinks kiosk carries no UVs."""
    out = {}
    for name, dress in (("kiosk", _news), ("kiosk_drinks", _drinks)):
        mb, body = MeshBuilder(), cfg["body"][name]
        _booth(mb, cfg, body)
        _roof(mb, cfg, body)
        _awning(mb, cfg, cfg["stripes"][name])
        dress(mb, cfg, stream(seed, "piece", name))
        out[name] = mb
    out["kiosk_drinks"] = {m: {**p, "uv": None} for m, p in out["kiosk_drinks"].gltf_parts().items()}
    return out
