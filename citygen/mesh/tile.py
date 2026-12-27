"""3D tiles: everything inside one square of the world, written as one .glb file.

A tile holds terrain (colored by biome), water, country roads, and the
streets, buildings and trees of any planned city that reaches into it. Each
building and tree belongs to exactly one tile (the one holding its center),
so tiles can be loaded and unloaded independently without duplicates.
"""
from __future__ import annotations

import math
import os
from dataclasses import replace
from pathlib import Path

import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon, box
from shapely.geometry.polygon import orient
from shapely.ops import substring, unary_union
from shapely.strtree import STRtree

from ..city.bridges import follow, ribbon_near, road_bridges, stopped, widened
from ..city.covered import Covers
from ..city.crowd import tile_bytes
from ..city.dressing import Dresser, Placement, building_highs, ground_heights
from ..city.geo import frame, lines, polygons
from ..city.ground import STREET_LIFT, Ground, apron_cells, terrain_cells
from ..city.massing import inner_walls, massed, outline
from ..city.moorings import land_zone
from ..city.landmarks import KINDS as LANDMARKS
from ..city.roofs import RoofLayout, roof_layouts, roof_stream
from ..kit import make_kit
from ..noise import Fractal
from ..terrain import BIOME_MATERIAL, SEA, classify
from .bases import PLINTH_KINDS, Bases
from .bridges import bridge_meshes, guests
from .builder import (Foot, MeshBuilder, add_arch, add_battlement, add_cap, add_dome, add_draped_cap,
                      add_draped_caps, add_hip_roof, add_loft,
                      add_ribbon, add_sheet, add_skirt, add_walls, closed, extrude, rectangle, regular_polygon)
from .gates import KINDS as RAMPART_KINDS, ramparts_of
from .gltf import write_glb
from .landmarks import landmark_mesh
from .mosque import KINDS as MOSQUE_KINDS, kept_spots, mosque_group, mosque_lamps, mosque_mesh, mosque_table
from .station import forecourt_skirt, keep_off, rail_meshes, rail_zone, station_mesh
from .corniche import front_meshes
from .port import (armour_placements, breakwater_meshes, ground_masks, keep_zone, quay_placements, split_cells,
                   wall_meshes)
from .props import tree_mesh
from .textures import images_for
from .vaults import covered_meshes
from .water import fine_ground, land_tint, level_cells, rim_cells, rim_mesh, river_meshes, wall_cells

ROAD_LIFT = 0.34


class TileContext:
    """Spatial indexes over the world and its planned cities, shared by every tile of a build."""

    def __init__(self, world, plans):
        self.world = world
        self.terrain = world.terrain
        self.size = int(world.cfg["tiles"]["size"])
        self.step = float(world.cfg["tiles"]["terrain_step"])
        self.palette = world.style["palette"]
        self.roofs = world.style.get("roofs", {})
        self.plinths = world.style.get("plinth", {})
        self.landmarks = world.style.get("landmarks", {})
        self.mosques = mosque_table(world.style)
        self.station = world.style.get("station", {})
        self.road_lines = [LineString(r.coords) for r in world.roads]
        self.road_tree = STRtree(self.road_lines) if self.road_lines else None
        self.road_alone = {}                     # road index: its bridges and fords, on the first tile that asks
        self.road_decks = {}                     # the same, each sharing a crossing with a higher road on it
        self.road_stand = {}                     # what stands of them (`structures`)
        self.ribbons = list(world.carve.ribbons.values()) if world.carve is not None else []
        self.ribbon_tree = STRtree([r.line for r in self.ribbons]) if self.ribbons else None
        self.plans = plans
        self.ground = Ground(world, plans)
        self.city_area = unary_union([p.boundary for p in plans]) if plans else None
        parks = [d.polygon for p in plans for d in p.districts if d.kind == "park"]
        self.park_area = unary_union(parks) if parks else None
        for area in (self.city_area, self.park_area):
            if area is not None:
                shapely.prepare(area)
        # street dressing: doors, shops, goods, street life (city/dressing.py), drawn as instances
        self.dress = bool(world.cfg["tiles"].get("dressing", True))
        self.kit = make_kit(world.seed, world.cfg, world.style) if self.dress else None
        self.materials = self.kit.materials if self.kit else self.palette
        self.texture_mode = str(world.cfg["tiles"].get("textures", "shared"))
        self.texture_images = images_for(world.style, world.seed, self.texture_mode)
        tiles = world.cfg["tiles"]
        self.quantize = {"quantize": bool(tiles.get("quantize", False)),       # KHR_mesh_quantization (prompt 39)
                         "fine_edge": float(tiles.get("fine_edge", 0.0)),
                         "float_materials": tuple(tiles.get("float_materials", ())),
                         "flat_angle": float(tiles.get("flat_angle", 0.0))}
        self.tint = GroundTint(world.seed, world.style.get("ground_tint", {}))
        lod = tiles.get("lod", {})
        self.lod_cfg = lod if lod.get("enabled", False) else None   # lod1 tiles (prompt 40, mesh/lod.py)
        self.lod = None                          # built on the first lod1 tile (mesh/lod.lod_of)
        self.cities = []
        self.paint_trees = []
        self.covers = []                         # covered souks (prompt 31): one rule for mesher and dresser
        self.bases = []                          # the painted feet of old-town and village houses (mesh/bases.py)
        self.rail_zones = [rail_zone(p) for p in plans]   # the station's ground, kept clear (prompt 33)
        self.port_cfg = world.style.get("port", {})       # quays, breakwater, lighthouse (prompt 34)
        self.ports = [p.port for p in plans if getattr(p, "port", None) is not None]
        self.port_keep = [keep_zone(p.port) if getattr(p, "port", None) is not None else None for p in plans]
        self.prop_zones = [land_zone(p, self.port_cfg.get("props")) for p in plans]   # cranes, cargo, boats ashore
        self.ramparts = [ramparts_of(world, p, self.ground) for p in plans]   # old-town walls and gates, or None
        for p in plans:
            fps = [b.footprint for b in p.buildings]
            centers = shapely.get_coordinates(shapely.centroid(fps)) if fps else np.zeros((0, 2))
            trees = np.array([(t.x, t.y) for t in p.trees]) if p.trees else np.zeros((0, 2))
            street_tree = STRtree([s.line for s in p.streets]) if p.streets else None
            covers = Covers(world, p, self.ground)
            dresser = Dresser(world, p, self.kit, self.ground) if self.dress else None
            if dresser is not None:
                dresser._covers = covers
            self.covers.append(covers)
            self.bases.append(Bases(world, p, self.ground))
            self.cities.append((p, centers, trees, street_tree, dresser))
            paint = [m.polygon for m in getattr(p, "paint", ())]
            self.paint_trees.append(STRtree(paint) if paint else None)

    def height(self, x, y):
        return self.ground.height(x, y)

    def road_own(self, k: int) -> list:
        """The bridges and fords of road k by itself, those inside a city left to the city."""
        if k not in self.road_alone:
            area = self.city_area
            found = road_bridges(self.world, k, self.road_lines[k], self.ground, ROAD_LIFT, area)
            self.road_alone[k] = [b for b in found
                                  if area is None or not area.contains(b.axis.interpolate(0.5, normalized=True))]
        return self.road_alone[k]

    def rank(self, k: int) -> tuple:
        """Which road holds a crossing two share: the lowest of these, the widest, then the first."""
        return -self.world.roads[k].width, k

    def decks(self, k: int) -> list:
        """The bridges and fords of road k, each following (`follow`) the higher road on a crossing they share. Only ever
        reads `road_own` and higher roads, so it does not matter which tile asks first."""
        if k not in self.road_decks:
            self.road_decks[k] = [self.followed(k, b) for b in self.road_own(k)]
        return self.road_decks[k]

    def followed(self, k: int, b):
        least = float(self.world.style["bridges"]["share"])
        for j in sorted((j for j in self.near_roads(k, b) if self.rank(j) < self.rank(k)), key=self.rank, reverse=True):
            for host in self.decks(j):
                if host.deck.intersection(b.deck).area >= least:
                    b = follow(b, host, self.world.style["bridges"])
        return b

    def near_roads(self, k: int, b) -> list:
        """The other roads a deck of road k could touch, a parallel road's deck counted, not only its line."""
        reach = b.deck.buffer(0.5 * max(road.width for road in self.world.roads))
        return sorted(int(j) for j in self.road_tree.query(reach, predicate="intersects") if int(j) != k)

    def structures(self, k: int) -> list:
        """The bridges and fords that stand on road k (`Bridge.standing`), their parapets stopped at any road that crosses
        them (`stopped`): where a road forks off a deck, a rail stops at it. All roads' `decks`, in no order that matters."""
        if k not in self.road_stand:
            cfg = self.world.style["bridges"]
            self.road_stand[k] = []
            for deck in self.decks(k):
                b, twins = deck.standing(), self.twins(k, deck)
                if b is not None:
                    for road, twin in twins:
                        b = widened(b, twin, cfg)
                    self.road_stand[k].append(stopped(b, self.ribbons_over(k, b, [road for road, _ in twins]), cfg))
        return self.road_stand[k]

    def twins(self, k: int, deck) -> list:
        """[(road, its Bridge)]: the roads that run beside this deck and stand on its structure."""
        return [(j, c) for j in self.near_roads(k, deck) for c in self.decks(j) if c.twin == (k, deck.along)]

    def ribbons_over(self, k: int, b, leave: list) -> list:
        area = b.deck.buffer(1.0)
        got = [ribbon_near(self.road_lines[j], self.world.roads[j].width, self.decks(j), area)
               for j in self.near_roads(k, b) if j not in leave]
        return [ribbon for ribbon in got if ribbon is not None]


