"""Trained bougainvillea and the jasmine spilling over the window baskets."""
from __future__ import annotations

import math

import numpy as np
from shapely.geometry import box

from .boats import prisms
from .builder import MeshBuilder, add_triangles
from .furniture import _lathe
from .props import _box, _slab

FRONT = np.array([0., 1., 0.])
UP = np.array([0., 0., 1.])


def _sprig(angle, depth):
    return np.array([math.cos(angle), depth, math.sin(angle)])


def _blades(mb, leaves, mat):
    """A broad base and a long tip, folded down on either side of the midrib."""
    if not leaves:
        return
    start, axis, colour = (np.asarray(v) for v in zip(*leaves))
    lateral = np.cross(axis, FRONT)
    bend = np.linalg.norm(lateral, axis=1)[:, None] * FRONT
    # Wider, rounder shoulders near the base, narrowing toward the tip along a raised vein.
    base = start + axis * 0.25 - bend * 0.063
    shoulder = start + axis * 0.57 - bend * 0.092
    p = np.stack([start, base + lateral * 0.25, shoulder + lateral * 0.31, start + axis,
                  shoulder - lateral * 0.31, base - lateral * 0.25], 1)
    idx = np.arange(len(leaves))[:, None, None] * 6 + [[0, 1, 2], [0, 2, 3], [0, 3, 4], [0, 4, 5]]
    normal = np.cross(lateral, axis)
    normal /= np.linalg.norm(normal, axis=1)[:, None]
    folded = lateral / np.linalg.norm(lateral, axis=1)[:, None] * 0.47
    n = np.stack([normal, normal + folded, normal + folded * 0.65, normal,
                  normal - folded * 0.65, normal - folded], 1)
    n /= np.linalg.norm(n, axis=2)[:, :, None]
    tint = colour[:, None, :] * np.array([0.46, 0.83, 0.92, 1.07, 0.84, 0.77])[None, :, None]
    mb.add(mat, p, n, p[:, :, [0, 2]], idx, col=tint)


def _leaves(leaves, rng, points, lengths, intensity):
    """Distichous leaves turn towards the sun and open out along each twig."""
    phase = rng.uniform(0, math.tau)
    for i, base in enumerate(points):
        angle = phase + i * 2.4 + rng.uniform(-0.36, 0.36)
        axis = _sprig(angle, rng.uniform(-0.25, 0.66)) * rng.uniform(*lengths)
        colour = np.array([rng.uniform(0.65, 1.0), 1., rng.uniform(0.60, 1.)])
        leaves.append((base, axis, colour * rng.uniform(*intensity)))


def _paper_flowers(flowers, centres, rng, tip, cfg):
    """Three coloured papery bracts around a tiny cream flower, in loose clusters."""
    for i in range(cfg["flowers"]):
        a = i * 2.4 + rng.uniform(-0.4, 0.4)
        size = rng.uniform(*cfg["bract"])
        base = tip + _sprig(a, rng.uniform(0.05, 0.58)) * size * (0.9 if i else 0)
        axis = a + rng.uniform(-0.55, 0.55)
        tint = np.array([1., rng.uniform(0.60, 1.0), rng.uniform(0.67, 1.0)])
        mat = str(rng.choice(cfg["colours"]))
        for j in range(3):
            angle = axis + math.tau * j / 3
            petal = _sprig(angle, rng.uniform(0.35, 1.0)) * size
            flowers[mat].append((base, petal, tint))
        centres.append((tip, base, size))


def _canes(mb, cfg):
    paths = []
    for parent, index, r, knots in cfg["wood"]:
        p = np.array(knots)
        if parent >= 0:
            p = np.vstack([paths[parent][index], p])
        paths.append(p)
        # Rounded bends between the support points, leaving the actual knots on the cane.
        a, b = p[:-1], p[1:]
        tangent = np.gradient(p, axis=0)
        t = np.arange(3)[None, :, None] / 3
        curve = a[:, None] + (b - a)[:, None] * (3 - 2 * t) * t ** 2
        curve += t * (1 - t) * ((1 - t) * tangent[:-1, None] - t * tangent[1:, None])
        points = np.vstack([curve.reshape(-1, 3), p[-1]])
        line = np.linspace(r, cfg["twig"], len(points))
        # Sweep a continuous branch with shared rings, so there are no cracks at the bends.
        axis = np.gradient(points, axis=0)
        axis /= np.linalg.norm(axis, axis=1)[:, None]
        u = np.cross(axis, FRONT)
        u /= np.linalg.norm(u, axis=1)[:, None]
        v = np.cross(axis, u)
        phi = np.arange(7) * math.tau / 7
        radial = np.cos(phi)[:, None] * u[:, None] + np.sin(phi)[:, None] * v[:, None]
        skin = points[:, None] + line[:, None, None] * radial
        k = np.arange(len(points) * len(phi)).reshape(len(points), -1)
        j = np.roll(k, -1, 1)
        band = np.stack([k[:-1], j[:-1], j[1:], k[1:]], 2)
        mb.add("entry_wood", skin, radial, skin[:, :, [0, 2]], band[:, :, [[0, 1, 2], [0, 2, 3]]])
    return paths


def _pocket(mb, cfg, root):
    """Give the root a visible soil bed where the paving would otherwise meet the bark."""
    bed = MeshBuilder()
    for (r, z, _), (radius, height, mat) in zip(cfg["pocket"], cfg["pocket"][1:]):
        _lathe(bed, [(r, z), (radius, height)], mat, 16)
    for mat, (pos, norm, uv, tris, _, _) in bed._parts.items():
        mb.add(mat, np.concatenate(pos) + [*root[:2], 0], np.concatenate(norm), np.concatenate(uv),
               np.concatenate(tris))


