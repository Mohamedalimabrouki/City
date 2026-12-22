"""The two public fountains: the colonial square's octagonal stone fountain with two scalloped bowls, and
the medina's wall fountain (sabil) with a horseshoe arch of striped voussoirs over zellige.

Same axes, origins and bounding boxes as the old pieces in mesh/furniture.py.
"""
from __future__ import annotations

import math

import numpy as np
from shapely.geometry import Polygon, box

from .builder import MeshBuilder, add_sheet, add_triangles
from .furniture import _lathe, _plate
from .plants import tube
from .props import _faces, _flat, _front, _side


def _facets(mb: MeshBuilder, profile, mat: str, sides: int, scallop: float = 0.0) -> None:
    """A lathed [(r, z)] profile with flat faces (an octagon reads as cut stone). With `scallop`, every
    second corner of the wider rings is drawn in, which flutes a bowl."""
    t = np.arange(sides + 1) * 2 * math.pi / sides
    inset = 1.0 - scallop * (np.arange(sides + 1) % 2)
    tris = []
    for (r0, z0), (r1, z1) in zip(profile[:-1], profile[1:]):
        a = [(r0 * s * math.cos(u), r0 * s * math.sin(u), z0) for u, s in zip(t, inset)]
        b = [(r1 * s * math.cos(u), r1 * s * math.sin(u), z1) for u, s in zip(t, inset)]
        for k in range(sides):
            if r0 > 1e-9:
                tris.append([a[k], a[k + 1], b[k + 1]])
            if r1 > 1e-9:
                tris.append([a[k], b[k + 1], b[k]])
    add_triangles(mb, tris, mat)


def _veils(mb: MeshBuilder, r0: float, z0: float, r1: float, z1: float, count: int, width: float) -> None:
    """Thin sheets of water falling in a curve from a bowl's lip, narrowing as they drop."""
    for a in (np.arange(count) + 0.5) * 2 * math.pi / count:
        u, t = np.array([math.cos(a), math.sin(a), 0.0]), np.array([-math.sin(a), math.cos(a), 0.0])
        path = [(r0, z0, width), (r0 + 0.65 * (r1 - r0), z0 - 0.3 * (z0 - z1), 0.75 * width), (r1, z1, 0.5 * width)]
        tris = []
        for (ra, za, wa), (rb, zb, wb) in zip(path[:-1], path[1:]):
            p, q = u * ra + [0, 0, za], u * rb + [0, 0, zb]
            tris += [[p - t * wa, q - t * wb, q + t * wb], [p - t * wa, q + t * wb, p + t * wa]]
        add_sheet(mb, tris, "water_pool", 0.004)


