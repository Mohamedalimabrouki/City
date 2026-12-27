"""Make the kits that come from Ali's game Tounes Rush, at real size.

  .venv/bin/python tools/tounes_kit.py PLAY.html [tounes2 | tounes3 | tounes4 | tounes5] [OUT_FOLDER]

tounes2 (22 December): eleven street objects. tounes3 (25 December, version 19): animals, plants of the Medina, goods.
tounes4 (27 December, version 22): thirty-four street people, two coats each (city/characters.py places them).
tounes5 (27 December): the game's people at the windows, posed for the city's balconies and window sills
(city/neighbors.py places them).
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
# the people at home: piece: (name in the game, tags). Each one posed for a balcony and, as `_window`, cut at a sill
# (POSES below). Left out by Ali's ground rules: the drummer (an instrument) and the boy with the flag (a real country's).
PEOPLE_AT_HOME = {
    "grandmother": ("teta", ["jasmine"]), "grandfather": ("goal", ["radio"]), "tea_man": ("tea", ["cafe"]),
    "aunt": ("couscous", ["food"]), "lady": ("canary", ["bird"]), "rug_woman": ("rug", ["cloth"]),
    "painter": ("painter", ["sea"]), "twins": ("twins", ["child"]), "bubbles_girl": ("bubbles", ["child"]),
    "washing_child": ("washing", ["child", "laundry"]), "newlyweds": ("wedding", []),
    "grandmother_window": ("teta", ["jasmine"]), "grandfather_window": ("goal", ["radio"]),
    "tea_man_window": ("tea", ["cafe"]), "aunt_window": ("couscous", []), "lady_window": ("canary", []),
    "rug_woman_window": ("rug", []), "cats_window": ("cats", ["cat"])}
HOMES = {n: (f"window {game}", None, "neighbor", ["neighbor", *tags]) for n, (game, tags) in PEOPLE_AT_HOME.items()}
KITS = {"tounes2": ({n: (n, h, "ground_prop", t) for n, (h, t) in THINGS.items()}, "wave of 22 December 2026"),
        "tounes3": (LIFE, "version 19, 24 December 2026"),
        "tounes4": (CROWD, "version 22, 26 December 2026"),
        "tounes5": (HOMES, "the window people of version 22, 27 December 2026")}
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


def flat(tri: np.ndarray, col: np.ndarray) -> dict:
    """One flat-shaded part of triangles (n, 3, 3) and their colors, without the triangles that have no surface."""
    n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    size = np.linalg.norm(n, axis=1)
    keep = size > 1e-9
    n = np.repeat(n[keep] / size[keep][:, None], 3, axis=0)
    col = np.clip(col[keep].reshape(-1, 3), 0.0, 1.0)
    return {"pos": tri[keep].reshape(-1, 3), "nrm": n, "uv": None,
            "col": np.concatenate([col, np.ones((len(col), 1))], axis=1), "idx": np.arange(len(n))}


# --- the people of the windows (tounes5) --------------------------------------------------------------
# The game poses them at run time on its own balconies. Here each is posed once for this city's balconies and sills, in
# the game's own units, then made a real size. A balcony piece stands on the floor (0) just behind the inner face of the
# rail (z = 0, +z to the street); an iron balcony has 0.59 m behind it to the door-window, a slab balcony more. A window
# piece has the sill's top at 0 and the dark glass at z = 0: the sills reach 0.08 to 0.09 m in front of it, and the
# narrowest opening is 0.7 m wide between open leaves. city/neighbors.py puts them there, measured on each piece.
RAIL = 1.015           # meters: the top of the city's highest railing over its floor (wrought iron; a slab's is 1.0)
EDGE = 0.085           # ... how far a slab balcony's edge reaches beyond the inner face of its rail: cloth hangs beyond it
ADULT, CHILD = 0.86, 0.8


def turn(x: float, y: float, z: float) -> np.ndarray:
    """The game's rotation (three.js, order XYZ) as a matrix."""
    cx, sx, cy, sy, cz, sz = np.cos(x), np.sin(x), np.cos(y), np.sin(y), np.cos(z), np.sin(z)
    rx = np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]])
    ry = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
    rz = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]])
    return rx @ ry @ rz


