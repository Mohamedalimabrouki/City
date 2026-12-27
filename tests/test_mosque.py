"""The mosques (citygen/mesh/mosque.py): limits, open portals, room for what hangs on the walls, the shapes from afar,
and the plain shapes without the style's `[mosque]` table."""
import dataclasses
import functools
import math

import numpy as np
import pytest
import shapely
from shapely.geometry import Polygon

from citygen.city import plan_city
from citygen.city.medina import mosque_complex
from citygen.city.model import Building
from citygen.config import load_config, load_style
from citygen.mesh.builder import MeshBuilder, rectangle
from citygen.mesh.mosque import Site, _flight, _portals, mosque_far, mosque_group, mosque_lamps, mosque_mesh, mosque_table
from citygen.mesh.mosque_lamp import pieces

STYLE = load_style("maghreb")
CFG = mosque_table(STYLE)
QIBLA = math.radians(90.0 - STYLE["qibla_bearing"])


def _ground(x, y):
    return 40.0 + 0.06 * np.asarray(x) - 0.03 * np.asarray(y)


def _great(width, hall, court, tower) -> list:
    return mosque_complex(300.0, 200.0, QIBLA, width, hall, court, tower, 0, "")[0]


def _small() -> list:
    """A quarter's mosque at its largest (`neighborhood_mosques`), two corners of its hall cut by the lot's edge."""
    u, v = np.array([math.cos(QIBLA), math.sin(QIBLA)]), np.array([-math.sin(QIBLA), math.cos(QIBLA)])
    at = [np.array([300.0, 200.0]) + s * v + d * u for s, d in
          ((-12, -12), (12, -12), (12, 11.2), (11.2, 12), (-7, 12), (-12, 7), (10.2, -10.2))]
    top = {"side": 2.2, "height": 3.2, "material": "lime_white", "cap": "dome_green"}
    return [Building(Polygon(at[:-1]), "mosque_hall", 0, 6.5, "lime_white", "roof_white", 1,
                     domes=[(300.0, 200.0, 6.2, "dome_white")]),
            Building(rectangle(*at[-1], 3.6, 3.6, QIBLA), "minaret", 0, 26.0, "lime_white", "lime_white", 1, top=top)]


MOSQUES = {"capital": _great(62.0, 40.0, 30.0, (7.5, 42.0)), "village": _great(16.0, 13.0, 10.0, (4.0, 16.0)),
           "quarter": _small()}
MOST = {"capital": 14_000, "village": 6_000, "quarter": 1_800}         # triangles


@functools.lru_cache
def _drawn(name: str) -> dict:
    return _draw(MOSQUES[name])


def _draw(buildings, draw=mosque_mesh, group=None, **more) -> dict:
    """{kind: MeshBuilder} of a mosque, each building drawn apart as the tiles do."""
    out = {}
    for k, b in enumerate(buildings):
        out[b.kind] = MeshBuilder(origin=(300, 200))
        draw(out[b.kind], b, group or mosque_group(buildings, k), _ground, CFG, 42, **more)
    return out


def _faces(meshes: dict, keep=None) -> tuple:
    """The triangles (n, 3, 3) and corner normals of the materials `keep` (all) in world meters, z up."""
    tri, nrm = [], []
    for mb in meshes.values():
        for mat, part in mb.gltf_parts().items():
            if keep is None or mat in keep:
                idx = part["idx"].reshape(-1, 3)
                p, n = (np.stack([a[:, 0], -a[:, 2], a[:, 1]], axis=1) for a in (part["pos"], part["nrm"]))
                tri.append(p[idx] + mb.origin)
                nrm.append(n[idx])
    return np.concatenate(tri), np.concatenate(nrm)


