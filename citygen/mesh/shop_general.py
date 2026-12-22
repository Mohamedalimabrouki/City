"""The hanout, a Tunisian corner grocer's front. The street lies along +y."""
from __future__ import annotations

from ..rng import stream
from .builder import MeshBuilder, add_triangles
from .props import _faces, _flat, _front, _side


def pieces(seed: int, cfg: dict) -> dict:
    """The grocer's opening, filling the old shop front's box."""
    return {"shop_front": hanout(cfg, stream(seed, "piece", "shop_front"))}


def hanout(cfg: dict, rng) -> MeshBuilder:
    """Frame, roller shutter box, stocked shelves, tiled counter, bread and drink crates."""
    mb = MeshBuilder()
    _frame(mb, cfg)
    _shelves(mb, cfg, rng)
    _counter(mb, cfg)
    _crates(mb, cfg)
    _bread(mb, cfg, rng)
    return mb


def _block(mb, x0, x1, y0, y1, z0, z1, mat, top=True, sides=(True, True), bottom=False):
    """The seen faces of a box: its front, and the sides, top and underside asked for."""
    quads = [_front(x0, x1, z0, z1, y1)]
    if sides[0]:
        quads.append(_side(x0, y0, y1, z0, z1, left=True))
    if sides[1]:
        quads.append(_side(x1, y0, y1, z0, z1))
    if top:
        quads.append(_flat(x0, x1, y0, y1, z1))
    if bottom:
        quads.append(_flat(x0, x1, y0, y1, z0, down=True))
    _faces(mb, quads, mat)


def _frame(mb, cfg):
    """Dark back wall, painted jambs, the shutter box with its blank sign and the rolled slats."""
    w, h, box_z = cfg["width"] / 2, cfg["height"], cfg["box_z"]
    jamb, depth = cfg["jamb"], cfg["box_depth"]
    _faces(mb, [_front(-w + jamb, w - jamb, 0.0, box_z, 0.02)], "shop_dark")
    for side in (-1, 1):
        x0, x1 = sorted((side * w, side * (w - jamb)))
        _block(mb, x0, x1, 0.0, 0.16, 0.0, box_z, cfg["paint"], top=False)
    _block(mb, -w, w, 0.0, depth, box_z, h, cfg["paint"], bottom=True)
    sign = cfg["sign"] / 2
    _block(mb, -sign - 0.04, sign + 0.04, depth, depth + 0.012, box_z + 0.035, h - 0.035, "entry_brass", bottom=True)
    _faces(mb, [_front(-sign, sign, box_z + 0.065, h - 0.065, depth + 0.016)], cfg["board"])
    for k in range(3):   # the last slats of the raised shutter
        z = box_z - 0.04 * (k + 1)
        _faces(mb, [_front(-w + jamb, w - jamb, z + 0.008, z + 0.04, 0.17)], "metal")


def _shelves(mb, cfg, rng):
    """Three boards of tins, bottles and packets, each trade in its own colour block."""
    x0, x1 = -cfg["width"] / 2 + cfg["jamb"], cfg["shelf_right"]
    step = (x1 - x0) / len(cfg["blocks"][0])
    for row, z in enumerate(cfg["shelves"]):
        _block(mb, x0, x1, 0.02, 0.22, z - 0.035, z, "wood", sides=(False, True), bottom=True)
        for k, (kind, mat) in enumerate(cfg["blocks"][row]):
            a = x0 + k * step + 0.025
            count, gap = cfg["counts"][kind], 0.012
            each = (step - 0.05) / count
            tall = cfg["sizes"][kind] * float(rng.uniform(0.9, 1.08))
            for i in range(count):
                left, right = a + i * each, a + (i + 1) * each - gap
                if kind == "bottle":
                    _bottle(mb, (left + right) / 2, 0.13, z, (right - left) / 2, tall, mat)
                else:
                    _block(mb, left, right, 0.06, 0.18, z, z + tall, mat, sides=(False, True))


def _bottle(mb, x, y, z, r, h, mat):
    """A four-sided bottle seen from the street: two body faces and two shoulder faces."""
    a, b, c = (x - r, y, z), (x, y + r, z), (x + r, y, z)
    s = z + 0.65 * h
    d, e, f = (x - r, y, s), (x, y + r, s), (x + r, y, s)
    tip = (x, y, z + h)
    _faces(mb, [[b, a, d, e], [c, b, e, f]], mat)
    add_triangles(mb, [[d, tip, e], [e, tip, f]], mat)


def _counter(mb, cfg):
    """A glazed tile plinth, a display case with brass bars and a marble top."""
    x0, x1 = -cfg["width"] / 2 + cfg["jamb"], cfg["counter_right"]
    front = cfg["depth"]
    _block(mb, x0, x1, 0.02, front - 0.04, 0.0, 0.52, "entry_tile", top=False, sides=(False, True))
    _block(mb, x0, x1, 0.02, front - 0.02, 0.52, 0.56, "entry_brass", sides=(False, True))
    _block(mb, x0, x1, 0.02, front - 0.05, 0.56, 0.84, "glass_dark", top=False, sides=(False, True))
    for k in range(4):
        x = x0 + (x1 - x0 - 0.035) * k / 3
        _block(mb, x, x + 0.035, front - 0.05, front - 0.035, 0.56, 0.84, "entry_brass", top=False)
    _block(mb, x0, x1 + 0.03, 0.02, front, 0.84, 0.9, "entry_marble", sides=(False, True), bottom=True)


def _crates(mb, cfg):
    """Two stacked crates of drinks by the door, bottle necks showing in the upper one."""
    x0, x1 = cfg["crate_x"]
    y0, y1 = 0.14, cfg["depth"] - 0.02
    for k, mat in enumerate(cfg["crates"]):
        z = 0.27 * k
        _block(mb, x0, x1, y0, y1, z, z + 0.23, mat, sides=(True, True), bottom=k > 0)
        _faces(mb, [_front(x0 + 0.05, x1 - 0.05, z + 0.07, z + 0.16, y1 + 0.004)], "shop_dark")
    for i in range(5):
        x = x0 + 0.07 + (x1 - x0 - 0.14) * i / 4
        _bottle(mb, x, y1 - 0.09, 0.5, 0.032, 0.21, cfg["drink"])


def _bread(mb, cfg, rng):
    """A rack of long loaves standing in two wooden trays above the crates."""
    x0, x1 = cfg["crate_x"]
    for z in cfg["bread_z"]:
        for i in range(6):
            x = x0 + 0.05 + (x1 - x0 - 0.1) * i / 5
            _loaf(mb, x + float(rng.uniform(-0.02, 0.02)), 0.17, z + 0.05, float(rng.uniform(0.38, 0.48)))
        _block(mb, x0, x1, 0.02, 0.27, z, z + 0.15, "wood", bottom=True)


def _loaf(mb, x, y, z, h):
    """A pointed loaf standing upright: its four faces toward the street."""
    r, mid = 0.038, z + h * 0.55
    left, front, right = (x - r, y, mid), (x, y + r, mid), (x + r, y, mid)
    low, high = (x, y, z), (x, y, z + h)
    add_triangles(mb, [[low, left, front], [low, front, right], [left, high, front], [front, high, right]], "bread_crust")
