"""The finer people: a face, hands that hold, clothes that hang, at most 850 triangles.

A figure of `[dressing.people.pieces]` that names a `head` is built here, the others in mesh/people.py. It keeps the
plain figure's name, height, pose and box (`_fit`), so nobody in the streets moves. Its joints come from mesh/gait.py at
any `step` of the walk (0 to 1), with the same points in the same order at each, so a later step can make it walk. An
outfit is a cut of the garments in mesh/clothes.py, with a head of mesh/heads.py and the hands and goods of this file.
"""
from __future__ import annotations

import math

import numpy as np

from .builder import MeshBuilder
from .clothes import (VALLEYS, axes, collar, drape, dummy, folds, hull, level, placket, ring, shoes, sleeves, trousers,
                      trunk, underside)
from .gait import SIDES, arms, joints, middle, unit
from .heads import head
from .sculpt import Surface, add_surfaces


def figure(look: dict, body: dict, size: tuple, cfg: dict, rng, box: tuple, step: float = 0.0) -> MeshBuilder:
    """One finer figure at `step` of its walk, fitted into `box` (lowest and highest corner) as it stands at step 0.
    `look`: its outfit, pose and colors; `body` its proportions; `size` its height, the width of its shoulders and its
    belly; `rng` deals its folds."""
    spec, (h, shoulders, belly) = cfg["heads"][look["head"]], size
    look = {"brows": look.get("hair"), "lips": cfg["finer"]["lips"][look["skin"]], **look}
    gait = {**cfg["gait"], "stoop": float(spec.get("stoop", 0.0))}
    fold = folds(rng.uniform(-1.0, 1.0, (2, 12)), float(cfg["finer"]["folds"]))

    def dressed(at: float) -> list:
        sk = joints({**body, **look.get("build", {})}, h, look["pose"], at, shoulders, belly, gait)
        return _DRESS[look["outfit"]](sk, look, spec, fold)

    parts = dressed(step)
    fit = _fit(parts if step == 0.0 else dressed(0.0), box)
    mb = MeshBuilder()
    add_surfaces(mb, [part.move(fit) for part in parts])
    return mb


def _fit(parts: list, box: tuple):
    """The map that puts a figure into its box: each side of the origin is stretched on its own. Cuts are made for the
    box, so this stays within a tenth (tests/test_people.py): more would squeeze heads."""
    pos = np.concatenate([np.array(p.pos) for p in parts])
    (lo, hi), (a, b) = (pos.min(axis=0), pos.max(axis=0)), box
    low, high = a / np.where(lo < 0.0, lo, 1.0), b / hi

    def fit(p):
        q = np.where(p < 0.0, p * low, p * high)
        q[:, 2] = (p[:, 2] - lo[2]) * b[2] / (hi[2] - lo[2])
        return q
    return fit


# --- hands --------------------------------------------------------------------------------------------

# A hand from the wrist to the finger tips, in hand lengths: how far along, toward the palm, half width, half thickness;
# then its thumb: along, toward the thumb's side, toward the palm, radius. Fingers are closed, a little bent, or a fist.
_OPEN = [(.06, 0, .174, .110), (.46, .01, .230, .085), (.72, .07, .202, .070), (.92, .17, .129, .045)]
_FIST = [(.06, 0, .174, .110), (.44, .01, .235, .095), (.60, .12, .218, .070), (.47, .26, .202, .055)]
_THUMB = {False: [(.10, .11, .03, .080), (.36, .240, .09, .062), (.60, .255, .14, .042)],
          True: [(.10, .12, .03, .080), (.34, .245, .14, .062), (.47, .13, .29, .042)]}


