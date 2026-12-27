"""The shared folder of Ali's two projects: every 3D piece of his game Tounes Rush and of the city, with pictures.

  .venv/bin/python tools/shared_assets.py game PLAY.html     the game's pieces (PLAY.html is only read)
  .venv/bin/python tools/shared_assets.py city               the city's pieces, whole buildings and textures
  .venv/bin/python tools/shared_assets.py catalogue          pictures of what is new, catalogue.json, Catalogue.html
  .venv/bin/python tools/shared_assets.py sheet WORDS OUT.png   one picture of every piece whose name holds the words

Folder: ~/Desktop/Shared Assets (SHARED_ASSETS=/other/folder to change it). Each side writes only under its own name
(`From Tounes Rush/`, `From the City/`) and never touches a file it did not make; a .glb put there by hand joins the
catalogue. One format for all: glTF binary, meters, +Y up, the front looks to -Z, the origin under the middle of the
piece, one color per corner (COLOR_0, linear), flat faces without normals. Outside git: private, never published.
"""
from __future__ import annotations

import hashlib
import json
import multiprocessing
import os
import re
import struct
import subprocess
import sys
import tempfile
from datetime import date
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from citygen.mesh.gltf import accessor_array, hex_to_rgb, read_glb, srgb_to_linear, write_glb  # noqa: E402

SHARED = Path(os.environ.get("SHARED_ASSETS", Path.home() / "Desktop" / "Shared Assets"))
SIDES = {"game": "From Tounes Rush", "city": "From the City"}
PICTURE = 240                     # pixels of a picture's side
WORKERS = 3                       # processes at once: the Mac stays usable
MATERIALS = {"paint": {"color": "#FFFFFF", "roughness": 0.9}, "paint_smooth": {"color": "#FFFFFF", "roughness": 0.85},
             "glass": {"color": "#FFFFFF", "roughness": 0.2, "alpha": 1.0}}

# What Ali's ground rules of 26 December 2026 keep out of new work (Tounes Rush Opus/Docs/Ground rules - my creative
# work.md): the piece stays in the folder with this note. (side/group/name pattern, note)
RULES = [(r"game/people/(tuba-player|drummer-of)|game/(village-guests/(drummer|lutenist)|window-people/drum$)|festival-orchestra|"
          r"game/street-things.*/(drum|harp|trombones|gramophone|gong)$", "instrument: not for new work (ground rule 1)"),
         (r"game/.*/(khomsas?|bigoud|.*tanit.*)$", "charm or goddess: ask first (ground rule 5)"),
         (r"game/(village/(cafe|lane|train)|arena/ring)-", "may hold an instrument: look closely (ground rule 1)"),
         (r"game/ship-things/winejar", "wine: not for new work (ground rule 6)"),
         (r"game/people/sunburnt", "laughs at his skin: ask first (ground rule 6)"),
         (r"game/runners/(hamma|nour|yasmine)", "white eyes here: the game paints the irises live, in its own program")]
LOOK = 2                          # a new number draws every picture again

# The city's kit categories, by folder.
CITY_GROUPS = {"door": "doors", "window": "windows", "balcony": "windows", "arcade": "arcades", "awning": "shops",
               "shop": "shops", "goods": "shops", "wall_goods": "shops", "kiosk": "street-furniture",
               "bench": "street-furniture", "fountain": "street-furniture", "furniture": "street-furniture",
               "parasol": "street-furniture", "lamp": "lamps", "pot": "plants", "plant": "plants", "tree": "plants",
               "person": "people", "cat": "animals", "vehicle": "vehicles", "roof": "roof-things",
               "wall_prop": "wall-things", "boat": "harbour", "bollard": "harbour", "cargo": "harbour", "crane": "harbour",
               "fender": "harbour", "rail": "harbour", "railing": "harbour", "rock": "harbour"}
# Whole buildings of the capital: name: (building kinds, district, how many)
CITY_BUILDINGS = {"medina-house": (("house",), "medina", 8), "medina-domed-house": (("domed",), "medina", 3),
                  "colonial-block": (("apartments",), "colonial", 6), "modern-block": (("apartments",), "modern", 4),
                  "port-shed": (("shed",), "port", 2), "marabout": (("marabout",), "cemetery", 2),
                  "minaret": (("minaret",), None, 4),
                  "medina-tower": (("tower",), "medina", 2), "kasbah-gate": (("kasbah_gate",), "medina", 1),
                  "kasbah-palace": (("kasbah_palace",), "medina", 1), "cathedral": (("cathedral",), "colonial", 1),
                  "theatre": (("theatre",), "colonial", 1), "station": (("station",), "port", 1)}


def slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-") or "piece"


# --- one piece -----------------------------------------------------------------------------------
def write_piece(path: Path, pos: np.ndarray, nrm: np.ndarray, col: np.ndarray) -> dict:
    """Write one piece (three corners per triangle; a normal of 0 means a flat face) and return its numbers.
    It is moved to stand on 0 with the middle of its box over the origin."""
    lo, hi = pos.min(0), pos.max(0)
    pos = pos - [(lo[0] + hi[0]) / 2, lo[1], (lo[2] + hi[2]) / 2]
    tri = pos.reshape(-1, 3, 3)
    face = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    area = np.linalg.norm(face, axis=1)
    face = face / np.maximum(area, 1e-30)[:, None]
    n = nrm.reshape(-1, 3, 3)
    size = np.linalg.norm(n, axis=2, keepdims=True)
    n = n / np.maximum(size, 1e-30)
    flat = (size[:, :, 0] < 0.2).any(1) | ((n * face[:, None]).sum(2) > np.cos(np.radians(4.0))).all(1)
    clear = (col.reshape(-1, 3, 4)[:, :, 3] < 0.95).any(1)
    keep = area > 1e-10                                     # no triangle without a surface
    parts = {}
    for name, sel in (("paint", keep & flat & ~clear), ("paint_smooth", keep & ~flat & ~clear), ("glass", keep & clear)):
        if sel.any():
            parts[name] = {"pos": tri[sel].reshape(-1, 3), "nrm": n[sel].reshape(-1, 3) if name == "paint_smooth" else None,
                           "uv": None, "col": col.reshape(-1, 3, 4)[sel].reshape(-1, 4), "idx": np.arange(3 * int(sel.sum()))}
    path.parent.mkdir(parents=True, exist_ok=True)
    total = write_glb(path, parts, MATERIALS, name=path.stem, quantize=True)
    return {"size": (hi - lo).round(2).tolist(), "triangles": int(keep.sum()), "bytes": int(total)}


def read_piece(path) -> dict:
    """{"pos", "nrm", "col"} of a shared piece, three corners per triangle, for a project that takes it: flat faces get
    their own normal again (the files leave it out)."""
    gltf, binary = read_glb(path)
    pos, nrm, col = [], [], []
    for node in gltf["nodes"]:
        if "mesh" not in node:
            continue
        for prim in gltf["meshes"][node["mesh"]]["primitives"]:
            a = prim["attributes"]
            idx = np.asarray(accessor_array(gltf, binary, prim["indices"]), dtype=np.int64)
            p = accessor_array(gltf, binary, a["POSITION"])[idx] * node.get("scale", [1, 1, 1]) + node.get("translation", [0, 0, 0])
            t = p.reshape(-1, 3, 3)
            face = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
            face = face / np.maximum(np.linalg.norm(face, axis=1), 1e-30)[:, None]
            pos.append(p)
            nrm.append(accessor_array(gltf, binary, a["NORMAL"])[idx] if "NORMAL" in a else np.repeat(face, 3, axis=0))
            col.append(accessor_array(gltf, binary, a["COLOR_0"])[idx])
    return {"pos": np.concatenate(pos), "nrm": np.concatenate(nrm), "col": np.concatenate(col)}


def fingerprint(pos: np.ndarray, col: np.ndarray) -> np.ndarray:
    """Sums over a piece's surface that a mirror (x to -x) leaves as they are: two pieces with the same are the same."""
    t = pos.reshape(-1, 3, 3)
    t = t - [(pos[:, 0].min() + pos[:, 0].max()) / 2, pos[:, 1].min(), (pos[:, 2].min() + pos[:, 2].max()) / 2]
    area = np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1)
    x, y, z = t.mean(1).T
    looks = np.stack([np.ones_like(x), x * x, y, y * y, z, z * z, y * z, x * x * y, x * x * z], axis=1)
    paint = np.concatenate([np.ones((len(t), 1)), col.reshape(-1, 3, 4)[:, :, :3].mean(1)], axis=1) * area[:, None]
    return np.concatenate([[len(t)], (paint.T @ looks).ravel()])


