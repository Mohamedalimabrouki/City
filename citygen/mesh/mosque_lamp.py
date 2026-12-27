"""The glass lamp of a great mosque: a flared neck over a round belly, a brass foot and rim, on three chains.

It hangs in the arches round a great court and in the galleries of the minarets (`mosque.mosque_lamps`); all sizes are in
the style's `[mosque.lamp]`.
"""
from __future__ import annotations

import numpy as np

from .boats import prisms
from .builder import MeshBuilder
from .street_lamp import _ring, _turned


def mosque_lamp(cfg: dict) -> MeshBuilder:
    """The lamp under its hook, which is the origin."""
    mb = MeshBuilder()
    _turned(mb, cfg["body"], _ring(int(cfg["sides"]), 0.0), 0.0)
    count, reach, drop, thick = cfg["chains"]
    rim = _ring(int(count), 0.5) * float(reach) - [0.0, 0.0, float(drop)]
    prisms(mb, str(cfg["metal"]), np.zeros((int(count), 3)), rim, float(thick), sides=3)
    return mb


def pieces(cfg: dict | None) -> dict:
    """{name: MeshBuilder} for the kit, from the style's `[mosque]` table."""
    return {"mosque_lamp": mosque_lamp(cfg["lamp"])} if cfg and "lamp" in cfg else {}
