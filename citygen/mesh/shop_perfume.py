"""A perfumer's shop front of the Souk el Attarine: painted arch, slim columns, mirrored shelves."""
import math

from citygen.mesh.builder import MeshBuilder, add_cone, add_triangles
from citygen.mesh.props import _bar, _faces, _flat, _front, _side
from citygen.rng import stream

NAME = "shop_front_perfume"


def pieces(seed: int, cfg: dict) -> dict:
    """The perfume shop front, in the box of the old plain one (2.6 x 0.55 x 2.5 m)."""
    mb = MeshBuilder()
    rng = stream(seed, "piece", NAME)
    _case(mb, cfg)
    _columns(mb, cfg)
    _arch(mb, cfg)
    _counter(mb, cfg)
    _stock(mb, cfg, rng)
    _lamp(mb, cfg)
    _candles(mb, cfg)
    for x in cfg["baskets_x"]:
        _basket(mb, cfg, x)
    return {NAME: mb}


def _case(mb, cfg) -> None:
    """Mirrored back wall with wooden mullions and two shelves."""
    wood, gold = cfg["wood"], cfg["brass"]
    _faces(mb, [_front(-1.2, 1.2, 0.85, 2.4, 0.012)], cfg["mirror"])
    _faces(mb, [_front(x - 0.022, x + 0.022, 0.85, 2.36, 0.02) for x in (-1.18, -0.4, 0.4, 1.18)], wood)
    for z in cfg["shelves"]:
        _faces(mb, [_flat(-1.2, 1.2, 0.012, 0.22, z), _flat(-1.2, 1.2, 0.012, 0.22, z - 0.035, down=True)], wood)
        _faces(mb, [_front(-1.2, 1.2, z - 0.035, z, 0.22)], gold)


def _turned(mb, x, y, profile, mat, sides) -> None:
    """A turned shape: rings (radius, height) joined bottom to top, outward faces only."""
    quads = []
    for (r0, z0), (r1, z1) in zip(profile, profile[1:]):
        for k in range(sides):
            a, b = (2 * math.pi * (k + j) / sides for j in (0, 1))
            quads.append([(x + r * math.cos(t), y + r * math.sin(t), z)
                          for r, t, z in ((r0, a, z0), (r0, b, z0), (r1, b, z1), (r1, a, z1))])
    _faces(mb, quads, mat)


def _columns(mb, cfg) -> None:
    """Two slim painted columns with a base and a capital."""
    y = cfg["column_y"]
    for s in (-1, 1):
        x = s * 1.25
        for z0, z1 in ((0.0, 0.14), (1.98, 2.08)):
            _faces(mb, [_front(x - 0.05, x + 0.05, z0, z1, y + 0.05), _side(x + 0.05, y - 0.05, y + 0.05, z0, z1),
                        _side(x - 0.05, y - 0.05, y + 0.05, z0, z1, left=True),
                        _flat(x - 0.05, x + 0.05, y - 0.05, y + 0.05, z1),
                        _flat(x - 0.05, x + 0.05, y - 0.05, y + 0.05, z0, down=True)][:5 if z0 else 4], cfg["trim"])
        _turned(mb, x, y, [(0.042, 0.14), (0.03, 1.9), (0.048, 1.98)], cfg["column"], 8)


def _arch(mb, cfg) -> None:
    """The small pointed arch with painted spandrels, gold diamonds and the cornice."""
    y, top, n = cfg["column_y"] + 0.05, 2.42, 14
    xs = [-1.2 + 2.4 * k / n for k in range(n + 1)]
    zs = [2.04 + 0.3 * (1 - abs(x / 1.2) ** 1.7) + (0.0 if k % 2 == 0 else -0.035) for k, x in enumerate(xs)]
    for k in range(n):
        a, b, za, zb = xs[k], xs[k + 1], zs[k], zs[k + 1]
        _faces(mb, [[(b, y, zb), (a, y, za), (a, y, top), (b, y, top)]], cfg["paint"])
        _faces(mb, [[(a, y, za), (b, y, zb), (b, y - 0.07, zb), (a, y - 0.07, za)]], cfg["brass"])
    _faces(mb, [_front(s * 1.3 - 0.05 - s * 0.05, s * 1.3 + 0.05 - s * 0.05, 2.08, top, y) for s in (-1, 1)],
           cfg["paint"])
    for x, z in ((-1.08, 2.29), (-0.8, 2.35), (0.8, 2.35), (1.08, 2.29), (0.0, 2.385)):
        _faces(mb, [[(x, y + 0.004, z - 0.035), (x - 0.06, y + 0.004, z), (x, y + 0.004, z + 0.035),
                     (x + 0.06, y + 0.004, z)]], cfg["brass"])
    _faces(mb, [_front(-1.3, 1.3, top, 2.5, 0.42), _flat(-1.3, 1.3, 0.0, 0.42, 2.5),
                _flat(-1.3, 1.3, 0.0, 0.42, top, down=True), _side(1.3, 0.0, 0.42, top, 2.5),
                _side(-1.3, 0.0, 0.42, top, 2.5, left=True)], cfg["wood"])
    _faces(mb, [_front(-1.3, 1.3, top, top + 0.022, 0.424)], cfg["brass"])


