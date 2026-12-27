"""The old town's walls, towers and city gates as they are drawn (mesh/gates.py): a village of the quick world gets a
wall with three gates from the real planner, so tiles and far look run on it without planning a city (about 1 s)."""
import dataclasses
import math
from types import SimpleNamespace

import numpy as np
import pytest
import shapely
from shapely.geometry import LineString, Point

from citygen.city import plan_city
from citygen.city.geo import tangent_angle
from citygen.city.dressing import Placement
from citygen.city.ground import STREET_LIFT
from citygen.city.medina import ramparts
from citygen.city.model import Landmark, Street
from citygen.config import load_config, load_style
from citygen.mesh import lod, tile
from citygen.mesh.builder import MeshBuilder
from citygen.mesh.gates import KINDS, gate_view, ramparts_of
from citygen.mesh.lod import build_lod
from citygen.mesh.tile import TileContext, build_tile
from citygen.world import generate_world


class Slope:
    """A ground that rises by these shares to the east and to the north."""

    def __init__(self, east: float, north: float):
        self.east, self.north = east, north

    def height(self, x, y):
        return 500.0 + self.east * np.asarray(x, dtype=float) + self.north * np.asarray(y, dtype=float)

    surface = height


def _out(ring, p) -> np.ndarray:
    """The direction out of the town at a point of its edge."""
    a = tangent_angle(ring.exterior, p)
    n = np.array([-math.sin(a), math.cos(a)])
    return -n if ring.contains(Point(p.x + n[0], p.y + n[1])) else n


@pytest.fixture(scope="module")
def town():
    """(world, plan) of a walled village: three gates, a boulevard to the first, a lane that takes one tower of the
    second."""
    cfg = load_config(quick=True)
    cfg["tiles"].update(dressing=False, textures="off")
    world = generate_world(cfg)
    plan = plan_city(world, next(s for s in world.settlements if s.kind == "village" and s.radius < 70.0))
    ring = shapely.Polygon(plan.medina.exterior).simplify(8.0)
    side = ring.exterior.length / 3
    gates = [ring.exterior.interpolate((k + 0.31) * side) for k in range(3)]
    dc = world.style["district"]["medina"]
    n = [_out(ring, p) for p in gates]
    boulevard = Street("boulevard", 34.0, LineString([(p.x, p.y) for p in (
        Point(gates[0].x + d * n[0][0], gates[0].y + d * n[0][1]) for d in (20.0, 90.0))]))
    x, back = 0.5 * dc["gate_width"] + 3.3, 0.5 * dc["wall_thickness"]          # ends 2 cm before the wall's inner face
    lane = LineString([(gates[1].x + x * n[1][1] - d * n[1][0], gates[1].y - x * n[1][0] - d * n[1][1])
                       for d in (back + 20.0, back + 0.02)])
    walls = ramparts(None, ring, gates, 0, dc, [Street("lane", 3.0, lane)])
    marks = [Landmark("gate", f"Bab {k}", p.x, p.y) for k, p in enumerate(gates)]
    return world, dataclasses.replace(plan, medina=ring, buildings=plan.buildings + walls,
                                      streets=[*plan.streets, boulevard],
                                      landmarks=[m for m in plan.landmarks if m.kind != "gate"] + marks)


