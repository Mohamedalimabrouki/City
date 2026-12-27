"""Make the kits that come from Ali's game Tounes Rush, at real size.

  .venv/bin/python tools/tounes_kit.py PLAY.html [tounes2 | tounes3 | tounes4] [OUT_FOLDER]

tounes2 (22 December): eleven street objects. tounes3 (25 December, version 19): animals, plants of the Medina, goods.
tounes4 (27 December, version 22): thirty-four street people, two coats each (city/characters.py places them).
PLAY.html is the game (version 19 or later); it is only read. Work on a copy when its own session is running.
"""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from citygen.mesh.gltf import write_glb  # noqa: E402

# piece: (height in meters, tags). The game draws them larger than life.
THINGS = {
    "bambastand": (2.05, ["cart", "food", "bambalouni"]), "mattresses": (1.95, ["cart", "bedding"]),
    "moped": (1.55, ["moped", "vehicle", "flowers"]), "melons": (0.55, ["fruit", "watermelon"]),
    "hindi": (0.8, ["fruit", "prickly pear"]), "harissaday": (0.8, ["food", "harissa"]),
    "glibettes": (0.75, ["food", "sunflower seeds"]), "makroudh": (0.5, ["food", "pastry"]),
    "bread": (1.6, ["food", "tabouna"]), "strawhats": (1.6, ["hats"]), "camelsaddle": (0.75, ["leather", "camel"])}
# piece: (name in the game, height in meters, category, tags); a number after an animal is its other coat
LIFE = {
    "donkey": ("animal the donkey of the mint", 1.5, "ground_prop", ["animal", "mint"]),
    "donkey_b": ("animal the donkey of the mint 1", 1.45, "ground_prop", ["animal", "mint"]),
    "goat": ("animal the goat and its straw hat", 1.1, "ground_prop", ["animal"]),
    "goat_b": ("animal the goat and its straw hat 1", 1.0, "ground_prop", ["animal"]),
    "sheep": ("animal sheep with a bow", 1.05, "ground_prop", ["animal"]),
    "hen": ("animal hen and her chicks", 0.5, "ground_prop", ["animal"]),
    "hen_b": ("animal hen and her chicks 1", 0.48, "ground_prop", ["animal"]),
    "rooster": ("animal the rooster of the crate", 0.95, "ground_prop", ["animal", "crate"]),
    "dog": ("animal the dog who runs along", 0.8, "cat", ["animal"]),
    "dog_b": ("animal the dog who runs along 3", 0.72, "cat", ["animal"]),
    "tortoise": ("animal the tortoise with the jasmine", 0.26, "cat", ["animal", "jasmine"]),
    "cat_cushion": ("animal the loaf of the blue cushion", 0.5, "pot", ["animal", "cat"]),
    "cat_family": ("animal the family in the flower pot", 0.8, "pot", ["animal", "cat", "flowers"]),
    "peacock": ("animal the peacock", 1.7, "ground_prop", ["animal"]),
    "gull": ("animal the gull with the bambalouni", 0.42, "ground_prop", ["animal", "sea"]),
    "basil": ("plant basil", 0.95, "pot", ["plant", "basil"]),
    "banana": ("plant banana", 1.95, "ground_prop", ["plant"]),
    "pomegranate": ("plant pomegranate", 1.75, "ground_prop", ["plant", "fruit"]),
    "lemonfan": ("plant lemonfan", 1.6, "ground_prop", ["plant", "fruit"]),
    "fig": ("plant fig", 2.2, "ground_prop", ["plant", "fruit", "cat"]),
    "bicycle": ("plant bicycle", 1.5, "ground_prop", ["plant", "bicycle", "flowers"]),
    "roses": ("plant roses", 1.15, "ground_prop", ["flowers", "copper", "rose water"]),
    "candles": ("candles", 0.6, "ground_prop", ["candles"]),
    "balghas": ("balghas", 0.6, "ground_prop", ["leather", "slippers"]),
    "octopuspots": ("octopuspots", 0.6, "ground_prop", ["sea", "pots"])}
# person: (name in the game, its two coats, tags); at the game's own size, which is a real one. Left out by Ali's ground
# rules: the tuba player and the drummer (instruments), the sunburnt tourist (laughs at a skin); and the boy whose flag
# is the real Tunisia's, not this country's.
PEOPLE = {
    "painter": ("painter", (0, 1), ["sea"]), "fisherman": ("fisherman", (0, 2), ["sea", "cat"]),
    "bambalouni_girl": ("bambalouni girl", (0, 1), ["child"]), "canary": ("lady of the canary", (0, 2), ["bird"]),
    "tea_boy": ("tea boy", (0, 3), ["cafe"]), "chechia_maker": ("chechia maker", (0, 2), ["trade"]),
    "coppersmith": ("coppersmith", (0, 1), ["trade"]), "student": ("student with books", (0, 3), []),
    "aunt": ("aunt of the bride", (0, 2), ["sweets"]), "archaeologist": ("archaeologist", (0, 3), []),
    "hannibal": ("little Hannibal", (0, 3), ["child", "costume"]), "guide": ("guide with umbrella", (0, 2), []),
    "petanque": ("petanque grandfather", (0, 1), []), "father": ("father and daughter", (0, 2), ["child"]),
    "supporter": ("football supporter", (0, 1), []), "mother": ("mother who dances", (0, 2), ["child"]),
    "jasmine_seller": ("jasmine seller", (0, 1), ["trade"]), "grandmother": ("grandmother in white", (0, 1), []),
    "girl_films": ("girl who films", (1, 2), []), "gladiator": ("small gladiator", (0, 1), ["child", "costume"]),
    "olive_farmer": ("olive farmer", (0, 1), ["trade"]), "popcorn": ("popcorn juggler", (0, 2), []),
    "camel_carrier": ("camel carrier", (0, 3), ["animal"]), "date_picker": ("date picker", (0, 2), ["trade"]),
    "melhfa": ("woman of the red melhfa", (0, 2), []), "boy_fennec": ("boy with a fennec", (0, 1), ["child", "animal"]),
    "straw_hat": ("woman of the high straw hat", (0, 3), []), "potter": ("potter with a tower", (0, 1), ["trade"]),
    "octopus": ("fisherman and octopus", (0, 1), ["sea"]), "diver": ("diver on dry land", (0, 1), ["sea"]),
    "kite": ("girl with a kite", (0, 1), ["child", "sea"]),
    "grandmother_dances": ("grandmother with two handkerchiefs", (0, 3), []),
    "headphones": ("girl with headphones", (0, 1), []), "man_cat": ("man with his cat", (0, 3), ["cat"])}
