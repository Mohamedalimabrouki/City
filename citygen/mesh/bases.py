"""The foot of the houses in old towns and villages: which base each one has, and where the ground is along its walls.

A lime-washed wall knows its street. Its lowest meter follows the ground line, not the highest corner of the house, and
shows a band of the image `limewash_foot` (mesh/textures.py): dust and splashes at the ground, alone (`plain`) or on a
base its owner painted by hand (blue, ochre, green-grey) or left as bare stone. The style's `[bases]` gives the odds in
each kind of district, the wall colors a paint does not suit and how high a base stands; houses that touch seldom have
the same one. Each house draws from its own stream, `stream(seed, "city", settlement, "base", building)`, and reads only
the houses before it in the plan, so nothing else moves and houses added at the end change none before them. The other
districts keep the level plinths of `[plinth]`. One `Bases` per city serves the tiles; the interiors ask the same one.
"""
from __future__ import annotations

import numpy as np
from shapely.strtree import STRtree

from ..city.ground import STREET_LIFT
from ..city.massing import outline
from ..rng import stream, weighted
from .builder import Foot
from .textures import BAND, EDGE, FEET, JOIN, UNDER, WASH

PLINTH_KINDS = frozenset({"house", "domed", "apartments", "villa", "shed", "mosque_hall", "marabout"})
TOUCH = 1.0          # meters between two footprints that are neighbours (next-door houses stand 0.2 to 0.4 m apart)


class Bases:
    """The base of every house of `plan` in a district `[bases]` names."""

    def __init__(self, world, plan, ground):
        self.cfg, self.palette = world.style.get("bases", {}), world.style["palette"]
        self.seed, self.plan, self.ground = world.seed, plan, ground
        self._chosen: dict | None = None         # building -> (kind, height, u), made at the first question

    def odds(self, b) -> dict:
        """{kind of base: weight} for building b, empty where it keeps the plinth of its district."""
        if b.kind not in PLINTH_KINDS or f"{b.wall}_foot" not in self.palette:
            return {}
        table = self.cfg.get("odds", {}).get(self.plan.districts[b.district].kind, {})
        never = self.cfg.get("never", {}).get(b.wall, ())
        return {kind: float(w) for kind, w in table.items() if kind not in never and w > 0.0}

    def chosen(self) -> dict:
        """{building: (kind, height, where its image starts)}, one house after the other in the plan's order: a kind a
        house already has beside it keeps only `again` of its weight."""
        if self._chosen is None:
            odds = {k: o for k, b in enumerate(self.plan.buildings) if (o := self.odds(b))}
            keys, beside = list(odds), {k: [] for k in odds}
            if keys:
                prints = [self.plan.buildings[k].footprint for k in keys]
                for i, j in STRtree(prints).query(prints, predicate="dwithin", distance=TOUCH).T.tolist():
                    if j < i:
                        beside[keys[i]].append(keys[j])
            low, high = (float(v) for v in self.cfg.get("height", (0.7, 1.1)))
            again, out = float(self.cfg.get("again", 0.05)), {}
            for k in keys:
                rng = stream(self.seed, "city", self.plan.settlement.key, "base", k)
                taken = {out[j][0] for j in beside[k]}
                kind = weighted(rng, {n: w * (again if n in taken else 1.0) for n, w in odds[k].items()})
                out[k] = (kind, float(rng.uniform(low, high)), float(rng.uniform(0.0, WASH)))
            self._chosen = out
        return self._chosen

    def feet(self, buildings: list) -> dict:
        """{building: the foot of its walls (`builder.add_walls`)} of those that have one; the others keep the plinth of
        their district. One ground query for them all: a tile asks for its own at once."""
        own = [k for k in buildings if k in self.chosen()] if self.cfg else []
        rings = [ring[:-1] for ring in (outline(self.plan.buildings[k])[:, :2] for k in own)]
        if not rings:
            return {}
        x, y = np.concatenate(rings).T
        ground = np.asarray(self.ground.height(x, y), dtype=np.float64) + STREET_LIFT["alley"]
        lines = np.split(ground, np.cumsum([len(r) for r in rings])[:-1])
        out = {}
        for k, line in zip(own, lines):
            kind, height, u = self.chosen()[k]
            stretch = EDGE / height
            out[k] = Foot(f"{self.plan.buildings[k].wall}_foot", line, JOIN / stretch, stretch, u,
                          (FEET.index(kind) + 1) * BAND - UNDER)
        return out