class GroundTint:
    """Large, soft brightness and warm/cool drift over the terrain, against texture repeats from the air.

    A pure function of world x, y (its own noise seeds), so both tiles at a shared edge give the
    same color and no seam shows. Values stay in (0, 1]: glTF multiplies base color x texture x
    COLOR_0, so the tint only darkens a little and cools or warms a little, never goes black.
    """

    def __init__(self, seed: int, cfg: dict):
        self.strength = float(cfg.get("brightness", 0.0))
        self.warmth = float(cfg.get("warmth", 0.0))
        octaves = int(cfg.get("octaves", 3))
        self.light = Fractal(seed, "ground_tint", float(cfg.get("wavelength", 400.0)), octaves)
        self.warm = Fractal(seed, "ground_tint_warmth", float(cfg.get("warm_wavelength", 900.0)), octaves)

    def __call__(self, x, y) -> np.ndarray:
        """(N, 3) linear RGB multipliers for world points x, y."""
        light = 1.0 - self.strength * np.clip(0.5 - self.light(x, y), 0.0, 1.0)
        t = np.clip(0.5 + self.warm(x, y), 0.0, 1.0)            # 1 = warm, 0 = cool
        rgb = np.stack([1.0 - self.warmth * (1.0 - t), np.full_like(t, 1.0 - self.warmth * 0.5),
                        1.0 - self.warmth * t], axis=-1)
        return rgb * light[..., None]


def tile_bounds(tc: TileContext, i: int, j: int) -> tuple:
    t = tc.size
    return i * t, j * t, (i + 1) * t, (j + 1) * t


def terrain_mesh(mb: MeshBuilder, tc: TileContext, x0: float, y0: float, corners: list = ()) -> float:
    """Height-field grid colored by biome (urban ground inside cities). Returns the lowest height.

    `corners`: dressers whose terrain-corner cache gets the grid's heights (doors and garden paths
    on open ground follow the drawn mesh, see Dresser.drawn).
    """
    s = tc.step
    n = int(round(tc.size / s))
    xs = x0 + np.arange(-1, n + 2) * s
    ys = y0 + np.arange(-1, n + 2) * s
    X, Y = np.meshgrid(xs, ys)
    Hu = tc.ground.uncut(X, Y)
    carve = tc.ground.carve
    rivers = None if carve is None else carve.sample(X, Y)
    He = tc.ground.cut(X, Y, Hu, rivers)
    for dresser in corners:
        dresser.seed_corners(int(round(xs[0] / s)), int(round(ys[0] / s)), He)
    H = He[1:-1, 1:-1]
    gx = (He[1:-1, 2:] - He[1:-1, :-2]) / (2 * s)
    gy = (He[2:, 1:-1] - He[:-2, 1:-1]) / (2 * s)
    nrm = np.stack([-gx, -gy, np.ones_like(gx)], axis=-1)
    nrm /= np.linalg.norm(nrm, axis=-1, keepdims=True)
    Xg, Yg = X[1:-1, 1:-1], Y[1:-1, 1:-1]
    pos = np.stack([Xg, Yg, H], axis=-1).reshape(-1, 3)
    nrm = nrm.reshape(-1, 3)
    uv = np.stack([pos[:, 0], -pos[:, 1]], axis=1)
    inner = np.arange(X.size).reshape(X.shape)[1:-1, 1:-1].ravel()
    col = land_tint(tc, pos[:, 0], pos[:, 1], None if rivers is None else rivers.take(inner))
    names, split = cell_materials(tc, Xg, Yg, H, gx, gy, s)
    fine, low = np.zeros(names.shape, dtype=bool), np.inf
    if carve is not None:
        apart = ground_masks(tc, X[:-1, :-1], Y[:-1, :-1], s)[1]
        fine, low = fine_ground(tc, X, Y, Hu, He, rivers.past.reshape(X.shape), names, apart, s, mb)
    rim = (rim_cells(tc, Xg, Yg, H) if carve is not None else fine) & ~split & ~fine
    land = names
    if carve is not None:
        slope = np.hypot(gx, gy)
        walls = wall_cells(tc, Hu[1:-1, 1:-1], H, slope) & ~split & ~fine
        if walls.any():                     # the land's own material, as it was before the valley was cut
            ux = (Hu[1:-1, 2:] - Hu[1:-1, :-2]) / (2 * s)
            uy = (Hu[2:, 1:-1] - Hu[:-2, 1:-1]) / (2 * s)
            land = np.where(walls, cell_materials(tc, Xg, Yg, Hu[1:-1, 1:-1], ux, uy, s)[0], names)
            rim |= walls
    cols = n + 1
    iy, ix = np.meshgrid(np.arange(n), np.arange(n), indexing="ij")
    v00 = iy * cols + ix
    quads = np.stack([v00, v00 + 1, v00 + cols + 1, v00 + cols], axis=-1)
    plain = ~split & ~fine & ~rim
    for mat in np.unique(names[plain]):
        q = quads[(names == mat) & plain]
        tris = np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]])
        used, remap = np.unique(tris, return_inverse=True)
        mb.add(str(mat), pos[used], nrm[used], uv[used], remap.reshape(-1, 3), col[used])
    if rim.any():
        rim_mesh(mb, tc, quads[rim], pos, nrm, uv, land, n, slope)
    if split.any():
        split_cells(mb, tc, Xg[:-1, :-1][split], Yg[:-1, :-1][split], names[split], s)
    level_cells(mb, tc, Xg, Yg, Hu[1:-1, 1:-1], s)
    return min(float(H.min()), low)