# --- the game ------------------------------------------------------------------------------------
TURNS = {"back": lambda p: p * [-1, 1, -1],                                     # its front looked to +z
         "ahead": lambda p: p,                                                  # ... to -z: the runners
         "left": lambda p: np.stack([p[:, 2], p[:, 1], -p[:, 0]], axis=1),      # a side of the street, looking to +x
         "right": lambda p: np.stack([-p[:, 2], p[:, 1], p[:, 0]], axis=1)}     # ... to -x


def game_part(job: tuple) -> list:
    """Every `parts`-th piece of the game, written as it comes out of the game's own code (`tounes_export.mjs`)."""
    play, part, parts = job
    out = []
    with subprocess.Popen(["node", "--max-old-space-size=3000", str(ROOT / "tools" / "tounes_export.mjs"), play,
                           str(part), str(parts)], stdout=subprocess.PIPE) as run:
        while len(head := run.stdout.read(4)) == 4:
            line = json.loads(run.stdout.read(struct.unpack("<I", head)[0]))
            n = line["n"]
            pos = np.frombuffer(run.stdout.read(n * 12), np.float32).reshape(-1, 3).astype(float)
            nrm = np.frombuffer(run.stdout.read(n * 4), np.int8).reshape(-1, 4)[:, :3] / 127.0
            col = np.frombuffer(run.stdout.read(n * 4), np.uint8).reshape(-1, 4) / 255.0
            row = {"order": line["i"], "group": line["group"], "name": line["name"], "error": line.get("error")}
            if n and len(pos) == n:
                turn = TURNS[line["face"]]
                pos, nrm = turn(pos), turn(nrm)
                row["file"] = f"{line['group']}/{slug(line['name'])}.glb"
                row.update(write_piece(SHARED / SIDES["game"] / row["file"], pos, nrm, col), print=fingerprint(pos, col).tolist())
            out.append(row)
    if run.returncode:
        raise SystemExit(f"the game's code stopped (part {part}): see the message above")
    return out


def game(play: str) -> None:
    sha = hashlib.sha256(Path(play).read_bytes()).hexdigest()[:16]
    with multiprocessing.Pool(WORKERS) as pool:
        rows = sorted((r for part in pool.map(game_part, [(play, i, WORKERS) for i in range(WORKERS)]) for r in part),
                      key=lambda r: r["order"])
    folder, kept, seen = SHARED / SIDES["game"], [], {}
    for r in rows:
        if r["error"]:
            print("left out:", r["group"], r["name"], "-", r["error"])
            continue
        key = np.array(r.pop("print"))
        twin = next((o for k, o in seen.get(r["group"], []) if np.allclose(k, key, rtol=2e-3, atol=2e-3)), None)
        if twin is not None:                               # the same piece again, or its mirror picture
            (folder / r["file"]).unlink()
            twin.setdefault("also", []).append(r["name"])
            continue
        seen.setdefault(r["group"], []).append((key, r))
        kept.append(r)
    for r in kept:                                         # one house for both sides of the street needs no side
        name = re.sub(r" (left|right)$", "", r["name"])
        if name != r["name"] and any(re.sub(r" (left|right)$", "", a) == name for a in r.get("also", [])):
            file = f"{r['group']}/{slug(name)}.glb"
            (folder / r["file"]).rename(folder / file)
            r.update(name=name, file=file)
    finish("game", kept, {"made_from": Path(play).name, "sha256": sha})


# --- the city ------------------------------------------------------------------------------------
class Paint:
    """The one color of each city material: its palette color times the mean of its texture."""

    def __init__(self, materials: dict, texture):
        self.materials, self.texture, self.known = materials, texture, {}

    def __call__(self, name: str) -> np.ndarray:
        if name not in self.known:
            spec = self.materials.get(name, {})
            rgb = np.array(srgb_to_linear(hex_to_rgb(spec.get("color", "#cccccc"))))
            if spec.get("texture"):
                pixels = np.asarray(self.texture(spec["texture"]).convert("RGB"), float) / 255.0
                rgb = rgb * np.where(pixels <= 0.04045, pixels / 12.92, ((pixels + 0.055) / 1.055) ** 2.4).mean((0, 1))
            self.known[name] = np.append(rgb, float(spec.get("alpha", 1.0)))
        return self.known[name]