def bougainvillea(cfg, rng):
    mb = MeshBuilder()
    canes = _canes(mb, cfg)
    _pocket(mb, cfg, canes[0][0])
    leaves, twigs, centres = [], [], []
    flowers = {mat: [] for mat in cfg["colours"]}
    for p, (count, start, chance) in zip(canes, cfg["sprays"]):
        for knot in p[start:]:
            phase = rng.uniform(0, math.tau)
            for j in range(count):
                a = phase + j * math.tau / count
                growth = _sprig(a, rng.uniform(0.12, 0.74)) * rng.uniform(*cfg["length"])
                tip = knot + growth
                elbow = knot + growth * 0.52 + UP * rng.uniform(-0.04, 0.06)
                twigs.extend([(knot, elbow), (elbow, tip)])
                points = np.vstack([np.linspace(knot, elbow, 4, endpoint=False)[1:], np.linspace(elbow, tip, 5)])
                _leaves(leaves, rng, points, cfg["leaf"], cfg["foliage"])
                if rng.random() < chance:
                    _paper_flowers(flowers, centres, rng, tip, cfg)
    root, end = zip(*twigs)
    prisms(mb, "leaf_dark", root, end, cfg["twig"])
    _blades(mb, leaves, "entry_leaf")
    for mat, petals in flowers.items():
        _blades(mb, petals, mat)
    if centres:
        source, base, size = (np.asarray(v) for v in zip(*centres))
        end = base + size[:, None] * FRONT * 0.53
        stems = np.any(source != base, axis=1)
        prisms(mb, "paper_carmine", source[stems], base[stems], cfg["twig"] * 0.56)
        # Three faces flare from each throat to the cream tip.
        rim = end[:, None] + size[:, None, None] * np.array(
            [[-0.11, 0., -0.06], [0., 0., 0.13], [0.11, 0., -0.06]])
        flower = np.concatenate([rim, base[:, None]], axis=1)
        add_triangles(mb, flower[:, [[1, 0, 3], [2, 1, 3], [0, 2, 3]]], "paper_carmine")
        add_triangles(mb, rim, "jasmine")
    # Wall ties enclose the trunk at two heights.
    wire, r = cfg["tie"]
    a = np.linspace(0., math.pi, 9)
    for x, y, z in canes[0][[3, 7]]:
        arch = np.column_stack([x + r * np.cos(a), y + r * np.sin(a), np.full_like(a, z)])
        path = np.vstack([arch[0] * [1, 0, 1], arch, arch[-1] * [1, 0, 1]])
        prisms(mb, "entry_bronze", path[:-1], path[1:], wire, 5)
    return mb


def _guard(mb, cfg):
    """A bowed grille with opposed C-scrolls and brass collars."""
    w, depth, low, high, rod = cfg["ironwork"]
    for half, d, a, b, mat in cfg["stone"]:
        _slab(mb, box(-half, a, half, b), 0., d, mat)
    bars = np.linspace(-w, w, cfg["bars"] + 1)
    r = w / cfg["bars"]
    for x in bars:
        profile = [[x, 0., low], [x, depth * 1.36, low], [x, depth * 1.36, low + r],
                   [x, depth, low + 3 * r], [x, depth, high], [x, 0., high]]
        prisms(mb, "entry_indigo", profile[:-1], profile[1:], rod, 5)
        for z in (low + 3 * r, high - 2 * r):
            prisms(mb, "entry_brass", [x, depth, z - rod * 2], [x, depth, z + rod * 2], rod * 1.6, 6)
    for z in (low + 3 * r, high - 2 * r):
        prisms(mb, "entry_indigo", [-w, depth, z], [w, depth, z], rod, 5)
        for x in bars[:-1] + r:
            a = np.linspace(0., math.tau, 13)
            circle = np.column_stack([x + r * np.cos(a), np.full_like(a, depth), z + r * np.sin(a)])
            prisms(mb, "entry_indigo", circle[:-1], circle[1:], rod * 0.72, 4)


def window_garden(cfg, rng):
    mb = MeshBuilder()
    _guard(mb, cfg)
    w, d, h = cfg["pot"]
    base = cfg["stone"][0][-2]
    _box(mb, -w, w, 0.012, d, base, base + h, "terracotta")
    _box(mb, -w * 1.01, w * 1.01, 0.012, d * 1.02, base + h * 0.68, base + h * 0.85, "pear_cobalt")
    leaves, stars = [], []
    phi = np.arange(10) * math.tau / 10
    star = np.array([_sprig(a, -0.18) * (1 if i % 2 else 0.38) for i, a in enumerate(phi)])
    for x in np.linspace(-w, w, cfg["trails"]):
        t = np.linspace(0, 1, 14)
        depth = d * (0.73 + 0.78 * (1 - np.exp(-10 * t)))
        sway = rng.uniform(-0.10, 0.10) * t + rng.uniform(-0.04, 0.04) * np.sin(7 * t)
        z = base + h + h * 0.6 * np.sin(math.pi * t) - t * rng.uniform(*cfg["fall"])
        points = np.column_stack([x + sway, depth, z])
        prisms(mb, "leaf_dark", points[:-1], points[1:], 0.004)
        _leaves(leaves, rng, np.repeat(points, 2, axis=0), cfg["leaf"], [0.36, 0.9])
        for pt in points[::4]:
            centre = pt + FRONT * cfg["blossom"] * 2
            prisms(mb, "leaf_dark", pt, centre, 0.002)
            rim = centre + star * cfg["blossom"]
            stars.extend([[centre, b, a] for a, b in zip(rim, np.roll(rim, -1, 0))])
    _blades(mb, leaves, "entry_leaf")
    add_triangles(mb, stars, "jasmine")
    return mb
