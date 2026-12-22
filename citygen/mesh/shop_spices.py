"""The spice seller of the Souk el Attarine: a wooden niche with painted shutters, and his sloped stall.

Faces are one-sided and hidden ones are left out. Sizes come from `[dressing.models.shop_spices]`.
"""
from __future__ import annotations

import math

from citygen.mesh.builder import MeshBuilder, add_cone, add_octahedron, add_triangles
from citygen.mesh.props import SPICES, _bar, _faces, _flat, _front, _side
from citygen.rng import stream


def pieces(seed: int, cfg: dict) -> dict[str, MeshBuilder]:
    return {"shop_front_spices": _shop(stream(seed, "piece", "shop_front_spices"), cfg),
            "spice_stall": _stall(stream(seed, "piece", "spice_stall"), cfg)}


def _shop(rng, cfg: dict) -> MeshBuilder:
    mb = MeshBuilder()
    _niche(mb, cfg)
    for side in (-1, 1):
        _shutter(mb, side, cfg)
    for z in cfg["shelves"]:
        _shelf(mb, rng, z, cfg)
    _counter(mb, cfg)
    for k, x in enumerate(cfg["bowls"]):
        _heap(mb, x, cfg["bowl_y"], cfg["counter_top"], cfg["bowl"], "terracotta", SPICES[k % 6])
    for k, x in enumerate(cfg["sacks"]):
        _sack(mb, x, SPICES[(k + 2) % 6], cfg)
    for x in cfg["strings"]:
        _peppers(mb, rng, x, cfg)
    _scale(mb, cfg)
    return mb


def _niche(mb, cfg: dict) -> None:
    """The dark back, and a deep cedar frame: two jambs and a carved lintel."""
    w, h, j, d = 1.3, 2.5, cfg["niche"], cfg["frame_depth"]
    _faces(mb, [_front(-w, w, 0.0, h, 0.03), _side(-w, 0.0, 0.03, 0.0, h, left=True), _side(w, 0.0, 0.03, 0.0, h),
                _flat(-w, w, 0.0, 0.03, h)], "shop_dark")
    top = h - cfg["lintel"]
    for s in (-1, 1):
        x0, x1 = sorted((s * j, s * (j + 0.09)))
        _faces(mb, [_front(x0, x1, 0.0, top, d), _side(x0, 0.03, d, 0.0, top, left=True),
                    _side(x1, 0.03, d, 0.0, top)], "wood")
    x = j + 0.09
    _faces(mb, [_front(-x, x, top, h, d), _flat(-x, x, 0.03, d, top, down=True), _flat(-x, x, 0.03, d, h),
                _side(-x, 0.03, d, top, h, left=True), _side(x, 0.03, d, top, h)], "wood")
    _faces(mb, [_front(a, a + 0.1, top + 0.03, h - 0.03, d + 0.004)
                for a in [-x + 0.07 + 0.2 * k for k in range(10)]], "door_yellow")


def _shutter(mb, side: int, cfg: dict) -> None:
    """Two folding leaves in a shallow zigzag beside the niche, with painted panels."""
    a, b, c = cfg["niche"] + 0.09, (cfg["niche"] + 0.09 + 1.3) / 2, 1.3
    y0, y1 = cfg["shutter_y"]
    h = cfg["shutter_top"]
    for p, q in (((a, y0), (b, y1)), ((b, y1), (c, y0))):
        (xa, ya), (xb, yb) = sorted(((side * p[0], p[1]), (side * q[0], q[1])))

        def quad(u0, u1, z0, z1, lift, xa=xa, xb=xb, ya=ya, yb=yb):
            at = lambda u: (xa + (xb - xa) * u, ya + (yb - ya) * u + lift)
            return [(*at(u1), z0), (*at(u0), z0), (*at(u0), z1), (*at(u1), z1)]

        _faces(mb, [quad(0.0, 1.0, 0.04, h, 0.0)], "door_green")
        _faces(mb, [quad(0.15, 0.85, z0, z1, 0.005) for z0, z1 in cfg["panels"]], "door_yellow")
        _faces(mb, [quad(0.3, 0.7, z0 + 0.08, z1 - 0.08, 0.01) for z0, z1 in cfg["panels"]], "door_red")


def _ring(mb, x, y, z0, z1, r0, r1, mat: str, sides: int = 8, first: int = 0, last: int | None = None) -> None:
    """The side of a tapered drum; `first` to `last` picks the faces that can be seen."""
    def at(k, r, z):
        t = 2 * math.pi * k / sides
        return (x + r * math.cos(t), y + r * math.sin(t), z)
    _faces(mb, [[at(k, r0, z0), at(k + 1, r0, z0), at(k + 1, r1, z1), at(k, r1, z1)]
                for k in range(first, sides if last is None else last)], mat)


def _cap(mb, x, y, z, r, mat: str, sides: int) -> None:
    pts = [(x + r * math.cos(2 * math.pi * k / sides), y + r * math.sin(2 * math.pi * k / sides), z)
           for k in range(sides)]
    add_triangles(mb, [[pts[0], pts[k], pts[k + 1]] for k in range(1, sides - 1)], mat)


