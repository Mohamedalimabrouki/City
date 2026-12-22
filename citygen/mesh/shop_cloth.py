"""The cloth merchant's niche of the medina and the Kairouan and mergoum rugs hung on walls."""
import numpy as np

from citygen.mesh.builder import MeshBuilder, add_triangles
from citygen.mesh.props import _bar, _faces, _flat, _front, _side
from citygen.rng import stream


def _poly(mb, pts, y: float, mat: str) -> None:
    """A flat convex shape given as (x, z) points, facing the street at depth y."""
    p = np.asarray(pts, dtype=float)
    q = np.roll(p, -1, axis=0)
    if np.sum(p[:, 0] * q[:, 1] - q[:, 0] * p[:, 1]) > 0:
        p = p[::-1]
    v = [(x, y, z) for x, z in p]
    add_triangles(mb, [[v[0], v[k], v[k + 1]] for k in range(1, len(v) - 1)], mat)


def _rect(mb, x0, x1, z0, z1, y, mat) -> None:
    _faces(mb, [_front(x0, x1, z0, z1, y)], mat)


def _lozenge(mb, cx, cz, rx, rz, y, mat) -> None:
    _poly(mb, [(cx, cz - rz), (cx + rx, cz), (cx, cz + rz), (cx - rx, cz)], y, mat)


def _block(mb, x0, x1, y0, y1, z0, z1, mat) -> None:
    """A box without its hidden back and bottom."""
    _faces(mb, [_front(x0, x1, z0, z1, y1), _flat(x0, x1, y0, y1, z1),
                _side(x1, y0, y1, z0, z1), _side(x0, y0, y1, z0, z1, left=True)], mat)


def _roll(mb, cx, cz, r, y1, mat, core: str) -> None:
    """A bolt of cloth lying with its end to the street: five sides and the end with its card core."""
    ring = [(cx + r * np.cos(a), cz + r * np.sin(a)) for a in np.linspace(0, 2 * np.pi, 7)[:6]]
    for k in range(6):
        (ax, az), (bx, bz) = ring[k], ring[(k + 1) % 6]
        if az + bz > 2 * cz - 0.5 * r:
            _faces(mb, [[(ax, 0.03, az), (ax, y1, az), (bx, y1, bz), (bx, 0.03, bz)]], mat)
    _poly(mb, ring, y1, mat)
    _lozenge(mb, cx, cz, 0.3 * r, 0.3 * r, y1 + 0.006, core)


def _rolls(mb, rng, colors, x0, x1, z, r) -> None:
    """Bolts stacked two high between x0 and x1."""
    n = int((x1 - x0) / (2 * r))
    for row, count in enumerate((n, n - 1)):
        for k in range(count):
            _roll(mb, x0 + r * (2 * k + 1 + row), z + r * 0.87 + row * r * 1.65, r,
                  float(rng.uniform(0.24, 0.31)), colors[int(rng.integers(len(colors)))], "rug_cream")


def _stack(mb, rng, colors, x0, x1, z, y1, layers: int) -> None:
    """Folded fabrics one on the other, each a little out of line."""
    for _ in range(layers):
        t = float(rng.uniform(0.06, 0.09))
        d = float(rng.uniform(-0.015, 0.015))
        _block(mb, x0 + d, x1 + d, 0.03, y1 + d, z, z + t, colors[int(rng.integers(len(colors)))])
        z += t


def _scarf(mb, x, width, top, drop, y, mat, stripe) -> None:
    """A hanging scarf in soft folds, with a striped hem and a fringe."""
    xs = np.linspace(x - width / 2, x + width / 2, 5)
    ys = [y, y + 0.035, y, y + 0.035, y]
    low = [top - drop, top - drop - 0.05, top - drop + 0.01, top - drop - 0.04, top - drop]
    for k in range(4):
        a, b, ya, yb = xs[k], xs[k + 1], ys[k], ys[k + 1]
        cuts = [(top, top), (low[k] + 0.22, low[k + 1] + 0.22), (low[k] + 0.13, low[k + 1] + 0.13), (low[k], low[k + 1])]
        for j, m in enumerate((mat, stripe, mat)):
            (za, zb), (wa, wb) = cuts[j], cuts[j + 1]
            _faces(mb, [[(b, yb, wb), (a, ya, wa), (a, ya, za), (b, yb, zb)]], m)
        for f in (0.25, 0.75):
            fx, fy = a + f * (b - a), ya + f * (yb - ya)
            fz = low[k] + f * (low[k + 1] - low[k])
            _poly(mb, [(fx - 0.012, fz), (fx + 0.012, fz), (fx, fz - 0.1)], fy, stripe)


