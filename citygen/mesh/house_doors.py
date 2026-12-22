"""Everyday house doors of the medina and the colonial street: nailed planks in an arched stone
frame, and the narrow panelled door with a small fanlight."""
from __future__ import annotations

import math

from citygen.mesh.builder import MeshBuilder
from citygen.mesh.props import DOOR_COLORS, _faces, _flat, _front, _side


def _arch(r: float, top: float, segments: int) -> list:
    """(x, z) points of a round-headed outline, from the right foot over the crown to the left foot."""
    arc = [(r * math.cos(math.pi * k / segments), top - r + r * math.sin(math.pi * k / segments))
           for k in range(segments + 1)]
    return [(r, 0.0)] + arc + [(-r, 0.0)]


def _ring(x, z, r0, r1, y, n: int = 8) -> list:
    """A flat ring (a knocker) facing the street."""
    def at(r, k):
        a = 2 * math.pi * k / n
        return (x + r * math.cos(a), y, z + r * math.sin(a))
    return [[at(r0, k), at(r0, k + 1), at(r1, k + 1), at(r1, k)][::-1] for k in range(n)]


def _nail(x, z, r, y) -> list:
    """A diamond-shaped nail head."""
    return [(x, y, z - r), (x - r, y, z), (x, y, z + r), (x + r, y, z)]


def _frame(mb, cfg: dict) -> None:
    """The arched stone frame: face, reveal and outer edge, with two impost blocks."""
    w, h, rim, n = cfg["width"], cfg["height"], cfg["rim"], cfg["segments"]
    back, leaf, face = cfg["depth"]
    inner = _arch(w / 2, h, n)
    outer = _arch(w / 2 + rim, h + cfg["rim_top"], n)
    quads = []
    for (a, b), (c, d) in zip(zip(inner, inner[1:]), zip(outer, outer[1:])):
        quads.append([(a[0], face, a[1]), (c[0], face, c[1]), (d[0], face, d[1]), (b[0], face, b[1])])
        quads.append([(a[0], back, a[1]), (a[0], face, a[1]), (b[0], face, b[1]), (b[0], back, b[1])])
        quads.append([(c[0], face, c[1]), (c[0], 0.0, c[1]), (d[0], 0.0, d[1]), (d[0], face, d[1])])
    spring = h - w / 2
    for s in (-1, 1):   # the imposts give the head its horseshoe waist
        x0, x1 = sorted((s * (w / 2 - cfg["impost"]), s * (w / 2)))
        quads += [_front(x0, x1, spring - 0.09, spring, face), _flat(x0, x1, leaf, face, spring),
                  _flat(x0, x1, leaf, face, spring - 0.09, down=True),
                  _side(s * (w / 2 - cfg["impost"]), leaf, face, spring - 0.09, spring, left=s > 0)]
    _faces(mb, quads, "stone_frame")


