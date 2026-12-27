"""The finer street models (mesh/models.py) stand exactly where the plain pieces stood."""
import copy

import numpy as np
import pytest

from citygen.config import load_config, load_style
from citygen.kit import LIT_CATEGORIES, make_kit
from citygen.mesh.models import MODELS, model_pieces

# triangles a piece may have: every one is stored once per tile and drawn up to thousands of times
BUDGET = {"awnings": 320, "benches": 520, "cafe_set": 900, "cats": 560, "fountains": 1600, "french_doors": 170,
          "grilles": 220, "house_doors": 340, "kiosks": 1100, "leafy_trees": 280, "pot_lemon": 700, "roof_gear": 300,
          "shop_cloth": 1000, "shop_copper": 1000, "shop_chechia": 1000, "shop_fruit": 1100, "shop_general": 800,
          "shop_perfume": 1000, "shop_pots": 1100, "shop_spices": 1000, "shutters": 150, "slab_balcony": 420,
          "slab_windows": 130, "street_lamp": 420}


@pytest.fixture(scope="module")
def kits():
    cfg = load_config()
    style = load_style(cfg["world"]["style"])
    plain = copy.deepcopy(style)
    plain["dressing"].pop("models")
    return make_kit(42, cfg, style), make_kit(42, cfg, plain), style


def test_every_model_keeps_the_box_of_the_piece_it_replaces(kits):
    """Parking, squares, cafes and windows read the boxes: a new model must move nothing."""
    new, old, style = kits
    made = {mod: module.pieces(42, style["dressing"]["models"][mod]) for mod, module in MODELS.items()}
    for mod, pieces in made.items():
        for name in pieces:
            a, b = new.pieces[name], old.pieces[name]
            assert np.abs(np.array(a.bounds) - np.array(b.bounds)).max() < 1e-3, name
            assert a.triangles <= BUDGET[mod], name
            assert (a.category, a.anchor) == (b.category, b.anchor)
            for mat, part in a.parts.items():
                assert mat in style["palette"] and np.isfinite(part["pos"]).all() and np.isfinite(part["nrm"]).all(), (name, mat)
    replaced = {name for pieces in made.values() for name in pieces}
    lit = {n + "_lit" for n in replaced}
    assert set(new.pieces) == set(old.pieces)
    wood = set(style["dressing"]["avenue_trees"]["wood"].values())   # stands where the light tree's own trunk stands
    for name in set(new.pieces) - replaced - lit - wood:              # every other piece is untouched
        a, b = new.pieces[name].parts, old.pieces[name].parts
        assert set(a) == set(b) and all(np.array_equal(a[m]["pos"], b[m]["pos"]) for m in a), name


def test_models_are_the_same_every_time_and_keep_their_night_glass(kits):
    new, old, style = kits
    a, b = (model_pieces(42, style["dressing"]["models"]) for _ in range(2))
    for name in a:
        p, q = (m if isinstance(m, dict) else m.gltf_parts() for m in (a[name], b[name]))
        assert set(p) == set(q) and all(p[m]["pos"].tobytes() == q[m]["pos"].tobytes() for m in p), name
        for glass in ("glass_dark", "lantern_glow"):   # the lit twins and night lamps need it in place: same width,
            if glass in old.pieces[name].parts and (glass == "lantern_glow" or old.pieces[name].category in LIT_CATEGORIES):
                was, now = (kit.pieces[name].parts[glass]["pos"] for kit in (old, new))     # height and front (-z)
                for edge in (lambda v: v[:, :2].min(0), lambda v: v[:, :2].max(0), lambda v: v[:, 2].min()):
                    assert np.abs(edge(was) - edge(now)).max() < 0.05, (name, glass)