def _niche(mb, cfg) -> None:
    """Dark back, wooden frame, scalloped valance, counter with painted panels, shelves and rail."""
    w, h, d, c, f = cfg["width"] / 2, cfg["height"], cfg["depth"], cfg["counter"], cfg["frame"]
    _rect(mb, -w, w, 0.0, h, 0.03, "shop_dark")
    _faces(mb, [_flat(-w, w, 0.0, 0.03, h), _side(w, 0.0, 0.03, 0.0, h), _side(-w, 0.0, 0.03, 0.0, h, left=True)],
           "shop_dark")
    for x in (-w, w - f):
        _block(mb, x, x + f, 0.03, 0.36, c, h - 0.12, "wood")
    _block(mb, -w, w, 0.03, 0.38, h - 0.12, h, "wood")
    for k in range(12):
        x = -w + f + (k + 0.5) * (2 * w - 2 * f) / 12
        half = (w - f) / 12
        _poly(mb, [(x - half, h - 0.12), (x + half, h - 0.12), (x, h - 0.21)], 0.381, "rug_green")
    _block(mb, -w + f, w - f, 0.03, d - 0.04, 0.0, c - 0.05, "wood")
    _block(mb, -w, w, 0.03, d, c - 0.05, c, "wood")
    for k in range(4):
        x = -w + f + 0.07 + k * (2 * w - 2 * f) / 4
        pw = (2 * w - 2 * f) / 4 - 0.14
        _rect(mb, x, x + pw, 0.1, c - 0.15, d - 0.032, "rug_green")
        _lozenge(mb, x + pw / 2, c / 2 - 0.02, pw * 0.32, 0.22, d - 0.025, "spice_yellow")
        _lozenge(mb, x + pw / 2, c / 2 - 0.02, pw * 0.14, 0.1, d - 0.018, "rug_red")
    for z in cfg["shelves"]:
        _block(mb, -w + f, w - f, 0.03, 0.32, z - 0.04, z, "wood")
    _bar(mb, (-w + f, 0.44, h - 0.15), (w - f, 0.44, h - 0.15), 0.012, "iron")


def shop_front_cloth(seed: int, cfg: dict) -> MeshBuilder:
    """Bolts and folded fabrics in the niche, scarves hung at both sides."""
    rng = stream(seed, "piece", "shop_front_cloth")
    mb, colors = MeshBuilder(), cfg["colors"]
    c, (mid, up), h = cfg["counter"], cfg["shelves"], cfg["height"]
    _niche(mb, cfg)
    _rolls(mb, rng, colors, -0.7, 0.7, up, 0.11)
    for k in range(4):
        x = -0.72 + 0.37 * k
        _stack(mb, rng, colors, x, x + 0.31, mid, 0.28, 3 + int(rng.integers(2)))
    _rolls(mb, rng, colors, -0.42, 0.42, c, 0.085)
    for x in (-0.95, -0.66, 0.52, 0.83):
        _stack(mb, rng, colors, x, x + 0.25, c, 0.44, 2 + int(rng.integers(3)))
    for k, x in enumerate((-1.03, -0.8, 0.8, 1.03)):
        _scarf(mb, x, 0.22, h - 0.15, (1.15, 0.9, 1.0, 1.2)[k] - 0.1, 0.43 + 0.02 * (k % 2),
               ("rug_red", "cloth_teal", "cloth_plum", "spice_orange")[k], ("spice_yellow", "rug_cream")[k % 2])
    edge = cfg["depth"] - 0.004
    for x, mat in ((-0.25, "rug_blue"), (0.3, "rug_red")):   # a length unrolled over the counter edge
        _faces(mb, [_flat(x - 0.14, x + 0.14, 0.34, edge, c + 0.004)], mat)
        _rect(mb, x - 0.14, x + 0.14, 0.42, c + 0.004, edge, mat)
    _block(mb, 1.1, cfg["reach"], 0.3, 0.52, c, c + 0.07, "cloth_mustard")   # a fold overhanging the end
    return mb


