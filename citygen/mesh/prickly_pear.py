"""Doorstep prickly pear. Pad joints, thorns and fruit take their anchors from the skin itself."""
from __future__ import annotations

import math

import numpy as np

from .builder import MeshBuilder, add_triangles
from .furniture import _lathe
from .plants import clump, smooth_add, smooth_normals

_UP = np.array([0., 0., 1.])


def _strip(n):
    """Join a lower ring to an upper ring, both counterclockwise viewed from above."""
    i = np.arange(n)
    j = (i + 1) % n
    return np.vstack([np.stack([i, j, n + j], 1), np.stack([i, n + j, n + i], 1)])


def _pot(mb, cfg, rng):
    n = cfg["sides"]
    for (r, z, _), (radius, height, finish) in zip(cfg["courses"], cfg["courses"][1:]):
        if finish != "entry_tile":
            _lathe(mb, [(r, z), (radius, height)], finish, n)
            continue
        # Wrap exactly a whole number of the gate's rosettes. Duplicate the seam for its two UVs.
        t = np.linspace(0., 1., n + 1)
        radial = np.stack([np.cos(math.tau * t), np.sin(math.tau * t), np.zeros_like(t)], 1)
        pos = np.vstack([r * radial + z * _UP, radius * radial + height * _UP])
        uv = np.column_stack([np.tile(t * cfg["rosettes"], 2), np.repeat([0., 1.], n + 1)])
        faces = np.arange(n)[:, None, None] + np.array([[0, 1, n + 2], [0, n + 2, n + 1]])
        mb.add(finish, pos, np.tile(radial, (2, 1)), uv * cfg["tile_size"], faces)
    _lathe(mb, [(radius, height), (0., height)], "soil", n)
    for i in range(cfg["pebbles"]):
        a = math.tau * i / cfg["pebbles"]
        x, y = rng.uniform(0.56, 0.83) * radius * np.array([math.cos(a), math.sin(a)])
        size = rng.uniform(0.08, 0.15) * radius
        clump(mb, rng, [x, y, height], size, size * 0.54, 0.15, "stone_frame", detail=0)
    return height


def _thorns(mb, pos, normal, up, cfg):
    """Stagger the areoles on both cheeks. Each triangular tuft bites slightly into the pad."""
    radius, short, long = cfg["spine"]
    each = len(pos) // 12
    i = np.array([12 * k + side + offset for k in range(each) for side in (3, 9)
                  for offset in ((-1, 1) if k % 2 else (0,))])
    n = normal[i]
    u = np.cross(n, up)
    u /= np.linalg.norm(u, axis=1)[:, None]
    v = np.cross(n, u)
    tip = pos[i] + np.where((i % 3 == 0)[:, None], long, short) * (n + 0.48 * up)
    p = pos[i] - n * radius * 0.4
    points = np.stack([p + v * radius, p - (u + v * 0.6) * radius, p + (u - v * 0.6) * radius, tip], 1)
    add_triangles(mb, points[:, [[0, 1, 3], [1, 2, 3], [2, 0, 3]]], "pear_spine")


def _pad(mb, cfg, rng, root, tip, size, turn, tint):
    """Build a flattened paddle from elliptical sections, a deep green base fading to a waxy tip."""
    axis = tip - root
    up = axis / np.linalg.norm(axis)
    a = math.radians(turn)
    front = np.cross(up, [math.cos(a), math.sin(a), 0.])
    front /= np.linalg.norm(front)
    across = np.cross(front, up)
    t = np.arange(12) * math.tau / 12
    oval = np.cos(t)[:, None] * across + cfg["thickness"] * np.sin(t)[:, None] * front
    sections = [root + axis * h + size * scale * oval * rng.uniform(0.96, 1.04, (12, 1))
                for h, scale in cfg["contour"]]
    p = np.vstack([*sections, root, tip])
    i = np.arange(12)
    j = (i + 1) % 12
    bottom = np.stack([j, i, np.full_like(i, len(p) - 2)], 1)
    top = np.stack([i + len(p) - 14, j + len(p) - 14, np.full_like(i, len(p) - 1)], 1)
    faces = np.vstack([bottom, *[_strip(12) + k * 12 for k in range(len(sections) - 1)], top])
    normals = smooth_normals(p, faces)
    h = (p - root) @ up / np.linalg.norm(axis)
    shade = (0.55 + 0.45 * h) * rng.uniform(0.89, 1.03, len(p))
    mb.add("pear_pad", p, normals, np.column_stack([(p - root) @ across, h]), faces,
           col=shade[:, None] * tint)
    _thorns(mb, p[:-2], normals[:-2], up, cfg)
    return np.array([np.tile(root, (12, 1)), *sections, np.tile(tip, (12, 1))]), up, across


