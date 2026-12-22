"""Finer models for the pieces the streets repeat most (22 December): each stands in the box of the plain
piece it replaces, so nothing else in the city moves. Their numbers: `[dressing.models.<module>]`."""
from __future__ import annotations

from . import awnings, benches, cafe_set, cats, fountains, french_doors, grilles, house_doors, kiosks, leafy_trees, pot_lemon, roof_gear, shop_chechia, shop_cloth, shop_copper, shop_fruit, shop_general, shop_perfume, shop_pots, shop_spices, shutters, slab_balcony, slab_windows, street_lamp

MODELS = {"awnings": awnings, "benches": benches, "cafe_set": cafe_set, "cats": cats, "fountains": fountains, "french_doors": french_doors, "grilles": grilles, "house_doors": house_doors, "kiosks": kiosks, "leafy_trees": leafy_trees, "pot_lemon": pot_lemon, "roof_gear": roof_gear, "shop_chechia": shop_chechia, "shop_cloth": shop_cloth, "shop_copper": shop_copper, "shop_fruit": shop_fruit, "shop_general": shop_general, "shop_perfume": shop_perfume, "shop_pots": shop_pots, "shop_spices": shop_spices, "shutters": shutters, "slab_balcony": slab_balcony, "slab_windows": slab_windows, "street_lamp": street_lamp}


def model_pieces(seed: int, cfg: dict | None) -> dict:
    """{kit piece: its new mesh} for every module that has a table in the style."""
    out: dict = {}
    for name, module in MODELS.items():
        if cfg and name in cfg:
            out.update(module.pieces(seed, cfg[name]))
    return out
