"""The cast-iron avenue lamp: a moulded post, a scroll bracket and a six-sided glass lantern.

It keeps the box of the plain lamp it replaces; all sizes are in `[dressing.models.street_lamp]`.
"""
from __future__ import annotations

import math

import numpy as np

from citygen.mesh.boats import prisms
from citygen.mesh.builder import MeshBuilder, add_triangles


def _ring(sides: int, start: float, stretch: float = 1.0) -> np.ndarray:
    """Unit corners counter-clockwise from angle `start`; `stretch` widens y."""
    a = start + np.arange(sides) * math.tau / sides
    return np.stack([np.cos(a), np.sin(a) * stretch, np.zeros(sides)], 1)


def _turned(mb, profile, unit, y: float) -> list[np.ndarray]:
    """Flat facets between the rings of a turned profile standing at (0, y); returns the rings."""
    rings = [r * unit + [0.0, y, z] for r, z, _ in profile]
    for low, high, (_, _, mat) in zip(rings, rings[1:], profile[1:]):
        low1, high1 = np.roll(low, -1, axis=0), np.roll(high, -1, axis=0)
        add_triangles(mb, np.concatenate([np.stack([low, low1, high1], 1),
                                          np.stack([low, high1, high], 1)]), mat)
    return rings


def _curve(mb, points, radius: float, sides: int) -> None:
    """A round iron bar through [y, z] points in the lamp's middle plane."""
    p = np.array([[0.0, y, z] for y, z in points])
    prisms(mb, "iron", p[:-1], p[1:], radius, sides=sides)


def _lantern(mb, cfg) -> None:
    sides = cfg["lantern_sides"]
    # A flat pane faces the street; y is stretched so the roof is as deep as it is wide.
    unit = _ring(sides, 0.0, 1.0 / math.sin(math.tau / sides))
    rings = _turned(mb, cfg["lantern"], unit, cfg["reach"])
    for low, high, row in zip(rings, rings[1:], cfg["lantern"][1:]):
        if row[2] == "lantern_glow":
            out = np.array([1.0, 1.0, 0.0]) * unit * cfg["rib"] * 0.5
            prisms(mb, "iron", low + out, high + out, cfg["rib"], sides=3)


def street_lamp(cfg) -> MeshBuilder:
    mb = MeshBuilder()
    sides = cfg["sides"]
    _turned(mb, cfg["post"], _ring(sides, math.pi / sides), 0.0)
    _curve(mb, cfg["arm"], cfg["arm_radius"], 4)
    _curve(mb, cfg["scroll"], cfg["scroll_radius"], 3)
    _lantern(mb, cfg)
    return mb


def pieces(seed: int, cfg: dict) -> dict[str, MeshBuilder]:
    return {"street_lamp": street_lamp(cfg)}