def _weave(mb, field, border, guard) -> None:
    """Edges, the three nested rectangles, the toothed border and both fringes (1.2 by 1.9 m from z 0.5)."""
    z0, z1 = 0.58, 2.32
    _faces(mb, [_side(0.6, 0.02, 0.04, z0, z1), _side(-0.6, 0.02, 0.04, z0, z1, left=True),
                _flat(-0.6, 0.6, 0.02, 0.04, z1), _flat(-0.6, 0.6, 0.02, 0.04, z0, down=True)], border)
    _rect(mb, -0.6, 0.6, z0, z1, 0.04, border)
    _rect(mb, -0.47, 0.47, z0 + 0.13, z1 - 0.13, 0.045, guard)
    _rect(mb, -0.43, 0.43, z0 + 0.17, z1 - 0.17, 0.05, field)
    for k in range(8):
        x = -0.525 + 0.15 * k
        for z in (z0 + 0.065, z1 - 0.065):
            _lozenge(mb, x, z, 0.055, 0.045, 0.047, guard)
    for k in range(9):
        z = z0 + 0.22 + 0.1625 * k
        for x in (-0.535, 0.535):
            _lozenge(mb, x, z, 0.045, 0.06, 0.047, guard)
    for k in range(14):
        x = -0.57 + 0.0877 * k
        _rect(mb, x - 0.012, x + 0.012, 0.5, z0, 0.04, "rug_cream")
        _rect(mb, x - 0.012, x + 0.012, z1, 2.4, 0.04, "rug_cream")


def rug(kind: int, scheme: list) -> MeshBuilder:
    """Kind 0 is a Kairouan medallion rug, the others are banded mergoum rugs."""
    field, border, guard, motif, heart = scheme
    mb = MeshBuilder()
    _weave(mb, field, border, guard)
    cz = 1.45
    if kind == 0:
        _poly(mb, [(-0.3, cz - 0.22), (0.0, cz - 0.52), (0.3, cz - 0.22), (0.3, cz + 0.22), (0.0, cz + 0.52),
                   (-0.3, cz + 0.22)], 0.055, motif)
        _lozenge(mb, 0.0, cz, 0.22, 0.34, 0.058, heart)
        _lozenge(mb, 0.0, cz, 0.1, 0.16, 0.06, field)
        for sx in (-1, 1):
            for sz in (-1, 1):
                x, z = sx * 0.43, cz + sz * 0.70
                _poly(mb, [(x, z), (x - sx * 0.27, z), (x, z - sz * 0.27)], 0.055, motif)
        for s in (-1, 1):
            _lozenge(mb, 0.0, cz + s * 0.61, 0.06, 0.08, 0.055, motif)
    else:
        for s in (-1, 1):
            z = cz + s * (0.47 if kind == 1 else 0.24)
            _rect(mb, -0.43, 0.43, z - 0.055, z + 0.055, 0.055, motif)
            for k in range(7):
                _lozenge(mb, -0.36 + 0.12 * k, z, 0.05, 0.045, 0.06, guard)
            for k in range(6):
                x = -0.43 + 0.86 * k / 6
                for up in (-1, 1):
                    _poly(mb, [(x, z + up * 0.07), (x + 0.143, z + up * 0.07), (x + 0.072, z + up * 0.14)], 0.055, border)
        spots = ((0.0, 0.34, 0.27),) if kind == 1 else ((-0.5, 0.3, 0.17), (0.0, 0.2, 0.12), (0.5, 0.3, 0.17))
        for dz, rx, rz in spots:
            _lozenge(mb, 0.0, cz + dz, rx, rz, 0.055, motif)
            _lozenge(mb, 0.0, cz + dz, rx * 0.62, rz * 0.62, 0.058, guard)
            _lozenge(mb, 0.0, cz + dz, rx * 0.3, rz * 0.3, 0.06, heart)
    return mb


def pieces(seed: int, cfg: dict) -> dict:
    """The cloth shop and the three wall rugs."""
    out = {"shop_front_cloth": shop_front_cloth(seed, cfg)}
    for k, scheme in enumerate(cfg["rugs"]):
        out[f"rug_hang_{k}"] = rug(k, scheme)
    return out
