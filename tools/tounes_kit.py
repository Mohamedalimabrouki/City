"""Make kits/tounes2: street objects from Ali's game Tounes Rush, at real size (22 December).

  .venv/bin/python tools/tounes_kit.py PLAY.html FOLDER

FOLDER holds copies of the game's `Workshop/source/things-*.js` and `Workshop/briefs/thing-view.js`; PLAY.html is a
build that knows them (`Workshop/build-hunt/play.html`). Nothing in the game's own folder is changed.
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

OUT = ROOT / "kits" / "tounes2"
# piece: (height in meters, tags). The game draws them larger than life.
PIECES = {
    "bambastand": (2.05, ["cart", "food", "bambalouni"]), "mattresses": (1.95, ["cart", "bedding"]),
    "moped": (1.55, ["moped", "vehicle", "flowers"]), "melons": (0.55, ["fruit", "watermelon"]),
    "hindi": (0.8, ["fruit", "prickly pear"]), "harissaday": (0.8, ["food", "harissa"]),
    "glibettes": (0.75, ["food", "sunflower seeds"]), "makroudh": (0.5, ["food", "pastry"]),
    "bread": (1.6, ["food", "tabouna"]), "strawhats": (1.6, ["hats"]), "camelsaddle": (0.75, ["leather", "camel"])}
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
    play, folder = sys.argv[1:3]
    with tempfile.TemporaryDirectory() as tmp:
        target = Path(tmp) / "things.json"
        subprocess.run(["node", str(ROOT / "tools" / "tounes_things.mjs"), play, folder, str(target)], check=True)
        things = json.loads(target.read_text())
    OUT.mkdir(parents=True, exist_ok=True)
    pieces = {}
    for name, (height, tags) in PIECES.items():
        part = soup(things[name], height)
        write_glb(OUT / f"{name}.glb", {"tr_std": part}, {"tr_std": MATERIAL}, name=name)
        lo, hi = part["pos"].min(0).round(3).tolist(), part["pos"].max(0).round(3).tolist()
        pieces[name] = {"file": f"{name}.glb", "category": "ground_prop", "anchor": "ground",
                        "size": np.subtract(hi, lo).round(3).tolist(), "triangles": len(part["idx"]) // 3, "tags": tags,
                        "source": f"streetThings.{name}", "bounds": {"min": lo, "max": hi}, "materials": ["tr_std"]}
        print(name, pieces[name]["size"], pieces[name]["triangles"])
    manifest = {"format": "citygen-kit/1", "source": "Tounes Rush Opus, wave of 22 December 2026", "units": "meters",
                "axes": "glTF: +Y up, front faces -Z, x along the wall, origin at the anchor",
                "materials": {"tr_std": MATERIAL}, "pieces": pieces}
    (OUT / "manifest.json").write_text(json.dumps(manifest, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