def _shelf(mb, rng, z: float, cfg: dict) -> None:
    """A plank with a row of spice jars, each under a brass or clay lid."""
    j, d = cfg["niche"], cfg["shelf_depth"]
    _faces(mb, [_flat(-j, j, 0.03, d, z), _front(-j, j, z - 0.05, z, d), _flat(-j, j, 0.03, d, z - 0.05, down=True)],
           "wood")
    n, r = cfg["jars"], cfg["jar_radius"]
    for k in range(n):
        x = -j + (2 * j) * (k + 0.5) / n
        high = float(rng.uniform(*cfg["jar_height"]))
        y = d - r - 0.01
        _ring(mb, x, y, z, z + high, r, r, SPICES[int(rng.integers(6))], sides=6, first=0, last=3)
        _cap(mb, x, y, z + high, r, "entry_brass" if k % 3 else "terracotta", 6)


def _counter(mb, cfg: dict) -> None:
    j, d, top = cfg["niche"], cfg["counter_depth"], cfg["counter_top"]
    _faces(mb, [_front(-j, j, 0.0, top, d), _flat(-j, j, 0.03, d, top)], "wood")
    _faces(mb, [_front(a, a + 0.3, 0.45, top - 0.08, d + 0.004) for a in (-0.72, -0.15, 0.42)], "door_green")


def _heap(mb, x, y, z, size, bowl: str, spice: str) -> None:
    """A round bowl heaped with a cone of spice."""
    r, high, cone = size
    _ring(mb, x, y, z, z + high, r * 0.7, r, bowl)
    _cap(mb, x, y, z + high, r, spice, 8)
    add_cone(mb, x, y, z + high, r * 0.88, cone, spice, segments=8)


def _sack(mb, x: float, spice: str, cfg: dict) -> None:
    """An open sack with its rim rolled down, standing before the counter."""
    r, high, cone = cfg["sack"]
    y = 0.55 - r
    _ring(mb, x, y, 0.0, high, r * 0.85, r * 0.9, "cloth_sand")
    _ring(mb, x, y, high, high + 0.06, r, r, "cloth_khaki")
    _cap(mb, x, y, high + 0.05, r, spice, 8)
    add_cone(mb, x, y, high + 0.05, r * 0.85, cone, spice, segments=8)


def _peppers(mb, rng, x: float, cfg: dict) -> None:
    """A string of dried peppers under the lintel."""
    top, y = 2.5 - cfg["lintel"], cfg["string_y"]
    n = cfg["peppers"]
    _bar(mb, (x, y, top), (x, y, top - 0.09 * n), 0.006, "rope")
    for k in range(n):
        add_octahedron(mb, x + (0.03 if k % 2 else -0.03), y, top - 0.08 - 0.09 * k, 0.035, 0.07,
                       "spice_red", twist=float(rng.uniform(0.0, 1.5)))


def _scale(mb, cfg: dict) -> None:
    """The brass balance: a cord, a beam and two hanging pans."""
    top, y, z = 2.5 - cfg["lintel"], cfg["scale_y"], cfg["scale_z"]
    _bar(mb, (0.0, y, top), (0.0, y, z), 0.008, "entry_brass")
    _bar(mb, (-0.24, y, z), (0.24, y, z), 0.014, "entry_brass")
    for x in (-0.23, 0.23):
        _bar(mb, (x, y, z), (x, y, z - 0.24), 0.005, "entry_brass")
        _ring(mb, x, y, z - 0.28, z - 0.24, 0.05, 0.11, "entry_brass")
        _cap(mb, x, y, z - 0.245, 0.105, "entry_brass", 8)


def _stall(rng, cfg: dict) -> MeshBuilder:
    """A sloped wooden counter with two rows of bowls and their coloured cones."""
    mb = MeshBuilder()
    w, d, (back, front) = 0.9, 0.7, cfg["stall_slope"]
    _faces(mb, [_front(-w, w, 0.0, front, d - 0.008), _front(-w, w, 0.0, back, 0.0, back=True),
                [(-w, 0.0, back), (w, 0.0, back), (w, d, front), (-w, d, front)],
                [(-w, d, 0.0), (-w, 0.0, 0.0), (-w, 0.0, back), (-w, d, front)],
                [(w, 0.0, 0.0), (w, d, 0.0), (w, d, front), (w, 0.0, back)]], "wood")
    order = rng.permutation(len(SPICES))
    r, high, cone = cfg["stall_bowl"]
    for k in range(6):
        x, y = -0.58 + 0.58 * (k % 3), 0.19 + 0.31 * (k // 3)
        z = back + (front - back) * y / d - 0.02
        tall = cfg["stall_top"] - z - high if k == 1 else cone * float(rng.uniform(0.75, 0.95))
        _heap(mb, x, y, z, (r, high, tall), "entry_brass" if k % 2 else "terracotta", SPICES[int(order[k])])
    _cloth(mb, cfg)
    return mb


def _cloth(mb, cfg: dict) -> None:
    """A striped, pointed hanging along the stall's front, just inside its edge."""
    d, front = 0.7, cfg["stall_slope"][1]
    for k in range(8):
        a, b = -0.88 + 0.22 * k, -0.66 + 0.22 * k
        mat = "cloth_brick" if k % 2 else "cloth_mustard"
        add_triangles(mb, [[(a, d, front - 0.03), (b, d, front - 0.03), ((a + b) / 2, d, front - 0.24)]], mat)