def _hand(s: Surface, row: list, limb: tuple, side: float, size: float, skin: str, cloth: str | None = None,
          fist: bool = False) -> None:
    """A hand `size` m long on the end of an arm whose surface `s` ends in `row`, thumb in front, palm to the thigh; a
    sleeve's edge is closed round the wrist in its own `cloth`. A `fist` holds a handle that runs from back to front."""
    d, wrist, way = unit(limb[2] - limb[1]), limb[2], np.array([-0.25 * side, 1.0, 0.0])
    t = unit(way - np.dot(way, d) * d)
    back = side * np.cross(d, t)
    at = lambda a, b, c: wrist + size * (a * d + b * t - c * back)
    path = _FIST if fist else _OPEN
    mid = [at(a, 0, c) for a, c, _, _ in path]
    last = [row[k] for k in (1, 0, 5, 4, 3, 2)]                # the arm's rows run the other way round
    if cloth:
        last = s.row([s.pos[i] for i in last])
    for k, (_, _, wide, thick) in enumerate(path):
        along = unit(mid[min(k + 1, len(mid) - 1)] - mid[max(k - 1, 0)])
        palm = s.row(ring(mid[k], t * wide * size, side * np.cross(along, t) * thick * size, 6, start=math.pi / 6))
        s.band(palm, last, skin if k else cloth or skin, flip=side > 0)
        last = palm
    for a, b, c in ((0, 1, 5), (1, 2, 5), (2, 4, 5), (2, 3, 4)):                                # the finger tips
        s.face(last[a], last[b], last[c], skin, side < 0)
    pts = [at(a, b, c) for a, b, c, _ in _THUMB[fist]]
    u, v = axes(unit(pts[1] - pts[0]), side)
    last = None
    for p, (_, _, _, r) in zip(pts, _THUMB[fist]):
        thumb = s.row([p + size * r * (u * math.cos(w) - v * math.sin(w)) for w in (0.0, 2.1, 4.2)])
        if last:
            s.band(last, thumb, skin, flip=side < 0)
        last = thumb
    s.face(*last, skin, side < 0)


# --- what they carry ----------------------------------------------------------------------------------

def _bag(sk: dict, grip, mat: str) -> Surface:
    """A plastic shopping bag, heavy below, hanging by its two handles in the hand."""
    s, h = Surface(), sk["h"] / 1.7
    x, y, z = grip
    rows = [s.row(ring((x, y, z - down * h), (hw * h, 0, 0), (0, hd * h, 0), 8, 2.8), creases)
            for down, hw, hd, creases in ((.42, .046, .105, ()), (.31, .076, .150, ()), (.14, .034, .125, (0, 4)))]
    for low, high in zip(rows, rows[1:]):
        s.band(low, high, mat)
    s.fan(rows[0][::-1], s.row([(x, y, z - .43 * h)])[0], mat)
    s.fan(rows[-1], s.row([(x, y, z - .15 * h)])[0], mat)
    ends = ((.012, 0), (-.012, .008), (-.012, -.008))
    for way in (1.0, -1.0):                                    # the handles, from its top corners into the fist
        low, high = (s.row([(x + a * h, y + (way * b + c) * h, z + e * h) for a, c in ends])
                     for b, e in ((.108, -.15), (.012, .012)))
        s.band(low, high, mat)
    return s


# --- outfits ------------------------------------------------------------------------------------------

# Sleeves and arms: place along the arm (0 to 2), half width, half depth, how far out and forward (of the height).
_SLEEVES = {
    "shirt": [(.17, .030, .032, .001, 0), (.62, .0265, .029, 0, 0), (1.0, .0235, .0255, .001, -.002),
              (1.93, .0185, .020, 0, 0)],
    "coat": [(.17, .029, .031, .001, 0), (.62, .0255, .0275, 0, 0), (1.0, .023, .025, .001, -.002),
             (1.92, .0205, .022, 0, 0)],
    "jebba": [(.25, .037, .042, .002, 0), (1.0, .037, .046, .005, -.002), (1.34, .040, .053, .006, -.003)],
    "under": [(1.05, .020, .022, 0, 0), (1.93, .018, .0195, 0, 0)],
    "girl": [(.22, .036, .038, .004, 0), (.80, .035, .038, .002, 0), (1.12, .027, .030, .001, -.001)],
    "bare": [(1.05, .021, .022, 0, 0), (1.95, .0155, .017, 0, 0)],
}


