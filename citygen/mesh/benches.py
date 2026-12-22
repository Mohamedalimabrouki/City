"""The two seats of the street: the colonial promenade bench (curved wooden slats between cast-iron
scroll ends) and the doukkana, the limewashed masonry bench beside a Tunisian house door.

The street lies along +y. No hidden face is made. Sizes and materials: `[dressing.models.benches]`.
"""
from __future__ import annotations

import numpy as np

from .builder import MeshBuilder
from .props import _faces


def pieces(seed: int, cfg: dict) -> dict[str, MeshBuilder]:
    return {"bench_iron": _bench(cfg["iron"]), "doukkana": _doukkana(cfg["doukkana"])}


def _stroke(line, width: float, x0: float, x1: float, tip: bool) -> list:
    """A flat iron bar following a (y, z) line, mitred at the joints; `tip` closes its far end."""
    p = np.asarray(line, dtype=np.float64)
    d = np.diff(p, axis=0)
    d /= np.linalg.norm(d, axis=1)[:, None]
    n = np.stack([-d[:, 1], d[:, 0]], axis=1)
    m = np.concatenate([n[:1], n[:-1] + n[1:], n[-1:]])
    m /= np.linalg.norm(m, axis=1)[:, None]
    left, right = p + m * width / 2, p - m * width / 2

    def at(x, q):
        return (x, q[0], q[1])

    quads = []
    for k in range(len(p) - 1):
        la, lb, ra, rb = left[k], left[k + 1], right[k], right[k + 1]
        side = [ra, rb, lb, la]
        quads += [[at(x1, q) for q in side], [at(x0, q) for q in side[::-1]],
                  [at(x0, la), at(x1, la), at(x1, lb), at(x0, lb)],
                  [at(x0, ra), at(x0, rb), at(x1, rb), at(x1, ra)]]
    if tip:
        quads.append([at(x1, right[-1]), at(x0, right[-1]), at(x0, left[-1]), at(x1, left[-1])])
    return quads


def _slat(y: float, z: float, along, width: float, thick: float, half: float) -> list:
    """A wooden slat along x, its section centred on (y, z) and `width` wide in the `along` direction."""
    u = np.asarray(along, dtype=np.float64)
    u = u / np.linalg.norm(u)
    v = np.array([-u[1], u[0]])
    c = np.array([y, z])
    sec = [c + u * a * width / 2 + v * b * thick / 2 for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    return [[(-half, *p), (-half, *q), (half, *q), (half, *p)] for p, q in zip(sec, sec[1:] + sec[:1])]


def _bench(c: dict) -> MeshBuilder:
    half, seat = c["length"] / 2, c["seat"]
    iron, wood = [], []
    for side in (-1, 1):
        x0, x1 = sorted((side * half, side * (half - c["frame"])))
        for line, width, tip in c["strokes"]:
            iron += _stroke(line, width, x0, x1, bool(tip))
    inner = half - c["frame"]
    for y, drop in c["seat_slats"]:           # the front slat rolls down, like a waterfall edge
        wood += _slat(y, seat - c["thick"] / 2 - drop, (1.0, -drop * 8), c["slat"], c["thick"], inner)
    for y, z, dy, dz in c["back_slats"]:
        wood += _slat(y, z, (dy, dz), c["slat"], c["thick"], inner)
    q = np.asarray(iron + wood, dtype=np.float64)
    low, high = np.asarray(c["box_low"]), np.asarray(c["box_high"])
    # land exactly on the old piece's box, keeping the seat height and the seat centre where they are
    for axis, fixed in ((1, 0.0), (2, seat)):
        a = q[..., axis]
        lo, hi = a.min(), a.max()
        a[...] = np.where(a < fixed, fixed + (a - fixed) * (low[axis - 1] - fixed) / (lo - fixed),
                          fixed + (a - fixed) * (high[axis - 1] - fixed) / (hi - fixed))
    mb = MeshBuilder()
    _faces(mb, q[:len(iron)], c["iron"])
    _faces(mb, q[len(iron):], c["wood"])
    return mb


def _outline(hw: float, depth: float, soft: float) -> list:
    """The plan of the bench from the wall round the front and back, its front corners eased."""
    return [(-hw, 0.0), (-hw, depth - soft), (-hw + soft, depth), (hw - soft, depth), (hw, depth - soft), (hw, 0.0)]


def _loft(a, za: float, b, zb: float) -> list:
    """The band between two plan outlines, seen from outside."""
    return [[(*a[k + 1], za), (*a[k], za), (*b[k], zb), (*b[k + 1], zb)] for k in range(len(a) - 1)]


def _doukkana(c: dict) -> MeshBuilder:
    hw, depth, height = c["length"] / 2, c["depth"], c["height"]
    soft, under = c["soft"], height - c["top"]
    body = _outline(hw - c["overhang"], depth - c["overhang"], soft)
    mb = MeshBuilder()
    z = 0.0
    for top, mat in c["bands"]:          # limewash, a blue fillet, the glazed tiles, a fillet, limewash
        top = min(top, under)
        _faces(mb, _loft(body, z, body, top), mat)
        z = top
    full = _outline(hw, depth, soft)
    low = _outline(hw - 0.012, depth - 0.012, soft)
    crown = _outline(hw - 0.018, depth - 0.018, soft)
    _faces(mb, _loft(body, under, low, under) + _loft(low, under, full, under + 0.015)
           + _loft(full, under + 0.015, full, height - 0.018) + _loft(full, height - 0.018, crown, height), c["stone"])
    a, b, d, e, f, g = [(*p, height) for p in crown]
    _faces(mb, [[a, g, f, b], [b, f, e, d]], c["stone"])
    return mb
