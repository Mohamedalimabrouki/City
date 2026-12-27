"""Pictures of 3D pieces without a build, a browser or Blender: a few seconds and little memory.

  .venv/bin/python tools/look.py OUT.png PIECE ... [--around 35,145,0,90] [--above 14] [--size 420]

PIECE: a piece of the city's kit (`car_sedan_0`, `tounes4/potter`; `car_taxi*` takes all that start so) or a .glb file.
One row per piece, one column per look: degrees round the piece from its street side (90 = from its +x end, a car's nose) and
degrees above it. Prints the triangles, the size (x, height, depth) and the materials of each piece.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]


def city_pieces(words: list, folder: Path) -> list:
    """[(name, file, what to print)] of the kit pieces asked for."""
    from citygen.config import load_config, load_style
    from citygen.kit import make_kit
    from citygen.mesh.textures import spec_for, texture
    from shared_assets import Paint, painted, write_piece

    cfg = load_config()
    style = load_style(cfg["world"]["style"])
    kit = make_kit(42, cfg, style)
    out = []
    for word in words:
        names = sorted(n for n in kit.pieces if (n.startswith(word[:-1]) if word.endswith("*") else n == word))
        if not names:
            sys.exit(f"No piece {word} in the kit.")
        for name in names:
            piece = kit.pieces[name]
            paint = Paint({**style["palette"], **piece.materials} if getattr(piece, "materials", None) else style["palette"],
                          lambda t: texture(t, 42, spec_for(style, t)))
            file = folder / f"{len(out):03d}.glb"
            about = write_piece(file, *painted(piece.parts, paint))
            corners = sum(len(q["pos"]) for q in piece.parts.values())
            out.append((name, file, f"{about['triangles']} triangles, {corners} corners, {about['size']} m, "
                                    f"materials: {', '.join(sorted(piece.parts))}"))
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("out")
    ap.add_argument("pieces", nargs="+")
    ap.add_argument("--around", default="35,145,0,90")
    ap.add_argument("--above", type=float, default=14.0)
    ap.add_argument("--size", type=int, default=420)
    a = ap.parse_args()
    looks = [float(v) for v in a.around.split(",")]
    with tempfile.TemporaryDirectory() as folder:
        files = [(Path(p).stem, Path(p).resolve(), "") for p in a.pieces if p.endswith(".glb")]
        words = [p for p in a.pieces if not p.endswith(".glb")]
        rows = (city_pieces(words, Path(folder)) if words else []) + files
        job = Path(folder) / "job.json"
        job.write_text(json.dumps({"size": a.size, "files": [str(f) for _, f, _ in rows for _ in looks],
                                   "eyes": [[v, a.above] for _ in rows for v in looks]}))
        raw = subprocess.run(["node", str(ROOT / "tools/shared_pictures.mjs"), str(job)], check=True, capture_output=True).stdout
    step, sheet = 4 + a.size * a.size * 3, Image.new("RGB", (len(looks) * a.size, len(rows) * (a.size + 18)), "white")
    pen = ImageDraw.Draw(sheet)
    for i, (name, _, about) in enumerate(rows):
        print(f"{name}: {about}" if about else name)
        pen.text((6, i * (a.size + 18) + a.size + 3), f"{name}  {about.split(', materials')[0]}", fill="black")
        for k in range(len(looks)):
            at = (i * len(looks) + k) * step
            image = np.frombuffer(raw, np.uint8, step - 4, at + 4).reshape(a.size, a.size, 3)
            sheet.paste(Image.fromarray(image), (k * a.size, i * (a.size + 18)))
    sheet.save(a.out)
    print(a.out, sheet.size)


if __name__ == "__main__":
    main()
