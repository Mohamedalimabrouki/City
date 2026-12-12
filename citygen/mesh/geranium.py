"""A geranium for a doorstep. The pot is turned in rings, with a band of glazed diamonds."""
from __future__ import annotations

import math

import numpy as np

from .builder import MeshBuilder, add_triangles
from .furniture import _lathe
from .plants import smooth_normals, tube

_UP = np.array([0., 0., 1.])


def _radial(angle):
    return np.array([math.cos(angle), math.sin(angle), 0.])


def _pot(mb, cfg):
    n, edge, glazes = cfg["sides"], cfg["band_edge"], cfg["glazes"]
    foot, lip = cfg["foot"], cfg["lip"]
    r, low = foot[-1]
    high = lip[0][1]
    inside, soil = lip[-1]
    _lathe(mb, foot, "terracotta", n)
    _lathe(mb, [(r, low), (r, low + edge)], glazes[0], n)
    _lathe(mb, [(r, high - edge), (r, high)], glazes[0], n)
    _lathe(mb, lip, "terracotta", n)
    _lathe(mb, [(inside, soil), (0., soil)], "soil", n)

    # Cut the enamel into four white corners and a central lozenge, all in the same surface.
    lift = (high - low - 2 * edge) * _UP
    ring = np.array([r * _radial(math.tau * i / n) + (low + edge) * _UP for i in range(n)])
    corners = np.stack([ring, np.roll(ring, -1, axis=0)], axis=1)
    corners = np.concatenate([corners, corners[:, ::-1] + lift], axis=1)
    tips = (corners + np.roll(corners, -1, axis=1)) / 2
    add_triangles(mb, np.stack([corners, tips, np.roll(tips, 1, axis=1)], axis=2), "faience_white")
    for k, glaze in enumerate(glazes):
        add_triangles(mb, tips[k::len(glazes), [[0, 1, 2], [0, 2, 3]]], glaze)
    return soil


def _fan(mb, material, centre, edge, inner, outer):
    """Curved petals and leaves, with the veins shaded from heart to rim."""
    pos = np.vstack([centre, edge])
    i = np.arange(len(edge)) + 1
    faces = np.stack([np.zeros_like(i), i, np.roll(i, -1)], axis=1)
    color = np.vstack([inner, np.broadcast_to(outer, edge.shape)])
    mb.add(material, pos, smooth_normals(pos, faces), pos[:, :2], faces, col=color)


def _leaf(mb, node, a, size, cfg, rng):
    """A short rising stalk, a drooping scalloped blade with a notch at its base."""
    u, v = _radial(a), _radial(a + math.pi / 2)
    centre = node + cfg["stalk"] * (u + rng.uniform(0.06, 0.48) * _UP)
    thick = cfg["stem"] / 2
    tube(mb, node, centre, thick, thick * 0.7, 4, "plant_green")
    t = np.arange(12) * math.tau / 12
    x = np.cos(t)
    length = np.where(np.arange(12) % 2, 0.79, 1.)
    length[6] = 0.26
    z = -rng.uniform(0.1, 0.52) * x - 0.17 + 0.08 * np.cos(6 * t)
    blade = x[:, None] * u + np.sin(t)[:, None] * v + z[:, None] * _UP
    edge = centre + size * length[:, None] * blade
    _fan(mb, "geranium_leaf", centre, edge, [0.14, 0.25, 0.22], rng.uniform(0.52, 1.) * np.ones(3))


def _flowers(mb, tip, angle, radius, rng):
    """Five little cupped flowers opening outwards and one upwards from the same stem tip."""
    t = np.arange(10) * math.tau / 10
    lobes = np.where(np.arange(10) % 2, 0.55, 1.)
    for j in range(6):
        a = angle + j * math.tau / 5
        tilt = rng.uniform(1., 1.35) if j else 0.
        u, v = _radial(a), _radial(a + math.pi / 2)
        normal = math.sin(tilt) * u + math.cos(tilt) * _UP
        across = math.cos(tilt) * u - math.sin(tilt) * _UP
        petals = np.cos(t)[:, None] * across + np.sin(t)[:, None] * v
        edge = tip + radius * (petals * lobes[:, None] + (0.8 + 0.45 * lobes[:, None]) * normal)
        mat = "geranium_coral" if j == 0 or rng.random() < 0.25 else "geranium_red"
        _fan(mb, mat, tip, edge, [0.36, 0.04, 0.16], [1., 1., 1.])


def geranium(cfg: dict, rng) -> MeshBuilder:
    mb = MeshBuilder()
    soil = _pot(mb, cfg)
    shoots, stem = cfg["shoots"], cfg["stem"]
    for j in range(shoots + 1):
        a = math.tau * j / shoots + rng.uniform(-0.18, 0.18)
        reach = rng.uniform(*cfg["reach"]) if j else 0.
        rise = rng.uniform(*cfg["rise"]) if j else cfg["centre_rise"]
        root = (soil - stem) * _UP + 0.29 * reach * _radial(a)
        tip = (soil + rise) * _UP + reach * _radial(a)
        tube(mb, root, tip, stem, stem / 2, 4, "plant_green")
        for k, share in enumerate(cfg["nodes"]):
            turn = a + (k - 1) * (1.28 if j else math.tau / 3) + rng.uniform(-0.33, 0.33)
            _leaf(mb, root + share * (tip - root), turn, rng.uniform(*cfg["leaf_radius"]), cfg, rng)
        _flowers(mb, tip, a, cfg["flower_radius"], rng)
    return mb