def plank_door(color: str, cfg: dict) -> MeshBuilder:
    """A round-headed plank door: seams, a wicket, rows of nails and a ring knocker."""
    mb = MeshBuilder()
    _frame(mb, cfg)
    w, h, n = cfg["width"], cfg["height"], cfg["segments"]
    y = cfg["depth"][1]
    r, spring = w / 2, h - w / 2
    arc = [(r * math.cos(math.pi * k / n), spring + r * math.sin(math.pi * k / n)) for k in range(n // 2 + 1)]
    leaf = [_front(-r, r, 0.0, spring, y)]
    leaf += [[(a[0], y, a[1]), (-a[0], y, a[1]), (-b[0], y, b[1]), (b[0], y, b[1])] for a, b in zip(arc, arc[1:])]
    _faces(mb, leaf, color)
    dark = [_front(x - 0.006, x + 0.006, 0.0, spring + math.sqrt(r * r - x * x) - 0.03, y + 0.004)
            for x in (-0.42, -0.21, 0.0, 0.21, 0.42)]
    ww, wh = cfg["wicket"]   # the small door within the door
    dark += [_front(-ww / 2 - 0.012, -ww / 2 + 0.012, 0.1, wh, y + 0.008),
             _front(ww / 2 - 0.012, ww / 2 + 0.012, 0.1, wh, y + 0.008),
             _front(-ww / 2, ww / 2, wh - 0.024, wh, y + 0.008), _front(-ww / 2, ww / 2, 0.1, 0.124, y + 0.008)]
    for z in cfg["nail_rows"]:
        dark += [_nail(-0.525 + 0.15 * k, z, cfg["nail"], y + 0.014) for k in range(8)]
    for k in range(1, 8):   # nails following the head
        a = math.pi * k / 8
        dark.append(_nail((r - 0.12) * math.cos(a), spring + (r - 0.12) * math.sin(a), cfg["nail"], y + 0.014))
    _faces(mb, dark, "stud_black")
    _faces(mb, _ring(0.13, 1.14, 0.05, 0.078, y + 0.024) + [_nail(0.13, 1.21, 0.035, y + 0.028)], "entry_brass")
    _faces(mb, [_flat(-r, r, y, cfg["depth"][2], 0.05), _front(-r, r, 0.0, 0.05, cfg["depth"][2])], "stone_frame")
    return mb


def _panel(x0, x1, z0, z1, y0, y1, b: float) -> list:
    """A raised panel: its face and four bevels."""
    low = [(x1, y0, z0), (x0, y0, z0), (x0, y0, z1), (x1, y0, z1)]
    top = [(x1 - b, y1, z0 + b), (x0 + b, y1, z0 + b), (x0 + b, y1, z1 - b), (x1 - b, y1, z1 - b)]
    return [top] + [[low[k], low[(k + 1) % 4], top[(k + 1) % 4], top[k]] for k in range(4)]


def narrow_door(color: str, cfg: dict) -> MeshBuilder:
    """A narrow panelled door with a small fanlight in a flat-headed stone frame."""
    mb = MeshBuilder()
    w, h, fan, rim, deep = cfg["narrow_width"], cfg["narrow_height"], cfg["fanlight"], cfg["narrow_rim"], cfg["narrow_depth"]
    r, low, top = w / 2, h + 0.06, h + 0.06 + fan
    stone = [_front(-r - rim, -r, 0.0, top, deep), _front(r, r + rim, 0.0, top, deep),
             _front(-r - rim, r + rim, top, top + rim, deep), _front(-r, r, h, low, 0.06),
             _side(-r, 0.0, deep, 0.0, top), _side(r, 0.0, deep, 0.0, top, left=True),
             _side(-r - rim, 0.0, deep, 0.0, top + rim, left=True), _side(r + rim, 0.0, deep, 0.0, top + rim),
             _flat(-r, r, 0.0, deep, top, down=True), _flat(-r - rim, r + rim, 0.0, deep, top + rim),
             _flat(-r, r, 0.015, 0.06, low), _flat(-r, r, 0.04, 0.06, h, down=True),
             _flat(-r, r, 0.04, deep, 0.04), _front(-r, r, 0.0, 0.04, deep)]
    _faces(mb, stone, "stone_frame")
    paint = [_front(-r, r, 0.0, h, 0.04)]
    for z0, z1 in cfg["panels"]:
        for x0, x1 in ((-r + 0.08, -0.05), (0.05, r - 0.08)):
            paint += _panel(x0, x1, z0, z1, 0.04, 0.062, 0.035)
    _faces(mb, paint, color)
    _faces(mb, [_front(-r, r, low, top, 0.015)], "glass_dark")   # off the wall face: no flicker
    mid = (-0.01, 0.028, low)
    bars = [_front(-0.01, 0.01, low, top, 0.03)]
    for s in (-1, 1):   # a fan of glazing bars
        bars.append([(s * r, 0.028, top - 0.11), (s * r, 0.028, top - 0.085), mid, (s * 0.02, mid[1], low)][::s])
        bars.append([(s * 0.27, 0.029, top), (s * 0.24, 0.029, top), mid, (s * 0.015, 0.029, low)][::s])
    bars.append(_front(-0.006, 0.006, 0.04, h, 0.044))
    _faces(mb, bars, "iron")
    _faces(mb, _ring(0.1, 1.08, 0.03, 0.048, 0.07), "entry_brass")
    return mb


def pieces(seed: int, cfg: dict) -> dict:
    """{kit piece name: MeshBuilder} for every plain house door; no random draws."""
    out = {}
    for color in DOOR_COLORS:
        out[color] = plank_door(color, cfg)
        out["door_narrow_" + color[5:]] = narrow_door(color, cfg)
    return out