CROWD = {name + ("_b" if k else ""): (f"person {game}" + (f" {coat}" if coat else ""), None, "character", ["person", *tags])
         for name, (game, coats, tags) in PEOPLE.items() for k, coat in enumerate(coats)}
KITS = {"tounes2": ({n: (n, h, "ground_prop", t) for n, (h, t) in THINGS.items()}, "wave of 22 December 2026"),
        "tounes3": (LIFE, "version 19, 24 December 2026"),
        "tounes4": (CROWD, "version 22, 26 December 2026")}
MATERIAL = {"color": "#FFFFFF", "roughness": 0.9, "metallic": 0.0,
            "note": "matte, vertex-colored (COLOR_0 is linear, base color white)"}


def soup(thing: dict, height: float | None) -> dict:
    """One flat-shaded part: scaled to `height` (None: as in the game), standing on 0, centred, its front turned to -Z."""
    pos = np.concatenate([np.array(p["pos"], float) for p in thing["parts"].values()]).reshape(-1, 3)
    col = np.concatenate([np.array(p["col"], float) for p in thing["parts"].values()]).reshape(-1, 3)
    lo, hi = pos.min(0), pos.max(0)
    height = float(hi[1] - lo[1]) if height is None else height
    pos = (pos - [(lo[0] + hi[0]) / 2, lo[1], (lo[2] + hi[2]) / 2]) * height / (hi[1] - lo[1]) * [-1.0, 1.0, -1.0]
    tri = pos.reshape(-1, 3, 3)
    n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    size = np.linalg.norm(n, axis=1)
    keep = size > 1e-9                              # no triangle without a surface
    n = np.repeat(n[keep] / size[keep][:, None], 3, axis=0)
    col = np.clip(col.reshape(-1, 3, 3)[keep].reshape(-1, 3), 0.0, 1.0)
    return {"pos": tri[keep].reshape(-1, 3), "nrm": n, "uv": None,
            "col": np.concatenate([col, np.ones((len(col), 1))], axis=1), "idx": np.arange(len(n))}


def weld(part: dict) -> dict:
    """The same part with equal corners (place, normal, color) stored once, in the order they first come."""
    key = np.concatenate([part["pos"].round(5), part["nrm"].round(4), part["col"].round(4)], axis=1)
    _, first, back = np.unique(key, axis=0, return_index=True, return_inverse=True)
    order = np.argsort(first)
    rank = np.empty(len(order), int)
    rank[order] = np.arange(len(order))
    return {**part, **{k: part[k][first[order]] for k in ("pos", "nrm", "col")}, "idx": rank[back.ravel()]}


def main() -> None:
    play, kit = sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else "tounes3"
    folder = Path(sys.argv[3]) if len(sys.argv) > 3 else ROOT / "kits" / kit
    table, wave = KITS[kit]
    with tempfile.TemporaryDirectory() as tmp:
        target = Path(tmp) / "things.json"
        subprocess.run(["node", str(ROOT / "tools" / "tounes_things.mjs"), play, str(target)], check=True)
        things = json.loads(target.read_text())
    folder.mkdir(parents=True, exist_ok=True)
    pieces = {}
    for name, (source, height, category, tags) in table.items():
        part = soup(things[source], height)
        if kit in ("tounes2", "tounes3"):           # as they were first written
            write_glb(folder / f"{name}.glb", {"tr_std": part}, {"tr_std": MATERIAL}, name=name)
        else:                                       # half the size: 16-bit places, corners once, no stored flat normals
            part = weld(part)
            write_glb(folder / f"{name}.glb", {"tr_std": part}, {"tr_std": MATERIAL}, name=name, quantize=True, flat_angle=2.0)
        lo, hi = part["pos"].min(0).round(3).tolist(), part["pos"].max(0).round(3).tolist()
        pieces[name] = {"file": f"{name}.glb", "category": category, "anchor": "ground",
                        "size": np.subtract(hi, lo).round(3).tolist(), "triangles": len(part["idx"]) // 3, "tags": tags,
                        "source": source if " " in source else f"streetThings.{source}",
                        "bounds": {"min": lo, "max": hi}, "materials": ["tr_std"]}
        print(name, pieces[name]["size"], pieces[name]["triangles"])
    manifest = {"format": "citygen-kit/1", "source": f"Tounes Rush Opus, {wave}", "units": "meters",
                "axes": "glTF: +Y up, front faces -Z, x along the wall, origin at the anchor",
                "materials": {"tr_std": MATERIAL}, "pieces": pieces}
    (folder / "manifest.json").write_text(json.dumps(manifest, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
