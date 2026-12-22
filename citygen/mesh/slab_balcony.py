"""The lived-in balcony of a Tunis apartment block: a concrete slab with a drip edge, claustra
(pierced concrete blocks) at both ends, iron bars between, a flower box, a towel and a gas bottle."""
import math

import numpy as np

from citygen.mesh.builder import MeshBuilder, add_triangles
from citygen.mesh.props import _faces, _flat, _front, _side
from citygen.rng import stream


def _door(mb: MeshBuilder, c: dict) -> None:
    """The glazed door onto the balcony, exactly where the old piece had it (the night light)."""
    gw, gh = c["door_width"] / 2, c["door_height"]
    _faces(mb, [_front(-gw, gw, 0.0, gh, 0.03)], "glass_dark")
    _faces(mb, [_front(-gw - 0.06, -gw, 0.0, gh + 0.06, 0.05), _front(gw, gw + 0.06, 0.0, gh + 0.06, 0.05),
                _front(-gw, gw, gh, gh + 0.06, 0.05), _front(-0.025, 0.025, 0.0, gh, 0.05)], c["frame"])


def _floor(mb: MeshBuilder, c: dict) -> None:
    """The slab, with a drip edge hanging under its front."""
    x, d, t = c["width"] / 2, c["depth"], c["slab"]
    lip, under = d - 0.06, -t + 0.04
    _faces(mb, [_flat(-x, x, 0.0, d, 0.0), _front(-x, x, -t, 0.0, d), _side(x, 0.0, d, under, 0.0),
                _side(-x, 0.0, d, under, 0.0, left=True), _flat(-x, x, 0.0, lip, under, down=True),
                _flat(-x, x, lip, d, -t, down=True), _front(-x, x, -t, under, lip, back=True),
                _side(x, lip, d, -t, under), _side(-x, lip, d, -t, under, left=True)], c["concrete"])


def _claustra(mb: MeshBuilder, c: dict, x0: float, x1: float) -> None:
    """One panel of pierced blocks (2 x 3): joints plus four corners per block leave diamond holes."""
    y, top, j = c["depth"] - 0.015, c["rail"] - 0.07, 0.035
    cw, ch = (x1 - x0 - j) / 2, (top - j) / 3
    quads = [_front(x0 + cw * i, x0 + cw * i + j, 0.0, top, y) for i in range(3)]
    tris = []
    for i in range(2):
        a, b = x0 + cw * i + j, x0 + cw * (i + 1)
        quads += [_front(a, b, ch * k, ch * k + j, y) for k in range(4)]
        for k in range(3):
            lo, hi = ch * k + j, ch * (k + 1)
            for u, v, su, sv in ((a, lo, 1, 1), (b, lo, -1, 1), (b, hi, -1, -1), (a, hi, 1, -1)):
                t = [(u, y, v), (u, y, v + sv * (hi - lo) * 0.46), (u + su * (b - a) * 0.46, y, v)]
                tris.append(t if su * sv > 0 else t[::-1])
    add_triangles(mb, tris, c["claustra"])
    side = [_side(x1, y - 0.07, y, 0.0, top), _side(x0, y - 0.07, y, 0.0, top, left=True)]
    _faces(mb, quads + side, c["claustra"])
    cap = c["depth"]
    _faces(mb, [_front(x0, x1, top, c["rail"], cap), _flat(x0, x1, cap - 0.11, cap, c["rail"]),
                _flat(x0, x1, cap - 0.11, cap, top, down=True), _side(x1, cap - 0.11, cap, top, c["rail"]),
                _side(x0, cap - 0.11, cap, top, c["rail"], left=True)], c["concrete"])


def _ironwork(mb: MeshBuilder, c: dict) -> None:
    """Bars between the two panels and the two side returns."""
    x, d, rail = c["width"] / 2, c["depth"], c["rail"]
    mid, y = x - c["claustra_width"], d - 0.04
    quads = [_front(-mid, mid, rail - 0.05, rail, y + 0.02), _flat(-mid, mid, y - 0.02, y + 0.02, rail),
             _front(-mid, mid, 0.09, 0.12, y + 0.01), _flat(-mid, mid, y - 0.01, y + 0.01, 0.12)]
    for u in np.arange(-mid + c["bar_gap"], mid - 0.05, c["bar_gap"]):
        quads.append(_front(u - 0.011, u + 0.011, 0.0, rail - 0.05, y))
    end = d - 0.125
    for s in (-1, 1):
        u = s * (x - 0.03)
        quads += [_side(u + 0.02, 0.0, end, rail - 0.05, rail), _side(u - 0.02, 0.0, end, rail - 0.05, rail, left=True),
                  _flat(u - 0.02, u + 0.02, 0.0, end, rail)]
        for v in np.arange(0.17, end, 0.22):
            quads += [_side(u, v - 0.012, v + 0.012, 0.0, rail - 0.05),
                      _side(u, v - 0.012, v + 0.012, 0.0, rail - 0.05, left=True)]
    _faces(mb, quads, c["iron"])