def fountain_colonial(c: dict) -> MeshBuilder:
    """Stepped octagonal basin with moulded rim and sunk panels, a carved baluster, two scalloped bowls
    with water veils and a brass finial."""
    r, top, sink = float(c["radius"]), float(c["height"]), float(c["sink"])
    stone, trim = c["stone"], c["trim"]
    mb = MeshBuilder()
    _facets(mb, [(r, -sink), (r, 0.11), (r - 0.3, 0.11)], trim, 8)
    _facets(mb, [(r - 0.3, 0.11), (r - 0.3, 0.19), (r - 0.43, 0.25), (r - 0.43, 0.5), (r - 0.3, 0.56),
                 (r - 0.3, 0.64), (r - 0.62, 0.64), (r - 0.66, 0.44)], stone, 8)
    _facets(mb, [(r - 0.66, 0.5), (0.0, 0.5)], "water_pool", 8)
    apothem = (r - 0.43) * math.cos(math.pi / 8) + 0.006
    half = (r - 0.43) * math.sin(math.pi / 8) - 0.16
    for a in (np.arange(8) + 0.5) * math.pi / 4:                # a panel on each face of the basin
        u, t = np.array([math.cos(a), math.sin(a), 0.0]) * apothem, np.array([-math.sin(a), math.cos(a), 0.0]) * half
        _faces(mb, [[u - t + [0, 0, 0.3], u + t + [0, 0, 0.3], u + t + [0, 0, 0.46], u - t + [0, 0, 0.46]]], trim)
    _facets(mb, [(0.5, 0.48), (0.5, 0.66), (0.4, 0.7)], trim, 8)
    _lathe(mb, [(0.4, 0.7), (0.24, 0.76), (0.22, 0.84), (0.33, 0.98), (0.31, 1.1), (0.15, 1.28), (0.2, 1.34)],
           stone, 12)                                          # the baluster
    _facets(mb, [(0.2, 1.32), (0.62, 1.38), (1.02, 1.52), (1.14, 1.6), (1.04, 1.63), (0.96, 1.57)],
            stone, 24, 0.09)
    _facets(mb, [(0.98, 1.58), (0.0, 1.58)], "water_pool", 24)
    _lathe(mb, [(0.22, 1.56), (0.13, 1.66), (0.11, 1.84), (0.19, 1.94), (0.1, 2.06), (0.14, 2.13)], stone, 10)
    _facets(mb, [(0.14, 2.11), (0.42, 2.18), (0.6, 2.3), (0.53, 2.33), (0.49, 2.28)], stone, 16, 0.1)
    _facets(mb, [(0.5, 2.29), (0.0, 2.29)], "water_pool", 16)
    _lathe(mb, [(0.11, 2.27), (0.07, 2.42), (0.13, 2.52), (0.05, 2.62), (0.08, 2.7), (0.0, top)], c["brass"], 8)
    _veils(mb, 1.09, 1.6, 1.42, 0.505, 8, 0.13)
    _veils(mb, 0.56, 2.31, 0.76, 1.585, 8, 0.07)
    return mb


def _horseshoe_arc(radius: float, zc: float, jamb: float, ref: float, steps: int) -> list:
    """(x, z) points of a horseshoe arc from the right spring over the top to the left one."""
    a0 = -math.acos(jamb / ref)
    return [(radius * math.cos(a), zc + radius * math.sin(a)) for a in np.linspace(a0, math.pi - a0, steps + 1)]


def _xz(p, y: float) -> tuple:
    """A point of the wall plane at depth y."""
    return (p[0], y, p[1])


def _arch(mb: MeshBuilder, c: dict, arc_in: list, arc_out: list, y0: float, y1: float) -> None:
    """Striped voussoirs standing out from the frame: fronts and the two curved edges, black and white."""
    for k in range(len(arc_in) - 1):
        a, b, p, q = arc_in[k], arc_in[k + 1], arc_out[k], arc_out[k + 1]
        mat = c["dark"] if k % 2 == 0 else c["light"]
        _faces(mb, [[_xz(a, y1), _xz(p, y1), _xz(q, y1), _xz(b, y1)],
                    [_xz(p, y0), _xz(q, y0), _xz(q, y1), _xz(p, y1)],
                    [_xz(b, y0), _xz(a, y0), _xz(a, y1), _xz(b, y1)]], mat)
    for a, p, flip in ((arc_in[0], arc_out[0], False), (arc_in[-1], arc_out[-1], True)):
        end = [_xz(a, y0), _xz(p, y0), _xz(p, y1), _xz(a, y1)]
        _faces(mb, [end[::-1] if flip else end], c["dark"])


