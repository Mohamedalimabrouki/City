"""Clipped street ficus: a forked grey trunk, visible limbs and a dense rounded crown of leaf clumps.

Each clump is shaded face by face (dark underside, lighter top); small tufts break the outline. The
finished tree is fitted to the box of the piece it replaces (`boxes` in `[dressing.models.leafy_trees]`).
"""
from __future__ import annotations

import math

import numpy as np

from ..rng import stream
from .builder import MeshBuilder
from .plants import _ICO_FACES, _ICO_VERTS, _OCT_FACES, _OCT_VERTS, smooth_add, smooth_normals, tube

GOLDEN = 2.399963


def _leaves(mb: MeshBuilder, rng, cfg: dict, center, rx: float, rz: float, small: bool) -> None:
    """One jittered clump: faces looking down are dark, faces looking up light."""
    verts, faces = (_OCT_VERTS, _OCT_FACES) if small else (_ICO_VERTS, _ICO_FACES)
    a = rng.uniform(0.0, 2 * math.pi)
    c, s = math.cos(a), math.sin(a)
    v = verts * (1.0 + rng.uniform(-cfg["jitter"], cfg["jitter"], len(verts)))[:, None]
    v = v @ np.array([[c, s, 0.0], [-s, c, 0.0], [0.0, 0.0, 1.0]]) * np.array([rx, rx, rz])
    pos = v + center
    nrm = smooth_normals(pos, faces)
    up = v[faces].mean(axis=1)[:, 2] / rz + rng.uniform(-0.15, 0.15, len(faces))
    shade = np.where(up < cfg["dark_below"], 0, np.where(up > cfg["light_above"], 2, 1))
    for k, material in enumerate(cfg["materials"]):
        sel = faces[shade == k]
        if len(sel):
            used = np.unique(sel)
            smooth_add(mb, material, pos[used], np.searchsorted(used, sel), nrm[used])


def _wood(mb: MeshBuilder, rng, cfg: dict, turn: float) -> None:
    """A short trunk that forks into limbs, each with one side branch."""
    mat, h = cfg["trunk_material"], cfg["height"]
    r = cfg["trunk_radius"] * h
    fork = np.array([0.0, 0.0, cfg["fork_height"] * h])
    tube(mb, (0.0, 0.0, -0.3), fork, r, r * 0.75, int(cfg["trunk_sides"]), mat, turn)
    for k in range(int(cfg["limbs"])):
        a = turn + k * 2 * math.pi / cfg["limbs"] + rng.uniform(-0.3, 0.3)
        out = np.array([math.cos(a), math.sin(a), 0.0])
        knee = fork + out * 0.09 * h + [0.0, 0.0, rng.uniform(0.14, 0.18) * h]
        tip = knee + out * 0.07 * h + [0.0, 0.0, 0.2 * h]
        tube(mb, fork - [0.0, 0.0, 0.1], knee, r * 0.62, r * 0.42, 4, mat)
        tube(mb, knee, tip, r * 0.42, r * 0.15, 3, mat)
        side = np.array([math.cos(a + 1.3), math.sin(a + 1.3), 0.0])
        tube(mb, knee, knee + side * 0.13 * h + [0.0, 0.0, 0.11 * h], r * 0.3, r * 0.1, 3, mat)


def _crown(mb: MeshBuilder, rng, cfg: dict, turn: float) -> None:
    """A rounded crown: a top clump, a lower ring, an upper ring and small tufts round the outline."""
    h = cfg["height"]
    z, rad, tall = cfg["crown_z"] * h, cfg["crown_radius"] * h, cfg["crown_half_height"] * h

    def put(a: float, out: float, up: float, size, small: bool = False) -> None:
        center = np.array([math.cos(a) * out * rad, math.sin(a) * out * rad, z + up * tall])
        rx = rng.uniform(*size) * h
        _leaves(mb, rng, cfg, center, rx, rx * cfg["flatten"], small)

    put(turn, 0.1, 0.58, cfg["clump"])
    low, high = int(cfg["low_clumps"]), int(cfg["high_clumps"])
    for k in range(low):
        put(turn + k * 2 * math.pi / low + rng.uniform(-0.25, 0.25), rng.uniform(0.6, 0.72),
            rng.uniform(-0.45, -0.2), cfg["clump"])
    for k in range(high):
        put(turn + 0.7 + k * 2 * math.pi / high + rng.uniform(-0.25, 0.25), rng.uniform(0.4, 0.55),
            rng.uniform(0.12, 0.34), cfg["clump"])
    for k in range(int(cfg["tufts"])):
        put(turn + k * GOLDEN, rng.uniform(*cfg["tuft_out"]), rng.uniform(-0.3, 0.35), cfg["tuft"], small=True)


def _fit(raw: MeshBuilder, box) -> MeshBuilder:
    """`raw` stretched axis by axis so that its bounds are `box` ([min xyz], [max xyz])."""
    everything = np.concatenate([pos for _, pos, _, _ in raw.arrays()])
    lo, hi = everything.min(axis=0), everything.max(axis=0)
    scale = (np.array(box[1]) - np.array(box[0])) / (hi - lo)
    mb = MeshBuilder()
    for material, part in raw._parts.items():
        first = 0                                   # add() numbered each chunk after the ones before
        for pos, nrm, uv, tris in zip(*part[:4]):
            n = nrm / scale
            n /= np.maximum(np.linalg.norm(n, axis=1), 1e-12)[:, None]
            mb.add(material, np.array(box[0]) + (pos - lo) * scale, n, uv, tris - first)
            first += len(pos)
    return mb


def pieces(seed: int, cfg: dict) -> dict:
    """{piece name: MeshBuilder} for the three broadleaf street trees."""
    out = {}
    for name, box in cfg["boxes"].items():
        rng = stream(seed, "piece", name)
        turn = rng.uniform(0.0, 2 * math.pi)
        raw = MeshBuilder()
        _wood(raw, rng, cfg, turn)
        _crown(raw, rng, cfg, turn)
        out[name] = _fit(raw, box)
    return out
