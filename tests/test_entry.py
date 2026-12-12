"""Street anchors, working clearances and the three detailed entry models."""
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
    for name, budget in (("door_blue_rich", 5500), ("lantern", 1400), ("pot_plant_b", 1500)):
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
