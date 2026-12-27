"""Neighbours at home (27 December, kit tounes5): the people of Tounes Rush's windows, `[people.neighbors]` in the style.

A grandmother at her window, a man with his teapot on the balcony, a woman with a rug over the railing, twins looking
down, three cats on a sill. A spot is a window with open shutters and no grille, or an iron or concrete balcony, on an
upper floor that a walker sees: `heights` m above a street straight out of its wall. They come after all people and
change nothing else.

Each spot decides on a stream of its own, keyed by the piece it is (`rng("neighbor", "spot", x, y, z)`): whether
somebody is at home (`chance` by kind of spot and district), who (the kind's `cast`; the `lively` ones keep
`lively_reach` m from a mosque and the cathedral, within `quiet_reach` m of a shrine or a cemetery only the `quiet`
ones), where along the balcony (`along`) and a turn in the order of all. One gives way to an earlier one closer than
`spread` m, and to the same person closer than `apart` m or on the same building; that is decided on the candidates
alone, so two tiles agree without knowing each other (a tile takes its own spots from what it draws and dresses the
walls of the other buildings `apart` m round those that could win). Then the place must be free: nothing but the spot's
own balcony or window stands there, no other building, no line or room over the lane, and no washing under the window.
The meshes a tile shows may add `bytes_share` to it (`least` of them always).

Where a neighbour goes is measured on the piece (glTF axes: x along the wall, y up, -z out to the street): on a
balcony, on its floor just behind the inner face of its rail; at a window, on the sill in front of the dark glass. The
kit's pieces are posed for that (tools/tounes_kit.py): their origin is that very point.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
import shapely
from shapely.geometry import LineString, Point
from shapely.strtree import STRtree

from .characters import PRAYER
from .crowd import piece_bytes
from .dressing import building_highs
from .openings import piece_boxes

KIT = "tounes5/"
WINDOWS = ("window_shutter_", "tounes/window_shutter_")          # open shutters, no grille
BALCONIES = {"balcony_iron": "iron", "balcony_iron_long": "long", "balcony_slab": "slab"}
CELL = 8.0                                                       # meters: the grid of the pieces round a spot


def spot_kind(name: str) -> str | None:
    """"window", "iron", "long" or "slab" when the piece gives a neighbour a place (lit or not), else None."""
    if name.endswith("_pane_lit"):
        return None
    base = name.removesuffix("_lit")
    return "window" if base.startswith(WINDOWS) else BALCONIES.get(base)


def place_of(p) -> tuple:
    return int(round(p.x * 100)), int(round(p.y * 100)), int(round(p.z * 100))


@dataclass
class Home:
    turn: float                                 # its place in the order of all, from its own stream
    key: tuple                                  # the spot piece's place (cm), which keys its stream
    x: float
    y: float
    z: float                                    # the spot piece's anchor, absolute
    yaw: float
    spot: str                                   # the spot piece's name, unlit
    house: int                                  # its building
    piece: str                                  # who comes: a piece of the kit
    offset: tuple                               # where it goes, in the spot piece's axes

    @property
    def who(self) -> str:
        return self.piece.removeprefix(KIT).removesuffix("_window")


class Neighbors:
    def __init__(self, crowd):
        self.crowd, self.d, self.plan, self.kit = crowd, crowd.d, crowd.plan, crowd.kit
        self.cfg = crowd.cfg.get("neighbors") or {}
        self.known = {n for n in self.kit.pieces if n.startswith(KIT)}
        self._homes: dict = {}                  # building -> the spots on it with somebody at home
        self._shapes: dict = {}                 # spot piece -> what `shape` measured
        self._highs: dict = {}                  # building -> the highest ground under it
        self._holy = None

    def rng(self, *path):
        return self.d.rng("neighbor", *path)

    # --- the spot pieces, measured --------------------------------------------------------------
    def shape(self, name: str) -> tuple:
        """(floor or sill y, glass z) of a window piece, (floor y, rail top y, triangles) of a balcony piece."""
        if name not in self._shapes:
            pc = self.kit.pieces[name]
            tri = np.concatenate([np.asarray(q["pos"])[np.asarray(q["idx"])] for q in pc.parts.values()]).reshape(-1, 3, 3)
            if spot_kind(name) == "window":
                if "glass_dark" in pc.parts:
                    glass = float(pc.parts["glass_dark"]["pos"][:, 2].min())
                else:                           # a kit window: a lit pane goes `pane_offset` before its glass
                    glass = float(self.kit.panes[name][4]) - float(self.d.lit_cfg.get("pane_offset", 0.008))
                low = tri.reshape(-1, 3)        # the sill: what reaches furthest out, under the window
                sill = low[(low[:, 2] < glass - 0.03) & (low[:, 1] < -0.001), 1]
                self._shapes[name] = (float(sill.max()) if len(sill) else 0.0, glass)
            else:
                normal = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
                flat = normal[:, 1] > 0.999 * np.linalg.norm(normal, axis=1)
                floor = float(tri[flat][np.argmax(np.linalg.norm(normal[flat], axis=1)), 0, 1])   # the widest
                rail = float(pc.parts["iron"]["pos"][:, 1].max())
                front = float(pc.parts["iron"]["pos"][:, 2].min())
                top = (tri[:, :, 1].min(1) > rail - 0.12) & (tri[:, :, 1].max(1) < rail + 0.002) \
                    & (tri[:, :, 2].max(1) < front + 0.15)
                self._shapes[name] = (floor, rail, tri[top])
        return self._shapes[name]

    def stand(self, name: str, x: float, half: float) -> tuple:
        """Where a neighbour `half` m to each side of `x` goes on a spot piece, in the piece's own axes."""
        if spot_kind(name) == "window":
            sill, glass = self.shape(name)
            return 0.0, sill, glass
        floor, _, rails = self.shape(name)
        near = rails[(rails[:, :, 0].max(1) > x - half) & (rails[:, :, 0].min(1) < x + half)]
        return x, floor, float(near[:, :, 2].max() if len(near) else rails[:, :, 2].max())

    # --- who is at home -------------------------------------------------------------------------
    def _odds(self, k: int) -> dict:
        district = self.d.kinds[self.plan.buildings[k].district]
        return {kind: float(row.get(district, 0.0)) for kind, row in self.cfg["chance"].items()}

    def homes(self, k: int) -> list:
        """The spots on building k's walls with somebody at home, as `wall_pieces` dresses them."""
        if k not in self._homes:
            some = any(v > 0.0 for v in self._odds(k).values())
            found = (self._draw(p, k) for p in (self.d.wall_pieces(k) if some else ()))
            self._homes[k] = [h for h in found if h is not None]
        return self._homes[k]

    def drawn(self, placed: list, owned) -> list:
        """The same for a tile's own buildings, from what it draws: each spot piece with the building behind it."""
        spots = [p for p in placed if spot_kind(p.piece)]
        if not spots:                           # a tile of the harbour, a field
            return []
        behind = shapely.points([(p.x + 0.25 * math.sin(p.yaw), p.y - 0.25 * math.cos(p.yaw)) for p in spots])
        at, houses = self.d.fp_tree.query(behind, predicate="intersects")
        found = (self._draw(spots[i], int(k)) for i, k in zip(at, houses) if owned(int(k)))
        return [h for h in found if h is not None]

    def _draw(self, p, k: int) -> Home | None:
        """Who is at home at spot piece p of building k, if anybody."""
        kind = spot_kind(p.piece)
        chance = self._odds(k).get(kind, 0.0) if kind else 0.0
        if p.scale != 1.0 or chance <= 0.0:
            return None
        key = place_of(p)
        rng = self.rng("spot", *key)
        lucky, turn, pick, side = rng.random(4)
        if lucky >= chance:
            return None
        name = p.piece.removesuffix("_lit")
        level = p.z + self.shape(name)[0]       # the floor or the sill: upstairs, even where the ground falls away
        if not self._upstairs(k, level):
            return None
        street = self._street(p, np.array([-math.sin(p.yaw), math.cos(p.yaw)]))
        lo, hi = (float(v) for v in self.cfg["heights"])
        if street is None or not lo <= level - street <= hi:
            return None
        cast = self.cfg["cast"].get(kind, {})
        names = [n for n in cast if KIT + n in self.known and float(cast[n]) > 0]
        near = self._near(p.x, p.y)             # 2 by a shrine or a cemetery, 1 by a mosque or the cathedral
        names = [n for n in names if not (near == 2 and n.removesuffix("_window") not in self.cfg["quiet"])
                 and not (near == 1 and n.removesuffix("_window") in self.cfg["lively"])]
        if not names:
            return None
        odds = np.cumsum([float(cast[n]) for n in names])
        piece = KIT + names[min(int(np.searchsorted(odds / odds[-1], pick, side="right")), len(names) - 1)]
        places = self.cfg["along"].get(kind, [0.0])
        x = float(places[int(side * len(places))]) * p.stretch
        lo_x, hi_x = (float(v[0]) for v in self.kit.pieces[piece].bounds)
        return Home(float(turn), key, p.x, p.y, p.z, p.yaw, name, k, piece,
                    self.stand(name, x, min(0.35, (hi_x - lo_x) / 2)))

    def _upstairs(self, k: int, level: float) -> bool:
        b = self.plan.buildings[k]
        if k not in self._highs:
            self._highs[k] = float(building_highs(self.d.ground, [b])[0])
        return level - self._highs[k] >= 0.75 * b.height / max(1, int(b.floors))

    def _street(self, p, out) -> float | None:
        """The height of the street or walk that sees a spot, straight out of its wall within `sight` m, or None."""
        for d in (1.5, 3.0, 5.0, 8.0):
            if d > float(self.cfg["sight"]):
                break
            q = Point(p.x + out[0] * d, p.y + out[1] * d)
            if any(tree is not None and len(tree.query(q, predicate="intersects"))
                   for tree in (self.d.surface_tree, self.crowd.walk_tree)):
                way = LineString([(p.x + out[0] * 0.3, p.y + out[1] * 0.3), q])
                if len(self.d.fp_tree.query(way, predicate="intersects")):
                    return None                 # a wall between
                return float(self.d.ground.surface(q.x, q.y))
        return None

    def _near(self, x: float, y: float) -> int:
        if self._holy is None:
            plan = self.plan
            graves = [dd.polygon for dd in plan.districts if dd.kind == "cemetery"]
            shrines = [b.footprint for b in plan.buildings if b.kind == "marabout"]
            self._holy = [(2, STRtree(graves + shrines), float(self.cfg["quiet_reach"])),
                          (1, STRtree([b.footprint for b in plan.buildings if b.kind in PRAYER]),
                           float(self.cfg["lively_reach"]))]
        at = Point(x, y)
        return next((level for level, tree, reach in self._holy
                     if len(tree.query(at, predicate="dwithin", distance=reach))), 0)

    def winners(self, homes: list) -> list:
        """The homes that no earlier one of them puts out: `spread` m between two, the same person `apart` m away
        and once on a building."""
        spread, apart = float(self.cfg["spread"]), float(self.cfg["apart"])
        homes = sorted(homes, key=lambda h: (h.turn, h.key))
        cells: dict = {}
        roofs: set = set()
        out = []
        for h in homes:
            cx, cy = math.floor(h.x / apart), math.floor(h.y / apart)
            earlier = (o for i in (-1, 0, 1) for j in (-1, 0, 1) for o in cells.get((cx + i, cy + j), ()))
            if (h.house, h.who) not in roofs and not any(
                    math.hypot(h.x - o.x, h.y - o.y) < (apart if o.who == h.who else spread) for o in earlier):
                out.append(h)
            cells.setdefault((cx, cy), []).append(h)
            roofs.add((h.house, h.who))
        return out

    # --- one tile -------------------------------------------------------------------------------
    def placements(self, tile, placed: list, centers: np.ndarray, near: list, people: list,
                   tile_bytes: float | None) -> list:
        """The neighbours of a tile, with absolute heights. `placed`: what the tile draws; `near`: that and what
        neighbouring tiles draw close by; `people`: the people put on the ground round it."""
        if not self.cfg or not self.known:
            return []
        x0, y0, x1, y1 = tile.bounds

        def owned(k: int) -> bool:
            return x0 <= centers[k][0] < x1 and y0 <= centers[k][1] < y1

        mine = self.drawn(placed, owned)
        could = self.winners(mine)              # more candidates only put more out
        if not could:
            return []
        at = shapely.points([(h.x, h.y) for h in could])
        round_it = np.unique(self.d.fp_tree.query(at, predicate="dwithin", distance=float(self.cfg["apart"]))[1])
        others = [h for k in map(int, round_it)
                  if not owned(k) and self.plan.buildings[k].kind in self.crowd.DRESSED for h in self.homes(k)]
        here = {h.key for h in mine}
        homes = [h for h in self.winners(mine + others) if h.key in here]
        if not homes:
            return []
        cells: dict = {}
        for p in [*near, *people]:
            cells.setdefault((math.floor(p.x / CELL), math.floor(p.y / CELL)), []).append(p)
        lines: dict = {}                        # street -> the lines over it in this tile
        budget = math.inf if tile_bytes is None else float(self.cfg["bytes_share"]) * tile_bytes
        used, shown, out = 0.0, set(), []
        for h in homes:
            p = self._put(h)
            if not self._free(h, p, cells, tile, lines):
                continue
            if p.piece not in shown:
                cost = piece_bytes(self.kit.pieces[p.piece], quantized=self.crowd.quantized)
                if used + cost > budget and len(shown) >= int(self.cfg["least"]):
                    continue                    # too heavy for this tile
                used += cost
                shown.add(p.piece)
            out.append(p)
        return out

    def _put(self, h: Home):
        """The placement of a neighbour: the spot's place plus `offset` turned as the spot piece is."""
        x, y, z = h.offset
        c, s = math.cos(h.yaw), math.sin(h.yaw)
        return self.crowd.Placement(h.piece, h.x + c * x + s * z, h.y + s * x - c * z, h.z + y, h.yaw, on_ground=False)

    def _free(self, h: Home, p, cells: dict, tile, lines: dict) -> bool:
        """Is nothing where the neighbour would be: no other piece but the spot's own, no other building, no line or
        room over the lane, and at a window no washing under it?"""
        box, z0, z1 = (v[0] for v in piece_boxes(self.kit, [p], 0.0))
        cx, cy = math.floor(h.x / CELL), math.floor(h.y / CELL)
        half = self.kit.pieces[h.spot].width / 2 + 0.1
        around = []
        for q in (q for i in (-1, 0, 1) for j in (-1, 0, 1) for q in cells.get((cx + i, cy + j), ())):
            kind, level = self.kit.pieces[q.piece].category, abs(q.z - h.z) < 0.05
            here = level and math.hypot(q.x - h.x, q.y - h.y) < 0.05
            door = level and q.piece.startswith("window_door_") and math.hypot(q.x - h.x, q.y - h.y) < half
            if not (kind in ("pane", "neighbor") or here and spot_kind(q.piece) or door):
                around.append(q)
        if around:
            polys, lows, highs = piece_boxes(self.kit, around, 0.0)
            washing = np.array([self.kit.pieces[q.piece].category == "laundry" for q in around])
            floor = np.where(washing & (spot_kind(h.spot) == "window"), z0 - 1.3, z0)
            level = (lows < z1 - 0.02) & (highs > floor + 0.02)
            if level.any() and shapely.area(shapely.intersection(polys[level], box)).max() > 0.002:
                return False
        walls = self.d.fp_tree.query(box, predicate="intersects")
        if any(int(k) != h.house and self.d.footprints[int(k)].intersection(box).area > 0.002 for k in walls):
            return False
        for k in map(int, self.d.surface_tree.query(box.buffer(1.0), predicate="intersects")):
            if k not in lines:
                lines[k] = self.d.spans(k, tile)
            for s in lines[k]:
                if s.kind == "sabat":                       # a room across the lane, `depth` m along it
                    low, high, reach = s.a[2], s.top, s.depth / 2
                else:                                       # a line, what hangs from it and its sag
                    low, high, reach = s.a[2] - 1.2 - 0.025 * math.dist(s.a[:2], s.b[:2]), s.a[2] + 0.1, 0.1
                if low < z1 and high > z0 and LineString([s.a[:2], s.b[:2]]).distance(box) < reach:
                    return False
        return True