def _flowers(mb: MeshBuilder, c: dict, seed: int) -> None:
    """A terracotta box on the rail with clumps of leaves and a few red heads."""
    rng = stream(seed, "piece", "balcony_slab")
    x0, x1, y0, y1, z0, z1 = -0.62, 0.08, c["depth"] - 0.17, c["depth"], c["rail"], c["rail"] + 0.14
    _faces(mb, [_front(x0, x1, z0, z1, y1), _front(x0, x1, z0, z1, y0, back=True), _side(x1, y0, y1, z0, z1),
                _side(x0, y0, y1, z0, z1, left=True), _flat(x0, x1, y0, y1, z1)], c["box"])
    leaves, heads = [], []
    for k in range(6):
        u = x0 + 0.08 + k * (x1 - x0 - 0.16) / 5 + rng.uniform(-0.02, 0.02)
        v, h, r = (y0 + y1) / 2 + rng.uniform(-0.03, 0.01), rng.uniform(0.09, 0.2), 0.075
        ring = [(u - r, v, z1), (u, v + r, z1), (u + r, v, z1), (u, v - r, z1)]
        tip = (u, v, z1 + h)
        leaves += [[ring[(i + 1) % 4], ring[i], tip] for i in range(4)]
        if k % 2 == 0:
            z = z1 + h
            heads += [[(u - 0.04, v + 0.03, z - 0.02), (u + 0.04, v + 0.03, z - 0.02), (u, v + 0.02, z + 0.05)]]
    add_triangles(mb, leaves, c["leaf"])
    add_triangles(mb, heads, c["flower"])


def _towel(mb: MeshBuilder, c: dict) -> None:
    """A small striped towel folded over the hand rail."""
    y1, y0, top = c["depth"] - 0.005, c["depth"] - 0.075, c["rail"] + 0.008
    x0, x1 = 0.28, 0.62
    _faces(mb, [_front(x0, x1, 0.62, top, y1), _front(x0, x1, 0.52, 0.57, y1), _flat(x0, x1, y0, y1, top),
                _front(x0, x1, 0.7, top, y0, back=True)], c["towel"])
    _faces(mb, [_front(x0, x1, 0.57, 0.62, y1)], c["stripe"])


def _bottle(mb: MeshBuilder, c: dict) -> None:
    """A gas bottle standing on the slab behind the bars."""
    cx, cy, r, h, n = -0.68, c["depth"] - 0.3, 0.155, 0.48, 8
    ring = [(cx + r * math.cos(2 * math.pi * k / n), cy + r * math.sin(2 * math.pi * k / n)) for k in range(n)]
    body, neck = [], []
    for k in range(n):
        a, b = ring[k], ring[(k + 1) % n]
        body.append([(*a, 0.0), (*b, 0.0), (*b, h), (*a, h)])
        neck.append([(*a, h), (*b, h), (cx, cy, h + 0.09)])
    _faces(mb, body, c["gas"])
    add_triangles(mb, neck, c["gas"])
    z0, z1, w = h + 0.06, h + 0.16, 0.05
    _faces(mb, [_front(cx - w, cx + w, z0, z1, cy + w), _side(cx + w, cy - w, cy + w, z0, z1),
                _side(cx - w, cy - w, cy + w, z0, z1, left=True), _flat(cx - w, cx + w, cy - w, cy + w, z1)], c["iron"])


def pieces(seed: int, cfg: dict) -> dict:
    """The kit piece `balcony_slab` (its `_lit` twin is made from its glass)."""
    mb = MeshBuilder()
    x, cw = cfg["width"] / 2, cfg["claustra_width"]
    _door(mb, cfg)
    _floor(mb, cfg)
    _claustra(mb, cfg, -x, -x + cw)
    _claustra(mb, cfg, x - cw, x)
    _ironwork(mb, cfg)
    _flowers(mb, cfg, seed)
    _towel(mb, cfg)
    _bottle(mb, cfg)
    return {"balcony_slab": mb}