def cell_materials(tc: TileContext, Xg, Yg, H, gx, gy, s: float) -> tuple:
    """(material of each terrain cell, cells a quay wall crosses) for the grid nodes Xg, Yg with heights H and
    gradients gx, gy, `s` m apart: the biome, urban ground inside cities, grass in parks, paving on quay aprons
    (prompt 34). The crossed cells are drawn apart (`split_cells`). Shared by the full and the lod1 terrain."""
    hc = (H[:-1, :-1] + H[1:, :-1] + H[:-1, 1:] + H[1:, 1:]) / 4
    xc, yc = Xg[:-1, :-1] + s / 2, Yg[:-1, :-1] + s / 2
    slope = np.hypot((gx[:-1, :-1] + gx[1:, 1:]) / 2, (gy[:-1, :-1] + gy[1:, 1:]) / 2)
    biome = classify(hc, slope, tc.terrain.moisture(xc, yc, hc))
    names = np.array(BIOME_MATERIAL, dtype=object)[biome]
    names[biome == SEA] = "beach"
    if tc.city_area is not None:
        urban = shapely.contains_xy(tc.city_area, xc, yc) & (biome != SEA)
        names[urban] = "urban_ground"
        if tc.park_area is not None:
            names[urban & shapely.contains_xy(tc.park_area, xc, yc)] = "grass"
    split = np.zeros(names.shape, dtype=bool)
    if tc.ports:                       # quays (prompt 34): paving on the aprons; cells a wall crosses drawn apart
        apron, split = ground_masks(tc, Xg[:-1, :-1], Yg[:-1, :-1], s)
        names[apron] = "quay"
    return names, split


def water_mesh(mb: MeshBuilder, x0, y0, x1, y1) -> None:
    pos = np.array([[x0, y0, 0.0], [x1, y0, 0.0], [x1, y1, 0.0], [x0, y1, 0.0]])
    uv = np.stack([pos[:, 0], -pos[:, 1]], axis=1)
    mb.add("water", pos, np.tile([0.0, 0.0, 1.0], (4, 1)), uv, [[0, 1, 2], [0, 2, 3]])


def road_meshes(mb: MeshBuilder, tc: TileContext, tile) -> None:
    if tc.road_tree is None:
        return
    for k in tc.road_tree.query(tile, predicate="intersects"):
        road = tc.world.roads[int(k)]
        line = tc.road_lines[int(k)]
        piece = line.intersection(tile)
        if tc.city_area is not None:
            piece = piece.difference(tc.city_area)
        decks = tc.decks(int(k))
        for seg in lines(piece):
            start = line.project(Point(seg.coords[0]))
            for part, deck in road_parts(seg, line, start, decks):
                begin = line.project(Point(part.coords[0]))
                if deck is None:
                    add_ribbon(mb, shapely.segmentize(part, 8.0).coords, road.width, tc.height, ROAD_LIFT, "asphalt", begin)
                else:
                    add_ribbon(mb, deck_coords(deck, part), road.width, deck.at, 0.0, deck_surface(deck), begin)


def road_parts(seg, line, start: float, decks: list) -> list:
    """[(piece of `seg`, its Bridge or None)], `seg` being the part of road `line` from `start` on."""
    end = start + seg.length
    inside = [b for b in decks if b.along < end and b.along + b.axis.length > start]
    if not inside:
        return [(seg, None)]
    out, here = [], start
    for b in inside:
        lo, hi = max(b.along, start), min(b.along + b.axis.length, end)
        if lo > here + 0.01:
            out.append((substring(line, here, lo), None))
        for a, c in b.shown():
            a, c = max(b.along + a, lo), min(b.along + c, hi)
            if c > a + 0.01:
                out.append((substring(line, a, c), b))
        here = hi
    if end > here + 0.01:
        out.append((substring(line, here, end), None))
    return out


def deck_coords(b, part) -> list:
    """The points of a ribbon on bridge `b` along `part` of its axis: its own, and one at each of the bridge's stations."""
    lo, hi = sorted(b.axis.project(Point(part.coords[i])) for i in (0, -1))
    s = b.s[(b.s > lo + 0.01) & (b.s < hi - 0.01)]
    vertices = np.array([b.axis.project(Point(c)) for c in shapely.segmentize(part, 8.0).coords])
    at = np.unique(np.concatenate([vertices, s]))
    return shapely.get_coordinates(shapely.line_interpolate_point(b.axis, at)).tolist()


def deck_surface(b) -> str:
    return "concrete" if b.kind == "ford" else "asphalt"


def street_meshes(mb: MeshBuilder, tc: TileContext, plan, street_tree, tile) -> None:
    if street_tree is None:
        return
    decks = {b.street: b for b in getattr(plan, "bridges", ())}
    for k in street_tree.query(tile, predicate="intersects"):
        st = plan.streets[int(k)]
        mat = st.surface or "asphalt"
        for seg in lines(st.line.intersection(tile)):
            if seg.length > 0.05 and int(k) in decks:
                add_ribbon(mb, deck_coords(decks[int(k)], seg), st.width, decks[int(k)].at, 0.0, mat,
                           st.line.project(Point(seg.coords[0])))
            elif seg.length > 0.05:
                add_ribbon(mb, shapely.segmentize(seg, 6.0).coords, st.width, tc.height,
                           STREET_LIFT.get(st.kind, 0.24), mat, st.line.project(Point(seg.coords[0])))


def paint_meshes(mb: MeshBuilder, tc: TileContext, plan, paint_tree, tile) -> None:
    """Painted lines and crossings owned by this tile, a few centimeters above the ribbon."""
    if paint_tree is None:
        return
    cfg = tc.world.style.get("streets", {})
    lift = float(cfg.get("paint_lift", 0.03))
    step = float(cfg.get("paint_step", 6.0))   # same spacing as the ribbon, so a long line never sinks into it
    caps, lifts = [], []
    for k in paint_tree.query(tile, predicate="intersects"):
        mark = plan.paint[int(k)]
        st = plan.streets[mark.street]
        z = STREET_LIFT.get(st.kind, 0.24) + lift
        for poly in polygons(mark.polygon.intersection(tile)):
            if poly.area > 0.005:
                caps.append(shapely.segmentize(poly, step))
                lifts.append(z)
    add_draped_caps(mb, caps, tc.height, "road_paint", lifts)   # one ground query for the whole tile


def deck_paint_meshes(mb: MeshBuilder, tc: TileContext, plan, tile) -> None:
    """The lines on a bridge's deck, on its own heights, a meter apart so they follow its crown."""
    lift = float(tc.world.style.get("streets", {}).get("paint_lift", 0.03))
    all_marks = getattr(plan, "deck_paint", ())
    for b in getattr(plan, "bridges", ()) if all_marks else ():
        marks = [m for m in all_marks if m.street == b.street]
        caps = [shapely.segmentize(poly, 1.0) for m in marks for poly in polygons(m.polygon.intersection(tile)) if poly.area > 0.005]
        add_draped_caps(mb, caps, b.at, "road_paint", [lift] * len(caps))


def walk_meshes(mb: MeshBuilder, tc: TileContext, plan, tile, street_tree=None) -> None:
    """Raised sidewalks and promenades owned by this tile (the tile holding their centroid).

    With `street_tree` (an STRtree over the street lines) each sidewalk triangle's paving runs
    along its nearest street: one walk piece wraps a block corner, so one direction would not do.
    """
    x0, y0, x1, y1 = tile.bounds
    step = float(tc.world.style.get("streets", {}).get("walk_step", 15.0))
    along = None if street_tree is None else (lambda x, y: street_directions(street_tree, x, y))
    for walk in getattr(plan, "walks", ()):
        c = walk.polygon.centroid
        if walk.kind == "seafront" or not (x0 <= c.x < x1 and y0 <= c.y < y1):   # mesh/corniche.py draws those
            continue
        whole = shapely.segmentize(orient(walk.polygon, sign=1.0), tc.ground.walk_step(walk.polygon, step))   # long blocks follow the ground
        for poly in polygons(whole):                       # GEOS may split a sliver in two
            add_draped_cap(mb, poly, tc.ground.walk_top, "sidewalk", along)
            for ring in (poly.exterior, *poly.interiors):
                pts = np.asarray(ring.coords)[:-1]
                top = tc.ground.walk_top(pts[:, 0], pts[:, 1])
                bottom = tc.height(pts[:, 0], pts[:, 1])
                add_skirt(mb, pts, top, bottom, "curb")


