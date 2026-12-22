"""Tall double French doors onto a colonial balcony, open louvred shutters beside them. The street lies along +y."""
from __future__ import annotations

from .builder import MeshBuilder
from .props import IRON, _faces, _flat, _front, _side


def pieces(seed: int, cfg: dict) -> dict:
    """One door-window per paint colour; nothing is drawn at random."""
    return {"window_door_" + paint: french_door("door_" + paint, cfg) for paint in cfg["paints"]}


def french_door(paint: str, cfg: dict) -> MeshBuilder:
    """The origin is at the window sill on the wall face; the floor is the balcony's, `sill` m lower."""
    mb = MeshBuilder()
    z0 = -float(IRON["sill"])
    _leaves(mb, cfg, z0, paint)
    _surround(mb, cfg, z0)
    for side in (-1, 1):
        _shutter(mb, cfg, z0, side, paint)
    return mb


def _raised(x0, x1, z0, z1, y0, y1, bevel) -> list:
    """A moulded panel: four slopes from depth y0 up to a flat field at y1."""
    outer = _front(x0, x1, z0, z1, y0)
    inner = _front(x0 + bevel, x1 - bevel, z0 + bevel, z1 - bevel, y1)
    return [inner] + [[outer[k], outer[(k + 1) % 4], inner[(k + 1) % 4], inner[k]] for k in range(4)]


def _leaves(mb, cfg, z0, paint):
    """The glass sheet and two leaves: glazing bars above, one moulded panel below, brass handles."""
    x, head, g = cfg["width"] / 2, cfg["head"], cfg["glass"]
    s, y, panel = cfg["stile"], g + 0.015, z0 + cfg["panel"]
    _faces(mb, [_front(-x, x, z0, head, g)], "glass_dark")
    wood = [_front(-x, x, z0, panel, y), _front(-x, -x + s, panel, head - s, y), _front(x - s, x, panel, head - s, y),
            _front(-s / 2, s / 2, panel, head - s, y), _front(-x, x, head - s, head, y)]
    rows = cfg["panes"]
    for k in range(1, rows):
        z = panel + (head - s - panel) * k / rows
        wood.append(_front(-x + s, x - s, z - 0.009, z + 0.009, y + 0.003))
    for side in (-1, 1):
        lo, hi = sorted((side * s / 2, side * (x - s)))
        mid = (lo + hi) / 2
        wood.append(_front(mid - 0.008, mid + 0.008, panel, head - s, y + 0.001))
        wood += _raised(lo + 0.02, hi - 0.02, z0 + 0.11, panel - 0.09, y + 0.001, y + 0.02, 0.035)
    _faces(mb, wood, paint)
    h = z0 + cfg["handle"]
    _faces(mb, [_front(c - 0.009, c + 0.009, h - 0.05, h + 0.05, y + 0.012) for c in (-0.022, 0.022)], "entry_brass")


def _surround(mb, cfg, z0):
    """Stone jambs and lintel, a two-step cornice and the threshold."""
    x, head, out = cfg["width"] / 2, cfg["head"], cfg["width"] / 2 + cfg["jamb"]
    p = cfg["proud"]
    (w0, a, b, d0), (w1, c, d1) = cfg["fillet"], cfg["crown"]
    stone = [_front(-out, -x, z0, a, p), _front(x, out, z0, a, p), _front(-x, x, head, a, p),
             _side(-x, 0.0, p, z0, head), _side(x, 0.0, p, z0, head, left=True), _flat(-x, x, 0.0, p, head, down=True),
             _side(out, 0.0, p, z0, a), _side(-out, 0.0, p, z0, a, left=True)]
    for w, lo, hi, depth in ((w0, a, b, d0), (w1, b, c, d1)):
        stone += [_front(-w, w, lo, hi, depth), _flat(-w, w, 0.0, depth, lo, down=True),
                  _side(w, 0.0, depth, lo, hi), _side(-w, 0.0, depth, lo, hi, left=True)]
    stone.append(_flat(-w1, w1, 0.0, d1, c))
    lip, reach, drop = cfg["lip"], cfg["reach"], cfg["drop"]
    gap, w = z0 - 0.005, out + lip
    stone += [_flat(-w, w, 0.0, reach, gap), _front(-w, w, gap - drop, gap, reach),
              _flat(-w, w, 0.0, reach, gap - drop, down=True),
              _side(w, 0.0, reach, gap - drop, gap), _side(-w, 0.0, reach, gap - drop, gap, left=True)]
    _faces(mb, stone, "stone_frame")


def _shutter(mb, cfg, z0, side, paint):
    """One open louvred leaf folded back on the wall: stiles, three rails and tilted slats."""
    a, b = cfg["leaf"]
    lo, hi = sorted((side * a, side * b))
    y0, y1 = cfg["shutter_depth"]
    s, r, top = cfg["stile"], cfg["rail"], cfg["head"]
    middle = z0 + cfg["panel"]
    quads = [_front(lo, lo + s, z0, top, y1), _front(hi - s, hi, z0, top, y1),
             _side(hi, y0, y1, z0, top), _side(lo, y0, y1, z0, top, left=True), _flat(lo, hi, y0, y1, top)]
    rails = [(z0, z0 + r), (middle - r / 2, middle + r / 2), (top - r, top)]
    quads += [_front(lo + s, hi - s, u, v, y1) for u, v in rails]
    for (_, low), (high, _) in zip(rails, rails[1:]):
        step = (high - low) / cfg["slats"]
        for k in range(cfg["slats"]):
            z = high - step * k
            quads.append([(hi - s, y1 - 0.004, z - step * 0.8), (lo + s, y1 - 0.004, z - step * 0.8),
                          (lo + s, y0 + 0.005, z), (hi - s, y0 + 0.005, z)])
    _faces(mb, quads, paint)