def painted(parts: dict, paint: Paint) -> tuple:
    """(positions, normals, colors) of a piece's parts, three corners per triangle, each material in its one color."""
    pos, nrm, col = [], [], []
    for name, p in parts.items():
        idx = np.asarray(p["idx"], dtype=np.int64)
        at = np.asarray(p["pos"], float)[idx]
        pos.append(at)
        nrm.append(np.asarray(p["nrm"], float)[idx] if p.get("nrm") is not None else np.zeros_like(at))
        c = np.tile(paint(name), (len(idx), 1))
        if p.get("col") is not None:
            own = np.asarray(p["col"], float)[idx]
            c[:, :own.shape[1]] *= own
        col.append(c)
    return np.concatenate(pos), np.concatenate(nrm), np.clip(np.concatenate(col), 0.0, 1.0)


def turned(q: np.ndarray, v: np.ndarray) -> np.ndarray:
    """v turned by the quaternion q = (x, y, z, w)."""
    u = np.cross(q[:3], v) * 2.0
    return v + q[3] * u + np.cross(q[:3], u)


def stood(pos: np.ndarray, nrm: np.ndarray, nx: float, ny: float) -> tuple:
    """A building turned so that its front, which looks to (nx, ny) on the map, looks to -Z, without the buried foot of its walls."""
    turn = np.arctan2(nx, ny)
    q = np.array([0.0, np.sin(turn / 2), 0.0, np.cos(turn / 2)])
    pos, nrm = turned(q, pos), turned(q, nrm)
    low = float(np.median(pos[pos[:, 1] < pos[:, 1].min() + 0.9][:, 1])) if len(pos) else 0.0
    pos[:, 1] = np.maximum(pos[:, 1], min(low, pos[:, 1].min() + 0.6))
    return pos, nrm


