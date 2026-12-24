"""Make the kits that come from Ali's game Tounes Rush, at real size.

  .venv/bin/python tools/tounes_kit.py PLAY.html [tounes2 | tounes3] [OUT_FOLDER]

tounes2 (22 December): eleven street objects. tounes3 (25 December, version 19): animals, plants of the Medina, goods.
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
KITS = {"tounes2": ({n: (n, h, "ground_prop", t) for n, (h, t) in THINGS.items()}, "wave of 22 December 2026"),
        "tounes3": (LIFE, "version 19, 24 December 2026")}
MATERIAL = {"color": "#FFFFFF", "roughness": 0.9, "metallic": 0.0,
            "note": "matte, vertex-colored (COLOR_0 is linear, base color white)"}


def soup(thing: dict, height: float) -> dict:
    """One flat-shaded part: scaled to `height`, standing on 0, centred, its front turned to -Z."""
    pos = np.concatenate([np.array(p["pos"], float) for p in thing["parts"].values()]).reshape(-1, 3)
    col = np.concatenate([np.array(p["col"], float) for p in thing["parts"].values()]).reshape(-1, 3)
    lo, hi = pos.min(0), pos.max(0)
    pos = (pos - [(lo[0] + hi[0]) / 2, lo[1], (lo[2] + hi[2]) / 2]) * height / (hi[1] - lo[1]) * [-1.0, 1.0, -1.0]
    tri = pos.reshape(-1, 3, 3)
    n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    size = np.linalg.norm(n, axis=1)
    keep = size > 1e-9                              # no triangle without a surface
    n = np.repeat(n[keep] / size[keep][:, None], 3, axis=0)
    col = np.clip(col.reshape(-1, 3, 3)[keep].reshape(-1, 3), 0.0, 1.0)
    return {"pos": tri[keep].reshape(-1, 3), "nrm": n, "uv": None,
            "col": np.concatenate([col, np.ones((len(col), 1))], axis=1), "idx": np.arange(len(n))}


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
        write_glb(folder / f"{name}.glb", {"tr_std": part}, {"tr_std": MATERIAL}, name=name)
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
