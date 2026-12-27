"""Characters (27 December, kit tounes4): the street people of Ali's game Tounes Rush, `[people.characters]` in the style.

Each is a small scene at the side of the way: the coppersmith in the copper souk, the tea boy beside a cafe table, the
painter by the sea, a father with his daughter on his shoulders on the promenade. They come after all other people and
give way to everybody and everything, so nobody else moves: a place without room stays empty.

`spots` decides once for the whole city where one may stand and who it is: along souks, lanes, sidewalks, promenades and
the seafront a station every `step` m, round gates, fountains and kiosks a point, each on a stream of its own
(`rng("character", <place>, ...)`). Spots keep `spread` m apart, and the same person comes back only `apart` m further:
a street deals from its own hand of cards, the first `hand` of the place's `cast` shuffled by weight; in a souk the
people of its own trade come first (`trade`). The `lively` ones (who dance, juggle, wear a costume) keep `lively_reach` m
from a mosque and the cathedral; within `quiet_reach` m of a shrine or a cemetery only the `quiet` ones may stand.
A tile takes the spots it holds and tries `tries` positions along the way round each, against the walls, the floor, the
doors, all that is drawn and all other people; the nearest free one is taken. Beside a cafe table (`cafe`) the piece
itself is the spot. Each stands wholly inside its tile, so tiles need not know each other's. The meshes a tile shows
may add `bytes_share` to it (`least` of them always): the people of a trade come first, then gates, squares and the
sea, and one person wears the same coat in the whole tile.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
import shapely
from shapely.geometry import Point
from shapely.strtree import STRtree

from .crowd import ANY_FLOOR, LANE, WALK, Cand, piece_bytes, yaw_to
from .parking import street_frame, walk_extents

RANK = 10                                       # after everybody else in crowd.RANK
PRAYER = {"mosque_hall", "mosque_court", "minaret", "cathedral"}
MIDDLE = {"souk": 0.8, "promenade": 2.4}        # about how far from the center line a spot is; else by the wall


@dataclass
class Spot:
    place: str
    key: tuple                                  # the spot's stream, after "character"
    x: float                                    # about where it is
    y: float
    street: int = -1                            # along a street: which one, how far, on which side
    d: float = 0.0
    side: int = 1
    turn: int = 0                               # its place in the hand that is dealt
    yaw: float = 0.0                            # at a gate, a fountain or a kiosk: where it looks
    piece: str = ""
    trade: bool = False                         # in the souk of its own trade


class Characters:
    def __init__(self, crowd):
        self.crowd, self.d, self.plan, self.kit = crowd, crowd.d, crowd.plan, crowd.kit
        self.cfg = crowd.cfg.get("characters") or {}
        self.coats: dict = {}                   # who -> the pieces that show them, one per coat
        for name in sorted(self.kit.pieces):
            if self.kit.pieces[name].category == "character":
                self.coats.setdefault(name.split("/")[-1].removesuffix("_b"), []).append(name)
        self._spots = None
        self._hands: dict = {}

    def rng(self, *path):
        return self.d.rng("character", *path)

    # --- the whole city: where one may stand, and who -------------------------------------------
    def spots(self) -> list:
        if self._spots is None:
            self._spots = self._deal(self._points() + self._seafront() + self._along())
        return self._spots

    def _points(self) -> list:
        """Round the medina gates, the boulevard's fountains and the kiosks."""
        at = [("gate", li, lm.x, lm.y, 0.0) for li, lm in enumerate(self.plan.landmarks) if lm.kind == "gate"]
        if "squares" in self.d.cfg:
            for m, p in enumerate(self.d.squares().items()):
                kind = self.kit.pieces[p.piece].category if p.piece in self.kit.pieces else ""
                if kind == "kiosk" or p.piece == "fountain_colonial":
                    x0, x1, y0, y1 = self.crowd.bounds(p.piece)
                    at.append(("square", m, p.x, p.y, max(x1 - x0, y1 - y0) / 2))
        out = []
        for place, m, x, y, size in at:
            cfg = self.cfg[place]
            for j in range(int(cfg["count"])):
                rng = self.rng(place, m, j)
                if rng.random() < float(cfg["chance"]):
                    a, r = 2 * math.pi * (j + rng.random()) / int(cfg["count"]), size + rng.uniform(*cfg["reach"])
                    way = np.array([math.cos(a), math.sin(a)])      # to the gate its face, to the passers-by at a fountain
                    out.append(Spot(place, (place, m, j), x + r * way[0], y + r * way[1], turn=j,
                                    yaw=yaw_to(-way if place == "gate" else way)))
        return out

    def _along(self) -> list:
        """Along the streets: souks, the lanes of the medina and the villages, sidewalks, the promenade."""
        out = []
        proms = {k for k, _ in self.d.squares().islands()} if "squares" in self.d.cfg else set()
        for k, st in enumerate(self.plan.streets):
            if st.kind == "bridge":
                continue
            foot = "souk" if st.kind == "souk" else "lane" if self.crowd.shared[k] else "sidewalk"
            for place in (foot, "promenade") if k in proms else (foot,):
                cfg = self.cfg[place]
                step = float(cfg["step"])
                d = (np.arange(int(st.line.length // step)) + 0.5) * step
                if not len(d):
                    continue
                p, n = street_frame(st.line, d)
                chance = cfg["chance"]
                for i in range(len(d)):
                    rng = self.rng(place, k, i)
                    lucky, side = rng.random(), 1 if rng.random() < 0.5 else -1
                    if isinstance(chance, dict) and lucky >= max(chance.values()):
                        continue
                    q = p[i] + n[i] * side * MIDDLE.get(place, st.width / 2 - 0.8)
                    odds = chance if not isinstance(chance, dict) else chance.get(
                        self.crowd._kind_at(q + n[i] * side * (3.0 if place == "sidewalk" else 0.0)), 0.0)
                    if lucky < float(odds):
                        out.append(Spot(place, (place, k, i), float(q[0]), float(q[1]), k, float(d[i]), side, i))
        return out

    def _seafront(self) -> list:
        """On the corniche's promenade, between the palms and the benches."""
        out, cfg = [], self.cfg["seafront"]
        for fi, f in enumerate(getattr(self.plan, "fronts", ())):
            st = self.plan.streets[f.street]
            step = float(cfg["step"])
            d = np.arange(f.span[0] + 2.0 + step / 2, f.span[1] - 2.0, step)
            p, n = street_frame(st.line, d) if len(d) else (np.zeros((0, 2)), np.zeros((0, 2)))
            for i in range(len(d)):
                rng = self.rng("seafront", f.street, fi, i)
                if rng.random() < float(cfg["chance"]):
                    q = p[i] + n[i] * f.side * (st.width / 2 + 3.0)
                    out.append(Spot("seafront", ("seafront", f.street, fi, i), float(q[0]), float(q[1]), f.street,
                                    float(d[i]), f.side, i))
        return out

    def _hand(self, place: str, street: int) -> list:
        """The people a street (or all the points of one kind) deals from, in order: the cast shuffled by weight."""
        if (place, street) not in self._hands:
            cfg = self.cfg[place]
            cast = cfg["village"] if place == "lane" and self.plan.streets[street].surface == "earth" else cfg["cast"]
            names = [w for w in cast if w in self.coats and float(cast[w]) > 0]
            luck = self.rng("hand", place, street).random(len(names))
            order = sorted(range(len(names)), key=lambda m: (-luck[m] ** (1.0 / float(cast[names[m]])), names[m]))
            self._hands[(place, street)] = [names[m] for m in order[:int(self.cfg["hand"])]]
        return self._hands[(place, street)]

    def _deal(self, spots: list) -> list:
        """The spots that keep `spread` m from the earlier ones, each with somebody not seen within `apart` m."""
        spread, apart = float(self.cfg["spread"]), float(self.cfg["apart"])
        lively, quiet, still = set(self.cfg["lively"]), set(self.cfg["quiet"]), self._still(spots)
        cells: dict = {}                        # spots kept, by cells of `spread` m
        seen: dict = {}                         # who -> where they stand already
        out = []
        for m, s in enumerate(spots):
            cx, cy = math.floor(s.x / spread), math.floor(s.y / spread)
            if any(math.hypot(s.x - o.x, s.y - o.y) < spread for i in (-1, 0, 1) for j in (-1, 0, 1)
                   for o in cells.get((cx + i, cy + j), ())):
                continue
            hand = self._hand(s.place, s.street)
            trade = self.cfg["souk"]["trade"].get(self.d.souk_of[s.street].shop, ()) if s.place == "souk" \
                and s.street in self.d.souk_of else ()
            for who in [w for w in trade if w in self.coats] + [hand[(s.turn + j) % len(hand)] for j in range(len(hand))]:
                if (still[m] == 2 and who not in quiet) or (still[m] == 1 and who in lively) or any(
                        math.hypot(s.x - x, s.y - y) < apart for x, y in seen.get(who, ())):
                    continue
                coats = self.coats[who]
                s.piece, s.trade = coats[int(self.rng("coat", *s.key).integers(len(coats)))], who in trade
                seen.setdefault(who, []).append((s.x, s.y))
                cells.setdefault((cx, cy), []).append(s)
                out.append(s)
                break
        return out

    def _still(self, spots: list) -> np.ndarray:
        """For each spot: 2 near a shrine or a cemetery, 1 near a mosque or the cathedral, else 0."""
        out = np.zeros(len(spots), dtype=int)
        plan, at = self.plan, shapely.points([(s.x, s.y) for s in spots]) if spots else []
        holy = [dd.polygon for dd in plan.districts if dd.kind == "cemetery"]
        for level, polys, reach in ((1, [b.footprint for b in plan.buildings if b.kind in PRAYER], self.cfg["lively_reach"]),
                                    (2, holy + [b.footprint for b in plan.buildings if b.kind == "marabout"], self.cfg["quiet_reach"])):
            if polys and len(spots):
                out[STRtree(polys).query(at, predicate="dwithin", distance=float(reach))[0]] = level
        return out

    # --- one tile -------------------------------------------------------------------------------
    def placements(self, tile, near: list, people: list, others: list, tile_bytes: float | None) -> list:
        """The characters of a tile, with absolute heights. `near`: what is drawn in and around it; `people`: its other
        people; `others`: the people a neighbouring tile may show close to its edges (candidates)."""
        if not self.cfg or not self.coats:
            return []
        x0, y0, x1, y1 = tile.bounds
        tries, group = [], []
        for m, (key, piece, spots) in enumerate(self._mine(tile, near)):
            tries += [Cand(RANK, key, piece, float(x), float(y), float(yaw), floors) for x, y, yaw, floors in spots]
            group += [m] * len(spots)
        if not tries:
            return []
        boxes = self.crowd.boxes(tries)
        ok = np.nonzero(self._free(boxes, tile, near, people, others))[0]
        put = {(p.x, p.y): p for p in self.crowd._place([tries[t] for t in ok], near)}
        budget = math.inf if tile_bytes is None else float(self.cfg["bytes_share"]) * tile_bytes
        used, shown, done, stand, out = 0.0, {}, set(), [], []
        for t in ok.tolist():                   # spot by spot, each spot's nearest try first
            p = put.get((tries[t].x, tries[t].y))
            if p is None or group[t] in done or any(shapely.distance(boxes[t], b) < float(self.cfg["clear"]) for b in stand):
                continue
            who = p.piece.removesuffix("_b")
            done.add(group[t])
            if who not in shown:
                cost = piece_bytes(self.kit.pieces[p.piece], quantized=self.crowd.quantized)
                if used + cost > budget and len(shown) >= int(self.cfg["least"]):
                    continue                    # too heavy for this tile
                used += cost
                shown[who] = p.piece
            p.piece = shown[who]                # both coats have one shape
            stand.append(boxes[t])
            out.append(p)
        return out

    def _mine(self, tile, near: list) -> list:
        """[(key, piece, tries)] of the spots in a tile, a trade's own people first; tries are (x, y, yaw, floors)."""
        x0, y0, x1, y1 = tile.bounds
        mine = [s for s in self.spots() if x0 <= s.x < x1 and y0 <= s.y < y1]
        out = [(s.key, s.piece, self._round(s)) for s in mine if s.trade]
        cfg = self.cfg["cafe"]
        for p in near:
            if p.piece != "cafe_set" or not (x0 <= p.x < x1 and y0 <= p.y < y1):
                continue
            key = ("cafe", *self.crowd._pos_key(p))
            rng = self.rng(*key)
            names = [w for w in cfg["cast"] if w in self.coats]
            if rng.random() >= float(cfg["chance"]) or not names:
                continue
            odds = np.cumsum([float(cfg["cast"][w]) for w in names])
            coats = self.coats[names[int(np.searchsorted(odds / odds[-1], rng.random(), side="right"))]]
            piece = coats[int(rng.integers(len(coats)))]
            u, n = np.array([math.cos(p.yaw), math.sin(p.yaw)]), np.array([-math.sin(p.yaw), math.cos(p.yaw)])
            spots = []
            for j in range(int(self.cfg["tries"])):
                way = n * (1.0 if j % 2 else -1.0) * rng.uniform(*cfg["reach"]) + u * rng.uniform(-0.5, 0.5)
                spots.append((p.x + way[0], p.y + way[1], yaw_to(-way) + rng.uniform(-0.3, 0.3), ANY_FLOOR))
            out.append((key, piece, spots))
        return out + [(s.key, s.piece, self._round(s)) for s in mine if not s.trade]

    def _round(self, s: Spot) -> list:
        """The positions to try for a spot, the nearest to it first: a little along the way and across it."""
        cfg, count = self.cfg[s.place], int(self.cfg["tries"])
        rng = self.rng("try", *s.key)
        u = np.sort(np.abs(rng.uniform(-1.0, 1.0, count))) * np.where(rng.random(count) < 0.5, -1.0, 1.0) * float(self.cfg["along"])
        v, turn = rng.random(count), rng.uniform(-1.0, 1.0, count) * math.radians(float(self.cfg["turn"]))
        x0, x1, y0, y1 = self.crowd.bounds(s.piece)
        if s.street < 0:                        # round a gate, a fountain or a kiosk: any way
            way = rng.uniform(0.0, 2 * math.pi)
            return [(s.x + 0.5 * u[j] * math.cos(way + j), s.y + 0.5 * u[j] * math.sin(way + j), s.yaw + turn[j], ANY_FLOOR)
                    for j in range(count)]
        st = self.plan.streets[s.street]
        d = np.clip(s.d + u, 0.5, max(0.5, st.line.length - 0.5))
        p, n = street_frame(st.line, d)
        ahead = 1.0 if rng.random() < 0.5 else -1.0
        corners = np.array([(x, y) for x in (x0, x1) for y in (y0, y1)])
        back = np.array([(corners @ (-math.sin(t), -math.cos(t))).max() for t in turn])   # how far its box reaches behind it
        behind = st.width / 2 - float(self.cfg["wall"]) - back                           # its back to the wall
        floors, ok = (WALK,), np.ones(count, dtype=bool)
        face = -n * s.side
        if s.place == "souk":
            off, floors = float(cfg["off"][0]) + v * (float(cfg["off"][1]) - float(cfg["off"][0])), (LANE,)
        elif s.place == "lane":
            off, floors = behind, (LANE,)
            ok[:] = st.width - float(self.cfg["wall"]) - (y1 - y0) >= float(cfg["passage"])
        elif s.place == "sidewalk":
            wide, _ = walk_extents(st, s.street, d, s.side, self.crowd.walks, self.crowd.walk_tree, self.d.surface_tree,
                                   self.crowd.design, self.crowd.min_carriage, self.crowd.inside(s.street))
            off = behind
            ok = np.nan_to_num(wide) - float(self.cfg["wall"]) - (y1 - y0) >= float(cfg["passage"])
        else:                                   # a promenade: among the strollers, its face to those who come
            face = np.stack([n[:, 1], -n[:, 0]], 1) * ahead - n * s.side * 0.6
            lo, hi = (float(o) for o in cfg["off"])
            off = lo + v * (hi - lo) + (st.width / 2 if s.place == "seafront" else 0.0)
        q = p + n * s.side * np.asarray(off)[:, None]
        return [(q[j, 0], q[j, 1], yaw_to(face[j]) + turn[j], floors) for j in range(count) if ok[j]]

    def _free(self, boxes: np.ndarray, tile, near: list, people: list, others: list) -> np.ndarray:
        """Is a box inside the tile, `clear` of all other people and off the way in front of each door?"""
        clear = float(self.cfg["clear"])
        out = shapely.contains_properly(tile.buffer(-clear / 2, join_style="mitre"), boxes)
        there = [Cand(0, (), p.piece, p.x, p.y, p.yaw) for p in people]
        taken = np.concatenate([self.crowd.boxes(there), self.crowd.boxes(others, env=True)])
        if len(taken):
            out[STRtree(taken).query(boxes, predicate="dwithin", distance=clear)[0]] = False
        doors = [Point(p.x - 0.5 * math.sin(p.yaw), p.y + 0.5 * math.cos(p.yaw)) for p in near
                 if self.kit.pieces[p.piece].category == "door"]
        if doors:
            out[STRtree(doors).query(boxes, predicate="dwithin", distance=float(self.cfg["door"]))[0]] = False
        return out
