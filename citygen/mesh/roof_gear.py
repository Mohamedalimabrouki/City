"""The things on the roofs of Tunis: a satellite dish on a tripod, ribbed water tanks and a welded stand.

Each piece keeps the box of the plain one it replaces; all sizes are in `[dressing.models.roof_gear]`.
"""
from __future__ import annotations

import math

import numpy as np

from citygen.mesh.builder import MeshBuilder, add_triangles


def _quads(out: dict, mat: str, q) -> None:
    """Keep quads (Q, 4, 3), counter-clockwise seen from their front, as triangles of `mat`."""
    q = np.asarray(q, dtype=np.float64).reshape(-1, 4, 3)
    out.setdefault(mat, []).extend([*q[:, [0, 1, 2]], *q[:, [0, 2, 3]]])


def _tube(out: dict, mat: str, a, b, radius: float, sides: int = 4) -> None:
    """A bar from a to b with `sides` flat faces and no end caps."""
    a, b = np.asarray(a, dtype=np.float64), np.asarray(b, dtype=np.float64)
    d = (b - a) / np.linalg.norm(b - a)
    e1 = np.cross(d, [1.0, 0.0, 0.0] if abs(d[2]) > 0.9 else [0.0, 0.0, 1.0])
    e1 /= np.linalg.norm(e1)
    e2 = np.cross(d, e1)
    t = math.pi / sides + np.arange(sides + 1) * math.tau / sides
    ring = radius * (np.cos(t)[:, None] * e1 + np.sin(t)[:, None] * e2)
    _quads(out, mat, [[a + p, a + n, b + n, b + p] for p, n in zip(ring[:-1], ring[1:])])


def _turned(out: dict, mat: str, profile, sides: int) -> None:
    """A body of revolution through [radius, height] rows; a last radius of 0 closes the top."""
    t = np.arange(sides + 1) * math.tau / sides
    unit = np.stack([np.cos(t), np.sin(t), np.zeros(sides + 1)], 1)
    for (r0, z0), (r1, z1) in zip(profile, profile[1:]):
        low, high = unit * r0 + [0, 0, z0], unit * r1 + [0, 0, z1]
        for k in range(sides):
            if r1 > 0:
                _quads(out, mat, [[low[k], low[k + 1], high[k + 1], high[k]]])
            else:
                out.setdefault(mat, []).append(np.array([low[k], low[k + 1], high[k]]))


def _finish(out: dict, box) -> MeshBuilder:
    """Stretch the whole piece by the few millimeters needed to fill `box` exactly, then build it."""
    every = np.concatenate([np.asarray(t) for t in out.values()]).reshape(-1, 3)
    lo, hi = every.min(0), every.max(0)
    to_lo, to_hi = np.asarray(box, dtype=np.float64)
    mb = MeshBuilder()
    mb.fine = True   # thin bars and the two faces of the bowl: never quantize them
    for mat, tris in out.items():
        add_triangles(mb, to_lo + (np.asarray(tris) - lo) * (to_hi - to_lo) / (hi - lo), mat)
    mb.fine = False
    return mb


def _bowl(out: dict, cfg: dict, centre, u, v, axis) -> np.ndarray:
    """The curved bowl, front and back, closed by its rim; returns the rim points."""
    n, full = cfg["segments"], cfg["rings"][-1]
    t = np.arange(n + 1) * math.tau / n
    around = np.cos(t)[:, None] * u + np.sin(t)[:, None] * v
    rings = [centre + r * around + cfg["depth"] * (r / full) ** 2 * axis for r in cfg["rings"]]
    back = axis * cfg["thick"]
    for k in range(n):
        a, b = rings[0][k], rings[0][k + 1]
        out.setdefault("dish_white", []).extend([np.array([centre, a, b]), np.array([centre, b, a]) - back])
        for low, high in zip(rings, rings[1:]):
            face = np.array([low[k], high[k], high[k + 1], low[k + 1]])
            _quads(out, "dish_white", [face, face[::-1] - back])
        rim = rings[-1]
        _quads(out, "concrete_dark", [[rim[k] - back, rim[k + 1] - back, rim[k + 1], rim[k]]])
    return rings[-1]