def _fruit(mb, cfg, origin, axis, u, v, mat):
    """A swelling pear and the little dark, toothed remains of its calyx."""
    r, length = cfg["fruit"]
    t = math.tau * np.arange(8) / 8
    radial = np.cos(t)[:, None] * u + np.sin(t)[:, None] * v
    profile = [(0.0, 0.29), (0.43, 0.93), (0.77, 1.0), (1., 0.64)]
    rings = [origin + length * z * axis + r * scale * radial for z, scale in profile]
    p = np.vstack(rings)
    faces = np.vstack([_strip(8) + k * 8 for k in range(3)])
    shade = np.repeat([0.37, 0.74, 1., 0.89], 8)
    mb.add(mat, p, smooth_normals(p, faces), p[:, :2], faces, col=np.repeat(shade[:, None], 3, 1))
    teeth = (np.arange(8) % 2)[:, None] * r * 0.4
    cap = origin + axis * length
    rim = cap + axis * teeth + radial * r * 0.44
    i = np.arange(8)
    smooth_add(mb, "entry_bronze", np.vstack([rings[-1], rim, cap - axis * r * 0.2]),
               np.vstack([_strip(8), np.stack([i + 8, (i + 1) % 8 + 8, i * 0 + 16], 1)]))


def _bloom(mb, cfg, origin, axis, u, v):
    """A flared yellow corolla surrounding a shorter orange cup."""
    t = math.tau * np.arange(16) / 16
    radial = np.cos(t)[:, None] * u + np.sin(t)[:, None] * v
    i = np.arange(16)
    for size, reach, mat in ((1., 1., "pear_petal"), (0.57, 0.92, "pear_gold")):
        lobes = np.where(i % 2, 0.66, 1.)[:, None]
        edge = origin + cfg["flower"] * (size * radial * lobes + axis * (reach + lobes * 0.26))
        faces = np.stack([i, (i + 1) % 16, i * 0 + 16], 1)
        smooth_add(mb, mat, np.vstack([edge, origin]), faces)


def prickly_pear(cfg: dict, rng) -> MeshBuilder:
    mb = MeshBuilder()
    soil = _pot(mb, cfg, rng)
    pads = []
    a = math.radians(cfg["turn"])
    direction = np.array([math.cos(a), math.sin(a), 0.])
    for parent, ring, bearing, end, size, turn in cfg["pads"]:
        x, y, z = end
        tip = x * direction + y * np.cross(_UP, direction) + (soil + z) * _UP
        start = soil * _UP if parent < 0 else pads[parent][0][ring, bearing]
        root = start - cfg["joint"] * (tip - start) / np.linalg.norm(tip - start)
        tint = cfg["tints"][int(rng.integers(len(cfg["tints"])))]
        pads.append(_pad(mb, cfg, rng, root, tip, size, turn + cfg["turn"], tint))

    for k, tilt, mat in cfg["tips"]:
        skin, up, across = pads[k]
        t = math.radians(tilt)
        axis = up * math.cos(t) + across * math.sin(t)
        u = across * math.cos(t) - up * math.sin(t)
        v = np.cross(axis, u)
        shoulder = skin[-2, 0 if tilt >= 0 else 6]
        anchor = skin[-1, 0] + abs(math.sin(t)) * (shoulder - skin[-1, 0])
        origin = anchor - cfg["joint"] * 0.5 * axis
        if mat == "bloom":
            _bloom(mb, cfg, origin, axis, u, v)
        else:
            _fruit(mb, cfg, origin, axis, u, v, mat)
    return mb