@pytest.mark.parametrize("name", MOSQUES)
def test_a_mosque_is_the_same_each_time_and_keeps_its_limits(name):
    first, again = _drawn(name), _draw(MOSQUES[name])
    for kind, mb in first.items():
        a, b = mb.gltf_parts(), again[kind].gltf_parts()
        assert list(a) == list(b) and all(np.array_equal(a[m][key], b[m][key]) for m in a for key in a[m])
        assert set(a) <= set(STYLE["palette"])
    assert sum(mb.triangles for mb in first.values()) <= MOST[name]
    tri, nrm = _faces(first)
    outline = shapely.union_all([Polygon(b.footprint.exterior) for b in MOSQUES[name]])
    points = tri.reshape(-1, 3)
    out = shapely.distance(outline, shapely.points(points[:, :2]))
    assert 0.3 < out.max() <= 0.6                                     # people walk 1.5 m from the outline
    up = points[:, 2] - _ground(points[:, 0], points[:, 1])
    at_head = (out > 0.25) & (up < 2.3)                               # what stands out there stands on the ground
    _, spot = np.unique(np.round(points[at_head, :2], 2), axis=0, return_inverse=True)
    foot = np.full(spot.max() + 1, np.inf)
    np.minimum.at(foot, spot.reshape(-1), up[at_head])
    assert foot.max() < 0.0
    ring = shapely.get_coordinates(outline.exterior)
    assert tri[..., 2].min() < _ground(ring[:, 0], ring[:, 1]).min() - 0.5
    way = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    assert np.all((way * nrm.mean(axis=1)).sum(axis=1) > 0.0)         # no face looks the wrong way


def _hits(tri: np.ndarray, a, b) -> int:
    """How many triangles the way from a to b goes through."""
    a, way = np.asarray(a, float), np.asarray(b, float) - a
    e, f = tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]
    h = np.cross(way, f)
    det = (e * h).sum(axis=1)
    det = np.where(np.abs(det) < 1e-12, np.nan, det)
    s = a - tri[:, 0]
    q = np.cross(s, e)
    u, v, t = (s * h).sum(axis=1) / det, (q * way).sum(axis=1) / det, (f * q).sum(axis=1) / det
    with np.errstate(invalid="ignore"):
        return int(np.sum((u >= 0) & (v >= 0) & (u + v <= 1) & (t >= 0) & (t <= 1)))


@pytest.mark.parametrize("name", ["capital", "village"])
def test_one_walks_through_the_portals_into_the_court(name):
    tri, _ = _faces(_drawn(name))
    site = Site(mosque_group(MOSQUES[name], 0), _ground, CFG, 42)
    assert len(_portals(site)) == 2
    for s, w in _portals(site):
        sill, _, _, end = _flight(site, s, w)
        beside = [np.array([*site.fr.xy(s + w, d), site.floor + 1.0]) for d in (-1.5, site.wall + 0.3)]
        assert _hits(tri, *beside) == 2                               # the wall's two faces
        for up in (0.4, 1.9):                                         # knees and head, up the steps
            way = [(-1.5, sill), (0.3, sill), (end + 0.3, site.floor), (site.gallery + 0.8, site.floor)]
            points = [np.array([*site.fr.xy(s, d), z + up]) for d, z in way]
            assert [_hits(tri, a, b) for a, b in zip(points, points[1:])] == [0, 0, 0]


@pytest.mark.parametrize("name", ["capital", "village"])
def test_glass_lamps_hang_in_the_arches_round_a_court(name):
    group, (lamp,) = mosque_group(MOSQUES[name], 0), pieces(CFG).values()
    lamps, (tri, _), site = mosque_lamps(group[1], group, _ground, CFG, 42), _faces(_drawn(name)), Site(group, _ground, CFG, 42)
    assert lamp.triangles < 200 and lamps == mosque_lamps(group[1], group, _ground, CFG, 42) and 9 <= len(lamps) <= 40
    assert not pieces(None) and not mosque_lamps(group[1], group, _ground, {k: v for k, v in CFG.items() if k != "lamp"}, 42)
    low = -float(CFG["lamp"]["body"][0][1])
    side = sorted(round(float((np.array(p[:2]) - site.fr.o) @ site.fr.u), 2) for p in lamps)
    assert np.allclose(side, [-s for s in reversed(side)])                    # the same left and right
    for x, y, z, _, scale in lamps:
        hook = np.array([x, y, z])
        assert _hits(tri, hook - [0, 0, 0.08], hook + [0.01, 0.01, 0.1]) == 1       # the crown of its arch is right over it
        assert _hits(tri, hook - [0, 0, low * scale], hook - [0, 0, 0.08]) == 0 and z - low * scale > site.floor + 2.1