def dish(cfg: dict) -> MeshBuilder:
    """A parabolic dish on a tripod, its receiver held in front on three arms."""
    out: dict = {}
    tilt = math.radians(cfg["tilt"])
    axis = np.array([0.0, math.cos(tilt), math.sin(tilt)])
    u, v = np.array([1.0, 0.0, 0.0]), np.array([0.0, math.sin(tilt), -math.cos(tilt)])
    centre = np.array(cfg["centre"])
    rim = _bowl(out, cfg, centre, u, v, axis)
    head = centre + axis * cfg["focus"]
    n = cfg["segments"]
    for k in (n // 4, 0, n // 2):   # the arm from the bottom of the rim and two side stays
        _tube(out, "iron", rim[k], head, 0.014 if k == n // 4 else 0.007, 3)
    _tube(out, "concrete", head - axis * 0.04, head + axis * 0.04, 0.04, 6)
    end = head + axis * 0.04
    t = np.arange(7) * math.tau / 6
    cap = end + 0.04 * (np.cos(t)[:, None] * u + np.sin(t)[:, None] * v)
    out["iron"].extend(np.array([end, cap[k], cap[k + 1]]) for k in range(6))
    mast = np.array([0.0, centre[1] - 0.09, 0.0])
    neck = mast + [0, 0, centre[2] - 0.08]
    _tube(out, "iron", mast, neck, 0.025)
    _tube(out, "iron", neck, centre - axis * cfg["thick"], 0.035)
    for a in (90, 210, 330):
        foot = mast + 0.24 * np.array([math.cos(math.radians(a)), math.sin(math.radians(a)), 0.0])
        _tube(out, "iron", foot, mast + [0, 0, 0.5], 0.014, 3)
    return _finish(out, cfg["box"])


def tank(mat: str, cfg: dict) -> MeshBuilder:
    """A ribbed plastic tank with a domed lid, on four feet, with its outlet pipe."""
    out: dict = {}
    profile = cfg["profile"]
    _turned(out, mat, profile, cfg["sides"])
    f = cfg["foot"]
    for x in (-0.36, 0.36):
        for y in (-0.36, 0.36):
            _tube(out, "concrete_dark", [x, y, 0.0], [x, y, profile[0][1]], f)
    _tube(out, "metal", [0.0, 0.53, 0.17], [0.0, 0.567, 0.17], 0.026)
    _tube(out, "metal", [0.0, 0.567, 0.19], [0.0, 0.567, 0.0], 0.022)
    return _finish(out, cfg["box"])


def _frame(out: dict, cfg: dict) -> None:
    """Angle-iron legs, crossed flat braces on the four sides, the top frame and its slats."""
    w, deck = cfg["angle"], cfg["deck"]
    e = cfg["box"][1][0] - w / 2
    r = w / math.sqrt(2)
    corners = [(-e, -e), (e, -e), (e, e), (-e, e)]
    for (x0, y0), (x1, y1) in zip(corners, corners[1:] + corners[:1]):
        _tube(out, "iron", [x0, y0, 0.0], [x0, y0, deck - w], r)
        _tube(out, "iron", [x0, y0, deck - w / 2], [x1, y1, deck - w / 2], r)
        a, b = np.array([x0, y0, 0.0]), np.array([x1, y1, 0.0])
        for z0, z1 in ((0.12, deck - w), (deck - w, 0.12)):
            low, high = a + [0, 0, z0], b + [0, 0, z1]
            up = np.array([0.0, 0.0, cfg["brace"] / 2])
            face = np.array([low - up, high - up, high + up, low + up])
            _quads(out, "iron", [face, face[::-1]])
    for y in (-0.42, 0.0, 0.42):
        _tube(out, "iron", [-e, y, deck - w / 2], [e, y, deck - w / 2], r * 0.8)


def tank_stand(cfg: dict) -> MeshBuilder:
    """A building's big white tank on a welded angle-iron stand."""
    out: dict = {}
    _frame(out, cfg)
    sides, profile = cfg["sides"], cfg["profile"]
    _turned(out, "tank_white", profile, sides)
    t = np.arange(sides) * math.tau / sides
    base = np.stack([np.cos(t), np.sin(t), np.zeros(sides)], 1) * profile[0][0] + [0, 0, cfg["deck"]]
    out["tank_white"].extend(np.array([base[0], base[k + 1], base[k]]) for k in range(1, sides - 1))
    _tube(out, "metal", [0.0, 0.73, 1.34], [0.0, 0.85, 1.34], 0.03)
    _tube(out, "metal", [0.0, 0.85, 1.36], [0.0, 0.85, 0.0], 0.025)
    return _finish(out, cfg["box"])


def pieces(seed: int, cfg: dict) -> dict[str, MeshBuilder]:
    return {"dish": dish(cfg["dish"]), "tank_white": tank("tank_white", cfg["tank"]),
            "tank_black": tank("tank_black", cfg["tank"]), "tank_stand": tank_stand(cfg["stand"])}