def apron_mesh(mb: MeshBuilder, tc: TileContext, b, street_tree=None) -> None:
    """The paved lot corner of a cut street corner (prompt 23): sidewalk paving on the triangles of
    `ground.apron_cells`, each corner at `Ground.apron_top` (what `Ground.surface` interpolates there, so
    doors, arcade pillars and trees stand on it), the paving rows along the nearest street, and a curb
    where it meets lower ground (not along the sidewalk, met at the same height, nor the building)."""
    walks = tc.ground.walk_tree
    for poly in polygons(b.apron):
        poly = orient(poly, sign=1.0)
        tri = apron_cells(poly, tc.ground.apron_cell)
        if len(tri):
            pts, inv = np.unique(tri.reshape(-1, 2), axis=0, return_inverse=True)
            z = tc.ground.apron_top(pts[:, 0], pts[:, 1])
            c = poly.representative_point()
            ux, uy = (street_directions(street_tree, [c.x], [c.y])[0] if street_tree is not None else (1.0, 0.0))
            uv = np.stack([pts[:, 0] * ux + pts[:, 1] * uy, pts[:, 0] * uy - pts[:, 1] * ux], axis=1)
            mb.add("sidewalk", np.column_stack([pts, z]), np.tile([0.0, 0.0, 1.0], (len(pts), 1)), uv,
                   np.asarray(inv).reshape(-1, 3))
        for ring in (poly.exterior, *poly.interiors):
            ends = np.asarray(ring.coords)[:, :2]
            ends = ends[np.r_[True, np.hypot(*np.diff(ends, axis=0).T) > 1e-9]]   # no repeated point
            if len(ends) < 4:
                continue
            mids = shapely.points((ends[:-1] + ends[1:]) / 2)
            curb = shapely.distance(b.footprint, mids) > 1e-3
            if walks is not None:
                curb[walks.query(mids, predicate="dwithin", distance=1e-3)[0]] = False
            top = tc.ground.apron_top(ends[:-1, 0], ends[:-1, 1])
            # the closed ring: add_skirt drops its closing point (np.allclose would also merge two open
            # ends a few centimeters apart, 7000 m from the origin)
            add_skirt(mb, ends, top, tc.height(ends[:-1, 0], ends[:-1, 1]), "curb", only=curb)


def path_meshes(mb: MeshBuilder, tc: TileContext, paths: list, drawn) -> None:
    """Paved paths from doors on open ground to the street, drawn by the tile owning their building,
    draped on the terrain mesh (`drawn`: `Ground.drawn` or the dresser's cached copy)."""
    cfg = tc.world.style.get("dressing", {}).get("paths", {})
    width, lift = float(cfg.get("width", 1.4)), float(cfg.get("lift", 0.04))
    for line in paths:
        add_ribbon(mb, line, width, drawn, lift, str(cfg.get("material", "sidewalk")))


def garden_meshes(mb: MeshBuilder, tc: TileContext, gardens: list, drawn) -> None:
    """Villa garden ground (prompt 24): each lot minus its house and paths, cut on the terrain mesh's
    triangles and draped on it (`drawn`) `[dressing.hedge] garden_lift` m up, in the `garden` material."""
    lift = float(tc.world.style.get("dressing", {}).get("hedge", {}).get("garden_lift", 0.02))
    for poly in gardens:
        tri = terrain_cells(poly, tc.step)
        if not len(tri):
            continue
        pts, inv = np.unique(tri.reshape(-1, 2), axis=0, return_inverse=True)
        z = np.asarray(drawn(pts[:, 0], pts[:, 1]), dtype=np.float64) + lift
        mb.add("garden", np.column_stack([pts, z]), np.tile([0.0, 0.0, 1.0], (len(pts), 1)),
               np.stack([pts[:, 0], -pts[:, 1]], axis=1), np.asarray(inv).reshape(-1, 3))


def street_directions(street_tree, x, y) -> np.ndarray:
    """(N, 2) unit direction of the nearest street line at each point (x east when undefined)."""
    pts = shapely.points(np.asarray(x, dtype=np.float64), np.asarray(y, dtype=np.float64))
    lines_ = street_tree.geometries[street_tree.nearest(pts)]
    d = shapely.line_locate_point(lines_, pts)
    length = shapely.length(lines_)
    a = shapely.get_coordinates(shapely.line_interpolate_point(lines_, np.maximum(d - 1.0, 0.0)))
    b = shapely.get_coordinates(shapely.line_interpolate_point(lines_, np.minimum(d + 1.0, length)))
    v = b - a
    n = np.hypot(v[:, 0], v[:, 1])
    return np.where(n[:, None] > 1e-9, v / np.maximum(n, 1e-9)[:, None], [1.0, 0.0])


LANDMARK_KINDS = frozenset(LANDMARKS)   # drawn by mesh/landmarks.py (prompt 32)
PAVED_KINDS = frozenset({"kasbah_ground", "station_forecourt"})   # open ground drawn as paving on the terrain
STATION_KINDS = frozenset({"station", "station_platforms"})   # drawn by mesh/station.py (prompt 33)


def building_mesh(mb: MeshBuilder, b, height_fn, roof: RoofLayout | None = None,
                  plinth: tuple[str, float] | Foot | None = None, frontage=None, roofs: list | None = None,
                  landmarks: dict | None = None, ground_z: np.ndarray | None = None) -> None:
    """One building. `roofs` ([(Mass, RoofLayout)], roofs.roof_layouts) draws a massed building (prompt
    23); otherwise `roof` is its one flat roof's layout. `frontage` is one bool per segment of
    `massing.outline(b)` (the footprint ring for a plain building): the walls that get the plinth, or the
    painted foot of an old-town house (`mesh/bases.py`). A cathedral or theatre (prompt 32) is drawn by
    `mesh/landmarks.py` with the style's `[landmarks]`.
    `ground_z`: the ground under its footprint ring, when the caller asked for many at once (`ring_heights`)."""
    if b.kind in LANDMARK_KINDS:
        landmark_mesh(mb, b, height_fn, landmarks or {})
        return
    high = building_walls(mb, b, height_fn, roof, plinth, frontage, roofs, ground_z)
    building_tops(mb, b, height_fn, high, roof, roofs)


def building_walls(mb: MeshBuilder, b, height_fn, roof: RoofLayout | None = None,
                   plinth: tuple[str, float] | Foot | None = None, frontage=None, roofs: list | None = None,
                   ground_z: np.ndarray | None = None) -> float:
    """The outer walls of `building_mesh` (from 0.6 m under the lowest ground of the footprint ring to the
    roof, or its parapet), as vertical quads; returns `high`, the highest ground of that ring (the
    interior's shell cuts its holes in these quads, prompt 48)."""
    fp = orient(b.footprint, sign=1.0)
    ring = np.asarray(fp.exterior.coords)
    ground = height_fn(ring[:, 0], ring[:, 1]) if ground_z is None else ground_z
    low, high = float(ground.min()), float(ground.max())
    z0, z1 = low - 0.6, high + b.height
    if roofs is not None and massed(b):
        _masses_walls(mb, b, roofs, z0, high, plinth, frontage)
        return high
    if roofs is not None:
        roof = roofs[0][1]
    parapet = b.roof_shape != "hip" and roof is not None and roof.band is not None
    extrude(mb, fp, z0, z1 + roof.height if parapet else z1, b.wall, None, z_ref=high, plinth=plinth,
            frontage=frontage)
    return high