@pytest.mark.parametrize("name", MOSQUES)
def test_a_minaret_has_light_in_its_gallery(name):
    group = mosque_group(MOSQUES[name], 0)
    lamps, (tri, _), tower = mosque_lamps(group[2], group, _ground, CFG, 42), _faces(_drawn(name)), group[2].footprint
    assert len(lamps) == (4 if tower.area > 4.4 ** 2 else 1) and not mosque_lamps(group[0], group, _ground, CFG, 42)
    for x, y, z, yaw, scale in lamps:
        body = np.array([x, y, z - 0.85 * scale])
        assert tower.contains(shapely.Point(x, y)) and _hits(tri, body, body + [0, 0, 0.8 * scale]) == 0
        out = 9.0 * np.array([math.cos(yaw), math.sin(yaw), 0.0])
        assert _hits(tri, body, body + out) == 0                               # one sees it from outside, level with it ...
        assert _hits(tri, body, body + out - [0, 0, 3.0]) == 0                      # ... and from below


def test_a_gate_makes_room_for_what_hangs_on_its_wall():
    buildings = MOSQUES["capital"]
    site = Site(mosque_group(buildings, 0), _ground, CFG, 42)

    def leaves(meshes: dict) -> np.ndarray:
        return _faces({"hall": meshes["mosque_hall"]}, {CFG["door"]})[0].mean(axis=1)[:, :2]

    before = leaves(_drawn("capital"))
    side = before[(before - site.fr.o) @ site.fr.u > site.w / 2 - 1.0]
    d = (side - site.fr.o) @ site.fr.n
    spot = side[d < d.min() + 1.0].mean(axis=0)                       # the middle of the gate nearest the court
    after = leaves(_draw(buildings[:1], kept=[(*spot, 1.0, -math.inf)], group=mosque_group(buildings, 0)))
    assert len(after) == len(before)                                  # it stands elsewhere, it is not left out
    assert np.hypot(*(after - spot).T).min() > 1.0 and np.hypot(*(before - spot).T).min() < 0.6
    rope = (*site.fr.xy(-site.w / 2, 3.0), 0.6, site.ring_top + 1.0)       # its end on the court's side, too high
    raised = Site(mosque_group(buildings, 0), _ground, CFG, 42, [rope])
    assert raised.ring_top == site.ring_top + 1.0 and raised.hall_top == site.hall_top


@pytest.mark.parametrize("name", MOSQUES)
def test_the_far_shape_has_the_same_outline(name):
    near, far = _drawn(name), _draw(MOSQUES[name], mosque_far)
    assert sum(mb.triangles for mb in far.values()) < 300
    for kind in near:
        a, b = _faces({kind: near[kind]})[0], _faces({kind: far[kind]})[0]
        assert abs(a[..., 2].max() - b[..., 2].max()) < 2.2           # but for the balls on the domes
        for axis in (0, 1):
            assert abs(np.ptp(a[..., axis]) - np.ptp(b[..., axis])) < 1.2


def test_the_tiles_draw_them_and_without_the_table_the_plain_shapes_stay(monkeypatch):
    from citygen.build import camera_views
    from citygen.mesh.lod import build_lod
    from citygen.mesh.tile import TileContext, build_tile
    from citygen.world import generate_world
    world = generate_world(load_config(quick=True, overrides={"tiles": {"dressing": False, "textures": "off"}}))
    villages = (plan_city(world, s) for s in sorted(world.settlements, key=lambda s: s.population))
    plan = next(p for p in villages if any(b.kind == "mosque_hall" for b in p.buildings))
    c = next(b for b in plan.buildings if b.kind == "mosque_hall").footprint.centroid
    drawn, far = [], []
    for table in (True, False):
        style = world.style if table else {k: v for k, v in world.style.items() if k != "mosque"}
        tc = TileContext(dataclasses.replace(world, style=style), [plan])
        tile = int(c.x // tc.size), int(c.y // tc.size)
        drawn.append(build_tile(tc, *tile)[0])
        far.append(build_lod(tc, *tile, False))
        assert ("mosque" in camera_views(plan, tc.ground, style=style)) == table
        monkeypatch.setattr("citygen.mesh.tile.mosque_mesh", None)     # nobody may call them without the table
        monkeypatch.setattr("citygen.mesh.lod.mosque_far", None)
    assert drawn[0].has(CFG["screen"]) and not drawn[1].has(CFG["screen"])
    assert drawn[0].triangles - drawn[1].triangles > 2_000 and 0 < far[0].triangles - far[1].triangles < 300
