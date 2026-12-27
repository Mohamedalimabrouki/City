"""The avenue trees (mesh/avenue_trees.py, city/avenue_trees.py): real crowns exactly where the light trees stand."""
import math
from dataclasses import replace
from types import SimpleNamespace

import numpy as np
import pytest
import shapely

from citygen.city.dressing import Dresser
from citygen.city.model import Tree, Walk
from citygen.config import load_config, load_style
from citygen.kit import Kit
from citygen.mesh.gltf import write_glb
from citygen.mesh.tile import instance_groups

LIGHT = {"tree_broadleaf": "tree_avenue", "tree_broadleaf_b": "tree_avenue_b", "tree_broadleaf_c": "tree_avenue_c"}


def small_city(finer: bool = True) -> SimpleNamespace:
    """The style, a kit of trees and the dresser of a plan with a boulevard, a far lane and a riverside walk."""
    cfg = load_config()
    style = load_style(cfg["world"]["style"])
    if not finer:
        del style["dressing"]["avenue_trees"]
    d = style["dressing"]
    kit = Kit(42, palette=style["palette"], trees=d["trees"], models={"leafy_trees": d["models"]["leafy_trees"]},
              avenue_trees=d.get("avenue_trees"))
    streets = [SimpleNamespace(kind=kind, width=width, line=shapely.LineString([(0, y), (300, y)]))
               for kind, width, y in (("boulevard", 14.0, 0.0), ("street", 6.0, 60.0))]
    walks = [Walk("riverside", shapely.box(0, 100, 300, 104), 4.0), Walk("sidewalk", shapely.box(0, 63, 300, 65), 2.0)]
    plan = SimpleNamespace(settlement=SimpleNamespace(key=0), streets=streets, walks=walks, buildings=[], districts=[])
    return SimpleNamespace(style=style, kit=kit, dresser=Dresser(SimpleNamespace(style=style, seed=42), plan, kit, None))


@pytest.fixture(scope="module")
def city():
    return small_city()


@pytest.fixture(scope="module")
def planted(city) -> list:
    """Placements as the tile makes them: trees on the boulevard, in the lane, in a yard, on the riverside."""
    spots = [(8.0 * k, y, kind) for y in (9.0, 64.0, 80.0, 102.0) for k, kind in
             enumerate(["broadleaf"] * 5 + ["palm", "olive"] + ["broadleaf"] * 5)]
    return [city.dresser.tree(k, Tree(x, y, kind, 6.0 + k % 5), 3.0 + 0.01 * k) for k, (x, y, kind) in enumerate(spots)]


def corners(city, p, leaves: bool = False) -> np.ndarray:
    """(N, 3, 3) the triangles of a placement in the world, x east, y north, z up; `leaves`: without the wood."""
    parts = city.kit.pieces[p.piece].parts
    v = np.concatenate([q["pos"][q["idx"]] for mat, q in parts.items() if not leaves or "leaf" in mat]) * p.scale
    c, s = math.cos(p.yaw), math.sin(p.yaw)
    return np.stack([p.x + c * v[:, 0] + s * v[:, 2], p.y + s * v[:, 0] - c * v[:, 2], p.z + v[:, 1]], axis=1).reshape(-1, 3, 3)


def test_the_same_trees_every_time(city, planted):
    again = small_city()
    names = [n for n in city.kit.pieces if n.startswith("tree_avenue")]
    assert len(names) == 8
    for name in names:
        a, b = city.kit.pieces[name].parts, again.kit.pieces[name].parts
        assert set(a) == set(b) and all(a[m][k].tobytes() == b[m][k].tobytes() for m in a for k in ("pos", "nrm", "col", "idx"))
    out = city.dresser.finer_trees(planted)
    assert out == again.dresser.finer_trees(planted)
    assert sorted(map(repr, city.dresser.finer_trees(planted[::-1]))) == sorted(map(repr, out))     # in any order