def _counter(mb, cfg) -> None:
    """The painted counter: marble-edged top and pointed carved panels."""
    d = 0.55
    _faces(mb, [_front(-1.2, 1.2, 0.0, 0.81, d - 0.015), _side(1.2, 0.0, d - 0.015, 0.0, 0.81),
                _side(-1.2, 0.0, d - 0.015, 0.0, 0.81, left=True)], cfg["paint"])
    _faces(mb, [_front(-1.2, 1.2, 0.81, 0.85, d), _flat(-1.2, 1.2, 0.012, d, 0.85),
                _flat(-1.2, 1.2, d - 0.015, d, 0.81, down=True), _side(1.2, 0.0, d, 0.81, 0.85),
                _side(-1.2, 0.0, d, 0.81, 0.85, left=True)], cfg["wood"])
    for x in (-0.9, -0.3, 0.3, 0.9):
        for w, z0, z1, peak, y, mat in ((0.23, 0.1, 0.55, 0.74, d - 0.01, cfg["brass"]),
                                        (0.19, 0.13, 0.54, 0.69, d - 0.006, cfg["trim"])):
            _faces(mb, [_front(x - w, x + w, z0, z1, y)], mat)
            add_triangles(mb, [[(x + w, y, z1), (x - w, y, z1), (x, y, peak)]], mat)


def _flacon(mb, x, y, z, h, r, mat, cap) -> None:
    """A little bottle with shoulders, a neck and a pointed stopper."""
    _turned(mb, x, y, [(r * 0.8, z), (r, z + h * 0.55), (r * 0.3, z + h * 0.75)], mat, 4)
    add_cone(mb, x, y, z + h * 0.75, r * 0.5, h * 0.25, cap, segments=4)


def _stock(mb, cfg, rng) -> None:
    """Rows of flacons on the shelves and tall stoppered decanters on the counter."""
    colors = cfg["flacons"]
    for row, z in enumerate(cfg["shelves"]):
        for k in range(cfg["per_shelf"]):
            x = -1.08 + 2.16 * k / (cfg["per_shelf"] - 1)
            h = float(rng.uniform(0.13, 0.24))
            _flacon(mb, x, 0.13, z, h, float(rng.uniform(0.038, 0.052)), colors[(k + row) % len(colors)], cfg["brass"])
    for k, x in enumerate(cfg["decanters_x"]):
        mat = colors[k % len(colors)]
        _turned(mb, x, 0.28, [(0.055, 0.85), (0.095, 0.95), (0.022, 1.11), (0.022, 1.21), (0.04, 1.23)], mat, 6)
        add_cone(mb, x, 0.28, 1.23, 0.035, 0.1, cfg["brass"], segments=6)


def _lamp(mb, cfg) -> None:
    """A hanging brass lamp under the middle of the arch."""
    y = 0.33
    _bar(mb, (0.0, y, 2.08), (0.0, y, 2.42), 0.006, cfg["brass"])
    _turned(mb, 0.0, y, [(0.015, 1.84), (0.085, 1.93), (0.085, 1.98), (0.02, 2.09)], cfg["brass"], 8)


def _candles(mb, cfg) -> None:
    """Tall decorated wedding candles with gold bands and a flame-shaped tip."""
    for k, x in enumerate(cfg["candles_x"]):
        h = 0.34 + 0.07 * (k % 2)
        _turned(mb, x, 0.42, [(0.024, 0.85), (0.022, 0.85 + h)], cfg["candle"], 5)
        _turned(mb, x, 0.42, [(0.028, 0.93), (0.028, 0.96)], cfg["brass"], 5)
        _turned(mb, x, 0.42, [(0.027, 1.04), (0.027, 1.06)], cfg["ribbon"], 5)
        add_cone(mb, x, 0.42, 0.85 + h, 0.022, 0.05, cfg["brass"], segments=5)


def _basket(mb, cfg, x) -> None:
    """A straw basket of small parcels, tied with a ribbon and a bow."""
    y = 0.39
    _turned(mb, x, y, [(0.09, 0.85), (0.13, 0.95)], cfg["straw"], 8)
    _turned(mb, x, y, [(0.119, 0.9), (0.129, 0.93)], cfg["ribbon"], 8)
    add_cone(mb, x, y, 0.93, 0.12, 0.08, cfg["candle"], segments=8)
    z = 0.915
    bow = [[(x, y + 0.135, z), (x - 0.06, y + 0.135, z - 0.03), (x - 0.06, y + 0.135, z + 0.035)],
           [(x, y + 0.135, z), (x + 0.06, y + 0.135, z + 0.035), (x + 0.06, y + 0.135, z - 0.03)]]
    add_triangles(mb, bow, cfg["ribbon"])
