"""Street joinery and green barrel tiles. Along the wall is x, out to the street is y."""
from __future__ import annotations

import math

import numpy as np
from shapely.geometry import Polygon, box

from .boats import prisms
from .builder import MeshBuilder, add_cap, add_triangles, extrude
from .props import _faces, _flat, _front, _slab


def _skirt(mb, previous, current, mat):
    """Join open outlines running from the left end via the street edge to the right end."""
    _faces(mb, np.stack([previous[:-1], current[:-1], current[1:], previous[1:]], 1), mat)


def landing(cfg):
    """A chamfered limestone step. The inset has a flush border and two rows of small tiles."""
    mb = MeshBuilder()
    c = cfg["clip"]
    for w, d, z, mat in cfg["tread"]:
        rim = np.array([[-w, 0], [-w, d - c], [-w + c, d], [w - c, d], [w, d - c], [w, 0]])
        ring = np.column_stack([rim, np.full(len(rim), z)])
        if z != cfg["tread"][0][2]:
            _skirt(mb, prev, ring, finish)
        prev, finish = ring, mat
    width, back, front, count = cfg["runner"]
    inset = box(-width, back, width, front)
    add_cap(mb, Polygon(rim).difference(inset), z, "entry_marble")
    size = width * 2 / count
    y = (back + front) / 2
    panel = box(-width, y - size, width, y + size)
    add_cap(mb, inset.difference(panel), z, "entry_shadow")
    p = np.asarray(_flat(-width, width, y - size, y + size, z))
    uv = (p[:, :2] - [-width, y - size]) * cfg["panel"][2] / size
    mb.add("entry_tile", p, [[0, 0, 1]] * 4, uv, [[0, 1, 2], [0, 2, 3]])
    return mb


def _barrels(mb, cfg, rng):
    """Tapered covers over the pans. The open mouths have a clay lining and a glazed cut edge."""
    count, rows = cfg["barrels"], cfg["courses"]
    pitch = cfg["width"] / count
    r, clay = pitch / 2, cfg["clay"]
    reach, rise = cfg["reach"], cfg["rise"]
    t = np.linspace(0., math.pi, 11)
    shape = np.column_stack([np.cos(t), np.zeros_like(t), np.sin(t)])
    x = (np.arange(count) + 0.5) * pitch - cfg["width"] / 2

    def course(f, radius):
        return np.array([0., reach * f, cfg["base"] + rise * (1 - f)]) + shape * radius

    # A continuous dark bed seen in the grooves and through the eave.
    _faces(mb, [[[-x[-1] - r, 0, cfg["base"] + rise], [-x[-1] - r, reach, cfg["base"]],
                 [x[-1] + r, reach, cfg["base"]], [x[-1] + r, 0, cfg["base"] + rise]][::-1]], "entry_shadow")
    for j in range(rows):
        a, b = j / rows, (j + 1) / rows
        start = course(a, r - clay)
        stop = course(b, r)
        edge = course(b, r - clay)
        throat = course(a, r - 2 * clay)
        for cx in x:
            shift = [cx, 0, 0]
            mat = str(rng.choice(cfg["glazes"]))
            for p, q, finish in ((start, stop, mat), (stop, edge, "barrel_edge"), (edge, throat, "entry_shadow")):
                _skirt(mb, p + shift, q + shift, finish)


def _braces(mb, cfg):
    """Deep carved side consoles with a round piercing and a stepped foot."""
    cx, half = cfg["bracket"]
    t = np.arange(16) * math.tau / 16
    hole = np.column_stack([np.cos(t), np.sin(t)]) * (half * 0.54) + [half * 1.37, cfg["eye"]]
    profile = Polygon(cfg["scroll"], [hole])
    tmp = MeshBuilder()
    extrude(tmp, profile, -half, half, "entry_indigo", "entry_indigo")
    add_cap(tmp, profile, -half, "entry_indigo", up=False)
    for x in (-cx, cx):
        for mat, (pos, norm, uv, tris, _, _) in tmp._parts.items():
            mb.add(mat, np.concatenate(pos)[:, [2, 0, 1]] + [x, 0, 0],
                   np.concatenate(norm)[:, [2, 0, 1]], np.concatenate(uv), np.concatenate(tris))
        for w, bottom, top, mat in cfg["foot"]:
            _slab(mb, box(x - half * w, bottom, x + half * w, top),
                  0., 2 * half * w, mat)
        # The painted faces of the two brackets follow the curve of the cut.
        pts = np.array([[x, y, z] for y, z in cfg["scroll"][1:-1]])
        prisms(mb, "entry_brass", pts[:-1], pts[1:], half * 0.13, 5)


def canopy(cfg, rng):
    mb = MeshBuilder()
    _barrels(mb, cfg, rng)
    _braces(mb, cfg)
    for i, (d, z, w, mat) in enumerate(cfg["cornice"]):
        lip = np.array([[-w, 0, z], [-w, d, z], [w, d, z], [w, 0, z]])
        if i == 0:
            _faces(mb, [lip], "entry_wood")
        else:
            _skirt(mb, prev, lip, finish)
        prev, finish = lip, mat
    # Close the two cheeks under the slope and cap the flashing at the wall.
    for side in (-1, 1):
        x = side * w
        p = [[x, 0, z], [x, d, z], [x, 0, cfg["base"] + cfg["rise"]]]
        add_triangles(mb, [p[::side]], "barrel_verdigris")
    h = cfg["base"] + cfg["rise"]
    _slab(mb, box(-w, h, w, h + cfg["clay"] * 6), 0, cfg["clay"] * 5, "entry_marble")
    count, mid, size = cfg["inlay"]
    d, _, w, _ = cfg["cornice"][2]
    t = np.arange(4) * math.pi / 2
    for i in range(count):
        x = ((i + 0.5) / count * 2 - 1) * w
        for depth, scale, mat in ((0.002, 1., "entry_marble"), (0.004, 0.58, "pear_turquoise")):
            q = np.column_stack([x + size * scale * 1.52 * np.cos(t), np.full(4, d + depth),
                                 mid + size * scale * np.sin(t)])
            _faces(mb, [q[::-1]], mat)
        if i:
            centre = x - w / count
            _faces(mb, [_front(centre - size / 4, centre + size / 4, mid - size / 4, mid + size / 4,
                               d + 0.002)], "entry_brass")
        _slab(mb, box(x - size * 0.72, cfg["cornice"][0][1] - size, x + size * 0.72, cfg["cornice"][0][1]),
              0, d - size, "entry_indigo")
    return mb