def building_tops(mb: MeshBuilder, b, height_fn, high: float, roof: RoofLayout | None = None,
                  roofs: list | None = None, flat=None) -> None:
    """Everything of `building_mesh` above its outer walls: roofs, parapet copings, roof rooms, domes,
    roof machines, battlements and arched doors. `flat` draws each flat roof instead of `roof_mesh` (the
    interiors' roofs, prompt 49: the deck with its wells and hollow roof rooms)."""
    fp = orient(b.footprint, sign=1.0)
    z1 = high + b.height
    flat = roof_mesh if flat is None else flat
    if roofs is not None and massed(b):
        _masses_roofs(mb, b, roofs, high, flat)
        _roof_things(mb, b, high, next(m for m, _ in roofs if m.main).top + high)
        return
    if roofs is not None:
        roof = roofs[0][1]
    if b.roof_shape == "hip":
        cx, cy, length, width, angle = frame(fp)
        corners = np.asarray(rectangle(cx, cy, length, width, angle).exterior.coords)[:4]
        add_hip_roof(mb, corners, z1, 0.32 * width, b.roof)
    else:
        if (roof is None or roof.band is None) and b.roof:
            add_cap(mb, fp, z1, b.roof)
        flat(mb, b, roof, z1)
    for x, y, r, mat in b.domes:
        extrude(mb, regular_polygon(x, y, r, 12), z1, z1 + 0.18 * r, b.wall, None, z_ref=high)
        add_dome(mb, x, y, z1 + 0.18 * r, r, mat)
    if b.machines or (b.top and "x" in b.top):
        _roof_things(mb, b, high, z1)
    elif b.top:
        cx, cy, _, _, angle = frame(fp)
        side, h = b.top["side"], b.top["height"]
        extrude(mb, rectangle(cx, cy, side * 1.35, side * 1.35, angle), z1, z1 + 0.6,
                b.top["material"], b.top["material"], z_ref=high)
        extrude(mb, rectangle(cx, cy, side, side, angle), z1 + 0.6, z1 + h, b.top["material"],
                b.top["material"], z_ref=high)
        add_dome(mb, cx, cy, z1 + h, side * 0.5, b.top["cap"], height=side * 0.62)
    if b.battlement:
        bt = b.battlement
        add_battlement(mb, bt["chains"], z1, bt["breast"], bt["merlon"], bt["depth"], b.wall)
    if b.arches:
        arch_meshes(mb, b, height_fn, high)


def ring_heights(ground, buildings: list) -> list:
    """The ground under each building's footprint ring as `building_mesh` reads it, in one query for a
    whole tile: the height is a pure function of position, so the values are the same, only numpy's
    per-call overhead is saved."""
    rings = [np.asarray(orient(b.footprint, sign=1.0).exterior.coords) for b in buildings]
    if not rings:
        return []
    pts = np.concatenate(rings)
    h = np.asarray(ground.height(pts[:, 0], pts[:, 1]), dtype=np.float64)
    return np.split(h, np.cumsum([len(r) for r in rings])[:-1])


def arch_meshes(mb: MeshBuilder, b, height_fn, high: float) -> None:
    """A building's horseshoe-arched gates, doors and windows (prompt 30): a door stands on the ground at
    its spot, a window's sill is measured from the building's highest ground."""
    xy = np.array([(a[0], a[1]) for a in b.arches])
    ground = np.atleast_1d(height_fn(xy[:, 0], xy[:, 1]))
    for (x, y, yaw, width, height, sill, frame_w, mat), g in zip(b.arches, ground):
        z = float(g) if sill <= 0.0 else high + sill
        add_arch(mb, x, y, z, yaw, width, height, frame_w, mat)


def paving_mesh(mb: MeshBuilder, tc: TileContext, b) -> None:
    """Open ground paved and draped on the terrain mesh `b.height` m up (the kasbah's parade ground and
    courtyards, prompt 30), cut on the terrain's own triangles like the villa gardens."""
    tri = terrain_cells(b.footprint, tc.step)
    if not len(tri):
        return
    pts, inv = np.unique(tri.reshape(-1, 2), axis=0, return_inverse=True)
    z = np.asarray(tc.ground.drawn(pts[:, 0], pts[:, 1]), dtype=np.float64) + float(b.height)
    mb.add(b.roof, np.column_stack([pts, z]), np.tile([0.0, 0.0, 1.0], (len(pts), 1)),
           np.stack([pts[:, 0], -pts[:, 1]], axis=1), np.asarray(inv).reshape(-1, 3))


def _masses_walls(mb: MeshBuilder, b, roofs: list, z0: float, high: float, plinth, frontage) -> None:
    """A massed building's walls, drawn as one solid: the outer walls once round the footprint, each segment
    up to the tallest mass standing on it (one ring, so the texture runs on across a step and the plinth
    stays one course), and the walls where a taller mass rises over a neighbour or a terrace."""
    ms = [m for m, _ in roofs]
    tops = [high + m.top + (lay.height if lay.band is not None else 0.0) for m, lay in roofs]
    ring = outline(b)
    seg = _segment_tops(ring, ms, tops)
    for z in np.unique(seg):
        add_walls(mb, ring, z0, float(z), b.wall, high, plinth, frontage, only=seg == z)
    for hole in orient(b.footprint, sign=1.0).interiors:
        hr = np.asarray(hole.coords)
        hs = _segment_tops(hr, ms, tops)
        for z in np.unique(hs):
            add_walls(mb, hr, z0, float(z), b.wall, high, only=hs == z)
    for _k, mring, mask, lo, hi in inner_walls(b, [t - high for t in tops]):
        add_walls(mb, mring, high + lo, high + hi, b.wall, high, only=mask)


def _masses_roofs(mb: MeshBuilder, b, roofs: list, high: float, flat=None) -> None:
    """Every roof of a massed building: hip, or the deck, parapet and rooms of a flat one (`roof_mesh`)."""
    flat = roof_mesh if flat is None else flat
    for m, lay in roofs:
        z = high + m.top
        if m.shape == "hip":
            cx, cy, length, width, angle = frame(m.polygon)
            corners = np.asarray(rectangle(cx, cy, length, width, angle).exterior.coords)[:4]
            add_hip_roof(mb, corners, z, 0.32 * width, m.roof)
        elif lay.band is not None:
            flat(mb, b, lay, z, m.roof)
        else:
            add_cap(mb, m.polygon, z, m.roof)


def _segment_tops(ring: np.ndarray, ms: list, tops: list) -> np.ndarray:
    """Top of the outer wall on each segment of a closed ring: the tallest mass whose outline runs there."""
    a, c = ring[:-1, :2], ring[1:, :2]
    mid = shapely.points((a + c) / 2)
    out = np.full(len(a), -np.inf)
    for m, top in zip(ms, tops):
        on = shapely.distance(m.polygon.boundary, mid) < 1e-3
        out = np.where(on, np.maximum(out, top), out)
    return np.where(np.isfinite(out), out, max(tops))


def _roof_things(mb: MeshBuilder, b, high: float, z_roof: float) -> None:
    """What massing puts on the main roof: lift motor rooms (a box with a steel door) and a corner dome
    or turret (a drum and a dome). Water tanks on stands are kit pieces (Dresser._machines)."""
    for m in b.machines:
        if m["kind"] != "lift":
            continue
        z = high + float(m["z"])
        room = rectangle(m["x"], m["y"], m["length"], m["width"], m["angle"])
        extrude(mb, room, z, z + m["height"], b.wall, b.roof, z_ref=high)
        u = np.array([math.cos(m["angle"]), math.sin(m["angle"])])
        n = np.array([-u[1], u[0]])
        c = np.array([m["x"], m["y"]]) + n * (m["width"] / 2 + 0.02)
        _quad(mb, (*(c + u * 0.45), z + 0.02), (*(c - u * 0.45), z + 0.02), (*(c - u * 0.45), z + 2.0),
              (*(c + u * 0.45), z + 2.0), "iron")
    if b.top and "x" in b.top:
        t = b.top
        x, y, r, h = t["x"], t["y"], t["radius"], t["height"]
        extrude(mb, regular_polygon(x, y, r, 12), z_roof, z_roof + h, t["material"], None, z_ref=high)
        extrude(mb, regular_polygon(x, y, r + 0.12, 12), z_roof + h, z_roof + h + 0.18, "stone_frame",
                "stone_frame", z_ref=high)
        add_dome(mb, x, y, z_roof + h + 0.18, r + 0.05, t["cap"], height=t["rise"])