def test_nobody_moves_and_only_the_trees_people_walk_under_change(city, planted):
    out = city.dresser.finer_trees(planted)
    back = {new: old for old, new in LIGHT.items()}
    assert [replace(p, piece=back.get(p.piece, p.piece)) for p in out if "bough" not in p.piece] == planted
    changed = [p for p in out if p.piece in back]
    assert {p.y for p in changed} == {9.0, 102.0}                    # the boulevard and the riverside, not lane or yard
    assert len(changed) == sum(p.piece in LIGHT and p.y in (9.0, 102.0) for p in planted) == 20
    assert len(out) == len(planted) + 4 * len(changed)
    looks = [(p.piece, *(q.piece for q in out[k + 1:k + 5])) for k, p in enumerate(out) if p.piece in back]
    assert all(len(set(look[1:])) == 4 for look in looks) and len(set(looks)) >= 18       # a row is no row of copies
    plain = small_city(finer=False)                                  # without its table the light trees stay
    assert plain.dresser.finer_trees(planted) == planted and not any("avenue" in n for n in plain.kit.pieces)


def test_a_finer_tree_fills_the_box_of_the_light_one_and_keeps_its_shade(city, planted):
    table = city.style["dressing"]["avenue_trees"]
    for name in LIGHT:
        light = replace(planted[0], piece=name, yaw=0.0, scale=1.0)
        finer = city.dresser.finer_trees([light])
        assert finer[0] == replace(light, piece=LIGHT[name])
        old, new = corners(city, light), np.concatenate([corners(city, p) for p in finer])
        lo, hi = old.min(axis=(0, 1)), old.max(axis=(0, 1))
        assert (new.min(axis=(0, 1)) >= lo - 1e-3).all() and (new.max(axis=(0, 1)) <= hi + 1e-3).all()
        assert abs(new[..., 2].max() - hi[2]) < 0.05                                     # as tall
        old_leaf, new_leaf = corners(city, light, True), np.concatenate([corners(city, p) for p in finer[1:]])
        assert new_leaf[..., 2].min() > old_leaf[..., 2].min() - 1e-3                    # and no lower over the walk
        foot, trunk = old[old[..., 2] < light.z], corners(city, finer[0]).reshape(-1, 3)
        trunk = trunk[np.abs(trunk[:, 2] - light.z - table["trunk"][1][0]) < 0.01]       # the ring above the roots
        middle = [(v.min(axis=0) + v.max(axis=0))[:2] / 2 for v in (foot, trunk)]
        assert np.linalg.norm(middle[0] - middle[1]) < 0.1                               # the trunk stands where it stood
        shade = [shapely.union_all(shapely.polygons(leaf[..., :2])).area for leaf in (old_leaf, new_leaf)]
        assert shade[1] > 0.85 * shade[0]
        assert len(new) <= 1600


def test_a_tile_pays_little_for_them(city, tmp_path):
    names, palette = [*LIGHT], city.style["palette"]
    light = [replace(city.dresser.tree(0, Tree(4.0 * k, 9.0, "broadleaf", 8.0), 0.0), piece=names[k % 3]) for k in range(70)]
    groups = instance_groups(SimpleNamespace(kit=city.kit), city.dresser.finer_trees(light), 0.0, 0.0)
    assert sum(len(g["t"]) for g in groups) == 350
    assert write_glb(tmp_path / "trees.glb", {}, palette, instances=groups, quantize=True) <= 90_000
    assert {m for g in groups for m in g["parts"]} == {"ficus_leaf", "ficus_bark"} and palette["ficus_leaf"]["double_sided"]
    for g in groups:
        for part in g["parts"].values():
            assert np.isfinite(part["pos"]).all() and np.allclose(np.linalg.norm(part["nrm"], axis=1), 1.0, atol=1e-6)
            assert 0.0 < part["col"].min() and part["col"].max() <= 1.0 and part["uv"] is None
