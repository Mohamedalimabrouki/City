"""Which trees get real crowns (mesh/avenue_trees.py): the broadleaf trees people walk under, `[dressing.avenue_trees]`.

They are the ones near the carriageway of a big street, near a promenade or near a paved square, all of which the plan
knows. No tree moves and no old stream gives another draw: a finer tree is the same placement with another piece, its own
wood, plus a bough in each quarter of its crown, dealt from `rng("avenue", x, y)` (its planned place in centimeters).
"""
from __future__ import annotations

import math
from dataclasses import replace

import numpy as np
import shapely
from shapely.strtree import STRtree

from ..mesh.avenue_trees import stand


class AvenueTrees:
    def __init__(self, dresser):
        self.cfg, self.rng = dresser.cfg["avenue_trees"], dresser.rng
        plan, kit = dresser.plan, dresser.kit.pieces
        self.boughs = [name for name in self.cfg["boughs"] if name in kit]
        self.wood = {plain: (name, stand(self.cfg, kit[plain].parts)[1]) for plain, name in self.cfg["wood"].items()
                     if plain in kit and name in kit and self.boughs}            # light tree -> its wood, where its boughs go
        areas = [area for area, st in zip(dresser.surfaces, plan.streets) if st.kind in self.cfg["streets"]]
        areas += [w.polygon for w in getattr(plan, "walks", ()) if w.kind in self.cfg["walks"]]
        areas += [b.footprint for b in plan.buildings if b.kind in self.cfg["squares"]]
        self.areas = STRtree(areas)

    def finer(self, placements: list) -> list:
        """The same list, each chosen tree in its old place in it."""
        trees = [i for i, p in enumerate(placements) if p.piece in self.wood]
        if not trees:
            return placements
        at = shapely.points([(placements[i].x, placements[i].y) for i in trees])
        near = self.areas.query(at, predicate="dwithin", distance=float(self.cfg["reach"]))[0]
        chosen = {trees[int(i)] for i in near}
        return [q for i, p in enumerate(placements) for q in (self.tree(p) if i in chosen else [p])]

    def tree(self, p) -> list:
        """A light tree's placement as five: its wood, and four boughs round the axis of its crown, a quarter turn apart."""
        name, crown = self.wood[p.piece]
        x, y, z = crown * p.scale
        c, s = math.cos(p.yaw), math.sin(p.yaw)
        axis = {"x": p.x + c * x - s * y, "y": p.y + s * x + c * y, "z": p.z + z}
        dealt = np.resize(self.rng("avenue", round(p.x * 100), round(p.y * 100)).permutation(len(self.boughs)), 4)
        return [replace(p, piece=name)] + [replace(p, piece=self.boughs[int(k)], yaw=p.yaw + q * math.pi / 2, **axis)
                                           for q, k in enumerate(dealt)]
