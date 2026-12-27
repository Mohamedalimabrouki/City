"""The outside walls: the lime-wash image, its foot with the painted bases, and which house has which base."""
from types import SimpleNamespace

import numpy as np
import pytest
from shapely.geometry import box
from shapely.strtree import STRtree

from citygen.city.ground import STREET_LIFT
from citygen.city.model import Building
from citygen.config import load_style
from citygen.mesh import textures as T
from citygen.mesh.bases import Bases
from citygen.mesh.builder import Foot, MeshBuilder, extrude
from citygen.mesh.textures import BAND, EDGE, FEET, JOIN, UNDER, WASH

SEED = 42


@pytest.fixture(scope="module")
def style():
    return load_style("maghreb")


@pytest.fixture(scope="module")
def images(style):
    """{name: values 0-1} of the lime wash, its foot and the old plaster at 512 px, as the style draws them."""
    return {name: np.asarray(T.texture(name, SEED, {**T.spec_for(style, name), "pixels": 512}), dtype=float) / 255.0
            for name in ("limewash", "limewash_foot", "plaster")}


def linear(a: np.ndarray) -> np.ndarray:
    return np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4)


def row(image: np.ndarray, v: float) -> np.ndarray:
    """The image's colors `v` of its height down, between two rows; it repeats."""
    n = len(image)
    y = (v * n - 0.5) % n
    k = int(y)
    return image[k] * (1.0 - y + k) + image[(k + 1) % n] * (y - k)


# --- the images ---------------------------------------------------------------------

def test_the_wash_and_its_foot_are_the_same_for_a_seed():
    def make(seed):
        T._under.cache_clear()
        return [np.asarray(T.texture(name, seed, {"pixels": 64})) for name in ("limewash", "limewash_foot")]

    for a, again, other in zip(make(7), make(7), make(8)):
        assert np.array_equal(a, again) and not np.array_equal(a, other)


def test_the_wash_wraps_both_ways(images):
    wash, foot = images["limewash"], images["limewash_foot"]
    across = np.abs(np.diff(wash, axis=1)).mean(), np.abs(np.diff(wash, axis=0)).mean()
    assert np.abs(wash[:, 0] - wash[:, -1]).mean() < 1.4 * across[0]
    assert np.abs(wash[0] - wash[-1]).mean() < 1.4 * across[1]
    assert np.abs(foot[:, 0] - foot[:, -1]).mean() < 1.4 * np.abs(np.diff(foot, axis=1)).mean()


def test_the_wash_is_as_bright_as_the_plaster_and_has_no_blots(images):
    """The far tiles take a wall's average color, and a blot is what the eye meets again on a long wall."""
    wash, plaster = images["limewash"], images["plaster"]
    assert linear(wash).mean() == pytest.approx(linear(plaster).mean(), rel=0.02)
    assert np.array_equal(wash[:, :, 0], wash[:, :, 2])                         # neutral: the wall keeps its color

    def blot(a, meters):
        return np.abs(T._blur(a[:, :, 0], 0.15 / meters * len(a)) - a.mean()).max()

    assert blot(wash, WASH) < 0.012 < 0.03 < blot(plaster, 3.0)


def test_the_foot_goes_on_into_the_wall_above_it(images):
    """At JOIN m over the ground every band is the lime wash the wall goes on with, and it is dusty at the ground."""
    wash, foot, tall = images["limewash"], images["limewash_foot"], len(FEET) * BAND
    above = row(wash, -JOIN / WASH)
    ground = {}
    for k, kind in enumerate(FEET):
        line = (k + 1) * BAND - UNDER
        assert np.abs(row(foot, (line - JOIN) / tall) - above).mean() < 0.006, kind
        ground[kind], high = row(foot, line / tall).mean(axis=0), row(foot, (line - 0.6) / tall).mean(axis=0)
        assert ground[kind].mean() < above.mean() - 0.04, kind
        assert kind == "plain" or high.mean() < above.mean() - 0.04, kind       # the paint, or the stone
    assert ground["blue"][2] > ground["blue"][0] and ground["ochre"][0] > ground["ochre"][2]


def test_only_the_outside_walls_have_the_larger_images(style):
    walls = ("lime_white", "warm_white", "sand", "ochre")
    for name in walls:
        wall, foot = style["palette"][name], style["palette"][f"{name}_foot"]
        assert wall["texture"] == "limewash" and wall["texture_size"] == [WASH, WASH]
        assert foot["texture"] == "limewash_foot" and foot["texture_size"] == [WASH, len(FEET) * BAND]
        assert foot["color"] == wall["color"] and foot.get("roughness") == wall.get("roughness")
    for name in T.texture_names(style):
        assert T.spec_for(style, name)["pixels"] <= T.LARGE.get(name, T.PIXELS[-1]), name