def city_buildings(paint_of) -> list:
    """Some whole buildings of the small city (`build --quick`), each with its doors, windows and shops, front to -Z; its
    gates, and its mosques with their lamps."""
    from citygen.city.dressing import Placement
    from citygen.city.massing import outline
    from citygen.interior.context import city_plan, load_build
    from citygen.interior.outside import Outside
    from citygen.mesh.builder import MeshBuilder
    from citygen.mesh.gates import ramparts_of
    from citygen.mesh.mosque import KINDS, mosque_group, mosque_lamps, mosque_mesh, mosque_table
    from citygen.mesh.tile import building_mesh, instance_groups

    class Bare:
        def __init__(self, kit):
            self.kit = kit

    ctx = load_build(ROOT / "output" / "bodjantouna-42")
    plan, style = city_plan(ctx), ctx.world.style
    paint, mosques, ramparts = paint_of(ctx.kit.materials), mosque_table(style), ramparts_of(ctx.world, plan, ctx.ground)
    out = []

    def whole(name: str, draw, placements: list, x: float, y: float, nx: float, ny: float, source: str) -> None:
        """What `draw` puts into a mesh round (x, y) and the kit pieces of `placements`, as one piece of the folder."""
        mb = MeshBuilder(origin=(x, y))
        draw(mb)
        pos, nrm, col = ([a] for a in painted(mb.gltf_parts(), paint))
        for g in instance_groups(Bare(ctx.kit), placements, x, y):
            p, n, c = painted(g["parts"], paint)
            for t, r, s in zip(g["t"], g["r"], g["s"]):
                pos.append(turned(r, p * s) + t)
                nrm.append(turned(r, n / s))
                col.append(c)
        pos, nrm = stood(np.concatenate(pos), np.concatenate(nrm), nx, ny)
        out.append((name, "buildings", pos, nrm, np.concatenate(col), source))

    def lamps(b, group: tuple) -> list:
        return [Placement("mosque_lamp", x, y, z, yaw, on_ground=False, scale=k)
                for x, y, z, yaw, k in mosque_lamps(b, group, ctx.ground.height, mosques, ctx.world.seed)]

    def mosque(name: str, k: int) -> None:
        """A whole mosque, from its hall k; the front is the side one comes in from."""
        group = mosque_group(plan.buildings, k)
        parts = [b for b in group if b is not None]
        (x, y), last = group[0].footprint.centroid.coords[0], parts[-1].footprint.centroid
        way = np.array([last.x - x, last.y - y]) / max(np.hypot(last.x - x, last.y - y), 1e-9)
        draw = lambda mb: [mosque_mesh(mb, b, group, ctx.ground.height, mosques, ctx.world.seed) for b in parts]
        whole(name, draw, [p for b in parts for p in lamps(b, group)], x, y, *way, f"building {k} of {plan.settlement.name}")

    halls = sorted((k for k, b in enumerate(plan.buildings) if b.kind == "mosque_hall"), key=lambda k: -plan.buildings[k].footprint.area)
    great = [k for k in halls if mosque_group(plan.buildings, k)[1] is not None]
    for name, ks in (("mosque-great", great), ("mosque-of-a-quarter", [k for k in halls if k not in great][:3])):
        for m, k in enumerate(ks):
            mosque(f"{name}-{m + 1}", k)
    for m, g in enumerate(ramparts.gates if ramparts else ()):
        whole(f"city-gate-{m + 1}", lambda mb: ramparts.gatehouse(mb, g), [], g.x, g.y, *g.n, f"a gate of {plan.settlement.name}")
    for name, (kinds, district, count) in CITY_BUILDINGS.items():
        ks = [k for k, b in enumerate(plan.buildings) if b.kind in kinds and district in (None, plan.districts[b.district].kind)]
        areas = np.array([plan.buildings[k].footprint.area for k in ks])
        if count == 1 or len(ks) <= count:
            picked = ks
        else:                                              # of usual size, the ones with the most to look at
            usual = [k for k, a in zip(ks, areas) if np.quantile(areas, 0.35) <= a <= np.quantile(areas, 0.8)]
            rich = {k: len(Outside(ctx, plan, k).placements) for k in usual[::max(1, len(usual) // 60)]}
            picked = sorted(sorted(rich, key=lambda k: (-rich[k], k))[:count])
        for m, k in enumerate(picked):
            o, b, group = Outside(ctx, plan, k), plan.buildings[k], mosque_group(plan.buildings, k)

            def draw(mb) -> None:
                if b.kind in KINDS and group[0] is not None:
                    mosque_mesh(mb, b, group, ctx.ground.height, mosques, ctx.world.seed)
                elif b.kind == "tower" and ramparts is not None:
                    ramparts.building(mb, k)
                else:
                    building_mesh(mb, b, ctx.ground.height, roofs=o.roofs, landmarks=style.get("landmarks", {}))

            # its front: the wall with the main door, else its longest wall (the ring runs counter-clockwise)
            e = np.diff(outline(b)[:, :2], axis=0)
            e = e[np.argmax(np.hypot(*e.T))]
            nx, ny = (o.doors[0].nx, o.doors[0].ny) if o.doors else (e[1], -e[0])
            whole(f"{name}-{m + 1}" if len(picked) > 1 else name, draw, o.placements + lamps(b, group) if b.kind == "minaret" else o.placements,
                  *b.footprint.centroid.coords[0], nx, ny, f"building {k} of {plan.settlement.name}")
    return out


def city() -> None:
    from citygen.config import load_config, load_style
    from citygen.interior.homekit import home_kit
    from citygen.interior import weave
    from citygen.kit import make_kit
    from citygen.mesh.textures import DEFAULTS, spec_for, texture, texture_names

    cfg = load_config()
    style, seed = load_style(cfg["world"]["style"]), 42
    kit, home = make_kit(seed, cfg, style), home_kit(seed, style)
    own = style.get("interiors", {}).get("textures", {})

    def image(name: str):
        spec = {**DEFAULTS, **own[name]} if name in own else spec_for(style, name)
        return weave.texture(name, seed, spec) if name in weave.MAKERS else texture(name, seed, spec)

    def paint_of(materials: dict) -> Paint:
        return Paint(materials, image)

    folder, rows = SHARED / SIDES["city"], []
    todo = [(n, CITY_GROUPS.get(p.category, "other"), *painted(p.parts, paint_of(kit.materials)), n)
            for n, p in kit.pieces.items() if p.source == "procedural" and not n.endswith("_lit")]
    todo += [(n.split("/")[1], "indoor", *painted(p.parts, paint_of(home.materials)), n)
             for n, p in home.pieces.items() if not n.endswith("_on")]
    todo += city_buildings(paint_of)
    for name, group, pos, nrm, col, source in todo:
        file = f"{group}/{slug(name)}.glb"
        rows.append({"group": group, "name": name.replace("_", " "), "file": file, "source": source,
                     **write_piece(folder / file, pos, nrm, col)})
    (folder / "textures").mkdir(parents=True, exist_ok=True)
    for name in sorted(set(texture_names(style)) | set(own)):
        file = f"textures/{slug(name)}.png"
        image(name).save(folder / file)
        rows.append({"group": "textures", "name": name.replace("_", " "), "file": file, "source": name,
                     "bytes": (folder / file).stat().st_size})
    commit = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "--short", "HEAD"], capture_output=True, text=True)
    finish("city", rows, {"made_from": f"City, commit {commit.stdout.strip()}, seed {seed}"})


# --- the folder ----------------------------------------------------------------------------------
def finish(side: str, rows: list, about: dict) -> None:
    """Write the side's pieces.json, and take away the files of its last list that this run no longer makes."""
    folder = SHARED / SIDES[side]
    listing = folder / "pieces.json"
    old = json.loads(listing.read_text(encoding="utf-8"))["pieces"] if listing.is_file() else []
    now = {r["file"] for r in rows}
    gone = [folder / r["file"] for r in old if r["file"] not in now and (folder / r["file"]).is_file()]
    for path in gone:
        path.unlink()
    keep = ("name", "group", "file", "size", "triangles", "bytes", "source", "also")
    data = {**about, "date": date.today().isoformat(), "pieces": [{k: r[k] for k in keep if r.get(k)} for r in rows]}
    listing.write_text(json.dumps(data, indent=0, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"{SIDES[side]}: {len(rows)} pieces, {sum(r.get('bytes', 0) for r in rows) / 1e6:.0f} MB, {len(gone)} old files gone")


def in_the_city() -> dict:
    """{file in the shared folder: kit piece of the city that comes from it}."""
    out = {}
    for path in sorted((ROOT / "kits").glob("*/manifest.json")):
        for name, spec in json.loads(path.read_text(encoding="utf-8")).get("pieces", {}).items():
            source = str(spec.get("source", ""))
            for group in ("animals", "plants", "people"):
                word = {"animals": "animal ", "plants": "plant ", "people": "person "}[group]
                if source.startswith(word):
                    n = re.sub(r" (\d+)$", lambda m: f" {int(m[1]) + 1}", source[len(word):])
                    out[f"{group}/{slug(n)}.glb"] = f"{path.parent.name}/{name}"
            if source.startswith("streetThings.") or (" " not in source and source):
                out[f"street-things/{slug(source.split('.')[-1])}.glb"] = f"{path.parent.name}/{name}"
    return out


def draw_part(files: list) -> list:
    """Draw these pieces ([(glb, jpg)]); returns the ones that could not be read."""
    from PIL import Image
    bad = []
    with tempfile.NamedTemporaryFile("w", suffix=".json") as f:
        json.dump({"size": PICTURE, "files": [str(g) for g, _ in files]}, f)
        f.flush()
        with subprocess.Popen(["node", str(ROOT / "tools" / "shared_pictures.mjs"), f.name], stdout=subprocess.PIPE) as run:
            for glb, jpg in files:
                ok = struct.unpack("<I", run.stdout.read(4))[0]
                raw = run.stdout.read(PICTURE * PICTURE * 3)
                if not ok:
                    bad.append(str(glb))
                    continue
                jpg.parent.mkdir(parents=True, exist_ok=True)
                Image.frombytes("RGB", (PICTURE, PICTURE), raw).save(jpg, quality=84, optimize=True)
    return bad


def catalogue() -> None:
    """Pictures of new or changed pieces, then catalogue.json (for Claude) and Catalogue.html (for Ali)."""
    from PIL import Image
    book = SHARED / "catalogue.json"
    old = json.loads(book.read_text(encoding="utf-8")) if book.is_file() else {"pieces": []}
    before, same_look = {r["id"]: r for r in old["pieces"]}, old.get("look") == LOOK
    used, rows, todo, about = in_the_city(), [], [], {}
    for side, title in SIDES.items():
        folder = SHARED / title
        listing = json.loads((folder / "pieces.json").read_text(encoding="utf-8")) if (folder / "pieces.json").is_file() else {}
        known = {r["file"]: r for r in listing.get("pieces", [])}
        about[side] = {k: v for k, v in listing.items() if k != "pieces"}
        for path in sorted([*folder.rglob("*.glb"), *folder.glob("textures/*.png")]):
            file = path.relative_to(folder).as_posix()
            r = known.get(file, {"name": path.stem.replace("-", " "), "group": path.parent.name, "file": file, "by_hand": True})
            row = {"id": f"{side}/{file.rsplit('.', 1)[0]}", "from": side, **r, "file": f"{title}/{file}",
                   "picture": f"pictures/{side}/{file.rsplit('.', 1)[0]}.jpg", "sha": hashlib.sha1(path.read_bytes()).hexdigest()[:12]}
            row["bytes"] = path.stat().st_size
            if side == "game" and file in used:
                row["in_the_city"] = used[file]
            row["note"] = next((note for pattern, note in RULES if re.search(pattern, row["id"])), None)
            rows.append({k: v for k, v in row.items() if v is not None})
            jpg = SHARED / row["picture"]
            if not same_look or before.get(row["id"], {}).get("sha") != row["sha"] or not jpg.is_file():
                todo.append((path, jpg))
    for path, jpg in [t for t in todo if t[0].suffix == ".png"]:       # a texture is its own picture, two by two
        im = Image.open(path).convert("RGB").resize((PICTURE // 2, PICTURE // 2), Image.LANCZOS)
        both = Image.new("RGB", (PICTURE, PICTURE))
        for at in ((0, 0), (PICTURE // 2, 0), (0, PICTURE // 2), (PICTURE // 2, PICTURE // 2)):
            both.paste(im, at)
        jpg.parent.mkdir(parents=True, exist_ok=True)
        both.save(jpg, quality=84, optimize=True)
    models = sorted((t for t in todo if t[0].suffix == ".glb"), key=lambda t: -t[0].stat().st_size)
    bad: list = []
    if models:
        with multiprocessing.Pool(min(WORKERS, len(models))) as pool:
            bad = [b for part in pool.map(draw_part, [models[i::WORKERS] for i in range(WORKERS) if models[i::WORKERS]]) for b in part]
    names = {SHARED / r["picture"] for r in rows}
    for r in before.values():                              # pictures of pieces that are gone
        if SHARED / r["picture"] not in names:
            (SHARED / r["picture"]).unlink(missing_ok=True)
    data = {"about": about, "look": LOOK, "pieces": rows}
    book.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace('},{"id"', '},\n{"id"') + "\n", encoding="utf-8")
    page = (ROOT / "tools" / "shared_catalogue.html").read_text(encoding="utf-8")
    (SHARED / "Catalogue.html").write_text(page.replace("/*DATA*/null", json.dumps(data, ensure_ascii=False).replace("</", "<\\/")),
                                           encoding="utf-8")
    (SHARED / "to-javascript.mjs").write_text((ROOT / "tools" / "shared_to_js.mjs").read_text(encoding="utf-8"), encoding="utf-8")
    print(f"catalogue: {len(rows)} pieces, {len(todo)} new pictures, {len(bad)} files that could not be read")
    for b in bad:
        print("  cannot be read:", b)


def sheet(words: str, out: str, columns: int = 8) -> None:
    """One picture of every piece whose id holds all the words, with names: for a session that must choose."""
    from PIL import Image, ImageDraw
    rows = [r for r in json.loads((SHARED / "catalogue.json").read_text(encoding="utf-8"))["pieces"]
            if all(w in r["id"] for w in words.lower().split())]
    high = PICTURE + 30
    im = Image.new("RGB", (PICTURE * min(columns, max(1, len(rows))), high * max(1, -(-len(rows) // columns))), "white")
    draw = ImageDraw.Draw(im)
    for k, r in enumerate(rows):
        x, y = k % columns * PICTURE, k // columns * high
        im.paste(Image.open(SHARED / r["picture"]), (x, y))
        draw.text((x + 5, y + PICTURE + 3), "/".join(r["id"].split("/")[1:])[:38], fill="black")
        size = " x ".join(f"{v:g}" for v in r.get("size", []))
        draw.text((x + 5, y + PICTURE + 15), f"{size} m, {r.get('triangles', 0):,} tri" if size else "texture", fill="#666")
    im.save(out)
    print(f"{len(rows)} pieces: {out}")


def main() -> None:
    what = sys.argv[1:] or ["help"]
    if not SHARED.is_dir():
        raise SystemExit(f"There is no folder {SHARED}")
    if what[0] == "game" and len(what) == 2:
        game(what[1])
    elif what[0] == "city":
        city()
    elif what[0] == "catalogue":
        catalogue()
    elif what[0] == "sheet" and len(what) == 3:
        sheet(what[1], what[2])
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main()