CLOTHS = ("cloth_1", "cloth_2", "cloth_3", "cloth_4", "cloth_5", "cloth_6")
FLAGS = ("awning_red", "awning_yellow", "awning_green", "awning_blue", "awning_cream")


def _quad(mb: MeshBuilder, a, b, c, d, mat: str) -> None:
    pos = np.array([a, b, c, d], dtype=np.float64)
    n = np.cross(pos[1] - pos[0], pos[3] - pos[0])
    n = n / max(np.linalg.norm(n), 1e-9)
    mb.add(mat, pos, np.tile(n, (4, 1)), np.zeros((4, 2)), [[0, 1, 2], [0, 2, 3]])


def roof_mesh(mb: MeshBuilder, b, layout: RoofLayout | None, z: float, roof: str | None = None) -> None:
    """The parapet coping, the stair room, the menzah and the roof deck of a flat roof (deck at z)."""
    if layout is None or layout.band is None:
        return
    roof = b.roof if roof is None else roof
    for poly in polygons(layout.inner):
        add_cap(mb, poly, z, roof)                         # the deck inside the parapet
    z_top = z + layout.height
    for band in polygons(layout.band):
        _coping(mb, b, band, z, z_top, roof)
    if layout.stair is not None:
        extrude(mb, layout.stair, z, z + layout.stair_height, b.wall, roof, z_ref=z)
        _opening(mb, layout.door, z + 0.02, z + layout.door_height, layout.door_width, "wood")
    if layout.menzah is not None:
        extrude(mb, layout.menzah, z, z + layout.menzah_height, b.wall, roof, z_ref=z)
        _opening(mb, layout.menzah_door, z + 0.02, z + layout.door_height, layout.door_width, "wood")
        for spot in layout.menzah_windows:
            _opening(mb, spot, z + 1.0, z + 1.8, 0.7, "glass_dark")


def _opening(mb: MeshBuilder, spot: tuple, z0: float, z1: float, width: float, mat: str) -> None:
    """A door or window panel just in front of a roof room's wall: spot = (x, y, outward yaw)."""
    x, y, yaw = spot
    half = width / 2
    t = np.array([-math.sin(yaw), math.cos(yaw)])       # along the wall
    c = np.array([x, y]) + np.array([math.cos(yaw), math.sin(yaw)]) * 0.02
    _quad(mb, (c[0] - t[0] * half, c[1] - t[1] * half, z0), (c[0] + t[0] * half, c[1] + t[1] * half, z0),
          (c[0] + t[0] * half, c[1] + t[1] * half, z1), (c[0] - t[0] * half, c[1] - t[1] * half, z1), mat)


def _coping(mb: MeshBuilder, b, band, z: float, z_top: float, roof: str | None = None) -> None:
    """The sloped top of one parapet band: from the building's ring at z_top down to the deck's ring at z.

    The outer face of the parapet is the building wall itself, drawn up to z_top, so only this
    coping strip is new geometry: 2 triangles per edge, which keeps a dense old town affordable.
    The band around a court has the deck outside it: its high ring is the court's (hole) ring.
    """
    band = orient(band, sign=1.0)
    outer = np.asarray(band.exterior.coords)[:, :2]
    holes = [np.asarray(h.coords)[:, :2] for h in band.interiors]
    outer = outer[:-1] if closed(outer) else outer
    holes = [h[:-1] if closed(h) else h for h in holes]
    roof = b.roof if roof is None else roof
    courts = [Polygon(h) for h in b.footprint.interiors]
    own = [any(Polygon(h).symmetric_difference(c).area < 1e-6 for c in courts) for h in band.interiors]
    if len(holes) != 1 or len(holes[0]) != len(outer):
        add_cap(mb, band, z_top, roof)                   # an outline the offset could not pair
        for hole, court in zip(band.interiors, own):     # a court's own walls already rise to the coping
            if not court:                                # a clockwise hole: the inner face looks at the deck
                add_walls(mb, hole.coords, z, z_top, b.wall, z)
        if own and all(own):             # the band around a court alone: the deck lies outside its ring
            add_walls(mb, band.exterior.coords, z, z_top, b.wall, z)
        return
    inner = holes[0][::-1]                               # same direction as the counter-clockwise outer ring
    k = int(np.argmin(((inner - outer[0]) ** 2).sum(axis=1)))
    z_in, z_out = (z_top, z) if own[0] else (z, z_top)   # around a court the deck is the outer ring
    add_loft(mb, np.roll(inner, -k, axis=0), z_in, outer, z_out, roof)


def span_mesh(mb: MeshBuilder, span, placements: list) -> None:
    """A sagging line between two walls, with laundry, flags or lanterns hanging from it."""
    a, b = np.array(span.a, dtype=float), np.array(span.b, dtype=float)
    d = b - a
    length = float(np.linalg.norm(d))
    if length < 0.5:
        return
    sag = 0.12 + 0.025 * length

    def at(dist: float) -> np.ndarray:
        t = dist / length
        p = a + d * t
        p[2] -= sag * 4 * t * (1 - t)
        return p

    pts = [at(t * length) for t in np.linspace(0.0, 1.0, 9)]
    mat, w = ("iron", 0.012) if span.kind == "cable" else ("rope", 0.016)
    side = np.cross(d, [0.0, 0.0, 1.0])
    side = side / max(np.linalg.norm(side), 1e-9) * w
    up = np.array([0.0, 0.0, w])
    for p0, p1 in zip(pts[:-1], pts[1:]):
        _quad(mb, p0 - side, p1 - side, p1 + side, p0 + side, mat)
        _quad(mb, p0 - up, p1 - up, p1 + up, p0 + up, mat)
    rng = np.random.default_rng(span.seed)
    drop = np.array([0.0, 0.0, 1.0])
    s = 0.4
    if span.kind == "laundry":
        while s < length - 0.5:
            cw, ch = rng.uniform(0.35, 0.75), rng.uniform(0.45, 0.95)
            if s + cw > length - 0.3:
                break
            p0, p1 = at(s), at(s + cw)
            p2, p3 = p1 - drop * ch, p0 - drop * ch
            add_sheet(mb, [[p0, p1, p2], [p0, p2, p3]], CLOTHS[int(rng.integers(len(CLOTHS)))])
            s += cw + rng.uniform(0.15, 0.6)
    elif span.kind == "bunting":
        k = 0
        while s < length - 0.4:
            p0, p1 = at(s), at(s + 0.3)
            add_sheet(mb, [[p0, p1, (p0 + p1) / 2 - drop * 0.34]], FLAGS[k % len(FLAGS)], 0.005)
            s += 0.42
            k += 1
    elif span.kind == "lanterns":
        s = 0.8
        yaw = math.atan2(d[1], d[0])
        while s < length - 0.5:
            p = at(s)
            placements.append(Placement(span.piece or "string_lantern", p[0], p[1], p[2], yaw, on_ground=False))
            s += span.step