def _zellige(mb: MeshBuilder, c: dict, half: float, z0: float, z1: float, y: float) -> None:
    """Diamond tiles in colored diagonals filling a rectangle of the niche."""
    cols, colors = 7, c["zellige"]
    s = 2 * half / cols
    for j in range(int((z1 - z0) / s)):
        for i in range(cols):
            x, z = -half + (i + 0.5) * s, z0 + (j + 0.5) * s
            h = 0.47 * s
            _faces(mb, [[(x + h, y, z), (x, y, z - h), (x - h, y, z), (x, y, z + h)][::-1]],
                   colors[(abs(2 * i - cols + 1) // 2 + j) % len(colors)])


def _star(mb: MeshBuilder, c: dict, zc: float, radius: float, y: float) -> None:
    """The eight-pointed star in the head of the arch: two squares, one turned."""
    for turn, mat, lift in ((0.0, "pear_cobalt", 0.0), (math.pi / 4, "pear_turquoise", 0.003)):
        pts = [(radius * math.cos(turn + k * math.pi / 2), y + lift, zc + radius * math.sin(turn + k * math.pi / 2))
               for k in range(4)]
        _faces(mb, [pts[::-1]], mat)
    pts = [(0.4 * radius * math.cos(k * math.pi / 2), y + 0.006, zc + 0.4 * radius * math.sin(k * math.pi / 2))
           for k in range(4)]
    _faces(mb, [pts[::-1]], "pear_gold")


def _trough(mb: MeshBuilder, c: dict, sink: float) -> None:
    """The marble trough: a foot, a flaring carved body with three sunk panels, a rim and its water."""
    stone, trim = c["stone"], c["trim"]
    _faces(mb, [_front(-0.4, 0.4, -sink, 0.16, 0.4), _side(0.4, 0.0, 0.4, -sink, 0.16),
                _side(-0.4, 0.0, 0.4, -sink, 0.16, left=True)], trim)
    lo, hi = (0.42, 0.4, 0.16), (0.52, 0.46, 0.55)
    (a, ya, za), (b, yb, zb) = lo, hi
    _faces(mb, [[(a, ya, za), (-a, ya, za), (-b, yb, zb), (b, yb, zb)],
                [(a, 0, za), (a, ya, za), (b, yb, zb), (b, 0, zb)],
                [(-a, ya, za), (-a, 0, za), (-b, 0, zb), (-b, yb, zb)],
                _flat(-a, a, 0.0, ya, za, down=True)], stone)
    for x in (-0.27, 0.0, 0.27):
        def y(z):
            return ya + (yb - ya) * (z - za) / (zb - za) + 0.004
        _faces(mb, [[(x + 0.1, y(0.24), 0.24), (x - 0.1, y(0.24), 0.24), (x - 0.11, y(0.47), 0.47),
                     (x + 0.11, y(0.47), 0.47)]], trim)
    x, o, i, z0, z1, wz = 0.55, 0.5, 0.42, 0.55, 0.64, 0.6
    _faces(mb, [_front(-x, x, z0, z1, o), _side(x, 0.0, o, z0, z1), _side(-x, 0.0, o, z0, z1, left=True),
                _flat(-x, x, i, o, z1), _flat(-x, -x + 0.08, 0.0, i, z1), _flat(x - 0.08, x, 0.0, i, z1),
                _front(-x + 0.08, x - 0.08, wz, z1, i, back=True),
                _side(x - 0.08, 0.0, i, wz, z1, left=True), _side(-x + 0.08, 0.0, i, wz, z1),
                _flat(-x, x, yb, o, z0, down=True)], stone)
    _faces(mb, [_flat(-x + 0.08, x - 0.08, 0.0, i, wz)], "water_pool")


def sabil(c: dict) -> MeshBuilder:
    """A medina wall fountain: stone frame, horseshoe niche with striped voussoirs and zellige, green
    tile crest under a marble cornice, brass spout and carved marble trough."""
    w, h = (float(v) for v in c["sabil"])
    sink, depth = float(c["sink"]), 0.16
    jamb, ref, zc, z0 = 0.5, 0.55, 1.85, 0.62
    arc_in, arc_out = _horseshoe_arc(ref, zc, jamb, ref, 15), _horseshoe_arc(ref + 0.21, zc, jamb, ref, 15)
    outline = [(-jamb, z0), (jamb, z0)] + arc_in
    niche = Polygon(outline)
    mb = MeshBuilder()
    _plate(mb, box(-w / 2, -sink, w / 2, h).difference(niche), depth, c["trim"])
    _faces(mb, [_side(w / 2, 0.0, depth, -sink, h), _side(-w / 2, 0.0, depth, -sink, h, left=True)], c["trim"])
    _faces(mb, [[_xz(b, 0.012), _xz(a, 0.012), _xz(a, depth), _xz(b, depth)]
                for a, b in zip(outline, outline[1:] + outline[:1])], c["stone"])
    _plate(mb, niche, 0.012, c["light"])
    _zellige(mb, c, jamb - 0.01, z0 + 0.02, zc - 0.05, 0.018)
    _star(mb, c, zc + 0.18, 0.27, 0.018)
    _arch(mb, c, arc_in, arc_out, depth, depth + 0.035)
    for sx in (-1.0, 1.0):                                      # slim colonnettes and tiles on the jambs
        x = sx * (jamb + 0.07)
        tube(mb, (x, depth + 0.02, 0.62), (x, depth + 0.02, 1.54), 0.05, 0.045, 8, c["stone"])
        for z, t in ((1.54, 0.08), (0.56, 0.08)):
            _faces(mb, [_front(x - 0.09, x + 0.09, z, z + t, depth + 0.08), _side(x + 0.09, depth, depth + 0.08, z, z + t),
                        _side(x - 0.09, depth, depth + 0.08, z, z + t, left=True),
                        _flat(x - 0.09, x + 0.09, depth, depth + 0.08, z + t),
                        _flat(x - 0.09, x + 0.09, depth, depth + 0.08, z, down=True)], c["stone"])
        for m in range(10):
            z = 0.1 + m * 0.24
            xc, s = sx * 0.85, 0.075
            _faces(mb, [[(xc + s, depth + 0.004, z), (xc, depth + 0.004, z + s), (xc - s, depth + 0.004, z),
                         (xc, depth + 0.004, z - s)]], c["zellige"][0 if m % 2 == 0 else 2])
    for m in range(14):                                         # the glazed tile frieze
        xa = -w / 2 + 0.07 + m * (w - 0.14) / 14
        _faces(mb, [_front(xa + 0.008, xa + (w - 0.14) / 14 - 0.008, h - 0.2, h - 0.05, depth + 0.004)],
               "barrel_jade" if m % 2 == 0 else "pear_cobalt")
    x, y = w / 2 + 0.08, depth + 0.12
    _faces(mb, [_flat(-x, x, -0.02, y, h + 0.12), _flat(-x, x, 0.0, y, h, down=True), _front(-x, x, h, h + 0.12, y),
                _side(x, 0.0, y, h, h + 0.12), _side(-x, 0.0, y, h, h + 0.12, left=True)], c["stone"])
    tube(mb, (0.0, 0.012, 1.12), (0.0, 0.04, 1.12), 0.11, 0.09, 8, c["brass"])   # rosette and spout
    add_triangles(mb, [[(0.0, 0.055, 1.12), (0.09 * math.cos(a), 0.04, 1.12 + 0.09 * math.sin(a)),
                        (0.09 * math.cos(a + math.pi / 4), 0.04, 1.12 + 0.09 * math.sin(a + math.pi / 4))]
                       for a in np.arange(8) * math.pi / 4], c["brass"])
    tube(mb, (0.0, 0.05, 1.12), (0.0, 0.2, 1.11), 0.024, 0.022, 6, c["brass"])
    tube(mb, (0.0, 0.19, 1.115), (0.0, 0.25, 1.07), 0.022, 0.018, 6, c["brass"])
    add_sheet(mb, [[(-0.012, 0.252, 1.07), (-0.015, 0.29, 0.6), (0.015, 0.29, 0.6)],
                   [(-0.012, 0.252, 1.07), (0.015, 0.29, 0.6), (0.012, 0.252, 1.07)]], "water_pool", 0.004)
    _trough(mb, c, sink)
    return mb


def pieces(seed: int, cfg: dict) -> dict:
    """The kit pieces of this module (no random draws: both fountains are fixed works of stone)."""
    return {"fountain_colonial": fountain_colonial(cfg), "sabil": sabil(cfg)}