def move(pos=(0.0, 0.0, 0.0), rot=(0.0, 0.0, 0.0), scale=1.0) -> np.ndarray:
    m = np.eye(4)
    m[:3, :3] = turn(*rot) * np.broadcast_to(np.asarray(scale, float), 3)
    m[:3, 3] = pos
    return m


def smooth(t):
    t = np.clip(t, 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


class Folk:
    """One window person as the game builds them: named parts, each under its parent. `set` changes a part (a name, or
    the m-th of that name), `reach` bends an arm until the hand is at a point."""
    ELBOW = {0.56: -0.271, 0.54: -0.261, 0.52: -0.251, 0.5: -0.2, 0.44: -0.18}   # by the arm's length: its middle ring

    def __init__(self, rig: list, scale: float):
        self.parts, self.scale = rig, scale
        self.guard = None                         # how far points are inside a rail or a glass (arms keep out)
        self.pose = [{"pos": p["pos"], "rot": p["rot"], "scale": p["scale"]} for p in rig]
        self.rail = RAIL / scale                  # the rail's top in the game's units

    def index(self, name: str, m: int = 0) -> int:
        return [i for i, p in enumerate(self.parts) if p["name"] == name][m]

    def set(self, name: str, m: int = 0, **changes) -> None:
        self.pose[self.index(name, m)].update(changes)

    def hide(self, *names: str) -> None:
        for i, p in enumerate(self.parts):
            if p["name"] in names:
                self.pose[i]["hide"] = True

    def world(self, i: int) -> np.ndarray:
        """Part i's place in the piece's own space (`free`: given there, not under its parent)."""
        p, q = self.parts[i], self.pose[i]
        local = move(q["pos"], q["rot"], q["scale"])
        if q.get("free") or p["parent"] < 0:
            return local
        above = self.pose[p["parent"]]
        m = self.world(p["parent"])
        if above.get("bend") and q["pos"][1] < above["ye"]:            # it hangs below the elbow
            m = m @ self.elbow(above)
        if q.get("level") is not None:                                 # held upright, `level` its tilt
            size = np.linalg.norm(m[:3, :3], axis=0).mean()
            out = move(rot=(0.0, 0.0, q["level"]), scale=size * np.asarray(q["scale"]))
            out[:3, 3] = (m @ np.append(q["pos"], 1.0))[:3]
            return out
        return m @ local

    @staticmethod
    def elbow(q: dict) -> np.ndarray:
        """What bends the forearm of an arm posed with `bend` (forward) and `swivel` (round the upper arm)."""
        return (move((0.0, q["ye"], 0.01)) @ move(rot=(0.0, q.get("swivel", 0.0), 0.0)) @ move(rot=(q["bend"], 0.0, 0.0))
                @ move((0.0, -q["ye"], -0.01)))

    def reach(self, name: str, target, m: int = 0, spread: float = 0.0, long: float = 0.56, swivel: bool = False) -> float:
        """Turns arm `name` (length `long`) and bends its elbow until the hand is at `target` (the piece's space) and
        the elbow and forearm stay out of what `guard` keeps; `spread`: how far it opens sideways; `swivel`: the
        forearm may also turn round the upper arm (to lie on a sill). Returns how far the hand stays from the target,
        in the game's units."""
        i = self.index(name, m)
        q = self.pose[i]
        up = self.world(self.parts[i]["parent"])
        want = (np.linalg.inv(up) @ np.append(target, 1.0))[:3] - q["pos"]
        ye, hand = self.ELBOW[long], np.array([0.0, -(long + 0.06), 0.0])
        a, b, c = np.meshgrid(np.linspace(-3.3, 1.2, 91), np.linspace(-2.4, 0.0, 49),
                              np.linspace(-np.pi, np.pi, 37) if swivel else [0.0], indexing="ij")
        elbow = np.array([0.0, ye, 0.01])
        below = hand - elbow
        y, z = np.cos(b) * below[1] - np.sin(b) * below[2], np.sin(b) * below[1] + np.cos(b) * below[2]
        fore = np.stack([np.cos(c) * below[0] + np.sin(c) * z, y, np.cos(c) * z - np.sin(c) * below[0]], -1) + elbow

        def pitched(v):
            side = v @ turn(0.0, 0.0, spread).T
            return np.stack([side[..., 0], np.cos(a) * side[..., 1] - np.sin(a) * side[..., 2],
                             np.sin(a) * side[..., 1] + np.cos(a) * side[..., 2]], -1)
        at = pitched(fore)
        miss = np.linalg.norm(at - want, axis=-1) + 0.01 * np.abs(b) + 0.004 * np.abs(c)   # of two ways, the plainer
        if self.guard is not None:
            joint = pitched(np.zeros_like(fore) + elbow)
            for point in (joint, (joint + at) / 2, at):
                miss += 4.0 * self.guard((point + q["pos"]) @ up[:3, :3].T + up[:3, 3])
        k = np.unravel_index(np.argmin(miss), miss.shape)
        q.update(rot=[float(a[k]), 0.0, spread], bend=float(b[k]), swivel=float(c[k]), ye=ye)
        return float(np.linalg.norm(at[k] - want))

    def soups(self) -> list:
        """[(part name, triangles (n, 3, 3), colors)] of everything shown, in the piece's space."""
        out = []
        for i, p in enumerate(self.parts):
            j, hidden = i, False
            while j >= 0:                          # hidden with what carries it
                hidden |= bool(self.pose[j].get("hide"))
                j = self.parts[j]["parent"]
            if hidden or not p["tri"]:
                continue
            tri = np.array(p["tri"], float).reshape(-1, 3)
            q = self.pose[i]
            if q.get("bend"):
                low = tri[:, 1] < q["ye"] - 1e-3
                tri[low] = (np.c_[tri[low], np.ones(low.sum())] @ self.elbow(q).T)[:, :3]
            m = self.world(i)
            tri = tri @ m[:3, :3].T + m[:3, 3]
            tri = tri.reshape(-1, 3, 3)
            if np.linalg.det(m[:3, :3]) < 0:
                tri = tri[:, ::-1]
            out.append((p["name"], tri, np.array(p["col"], float).reshape(-1, 3, 3)))
        return out


def stretch_between(folk: Folk, name: str, a, b) -> None:
    """The part `name` (1 high, standing at its origin) from point a to point b: a stream of tea."""
    d = np.subtract(b, a)
    length = float(np.linalg.norm(d))
    y = d / max(length, 1e-9)
    x = np.cross(y, [0.0, 0.0, 1.0])
    x /= np.linalg.norm(x)
    i = folk.index(name)
    folk.parts[i] = {**folk.parts[i], "parent": -1}
    m = np.stack([x, y, np.cross(x, y)], 1)
    folk.pose[i] = {"pos": list(a), "rot": [float(np.arctan2(-m[1, 2], m[2, 2])), float(np.arcsin(np.clip(m[0, 2], -1, 1))),
                    float(np.arctan2(-m[0, 1], m[0, 0]))], "scale": [1.0, length, 1.0]}


def point(folk: Folk, name: str, at, m: int = 0) -> np.ndarray:
    """A point of a part, in the piece's space."""
    i = folk.index(name, m)
    return (folk.world(i) @ np.append(at, 1.0))[:3]


def clip_above(tri: np.ndarray, col: np.ndarray, level: float = 0.0) -> tuple:
    """The triangles cut at y = level: what is above it (a window shows nothing below its sill)."""
    keep_t, keep_c = [], []
    for t, c in zip(tri, col):
        over = t[:, 1] >= level
        if over.all():
            keep_t.append(t)
            keep_c.append(c)
            continue
        if not over.any():
            continue
        ring = []                                  # the corners of the part that stays, in order
        for k in range(3):
            a, b = k, (k + 1) % 3
            if over[a]:
                ring.append((t[a], c[a]))
            if over[a] != over[b]:
                f = (level - t[a, 1]) / (t[b, 1] - t[a, 1])
                ring.append((t[a] + f * (t[b] - t[a]), c[a] + f * (c[b] - c[a])))
        for k in range(1, len(ring) - 1):
            keep_t.append(np.array([ring[0][0], ring[k][0], ring[k + 1][0]]))
            keep_c.append(np.array([ring[0][1], ring[k][1], ring[k + 1][1]]))
    return np.array(keep_t).reshape(-1, 3, 3), np.array(keep_c).reshape(-1, 3, 3)


TORSO = ("all", "kid", "bride", "groom")


class Sill:
    """A window person, posed upright with the waist at height `cut`, is put on a sill: nothing below it, the chest
    squeezed in to the sill's depth there and leaning out over it (`lean`, meters out per meter up)."""

    def __init__(self, folk: Folk, cut: float, lean: float = 0.27, stand: float = 0.12, waist: float = 0.22):
        self.cut, self.lean, self.stand, self.waist = cut, lean, stand, waist
        folk.guard = self.short

    def short(self, p: np.ndarray) -> np.ndarray:
        """How far points are from where an arm must be: in front of the glass and the leaves, and on the sill, not
        under it (what hangs under it is cut away, and a hand without its arm floats)."""
        out = p[..., 2] + self.stand + self.lean * np.clip(p[..., 1] - self.cut, 0.0, None)
        return np.maximum(0.0, 0.11 - out) + np.maximum(0.0, self.cut + 0.075 - p[..., 1])

    def at(self, x: float, y: float, z: float) -> list:
        """A point of the finished window (x along the sill, y over it, z from the glass) in the upright space."""
        return [x, y + self.cut, z - self.stand - self.lean * max(y, 0.0)]

    def place(self, name: str, tri: np.ndarray) -> np.ndarray:
        out = tri.copy()
        y = out[..., 1] - self.cut
        if name in TORSO:
            out[..., 0] *= 0.82 + 0.18 * smooth(y / 0.45)
            out[..., 2] *= self.waist + (1.0 - self.waist) * smooth(y / 0.45)
        out[..., 1] = y
        out[..., 2] += self.stand + self.lean * np.clip(y, 0.0, None)
        return out


def on_sill(folk: Folk, sill: Sill, keep=()) -> tuple:
    """The window piece's triangles and colors; the parts in `keep` may hang below the sill (a cat's tail)."""
    tri, col = [], []
    for name, t, c in folk.soups():
        t = sill.place(name, t) if sill else t
        if name not in keep:
            t, c = clip_above(t, c)
        tri.append(t)
        col.append(c)
    return np.concatenate(tri), np.concatenate(col)


def behind_rail(folk: Folk) -> None:
    """Moves the bodies back until nothing of them or their heads under the rail's top reaches the rail, and keeps the
    arms behind it from then on."""
    far = max((t[..., 2][t[..., 1] < folk.rail].max(initial=-9.0)
               for n, t, _ in folk.soups() if n in (*TORSO, "head", "head2")), default=-9.0)
    back = max(0.0, far + 0.03)
    for i, p in enumerate(folk.parts):
        if p["name"] in TORSO:
            x, y, z = folk.pose[i]["pos"]
            folk.pose[i]["pos"] = [x, y, z - back]

    def guard(at: np.ndarray) -> np.ndarray:      # elbows and forearms under the rail's top stay behind it
        return np.where(at[..., 1] < folk.rail + 0.04, np.maximum(0.0, at[..., 2] + 0.09), 0.0)
    folk.guard = guard


def standing(folk: Folk) -> tuple:
    tri, col = zip(*[(t, c) for _, t, c in folk.soups()])
    return np.concatenate(tri), np.concatenate(col)


def posed(things: dict, name: str, source: str) -> dict:
    """The kit piece `name`: the game's window person `source` posed by its recipe (POSES), real size, its front -Z."""
    scale, recipe = POSES[name]
    folk = Folk(things[source]["rig"], scale)
    tri, col = recipe(folk)
    return flat(tri * scale * [-1.0, 1.0, -1.0], col)


def body(folk: Folk, name: str, x: float = 0.0, z: float = -0.4, lean: float = 0.1, yaw: float = 0.0,
         m: int = 0, y: float = 0.0, depth: float = 0.82) -> None:
    """Stands a body on the balcony, a little flatter front to back (`depth`): an iron balcony is shallow."""
    folk.set(name, m, pos=[x, y, z], rot=[lean, yaw, 0.0], scale=[1.0, 1.0, depth])


def grandmother(f: Folk) -> tuple:
    body(f, "all")
    f.set("head", rot=[0.16, 0.22, 0.06])
    behind_rail(f)
    f.reach("armL", [-0.46, f.rail + 0.12, -0.02], spread=-0.2)        # her basket of jasmine rests on the rail
    f.set("armR", rot=[-0.7, 0.0, 2.35])                               # a handful for the street, high over all
    return standing(f)


def grandfather(f: Folk) -> tuple:
    body(f, "all", lean=0.08)
    f.set("head", rot=[0.1, -0.2, -0.05])
    behind_rail(f)
    f.reach("armL", [-0.6, f.rail + 0.26, -0.01], spread=-0.25)        # the radio on the rail
    f.set("armR", rot=[-0.35, 0.0, 2.45])                              # "goal!"
    return standing(f)


def tea_man(f: Folk) -> tuple:
    body(f, "all", lean=0.06)
    f.set("head", rot=[0.12, 0.2, 0.0])
    behind_rail(f)
    f.set("armR", rot=[0.15, 0.0, 2.45])                               # the pot as high as the arm goes
    f.set("pot", level=0.55)
    f.reach("armL", [-0.08, f.rail + 0.05, -0.02], spread=0.7)         # the glass under its spout
    f.set("glass", level=0.0)
    spout = point(f, "pot", [-0.36, 0.16, 0.0])
    stretch_between(f, "tea", point(f, "glass", [0.0, 0.2, 0.0]), spout)
    return standing(f)


def aunt(f: Folk) -> tuple:
    body(f, "all", x=0.12, lean=0.08)
    f.set("head", rot=[0.12, 0.25, 0.06])
    behind_rail(f)
    f.set("dish", pos=[-0.4, f.rail + 0.005, -0.03], rot=[0.0, 0.0, 0.0], scale=[0.64] * 3, free=True)
    f.hide("steam")                                                    # still steam reads as a white squiggle
    f.reach("armL", [-0.68, f.rail + 0.12, -0.05], spread=-0.35)       # her hand on the dish of couscous
    f.set("armR", rot=[-0.3, 0.0, 2.45])                               # the spoon that knows no refusal
    return standing(f)


def lady(f: Folk) -> tuple:
    body(f, "all", x=0.34, lean=0.08)
    f.set("head", rot=[0.1, -0.3, 0.1])
    behind_rail(f)
    cage, size = np.array([-0.46, f.rail + 0.01, -0.01]), 0.74
    for part, off in (("cage", (0.0, 0.0, 0.0)), ("gate", (-0.14, 0.04, 0.235)), ("bird", (0.0, 0.34, 0.0))):
        f.set(part, pos=list(cage + np.multiply(off, size)), rot=[0.0, 0.0, 0.0], scale=[size] * 3, free=True)
    f.set("wL", rot=[0.0, 0.0, 1.2])
    f.set("wR", rot=[0.0, 0.0, -1.2])
    f.reach("armL", [-0.2, f.rail + 0.2, -0.02], spread=-0.2, long=0.5)
    f.set("armR", rot=[-0.25, 0.0, 2.3])
    return standing(f)


def rug_woman(f: Folk) -> tuple:
    body(f, "all", lean=0.1, z=-0.42)
    f.set("head", rot=[0.08, -0.22, 0.05])
    behind_rail(f)
    edge = (EDGE + 0.03) / f.scale                                     # where the rug falls, past the slab
    f.set("rug", pos=[0.0, f.rail + 0.035, edge - 0.2], rot=[0.0, 0.0, 0.0], free=True)
    f.hide("dust")
    for m, rx in enumerate((-np.pi / 2, np.pi / 2 - 0.02, -0.03, 0.06, -0.05, 0.04, -0.02)):
        f.set("strip", m, rot=[float(rx), 0.0, 0.0])
    for arm, x in (("armL", -0.3), ("armR", 0.3)):
        f.reach(arm, [x, f.rail + 0.06, edge - 0.21], spread=np.sign(x) * 0.12, long=0.54)
    return standing(f)


def painter(f: Folk) -> tuple:
    body(f, "all", x=-0.22, lean=0.06)
    f.set("head", rot=[0.08, -0.12, -0.04])
    behind_rail(f)
    size = 0.72
    f.hide("of_hamma", "of_nour", "of_elyssa", "of_hannibal", "of_qattous")
    f.set("pic", pos=[0.47, f.rail + 0.61 * size + 0.015, 0.05], rot=[-0.04, -0.12, 0.05], scale=[size] * 3, free=True)
    f.reach("armR", [0.6, f.rail + 0.22, -0.04], spread=0.35)
    f.set("armL", rot=[-0.3, 0.0, -2.3])
    return standing(f)


def twins(f: Folk) -> tuple:
    for m, x, z, lean, look in ((0, -0.3, -0.34, 0.14, 0.3), (1, 0.32, -0.32, 0.1, -0.25)):
        body(f, "kid", x=x, z=z, lean=lean, m=m, y=0.15 + 0.06 * m)
        f.set("head", m, rot=[0.3, look, 0.14 if m else -0.1])
    behind_rail(f)
    for m, side in ((0, -1.0), (1, 1.0)):
        x = f.pose[f.index("kid", m)]["pos"][0]
        f.set("wave", m, rot=[-0.2, 0.0, side * 2.5])
        f.reach("rest", [x - side * 0.2, f.rail + 0.05, -0.0], m=m, spread=-side * 0.1, long=0.44)
    return standing(f)


def bubbles_girl(f: Folk) -> tuple:
    body(f, "all", lean=0.08, y=0.04)
    f.set("head", rot=[0.06, 0.2, 0.08])
    behind_rail(f)
    f.set("armR", rot=[-2.2, 0.0, -0.45])                              # the wand to her mouth
    f.reach("armL", [-0.3, f.rail + 0.07, -0.02], spread=-0.15, long=0.5)
    y = f.rail
    for m, (at, s) in enumerate((((0.22, y + 0.45, 0.2), 0.75), ((0.46, y + 0.72, 0.34), 1.0),
                                 ((0.2, y + 0.98, 0.42), 0.6), ((0.62, y + 0.42, 0.4), 0.5))):
        f.set("bub", m, pos=list(at), scale=[s] * 3, free=True)
    for m in range(4, 7):
        f.set("bub", m, hide=True)
    return standing(f)


def washing_child(f: Folk) -> tuple:
    f.set("line", pos=[0.0, 0.0, 0.065 - 0.82], scale=[0.74, 1.0, 1.0])     # its poles held by the rail
    for m in range(5):
        f.set("sheet", m, pos=[-0.46 + 0.23 * m, 1.9, 0.065], rot=[0.0, 0.0, 0.03 * (-1) ** m], scale=[0.74, 1.0, 1.0])
    body(f, "all", x=-0.66, z=-0.35, lean=0.04)
    f.set("head", rot=[0.02, 0.15, 0.2])
    behind_rail(f)
    for arm, side in (("armL", -1.0), ("armR", 1.0)):
        f.reach(arm, [-0.66 + side * 0.2, f.rail + 0.05, 0.0], spread=side * 0.15, long=0.44)
    return standing(f)


def newlyweds(f: Folk) -> tuple:
    body(f, "bride", x=-0.34, z=-0.42, lean=0.04)
    body(f, "groom", x=0.38, z=-0.42, lean=0.04)
    f.set("head", rot=[0.08, 0.3, 0.1])
    f.set("head2", rot=[0.08, -0.3, -0.08])
    behind_rail(f)
    f.set("bL", rot=[-2.0, 0.0, -0.75])                                # sugared almonds for everybody
    f.reach("bR", [-0.05, f.rail + 0.05, -0.02], spread=0.1)
    f.set("gR", rot=[-0.3, 0.0, 2.3])
    return standing(f)


# --- at the windows: upright in the game's space, then on the sill (Sill) ------------------------------
def grandmother_window(f: Folk) -> tuple:
    s = Sill(f, cut=0.93, stand=0.14)
    f.set("all", pos=[0.0, 0.0, 0.0])
    f.set("head", rot=[0.14, 0.2, 0.08])
    f.reach("armL", s.at(-0.38, 0.19, 0.34), spread=-0.15)             # the basket held out over the street
    f.reach("armR", s.at(0.08, 0.08, 0.17), spread=0.25, swivel=True)
    return on_sill(f, s)


def grandfather_window(f: Folk) -> tuple:
    s = Sill(f, cut=0.9)
    f.set("head", rot=[0.12, -0.25, -0.05])
    f.reach("armL", s.at(-0.56, 0.22, 0.3), spread=-0.35)              # the radio held out to the street
    f.reach("armR", s.at(0.08, 0.08, 0.17), spread=0.3, swivel=True)
    return on_sill(f, s)


def tea_man_window(f: Folk) -> tuple:
    s = Sill(f, cut=0.92)
    f.set("head", rot=[0.12, 0.22, 0.0])
    f.reach("armR", s.at(0.44, 0.34, 0.34), spread=0.25)
    f.set("pot", level=0.0)
    f.reach("armL", s.at(-0.16, 0.3, 0.24), spread=0.4)
    f.set("glass", level=0.0)
    f.hide("tea")
    return on_sill(f, s)


def aunt_window(f: Folk) -> tuple:
    s = Sill(f, cut=0.92)
    f.hide("dish", "steam")
    f.set("head", rot=[0.14, 0.2, 0.1])
    f.reach("armL", s.at(-0.06, 0.08, 0.17), spread=-0.3, swivel=True)
    f.set("armR", rot=[0.35, 0.0, 2.5])                                # "come in and eat!"
    return on_sill(f, s)


def lady_window(f: Folk) -> tuple:
    s = Sill(f, cut=0.9)
    f.hide("cage", "gate", "bird")
    f.set("all", pos=[0.0, 0.0, 0.0])
    f.set("head", rot=[0.14, -0.2, 0.14])
    f.reach("armL", s.at(0.12, 0.08, 0.16), spread=-0.3, long=0.5, swivel=True)    # arms folded on the sill
    f.reach("armR", s.at(-0.12, 0.13, 0.19), spread=0.3, swivel=True)
    return on_sill(f, s)


def rug_woman_window(f: Folk) -> tuple:
    s = Sill(f, cut=0.92)
    f.hide("rug", "dust")
    f.set("head", rot=[0.1, 0.18, -0.12])
    f.reach("armL", s.at(-0.04, 0.08, 0.17), spread=-0.3, long=0.54, swivel=True)
    f.set("armR", rot=[-0.5, 0.0, 2.25])                               # she waves
    return on_sill(f, s)


def cats_window(f: Folk) -> tuple:
    for m, (x, z, yaw) in enumerate(((-0.42, 0.22, 0.25), (0.0, 0.2, -0.05), (0.43, 0.22, -0.3))):
        f.set("cat", m, pos=[x, 0.0, z], rot=[0.0, yaw, 0.0], scale=[1.0, 1.0, 0.72])
        f.set("face", m, rot=[0.1, -yaw * 0.4, 0.1 * (m - 1)])
        f.set("tail", m, pos=[0.17 if m < 2 else -0.17, 0.05, 0.16], rot=[-0.12, 0.0, 0.1 * (1 - m)],
              scale=[1.0, 0.8, 1.0])
    f.set("paw", rot=[-0.3, 0.0, 0.2])
    return on_sill(f, None, keep=("tail", "paw"))


# piece: (scale, recipe); the game's person of each is in PEOPLE_AT_HOME
POSES = {"grandmother": (ADULT, grandmother), "grandfather": (ADULT, grandfather), "tea_man": (ADULT, tea_man),
         "aunt": (ADULT, aunt), "lady": (ADULT, lady), "rug_woman": (ADULT, rug_woman), "painter": (ADULT, painter),
         "twins": (0.85, twins), "bubbles_girl": (CHILD, bubbles_girl), "washing_child": (ADULT, washing_child),
         "newlyweds": (ADULT, newlyweds), "grandmother_window": (ADULT, grandmother_window),
         "grandfather_window": (ADULT, grandfather_window), "tea_man_window": (ADULT, tea_man_window),
         "aunt_window": (ADULT, aunt_window), "lady_window": (ADULT, lady_window),
         "rug_woman_window": (ADULT, rug_woman_window), "cats_window": (0.56, cats_window)}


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
        part = posed(things, name, source) if kit == "tounes5" else soup(things[source], height)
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