def sabat_mesh(mb: MeshBuilder, span) -> None:
    """A sabat: a room built across an alley (or over an impasse's mouth) from wall to wall, the lane
    running under it; `span.depth` meters long along the lane."""
    a, b = np.array(span.a[:2], dtype=float), np.array(span.b[:2], dtype=float)
    across = b - a
    gap = float(np.hypot(*across))
    if gap < 0.5:
        return
    w = across / gap
    a, b = a - w * 0.3, b + w * 0.3   # sink the ends into both walls
    along = np.array([-w[1], w[0]]) * (span.depth / 2)
    floor, top = span.a[2], span.top
    outline = Polygon([a - along, b - along, b + along, a + along])
    extrude(mb, outline, floor, top, "lime_white", "roof_white")
    add_cap(mb, outline, floor, "lime_white", up=False)
    for sgn in (-1.0, 1.0):   # a beam under each edge and a small window on each face
        edge = along * sgn
        beam = Polygon([a + edge * 0.92, b + edge * 0.92, b + edge * 1.04, a + edge * 1.04])
        extrude(mb, beam, floor - 0.18, floor, "wood", "wood")
        mid = (a + b) / 2 + edge * 1.005
        z0, z1 = floor + 0.9, min(floor + 1.9, top - 0.3)
        if z1 - z0 > 0.4:
            half = w * min(0.45, gap * 0.2)
            _quad(mb, (*(mid - half), z0), (*(mid + half), z0), (*(mid + half), z1), (*(mid - half), z1), "glass_dark")


def street_frontage(ring, plan, walk_width: np.ndarray, street_tree, reach: float) -> np.ndarray:
    """One bool per exterior wall segment: True where the wall faces a street or its sidewalk.

    Party walls and block interiors stay plain, so the plinth costs bytes only where it can be
    seen. Distances are measured from the wall midpoint to the street center line, allowing for
    half the street plus the raised sidewalk on that street.
    """
    pts = np.asarray(ring, dtype=np.float64)[:, :2]
    if closed(pts):
        pts = pts[:-1]
    if len(pts) < 2 or street_tree is None:
        return np.zeros(max(len(pts), 0), dtype=bool)
    a, b = pts, np.roll(pts, -1, axis=0)
    mids = (a + b) / 2.0
    lo, hi = mids.min(axis=0) - reach, mids.max(axis=0) + reach
    mask = np.zeros(len(a), dtype=bool)
    for k in street_tree.query(box(lo[0], lo[1], hi[0], hi[1])):
        street = plan.streets[int(k)]
        gap = street.width / 2.0 + walk_width[int(k)] + 0.6
        mask |= shapely.distance(street.line, shapely.points(mids)) <= gap
    return mask


def frontage_inputs(plan) -> tuple:
    """(walk_width, reach) for `street_frontage`: the widest sidewalk of each street, and how far from a
    wall a street center line can still make it a frontage (the interior's shell uses them too)."""
    walk_width = np.zeros(len(plan.streets))
    for walk in getattr(plan, "walks", ()):
        if walk.kind == "sidewalk" and 0 <= walk.street < len(walk_width):
            walk_width[walk.street] = max(walk_width[walk.street], float(walk.width))
    reach = 0.6 + max((s.width / 2.0 + walk_width[k] for k, s in enumerate(plan.streets)),
                      default=0.0)
    return walk_width, reach


def build_tile(tc: TileContext, i: int, j: int) -> tuple:
    """Meshes of one tile, plus the dressing placements to draw as instances."""
    x0, y0, x1, y1 = tile_bounds(tc, i, j)
    tile = box(x0, y0, x1, y1)
    mb = MeshBuilder(origin=(x0, y0))
    dressers = [c[4] for c in tc.cities if c[4] is not None and c[0].boundary.intersects(tile)]
    if terrain_mesh(mb, tc, x0, y0, dressers) < 0.0:
        water_mesh(mb, x0, y0, x1, y1)
    river_meshes(mb, tc, tile)
    road_meshes(mb, tc, tile)
    bridge_meshes(mb, tc, tile)
    placements: list = []
    spans: list = []
    for ci, (plan, centers, trees, street_tree, dresser) in enumerate(tc.cities):
        zone = tc.rail_zones[ci]
        if zone is not None and zone.intersects(tile):      # the tracks run on past the city limit
            rail_meshes(mb, tc, plan, tile)
        port = getattr(plan, "port", None)
        harbor = port is not None and port.zone.intersects(tile)
        if harbor:                                          # quay walls and the breakwater lie past the city limit
            wall_meshes(mb, tc, port, tile)
            breakwater_meshes(mb, tc, port, plan, tile)
        if not plan.boundary.intersects(tile):
            if harbor:
                placements += quay_placements(tc, port, tile) + armour_placements(tc, port, plan, tile)
            if dresser is not None:
                placements += dresser.props(tile)             # boats at anchor past the city limit (prompt 35)
            continue
        street_meshes(mb, tc, plan, street_tree, tile)
        covered_meshes(mb, tc.covers[ci], tile, dresser is not None)
        paint_meshes(mb, tc, plan, tc.paint_trees[ci], tile)
        deck_paint_meshes(mb, tc, plan, tile)
        walk_meshes(mb, tc, plan, tile, street_tree)
        front_meshes(mb, tc, plan, tile, None if street_tree is None else
                     (lambda x, y: street_directions(street_tree, x, y)))   # the seafront promenade (prompt 36)
        walk_width, reach = frontage_inputs(plan)
        inside = (centers[:, 0] >= x0) & (centers[:, 0] < x1) & (centers[:, 1] >= y0) & (centers[:, 1] < y1)
        owned = np.nonzero(inside)[0]
        ramparts = tc.ramparts[ci]
        plain = [int(k) for k in owned if plan.buildings[int(k)].kind not in PAVED_KINDS | STATION_KINDS | LANDMARK_KINDS]
        under = dict(zip(plain, ring_heights(tc.ground, [plan.buildings[k] for k in plain])))
        feet = tc.bases[ci].feet(plain)
        hung: list = []                                         # lamps in the mosques' arches and galleries
        for k in owned:
            b = plan.buildings[int(k)]
            if b.kind in PAVED_KINDS:
                paving_mesh(mb, tc, b)
                if b.kind == "station_forecourt":
                    forecourt_skirt(mb, b, tc.ground.drawn)
                continue
            if b.kind in STATION_KINDS:                         # the railway station (prompt 33)
                station_mesh(mb, b, tc.height, tc.station, tc.world.seed)
                continue
            kind = plan.districts[b.district].kind
            frontage, plinth = None, feet.get(int(k))
            if plinth is None and b.kind in PLINTH_KINDS and kind in tc.plinths:
                spec = tc.plinths[kind]
                plinth = (str(spec["material"]), float(spec["height"]))
            if plinth is not None:
                frontage = street_frontage(outline(b), plan, walk_width, street_tree, reach)
            if b.kind in LANDMARK_KINDS:                       # the cathedral and the theatre (prompt 32)
                building_mesh(mb, b, tc.height, landmarks=tc.landmarks)
                continue
            roofs = roof_layouts(b, kind, roof_stream(tc.world.seed, plan.settlement.key, int(k)), tc.roofs)
            group = mosque_group(plan.buildings, int(k)) if tc.mosques and b.kind in MOSQUE_KINDS else (None,)
            if ramparts is not None and b.kind in RAMPART_KINDS:    # walls and towers with battlements (mesh/gates.py)
                ramparts.building(mb, int(k))
            elif group[0] is not None:                          # portals, arcades and relief (mesh/mosque.py)
                kept = kept_spots(dresser, street_tree, group)
                mosque_mesh(mb, b, group, tc.height, tc.mosques, tc.world.seed, kept, street_tree)
                if dresser is not None:
                    hung += [Placement("mosque_lamp", x, y, z, yaw, on_ground=False, scale=k)
                             for x, y, z, yaw, k in mosque_lamps(b, group, tc.height, tc.mosques, tc.world.seed, kept)]
            else:
                building_mesh(mb, b, tc.height, plinth=plinth, frontage=frontage, roofs=roofs, ground_z=under[int(k)])
            if dresser is not None:
                dresser.keep_roof(int(k), roofs)
            if b.apron is not None:
                apron_mesh(mb, tc, b, street_tree)
        if ramparts is not None:
            ramparts.gatehouses(mb, x0, y0, x1, y1)
        if dresser is not None:
            highs = building_highs(tc.ground, [plan.buildings[int(k)] for k in owned])
            paths: list = []
            gardens: list = []
            for k, high in zip(owned, highs):
                first = len(paths)
                placements += dresser.finished_building(int(k), float(high), paths)
                if plan.buildings[int(k)].kind == "villa":     # garden ground and hedges (prompt 24)
                    ground, hedges = dresser.garden(int(k), paths[first:])
                    placements += hedges
                    if ground is not None:
                        gardens.append(ground)
            path_meshes(mb, tc, paths, dresser.drawn)
            garden_meshes(mb, tc, gardens, dresser.drawn)
            if street_tree is not None:
                for k in street_tree.query(tile, predicate="intersects"):
                    spans += dresser.spans(int(k), tile)
                    placements += dresser.street_props(int(k), tile)
            placements += dresser.squares().placements(tile)     # benches, kiosks, fountains (prompt 26)
            placements += dresser.seafront().placements(tile)    # lamps, benches, railing on the corniche (prompt 36)
        if len(trees):
            inside = (trees[:, 0] >= x0) & (trees[:, 0] < x1) & (trees[:, 1] >= y0) & (trees[:, 1] < y1)
            ks = np.nonzero(inside)[0]
            if len(ks):
                xy, kept, away = (dresser.tree_spots(trees[ks]) if dresser is not None
                                  else (trees[ks], np.ones(len(ks), dtype=bool), np.zeros((len(ks), 2))))
                zs = np.atleast_1d(tc.ground.surface(xy[:, 0], xy[:, 1]))
                for k, (x, y), z, keep, aw in zip(ks, xy, zs, kept, away):
                    if not keep:                       # no room beside an arcade (prompt 22)
                        continue
                    t = plan.trees[int(k)]
                    t = replace(t, x=float(x), y=float(y)) if aw.any() else t
                    kit_tree = dresser.tree(int(k), t, float(z), aw) if dresser is not None else None
                    if kit_tree is not None:
                        placements.append(kit_tree)
                    else:
                        tree_mesh(mb, t, float(z))
        if dresser is not None:
            ground_heights(tc.ground, placements)
            placements[:] = dresser.under_roofs(placements)   # nothing pierces a souk roof (prompt 31)
        if dresser is not None and dresser.world.style.get("people"):     # people in the streets (prompt 29)
            placements += dresser.crowd().people(tile, placements, centers, tile_bytes(tc.kit, mb, placements))
        placements += hung                                  # after the crowd, which makes room for what a tile weighs
        if zone is not None:                                # nothing stands on the tracks (prompt 33)
            placements[:] = keep_off(placements, zone, tc.kit)
        if ramparts is not None:                            # nor in the stone of a city gate, no lamp before its arch
            placements[:] = ramparts.opened(placements, tc.kit, tile)
        if harbor:                                          # nothing in the sea or on the quay edge (prompt 34)
            placements[:] = keep_off(placements, tc.port_keep[ci], tc.kit)
            placements += quay_placements(tc, port, tile) + armour_placements(tc, port, plan, tile)
        if dresser is not None and getattr(plan, "props", None):   # boats, cranes and cargo (prompt 35): nothing
            ashore = tc.prop_zones[ci]                      # else stands where they stand on land
            if ashore is not None and ashore.intersects(tile):
                placements[:] = keep_off(placements, ashore, tc.kit)
            placements += dresser.props(tile)
    ground_heights(tc.ground, placements)
    for dresser in dressers:                                # last: nobody else sees the finer crowns
        placements[:] = dresser.finer_trees(placements)
    for span in spans:
        if span.kind == "sabat":
            sabat_mesh(mb, span)
        else:
            span_mesh(mb, span, placements)
    return mb, placements


