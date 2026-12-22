"""Street anchors, working clearances and the detailed entry models."""
import numpy as np
import pytest

from citygen.config import load_config, load_style
from citygen.kit import make_kit
from citygen.mesh.entry import entry_pieces


@pytest.fixture(scope="module")
def entry():
    return make_kit(42, load_config(), load_style("maghreb"))


def test_entry_fits_the_existing_doorway(entry):
    gate, lamp, pot = (entry.pieces[n] for n in ("door_blue_rich", "lantern", "pot_plant_b"))
    assert gate.anchor == lamp.anchor == "wall" and pot.anchor == "ground"
    assert gate.bottom == pot.bottom == 0 and gate.top <= 2.58 and gate.width <= 3.011
    assert lamp.bottom >= -0.47 and lamp.width <= 0.34 and lamp.bounds[1][2] == 0
    assert "lantern_glow" in lamp.parts and lamp.bounds[0][2] >= -0.61
    assert pot.top < 0.66 and {"soil", "geranium_leaf", "geranium_red"} <= pot.parts.keys()
    for part in pot.parts.values():
        assert np.linalg.norm(part["pos"][:, [0, 2]], axis=1).max() < 0.35
    # Both panels span complete repeats of the pattern, from the lower edge to the cap.
    tile = gate.parts["entry_tile"]
    repeat = entry.materials["entry_tile"]["texture_size"]
    for uv in tile["uv"].reshape(-1, 4, 2):
        assert np.allclose(np.ptp(uv, axis=0) / repeat, [1, 3])


def test_entry_geometry_and_repeatability(entry):
    again = entry_pieces(42, load_style("maghreb")["dressing"]["entry"])
    budgets = {"door_blue_rich": 5500, "lantern": 1400, "pot_plant_b": 1500, "pot_prickly_pear": 3400,
               "hood_ceramic": 3600, "climber_entry": 18500, "window_jasmine": 3600, "entry_landing": 80,
               "entry_bell": 520, "entry_course": 50}
    budgets.update({f"door_{c}_rich": 5500 for c in ("green", "yellow", "brown", "red")})
    assert again.keys() == budgets.keys()
    for name, budget in budgets.items():
        piece = entry.pieces[name]
        assert piece.triangles <= budget
        parts = again[name].gltf_parts()
        assert parts.keys() == piece.parts.keys() <= entry.materials.keys()
        for mat, part in piece.parts.items():
            for key, values in part.items():
                if values is not None:
                    assert np.isfinite(values).all() and np.array_equal(values, parts[mat][key])
            idx = part["idx"].reshape(-1, 3)
            a, b, c = part["pos"][idx].transpose(1, 0, 2)
            face = np.cross(b - a, c - a)
            assert np.allclose(np.linalg.norm(part["nrm"], axis=1), 1)
            assert (np.sum(face * part["nrm"][idx].mean(axis=1), axis=1) > 1e-10).all(), mat
            if entry.materials[mat].get("texture"):
                assert part["uv"] is not None


def test_sister_gates_share_the_blue_gate_in_their_own_paint(entry):
    colors = load_style("maghreb")["dressing"]["entry"]["colors"]
    blue = entry.pieces["door_blue_rich"]
    assert len({board for board, _ in colors.values()}) == len(colors) == 5
    for name, (board, shadow) in colors.items():
        gate = entry.pieces[name]
        assert gate.triangles == blue.triangles and np.allclose(gate.bounds, blue.bounds)
        assert gate.parts.keys() - blue.parts.keys() <= {board, shadow}
        assert np.array_equal(gate.parts[board]["pos"], blue.parts["entry_cedar"]["pos"])


def test_garden_and_tread_fit(entry):
    pear, vine, sill, step = (entry.pieces[n] for n in
                              ("pot_prickly_pear", "climber_entry", "window_jasmine", "entry_landing"))
    assert pear.bottom == 0 and 1.3 < pear.top < 1.44
    for part in pear.parts.values():
        assert np.linalg.norm(part["pos"][:, [0, 2]], axis=1).max() < 0.32
    assert {"pear_ruby", "pear_gold", "pear_petal", "pear_spine"} <= pear.parts.keys()
    assert vine.bottom < 0 and vine.top > 3 and vine.bounds[0][0] > 0
    assert {"paper_pink", "paper_rose", "paper_carmine"} <= vine.parts.keys()
    assert sill.category == "wall_prop" and "glass_dark" not in sill.parts
    assert step.bottom < -0.095 and step.top < 0.15
    assert np.allclose(np.ptp(step.parts["entry_tile"]["uv"], axis=0) /
                       entry.materials["entry_tile"]["texture_size"], [9, 2])


def test_gate_clearances_and_original_placements(entry):
    from types import SimpleNamespace

    from citygen.city.dressing import Dresser, Facade, Placement

    style = load_style("maghreb")
    dresser = Dresser.__new__(Dresser)
    dresser.kit, dresser.cfg = entry, style["dressing"]
    dresser.world = SimpleNamespace(style=style)
    dresser.ground = SimpleNamespace(surface=lambda x, y: np.zeros_like(x))
    dresser.kinds = ["colonial"]
    b = SimpleNamespace(district=0, height=5., setback=None, steps=[])
    # Street to the north, so local +x is east. A full width wall and a low branch-free sill.
    wall = Facade(np.array([6., 0]), np.array([-6., 0]), np.array([0., 1.]), 12., 0, "street")
    front = (wall, np.zeros(2), "front", "door_blue_rich", 0.)

    def place(extra):
        out = [Placement("door_blue_rich", 0, 0, 0, 0, False), Placement("tounes/hood_canopy", 0, 0, 3, 0),
               Placement("tounes/pot_cactus", 1.4, 0.4, 0, 1.8),
               Placement("tounes/window_grille_blue", -3, 0, 2.5, 0, False), *extra]
        anchors = [(p.x, p.y, p.z, p.yaw) for p in out]
        dresser._entry_finish(front, b, 1.2, out)
        assert [(p.x, p.y, p.z, p.yaw) for p in out[:len(anchors)]] == anchors
        return [p.piece for p in out]

    names = place([])
    assert names[:4] == ["door_blue_rich", "hood_ceramic", "pot_prickly_pear", "tounes/window_grille_blue"]
    assert {"climber_entry", "window_jasmine", "entry_landing", "entry_bell"} <= set(names)
    assert names.count("entry_course") == 2
    assert "climber_entry" not in place([Placement("lantern", 1.25, 0, 2.6, 0, False)])
    dresser.ground.surface = lambda x, y: y * 0.4
    assert "entry_landing" not in place([])