def _skirt(sk: dict, rows: list, room: float, fold: tuple, belly: float = 0.0) -> list:
    """Rows of a robe or a skirt round the legs: height, half width, half depth, how deep it folds and how far its
    middle is ahead (of the height)."""
    h = sk["h"]
    return [(hull(sk, z * h, hw * h, hd * h + belly, ahead * h, rows[0][0] * h, room * h, fold, deep * h), VALLEYS)
            for z, hw, hd, deep, ahead in rows]


def _shirt(sk: dict, look: dict, spec: dict, fold: tuple) -> list:
    """A man in a shirt that hangs over his trousers."""
    h, z, d, mat, belly = sk["h"], sk["z"], sk["chest_d"], look["shirt"], sk["belly"]
    s, neck, limbs = Surface(), (sk["neck_r"] * 1.22, 0.028 * h, 0.022 * h), arms(sk)
    hem = level(sk, sk["hip_z"] - 0.012 * h, sk["hip_w"] + 0.010 * h, d + 0.012 * h, 0.0, fold, 0.0055 * h)
    hem[:, 2] += 0.012 * h * np.cos(np.arange(12) * math.pi / 3)                               # its tails hang lower
    waist = level(sk, z["waist"], sk["waist_w"] + 0.007 * h, d + 0.003 * h + belly, belly * 0.4, fold, 0.004 * h)
    chest = level(sk, z["chest"] - 0.012 * h, sk["sw"] * 0.80 + 0.004 * h, d * 1.05 + 0.004 * h)
    rows = [(hem, VALLEYS), (waist, VALLEYS), (chest, (3,))]
    holes = trunk(s, sk, mat, rows, 0.004 * h, 0.031 * h, neck, None, mat)
    ends = sleeves(s, sk, holes, limbs, _SLEEVES["shirt"], mat)
    turned = collar(sk, neck, mat, s, 0.012, 0.012)
    for side in SIDES:
        _hand(s, ends[side], limbs[side], side, 0.105 * h, look["skin"], mat)
    return [s, turned, trousers(sk, look["trousers"]), *shoes(sk, look), *head(spec, look, sk)[0]]


def _coat(sk: dict, look: dict, spec: dict, fold: tuple) -> list:
    """A woman in a long coat and a headscarf that falls over her shoulders, a bag in her hand."""
    h, z, d, mat = sk["h"], sk["z"], sk["chest_d"], look["dress"]
    s, limbs, size = Surface(), arms(sk), 0.100 * h
    rows = _skirt(sk, [(look["hem"], .118, .098, .018, 0), (0.21, .114, .090, .015, 0), (0.38, .109, .083, .008, 0)],
                  .010, fold)
    rows += [(level(sk, z["waist"], sk["waist_w"] + 0.010 * h, d * 0.92 + 0.006 * h), (3,)),
             (level(sk, z["chest"] - 0.01 * h, sk["sw"] * 0.86, d * 1.10 + 0.004 * h, 0.004 * h), (3,))]
    holes = trunk(s, sk, mat, rows, 0.004 * h, 0.030 * h)
    underside(s, sk, mat)
    top, length = limbs[1.0][0], sk["upper_arm"] + sk["forearm"]                # the loaded arm hangs clear of the coat
    side_x = max(p[0] for p in s.pos if p[2] > 0.3 * h)
    wrist = np.array([side_x + 0.050 * h, 0.015 * h, top[2] - 0.965 * length])
    limbs[1.0] = (top, middle(top, wrist, sk["upper_arm"], sk["forearm"], (0.6, -1.0, 0.0)), wrist)
    ends = sleeves(s, sk, holes, limbs, _SLEEVES["coat"], mat)
    parts, scarf = head(spec, look, sk)
    drape(sk, scarf, dummy(sk, rows, 0.004 * h, 0.030 * h), look["scarf"])
    for side in SIDES:
        _hand(s, ends[side], limbs[side], side, size, look["skin"], mat, side > 0)
    grip = wrist + (0.47 * unit(wrist - limbs[1.0][1]) - (0.14, 0, 0)) * size
    return [s, *shoes(sk, look, 0.42), *parts, _bag(sk, grip, look["bag"])]