@pytest.fixture(scope="module")
def drawn(town):
    """Tiles and far look of the walled village: (context, {tile: (mesh, far mesh)})."""
    world, plan = town
    tc = TileContext(world, [plan])
    x0, y0, x1, y1 = (int(v // tc.size) for v in plan.medina.buffer(20.0).bounds)
    tiles = [(i, j) for i in range(x0, x1 + 1) for j in range(y0, y1 + 1)]
    return tc, {(i, j): (build_tile(tc, i, j)[0], build_lod(tc, i, j, False)) for i, j in tiles}


def _faces(mb: MeshBuilder, only=None) -> tuple:
    """(triangles (k, 3, 3), their stored normals)."""
    tri, nrm = [], []
    for name, (pos, n, _uv, tris, *_rest) in sorted(mb._parts.items()):
        if only is None or name in only:
            t = np.concatenate(tris)
            tri.append((np.concatenate(pos) + mb.origin)[t])
            nrm.append(np.concatenate(n)[t].mean(axis=1))
    return np.concatenate(tri), np.concatenate(nrm)


def _gate(works, g) -> MeshBuilder:
    mb = MeshBuilder()
    works.gatehouse(mb, g)
    return mb


def test_without_the_table_walls_and_towers_stay_plain_boxes(town, drawn, monkeypatch):
    world, plan = town
    seen = []                                       # what goes through the old functions, near and far

    def spy(module, name, which):
        old = getattr(module, name)
        monkeypatch.setattr(module, name, lambda *a, **k: (seen.append((name, a[which].kind)), old(*a, **k))[1])

    spy(tile, "building_mesh", 1), spy(lod, "solo_mesh", 3)
    key, (new, far) = next(iter(drawn[1].items()))
    twice = build_tile(drawn[0], *key)[0], build_lod(drawn[0], *key, False)
    assert seen and not {kind for _, kind in seen} & KINDS
    assert all(np.array_equal(_faces(a)[0], _faces(b)[0]) for a, b in zip((new, far), twice))      # the same again
    seen.clear()
    plain = dataclasses.replace(world, style={k: v for k, v in world.style.items() if k != "gates"})
    tc = TileContext(plain, [plan])
    assert tc.ramparts == [None] and gate_view(plan, tc.ground, plain.style) is None
    old, old_far = build_tile(tc, *key)[0], build_lod(tc, *key, False)
    ours = sorted(b.kind for b in plan.buildings if b.kind in KINDS
                  and (b.footprint.centroid.x // tc.size, b.footprint.centroid.y // tc.size) == key)
    assert len(ours) > 6
    for name in ("building_mesh", "solo_mesh"):
        assert sorted(kind for n, kind in seen if n == name and kind in KINDS) == ours
    count = [sum(len(t) for t in mb._parts["rampart"][3]) for mb in (old, new, old_far, far)]
    assert count[0] < 60 * len(ours) < count[1] and count[3] < 0.3 * count[1]
    assert not {"gate_pale", "gate_dark", "gate_stone"} & (set(old._parts) | set(old_far._parts))
    mine = {"rampart", "minaret_stone", "paving", "wood", "iron", "stud_black", "marble", "lantern_glow"}
    for name, (pos, *_rest) in old._parts.items():                    # and nothing else in the tile moved
        if name not in mine:
            assert np.array_equal(np.concatenate(pos), np.concatenate(new._parts[name][0])), name


def test_every_gate_stands_in_one_tile_and_within_its_budget(town, drawn):
    world, plan = town
    tc, tiles = drawn
    works = tc.ramparts[0]
    assert len(works.gates) == 3 and works.gates[0].design == "free"  # a boulevard leads to it
    assert {g.design for g in works.gates[1:]} == {"arch", "gallery"}
    assert "turret" in works.gates[1].sides and works.gates[2].sides == ("tower", "tower")
    again = ramparts_of(world, plan, tc.ground)
    each = [_gate(works, g) for g in works.gates]
    assert again.gates == works.gates and max(mb.triangles for mb in each) <= 1800
    assert max(_gate(works, g._replace(sides=("", ""))).triangles for g in works.gates) <= 1800    # no tower beside it
    assert np.array_equal(_faces(_gate(again, again.gates[1]))[0], _faces(each[1])[0])
    edge = works.gates[1].x                                           # a tile edge right through a gate's point
    left, right = MeshBuilder(), MeshBuilder()
    works.gatehouses(left, -1e6, -1e6, edge, 1e6), works.gatehouses(right, edge, -1e6, 1e6, 1e6)
    assert left.triangles == sum(mb.triangles for mb, g in zip(each, works.gates) if g.x < edge)
    assert left.triangles + right.triangles == sum(mb.triangles for mb in each)
    dark = [sum(len(t) for t in mb._parts["gate_dark"][3]) for mb in (*each, *(near for near, _ in tiles.values()))
            if "gate_dark" in mb._parts]
    assert sum(dark[:3]) == sum(dark[3:])                             # the tiles hold all of them, once


@pytest.mark.parametrize("east, north", [(0.0, 0.0), (0.09, -0.05), (-0.06, 0.1)])
def test_the_way_through_every_gate_is_free(town, east, north):
    # 5.0 m wide and 4.2 m high over the street, along the whole passage, on level and on sloping ground
    world, plan = town
    ground = Slope(east, north)
    works = ramparts_of(world, plan, ground)
    for g in works.gates:
        t, normals = _faces(_gate(works, g))
        x, y = ((t[..., :2] - (g.x, g.y)) @ np.array(v) for v in (g.u, g.n))
        street = ground.height(t[..., 0], t[..., 1]) + STREET_LIFT["souk"]
        side = shapely.polygons(np.stack([x, t[..., 2] - street], axis=2))
        way = shapely.box(-2.499, 0.01, 2.499, 4.2)
        cut = np.where(shapely.area(side) > 1e-9, shapely.area(shapely.intersection(side, way)) > 1e-6,
                       shapely.intersects(side, way))                 # faces along the street show as lines
        assert not cut.any(), (g.design, float(y[cut].min()))
        face = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])         # no empty triangle, none turned the wrong way
        size = np.linalg.norm(face, axis=1)
        assert size.min() > 1e-8 and ((face / size[:, None]) * normals).sum(axis=1).min() > 0.7
        assert t[..., 2].min() < ground.height(t[..., 0], t[..., 1]).min() + 0.3   # the feet reach the ground
        axis = LineString([(g.x + d * g.n[0], g.y + d * g.n[1]) for d in (-20.0, 20.0)])
        assert min(axis.distance(p) for p in works.piers()) > 2.5


def test_walls_follow_the_ground_on_the_plan_s_own_footprints(town):
    world, plan = town
    ground = Slope(0.05, 0.08)
    works = ramparts_of(world, plan, ground)
    height, course = world.style["district"]["medina"]["wall_height"], world.style["gates"]["course"]
    runs, towers, turrets = works._works
    levels = {r.walk for rs in runs.values() for r in rs}
    assert len(levels) > 3                                            # the slope makes steps
    for r in (r for rs in runs.values() for r in rs):
        xy = np.asarray(r.poly.exterior.coords)[:, :2]
        assert r.walk >= ground.height(xy[:, 0], xy[:, 1]).max() + height - 0.3      # never under the plan's height
        assert abs(r.walk / course - round(r.walk / course)) < 1e-6
    merlon = sum(world.style["gates"][k][i] for k, i in (("parapet", 0), ("merlon", 2)))
    for k, b in enumerate(plan.buildings):
        if b.kind in KINDS:
            mb = MeshBuilder()
            works.building(mb, k)
            t = _faces(mb)[0]
            assert shapely.contains_xy(b.footprint.buffer(0.45), t[..., 0], t[..., 1]).all()
            tall = [towers[k]] if k in towers else turrets.get(k, [])
            top = max([p.deck for p in tall] + [r.walk for r in runs.get(k, ())])
            assert abs(t[..., 2].max() - top - merlon) < 1e-6
            far = MeshBuilder()
            works.far_building(far, k, 0.3)
            assert abs(_faces(far)[0][..., 2].max() - top - merlon) < 0.6 and far.triangles < 0.35 * mb.triangles


def test_the_gate_camera_stands_outside_and_sees_the_arch(town, drawn):
    world, plan = town
    view = gate_view(plan, drawn[0].ground, world.style)
    cam, look = np.array(view["cam"]), np.array(view["look"])
    far, near = world.style["gates"]["view"][:2]
    assert near <= math.hypot(*(cam - look)[:2]) <= far + 0.2 and not plan.medina.contains(Point(cam[:2]))
    assert min(math.hypot(m.x - look[0], m.y - look[1]) for m in plan.landmarks if m.kind == "gate") < 0.2
    line = LineString([cam[:2], look[:2]])
    others = [b for b in plan.buildings if b.kind not in KINDS]
    assert not any(b.footprint.intersects(line) for b in others if not plan.medina.intersects(b.footprint))
    open_town = SimpleNamespace(buildings=others, landmarks=plan.landmarks, medina=plan.medina, trees=())
    assert gate_view(open_town, drawn[0].ground, world.style) is None      # a village without walls has no gates


def test_the_style_adds_at_most_three_colors():
    style = load_style("maghreb")
    named = {v for table in (style["gates"], *(v for v in style["gates"].values() if isinstance(v, dict)))
             for v in table.values() if isinstance(v, str)} | set(style["gates"]["house"]["tones"])
    assert named - {"round", "point"} <= set(style["palette"])
    assert len([k for k in style["palette"] if k.startswith("gate_")]) <= 3


def test_nothing_but_people_stands_on_the_way_to_a_gate(town):
    """The guided walk begins on that line, and one sees through the arch from afar."""
    world, plan = town
    walls, far = ramparts_of(world, plan, Slope(0.0, 0.0)), world.style["gates"]["axis"][0]
    piece = lambda category: SimpleNamespace(category=category, bounds=(np.full(3, -0.4), np.full(3, 0.4)))
    kit = SimpleNamespace(pieces={name: piece(name) for name in ("person", "goods", "lamp", "fountain")})
    for g in walls.gates:
        at = lambda name, d, x=0.0: Placement(name, g.x + d * g.n[0] - x * g.n[1], g.y + d * g.n[1] + x * g.n[0], 0.0, 0.0)
        near = [at("goods", 0.4 * far), at("lamp", 0.6 * far), at("fountain", 0.9 * far, 1.0)]
        kept = [at("person", 0.5 * far), at("goods", far + 1.0), at("lamp", 0.6 * far, 2.5)]
        assert walls.opened(near + kept, kit, Point(g.x, g.y).buffer(200.0)) == kept