def instance_groups(tc: TileContext, placements: list, x0: float, y0: float) -> list:
    """Placements grouped by piece, as glTF instance transforms local to the tile."""
    groups: dict = {}
    for p in placements:
        if tc.kit is not None and p.piece in tc.kit.pieces:
            groups.setdefault(p.piece, []).append(p)
    out = []
    for name, ps in sorted(groups.items()):
        t = np.array([(p.x - x0, p.z, -(p.y - y0)) for p in ps])
        half = np.array([p.yaw for p in ps]) / 2.0
        pitch = np.array([p.tilt for p in ps]) / 2.0          # yaw about up, after a tilt about the piece's z (glTF)
        sz, cz = np.sin(pitch), np.cos(pitch)
        r = np.stack([np.sin(half) * sz + 0.0, np.sin(half) * cz, np.cos(half) * sz + 0.0, np.cos(half) * cz], axis=1)
        sc = np.array([(p.scale * p.stretch, p.scale, p.scale) for p in ps])   # stretch: along the wall only
        out.append({"name": name, "parts": tc.kit.pieces[name].parts, "t": t, "r": r, "s": sc})
    return out


def texture_files(tc: TileContext, parts: dict, instances: list) -> list[str]:
    """Shared texture files one tile uses; the resume check (build.py) waits for them too."""
    if tc.texture_mode != "shared":
        return []
    names = set(parts)
    for inst in instances:
        names.update(inst["parts"])
    files = set()
    for name in names:
        texture = tc.materials.get(name, {}).get("texture")
        if texture and texture in tc.texture_images:
            files.add(tc.texture_images[texture]["uri"])
    return sorted(files)


def export_tile(tc: TileContext, i: int, j: int, folder: Path) -> dict:
    mb, placements = build_tile(tc, i, j)
    entry = write_tile(tc, i, j, mb, placements, folder)
    owed = guests(tc, i, j)
    if owed:
        entry["guests"] = owed
    if tc.lod_cfg is not None:
        from .lod import write_lod                     # imported here: mesh/lod.py builds on this module
        lod = write_lod(tc, i, j, folder, water=mb.has("water"))
        entry["lod1"] = lod
        entry["files"] = [*entry.get("files", []), lod["file"]]   # resume waits for the lod1 file too
    return entry


def write_tile(tc: TileContext, i: int, j: int, mb: MeshBuilder, placements: list, folder: Path) -> dict:
    """Write a built tile (`build_tile`) as tile_i_j.glb in `folder`; returns its index entry."""
    x0, y0, _, _ = tile_bounds(tc, i, j)
    instances = instance_groups(tc, placements, x0, y0)
    parts = mb.gltf_parts(fine=True)
    path = Path(folder) / f"tile_{i}_{j}.glb"
    part = path.with_name(path.name + ".part")   # renamed at the end: a half-written tile never counts as done
    size = write_glb(part, parts, tc.materials, translation=(x0, 0.0, -y0),
                     name=f"tile_{i}_{j}", extras={"i": i, "j": j, "x0": x0, "y0": y0}, instances=instances,
                     images=tc.texture_images, **tc.quantize)
    os.replace(part, path)
    unique = mb.triangles + sum(tc.kit.pieces[g["name"]].triangles for g in instances)
    drawn = mb.triangles + sum(len(g["t"]) * tc.kit.pieces[g["name"]].triangles for g in instances)
    entry = {"i": i, "j": j, "file": path.name, "x0": x0, "y0": y0, "triangles": unique,
             "drawn": drawn, "pieces": sum(len(g["t"]) for g in instances), "bytes": size}
    files = texture_files(tc, parts, instances)
    if files:
        entry["files"] = files
    return entry
