"""A small lemon tree in a thrown terracotta pot, in the box of the plain `pot_plant` it replaces."""
from __future__ import annotations

import math

import numpy as np

from ..rng import stream
from .builder import MeshBuilder
from .furniture import _lathe
from .plants import smooth_add, smooth_normals, tube
from .props import catalog

_UP = np.array([0., 0., 1.])
_GOLDEN = math.pi * (3 - math.sqrt(5))


def _radial(angle):
    return np.array([math.cos(angle), math.sin(angle), 0.])


def _old_box(seed):
    """(half width, height) of the old piece, which doors, windows and benches were placed around."""
    mb = catalog(stream(seed, "props"), seed)["pot_plant"][0]
    pos = np.concatenate([p for _m, p, _t, _f in mb.arrays()])
    return float(pos[:, 0].max()), float(pos[:, 2].max())


def _pot(mb, cfg, half, height):
    for key, mat in (("body", "terracotta"), ("ground", "soil")):
        _lathe(mb, [(r * half, z * height) for r, z in cfg[key]], mat, cfg["sides"])
    return cfg["ground"][0][1] * height


def _leaf(base, along, length, width, fold):
    """A pointed blade folded along its midrib: base, left, middle, right, tip."""
    side = np.cross(along, _UP)
    side /= np.linalg.norm(side)
    face = np.cross(side, along)
    mid = base + 0.45 * length * along
    wing = width * side + fold * width * face
    return np.array([base, mid + wing, mid, mid - wing, base + length * along - 0.12 * length * _UP])


def _foliage(cfg, centre, radii, rng):
    """{material: [(points, faces)]}: leaves in layers over a rounded crown, the young ones outside."""
    faces = np.array([[0, 2, 1], [1, 2, 4], [0, 3, 2], [2, 3, 4]])
    out = {name: [] for name in cfg["greens"]}
    n = cfg["leaves"]
    for i in range(n):
        h = 1 - 2 * (i + 0.5) / n
        a = i * _GOLDEN + rng.uniform(-0.3, 0.3)
        out_dir = math.sqrt(1 - h * h) * _radial(a) + h * _UP
        outer = i % 3 == 0
        base = centre + radii * out_dir * (rng.uniform(0.72, 0.9) if outer else rng.uniform(0.3, 0.68))
        along = out_dir * [1., 1., 0.35] + 0.7 * _radial(a + rng.uniform(-1.6, 1.6))
        along /= np.linalg.norm(along)
        length = rng.uniform(*cfg["leaf_length"])
        pts = _leaf(base, along, length, cfg["leaf_width"] * length, rng.uniform(0.15, 0.6))
        out[cfg["greens"][int(outer)]].append((pts, faces))
    return out


def _lemon(top, length, radius, sides=5):
    """A lemon hanging from `top`: two points and one belly ring."""
    ring = [top - 0.5 * length * _UP + radius * _radial(math.tau * k / sides) for k in range(sides)]
    pts = np.array([top, top - length * _UP, *ring])
    faces = []
    for k in range(sides):
        a, b = 2 + k, 2 + (k + 1) % sides
        faces += [[0, a, b], [1, b, a]]
    return pts, np.array(faces)


def _fit(groups, half, height, low):
    """Stretch the crown, each side on its own, so it ends exactly on the old box."""
    every = np.concatenate([p for parts in groups.values() for p, _f in parts])
    lo, hi = every.min(axis=0), every.max(axis=0)
    for parts in groups.values():
        for p, _f in parts:
            for k in (0, 1):
                p[:, k] *= np.where(p[:, k] > 0, half / hi[k], -half / lo[k])
            p[:, 2] = low + (p[:, 2] - low) * (height - low) / (hi[2] - low)


def pot_lemon(cfg: dict, half: float, height: float, rng) -> MeshBuilder:
    mb = MeshBuilder()
    soil = _pot(mb, cfg, half, height)
    centre = cfg["crown_at"] * height * _UP
    radii = np.array([half, half, height - centre[2]])
    tube(mb, soil * _UP, centre, cfg["stem"], cfg["stem"] * 0.65, 5, "trunk")
    for j in range(cfg["branches"]):
        tip = centre + 0.6 * radii * (_radial(j * _GOLDEN) + rng.uniform(-0.3, 0.8) * _UP)
        tube(mb, centre - 0.07 * _UP, tip, cfg["stem"] * 0.5, cfg["stem"] * 0.2, 3, "trunk")
    groups = _foliage(cfg, centre, radii, rng)
    groups["spice_yellow"] = []
    for j in range(cfg["lemons"]):
        a = math.pi / 2 + j * math.tau / cfg["lemons"] + rng.uniform(-0.3, 0.3)
        top = centre + radii * (0.83 * _radial(a)) + rng.uniform(-0.09, 0.08) * _UP
        groups["spice_yellow"].append(_lemon(top, cfg["lemon_length"], cfg["lemon_radius"]))
    _fit(groups, half, height, soil)
    for mat, parts in groups.items():
        for pts, faces in parts:
            if mat == "spice_yellow":
                smooth_add(mb, mat, pts, faces)
            else:
                mb.add(mat, pts, smooth_normals(pts, faces), pts[:, :2], faces)
    return mb


def pieces(seed: int, cfg: dict) -> dict[str, MeshBuilder]:
    half, height = _old_box(seed)
    return {"pot_plant": pot_lemon(cfg, half, height, stream(seed, "piece", "pot_plant"))}