@pytest.mark.slow  # the images at their own size: about 3 s; run with: python -m pytest -q -m slow
def test_the_images_are_small_files(style):
    size = {name: len(T.encoded(name, SEED, T.spec_for(style, name)).data) for name in T.image_names(style)}
    assert size["limewash"] + size["limewash_foot"] < 350_000 and size["stone"] + size["paving"] < 550_000
    assert sum(size.values()) < 1_700_000


# --- the bases ----------------------------------------------------------------------

HEIGHT = SimpleNamespace(height=lambda x, y: 5.0 + 0.08 * np.asarray(x) - 0.03 * np.asarray(y))


def quarter(style, more: int = 0, wall: str = "lime_white", kind: str = "medina") -> Bases:
    """The bases of a quarter of 12 x 8 houses, a hand apart, and `more` farther away."""
    prints = [box(6.3 * i, 9.3 * j, 6.3 * i + 6.0, 9.3 * j + 9.0) for j in range(8) for i in range(12)]
    prints += [box(200.0 + 9.0 * i, 0.0, 206.0 + 9.0 * i, 8.0) for i in range(more)]
    plan = SimpleNamespace(buildings=[Building(p, "house", 0, 6.8, wall, "roof_white", 2) for p in prints],
                           districts=[SimpleNamespace(kind=kind)], settlement=SimpleNamespace(key="capital"))
    return Bases(SimpleNamespace(style=style, seed=SEED), plan, HEIGHT)


def test_next_door_houses_have_different_bases(style):
    bases = quarter(style)
    got = bases.chosen()
    assert len(got) == 96 and {kind for kind, _, _ in got.values()} == set(FEET)
    prints = [b.footprint for b in bases.plan.buildings]
    pairs = [(i, j) for i, j in STRtree(prints).query(prints, predicate="dwithin", distance=0.5).T.tolist() if i < j]
    assert len(pairs) > 250 and sum(got[i][0] == got[j][0] for i, j in pairs) < 0.08 * len(pairs)
    assert "blue" not in {kind for kind, _, _ in quarter(style, wall="sand").chosen().values()}


def test_a_house_keeps_its_base_when_others_are_added(style):
    before, after = quarter(style).chosen(), quarter(style, more=9).chosen()
    assert len(after) == len(before) + 9 and {k: after[k] for k in before} == before


def test_other_quarters_and_other_walls_have_no_painted_base(style):
    assert quarter(style, kind="colonial").feet(range(96)) == {} == quarter(style, wall="cream").feet(range(96))
    assert set(style["plinth"]) == {"colonial", "modern", "residential", "suburb"}


def test_a_base_follows_the_street_and_turns_the_corner(style):
    bases = quarter(style)
    low, high = style["bases"]["height"]
    for k, foot in bases.feet(range(96)).items():
        house = bases.plan.buildings[k].footprint
        x, y = np.asarray(house.exterior.coords)[:-1].T
        assert np.allclose(foot.line, HEIGHT.height(x, y) + STREET_LIFT["alley"])
        assert low <= EDGE / foot.stretch <= high and foot.top == pytest.approx(JOIN / foot.stretch)
    k, foot = 0, bases.feet([0])[0]
    ring, z0, z1 = np.asarray(bases.plan.buildings[k].footprint.exterior.coords)[:-1], 3.0, 12.0
    mb = MeshBuilder()
    extrude(mb, bases.plan.buildings[k].footprint, z0, z1, "wall", None, z_ref=5.5, plinth=foot,
            frontage=[True, False, False, False])
    parts = mb.gltf_parts()
    assert set(parts) == {"wall", "lime_white_foot"} and isinstance(foot, Foot)
    area = {}
    for name, part in parts.items():
        a, b, c = np.moveaxis(part["pos"][part["idx"].reshape(-1, 3)], 1, 0)
        area[name] = np.linalg.norm(np.cross(b - a, c - a), axis=1).sum() / 2.0
    assert len(parts["lime_white_foot"]["idx"]) == 3 * 2 * 3                     # the street wall and the two beside
    assert sum(area.values()) == pytest.approx(30.0 * (z1 - z0))                 # no gap and nothing drawn twice
    line = {tuple(p): z for p, z in zip(ring.round(6), foot.line)}
    for name, start in (("lime_white_foot", foot.v), ("wall", 0.0)):             # glTF: x east, y up, -z north
        pos, uv = parts[name]["pos"].astype(float), parts[name]["uv"].astype(float)
        over = pos[:, 1] - np.array([line[tuple(p)] for p in np.column_stack([pos[:, 0], -pos[:, 2]]).round(6)])
        edge = np.isclose(over, foot.top, atol=1e-5)
        assert edge.sum() >= 6 and np.allclose(uv[edge, 1], start - JOIN, atol=1e-5)      # the same row of the wash