def _jebba(sk: dict, look: dict, spec: dict, fold: tuple) -> list:
    """A man in a jebba: a wide robe to the ankles, its short wide sleeves open over the shirt's, braid at its neck."""
    h, z, d, mat, belly = sk["h"], sk["z"], sk["chest_d"], look["robe"], sk["belly"]
    s, under, limbs = Surface(), Surface(), arms(sk, 0.22)
    rows = _skirt(sk, [(look["hem"], .138, .088, .021, .010), (0.27, .128, .080, .019, .008),
                       (sk["hip_z"] / h, .118, .077, .012, .005)], .012, fold, belly * 0.3)
    rows.append((level(sk, z["waist"] + 0.02 * h, sk["waist_w"] + 0.022 * h, d + 0.012 * h + belly, belly * 0.4, fold,
                       0.007 * h), VALLEYS))
    neck = (sk["neck_r"] * 1.36, 0.024 * h, 0.012 * h)
    holes = trunk(s, sk, mat, rows, 0.010 * h, 0.040 * h, neck, (look["trim"], 0.011 * h), look["under"])
    underside(s, sk, mat)
    wide = sleeves(s, sk, holes, limbs, _SLEEVES["jebba"], mat)
    ends = sleeves(under, sk, None, limbs, _SLEEVES["under"], look["under"])
    for side in SIDES:                                         # the wide sleeve's lining, then the hand
        edge, (_, elbow, wrist) = np.array([s.pos[i] for i in wide[side]]), limbs[side]
        mid = edge.mean(axis=0)
        rim, deep = mid + (edge - mid) * .97, mid + (edge - mid) * .55 - (wrist - elbow) * .28
        s.band(s.row(rim), s.row(deep), mat, flip=side > 0)
        _hand(under, ends[side], limbs[side], side, 0.105 * h, look["skin"], look["under"])
    feet = shoes(sk, {**look, "legs": look["under"]}, 0.42, True)
    return [s, under, placket(sk, holes["front"], look["trim"]), *feet, *head(spec, look, sk)[0]]


def _girl(sk: dict, look: dict, spec: dict, fold: tuple) -> list:
    """A girl in a dress to the calves, gathered at the waist, with a round white collar and white stockings."""
    h, z, d, mat = sk["h"], sk["z"], sk["chest_d"], look["dress"]
    s, skin, neck, limbs = Surface(), Surface(), (sk["neck_r"] * 1.30, 0.020 * h, 0.0), arms(sk)
    rows = _skirt(sk, [(look["hem"], .133, .078, .020, .022), (sk["hip_z"] / h + 0.01, .104, .070, .013, .010)],
                  .010, fold)
    rows += [(level(sk, z["waist"] - 0.01 * h, sk["waist_w"] + 0.002 * h, d * 0.98, 0.0, fold, 0.003 * h), VALLEYS),
             (level(sk, z["chest"] - 0.01 * h, sk["sw"] * 0.80, d * 1.06), ())]
    holes = trunk(s, sk, mat, rows, 0.004 * h, 0.033 * h, neck, None, look["collar"])
    underside(s, sk, mat)
    sleeves(s, sk, holes, limbs, _SLEEVES["girl"], mat)
    ends = sleeves(skin, sk, None, limbs, _SLEEVES["bare"], look["skin"])
    for side in SIDES:
        _hand(skin, ends[side], limbs[side], side, 0.105 * h, look["skin"])
    round_ = collar(sk, neck, look["collar"], s, 0.020, 0.0, 0.4, 0.004)
    return [s, round_, skin, *shoes(sk, look, 0.8), *head(spec, {**look, "ribbon": look["collar"]}, sk)[0]]


_DRESS = {"shirt": _shirt, "dress": _coat, "jebba": _jebba, "girl": _girl}
