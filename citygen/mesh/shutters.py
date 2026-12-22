"""The kit window with open louvred shutters: the most repeated window of the city.

Every face is a one-sided quad and no hidden face is made: the piece is drawn thousands of times.
Sizes and counts come from `[dressing.models.shutters]`.
"""
from __future__ import annotations

from citygen.mesh.builder import MeshBuilder
from citygen.mesh.props import _box, _faces, _flat, _front, _side

COLORS = ("blue", "brown", "green", "red", "yellow")


def pieces(seed: int, cfg: dict) -> dict[str, MeshBuilder]:
    return {f"window_shutter_{c}": _window(f"door_{c}", cfg) for c in COLORS}


def _window(color: str, cfg: dict) -> MeshBuilder:
    mb = MeshBuilder()
    w, h = cfg["width"], cfg["height"]
    _surround(mb, cfg)
    _box(mb, -w / 2, w / 2, 0.0, 0.07, 0.0, h, "glass_dark")   # as before: the night twin swaps this
    for side in (-1, 1):
        x0, x1 = sorted((side * w / 2, side * (w / 2 + cfg["leaf"])))
        _leaf(mb, x0, x1, color, cfg)
        _hinges(mb, side * w / 2, side, cfg)
    _sill(mb, cfg)
    return mb


def _surround(mb, cfg) -> None:
    """The stone frame behind the glass: its back and underside never show."""
    x, z0, z1 = cfg["width"] / 2 + cfg["surround"], -cfg["surround_low"], cfg["height"] + cfg["surround_low"]
    y0, y1 = cfg["surround_depth"]
    _faces(mb, [_front(-x, x, z0, z1, y1), _side(-x, y0, y1, z0, z1, left=True), _side(x, y0, y1, z0, z1),
                _flat(-x, x, y0, y1, z1)], "stone_frame")


def _leaf(mb, x0, x1, color: str, cfg: dict) -> None:
    """Two stiles, three rails and two fields of slats before a dark back board."""
    h, stile, rail = cfg["height"], cfg["stile"], cfg["rail"]
    back, board, front = cfg["leaf_depth"]
    a, b, mid = x0 + stile, x1 - stile, h * cfg["middle"]
    fields = ((rail, mid - rail / 2), (mid + rail / 2, h - rail))
    quads = [_front(x0, a, 0.0, h, front), _front(b, x1, 0.0, h, front),
             _side(x0, back, front, 0.0, h, left=True), _side(x1, back, front, 0.0, h),
             _flat(x0, x1, back, front, h),
             _front(a, b, 0.0, rail, front), _front(a, b, mid - rail / 2, mid + rail / 2, front),
             _front(a, b, h - rail, h, front)]
    for z0, z1 in fields:
        quads += _louvres(a, b, z0, z1, cfg)
    _faces(mb, quads, color)
    # The dark board runs under the stiles, so nothing behind the leaf can show at a slant.
    _faces(mb, [_front(x0, x1, 0.0, h, board)], "iron")


def _louvres(x0, x1, z0, z1, cfg: dict) -> list:
    """Slats leaning out at the foot, so their faces look up into the light; a dark line between two."""
    y0, y1 = cfg["slat_depth"]
    step = (z1 - z0) / cfg["slats"]
    out = []
    for k in range(cfg["slats"]):
        low = z0 + step * k
        foot, top = low + step * cfg["gap"], low + step
        out.append([(x1, y1, foot), (x0, y1, foot), (x0, y0, top), (x1, y0, top)])
    return out


def _hinges(mb, x: float, side: int, cfg: dict) -> None:
    """Small iron straps from the jamb onto the leaf."""
    length, high = cfg["hinge"]
    x0, x1 = sorted((x - side * length * 0.25, x + side * length * 0.75))
    y = cfg["leaf_depth"][2] + 0.004
    _faces(mb, [_front(x0, x1, z - high / 2, z + high / 2, y) for z in cfg["hinge_heights"]], "iron")


def _sill(mb, cfg) -> None:
    x = cfg["width"] / 2 + cfg["sill_over"]
    z0, z1 = cfg["sill"]
    y = cfg["sill_depth"]
    _faces(mb, [_front(-x, x, z0, z1, y), _flat(-x, x, 0.0, y, z1), _flat(-x, x, 0.0, y, z0, down=True),
                _side(-x, 0.0, y, z0, z1, left=True), _side(x, 0.0, y, z0, z1)], "stone_frame")
