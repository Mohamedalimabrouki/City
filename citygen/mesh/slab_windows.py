"""Windows of the 1970s apartment blocks: aluminium sliding sashes under a roller shutter box.

Open windows have their slats half lowered, `_shut` ones closed. Every face is a one-sided quad and
thousands are drawn. Sizes, depths and materials come from `[dressing.models.slab_windows]`.
"""
from __future__ import annotations

from citygen.mesh.builder import MeshBuilder
from citygen.mesh.props import _faces, _flat, _front, _side


def pieces(seed: int, cfg: dict) -> dict[str, MeshBuilder]:
    out = {}
    for tint, mat in cfg["tints"].items():
        out[f"window_slab_{tint}"] = _window(mat, cfg, shut=False)
        out[f"window_slab_{tint}_shut"] = _window(mat, cfg, shut=True)
    return out


def _window(color: str, cfg: dict, shut: bool) -> MeshBuilder:
    mb = MeshBuilder()
    _sill(mb, cfg)
    _box(mb, color, cfg)
    _guides(mb, cfg)
    if shut:
        _closed(mb, color, cfg)
    else:
        _sashes(mb, cfg)
        _lowered(mb, color, cfg)
        _band(mb, cfg)
    return mb


def _sill(mb, cfg: dict) -> None:
    """The thin concrete sill."""
    x = cfg["width"] / 2 + cfg["sill_over"]
    z0, y = -cfg["sill_height"], cfg["sill_depth"]
    _faces(mb, [_front(-x, x, z0, 0.0, y), _flat(-x, x, 0.0, y, 0.0), _flat(-x, x, 0.0, y, z0, down=True),
                _side(-x, 0.0, y, z0, 0.0, left=True), _side(x, 0.0, y, z0, 0.0)], "concrete")


def _band(mb, cfg: dict) -> None:
    """The slim concrete course that runs on from the sill of an open window."""
    x, y = cfg["band_half"], cfg["band_depth"]
    z0, z1 = cfg["band"]
    inner = cfg["width"] / 2 + cfg["sill_over"]                  # the sill itself covers the middle
    for a, b in ((-x, -inner), (inner, x)):
        _faces(mb, [_front(a, b, z0, z1, y), _flat(a, b, 0.0, y, z1), _flat(a, b, 0.0, y, z0, down=True)], "concrete")


def _box(mb, color: str, cfg: dict) -> None:
    """The roller shutter box above the window, with an aluminium lip where the slats come out."""
    x = cfg["width"] / 2 + cfg["box_over"]
    z0, z1, y = cfg["box_low"], cfg["top"], cfg["box_depth"]
    _faces(mb, [_front(-x, x, z0, z1, y), _flat(-x, x, 0.0, y, z1), _flat(-x, x, 0.0, y, z0, down=True),
                _side(-x, 0.0, y, z0, z1, left=True), _side(x, 0.0, y, z0, z1)], color)
    _faces(mb, [_front(-x, x, z0, z0 + cfg["lip"], y + 0.003)], cfg["alu"])


def _guides(mb, cfg: dict) -> None:
    """The two side channels of the frame, in which the shutter runs."""
    w, f, y, z1 = cfg["width"] / 2, cfg["frame"], cfg["guide_depth"], cfg["box_low"]
    quads = []
    for side in (-1, 1):
        x0, x1 = sorted((side * w, side * (w + f)))
        quads += [_front(x0, x1, 0.0, z1, y), _side(side * w, 0.0, y, 0.0, z1, left=side > 0),
                  _side(side * (w + f), 0.0, y, 0.0, z1, left=side < 0)]
    _faces(mb, quads, cfg["alu"])


def _sashes(mb, cfg: dict) -> None:
    """Dark glass behind two sliding sashes, the right one running in front of the left."""
    w, h, z1 = cfg["width"] / 2, cfg["height"], cfg["box_low"]
    rail, stile = cfg["rail"], cfg["stile"]
    back, front = cfg["sash_depth"]
    _faces(mb, [_front(-w, w, 0.0, h, cfg["glass_depth"])], "glass_dark")   # as before: lit at night
    quads = [_front(-w, 0.0, 0.0, rail, back), _flat(-w, 0.0, 0.0, back, rail),
             _front(0.0, w, 0.0, rail, front), _flat(0.0, w, 0.0, front, rail),
             _front(-stile, 0.0, rail, z1, back), _front(0.0, stile, rail, z1, front),
             _side(0.0, back, front, 0.0, z1, left=True)]
    _faces(mb, quads, cfg["alu"])


def _slats(x: float, z0: float, z1: float, count: int, cfg: dict) -> list:
    """Ribs of a rolled-down shutter: each leans out at its foot, with a dark line under it."""
    y0, y1 = cfg["slat_depth"]
    step = (z1 - z0) / count
    out = []
    for k in range(count):
        foot, top = z0 + step * (k + cfg["gap"]), z0 + step * (k + 1)
        out.append([(x, y1, foot), (-x, y1, foot), (-x, y0, top), (x, y0, top)])
    return out


def _lowered(mb, color: str, cfg: dict) -> None:
    """The slats half way down, with their heavier bottom bar."""
    x, z0, z1 = cfg["width"] / 2, cfg["half_low"], cfg["box_low"]
    _faces(mb, _slats(x, z0, z1, cfg["half_slats"], cfg), color)
    y = cfg["slat_depth"][1]
    _faces(mb, [_front(-x, x, z0 - cfg["bar"], z0, y), _flat(-x, x, cfg["sash_depth"][1], y, z0 - cfg["bar"], down=True)],
           cfg["alu"])


def _closed(mb, color: str, cfg: dict) -> None:
    """The slats right down on their bar; a dark board shows between them, a plain back to the room."""
    x, z0, z1 = cfg["width"] / 2, cfg["bar"], cfg["box_low"]
    y0, y1 = cfg["slat_depth"]
    _faces(mb, _slats(x, z0, z1, cfg["shut_slats"], cfg), color)
    _faces(mb, [_front(-x, x, z0, z1, y0 - 0.006)], "iron")
    _faces(mb, [_front(-x, x, 0.0, cfg["height"], cfg["glass_depth"], back=True)], color)
    _faces(mb, [_front(-x, x, 0.0, z0, y1), _flat(-x, x, 0.0, y1, z0)], cfg["alu"])
