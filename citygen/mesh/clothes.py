"""Clothes of the finer people (mesh/figures.py): shirts, robes, dresses, trousers, shoes and a scarf's cloth, cut for
the joints of mesh/gait.py at any moment of the walk.

A garment is one surface from the hem to the neck (`trunk`), the sleeves sewn into its armholes (`sleeves`): no gap can
open at a shoulder. Its rows have 12 columns: 0 on the right side, 3 in front, 6 on the left, 9 behind. Below the hips a
row is a hull round both legs (`hull`), so a stride pulls the cloth; where it hangs free it falls in folds, its valleys
in the `VALLEYS` columns. Cloth on cloth (a scarf, a collar) is laid on what is below it (`lay`, `collar`). Sizes are in
meters; the numbers of a cut are fractions of the figure's height.
"""
from __future__ import annotations

import math

import numpy as np

from .gait import SIDES, unit
from .heads import SCARF_FOOT
from .sculpt import Surface, reach

N = 12
VALLEYS = (1, 3, 5, 7, 9, 11)
NECK = 0.008                                                   # a neck comes out of the chest this much ahead
LEAN = 0.7                                                     # the slope of the cloth over a lifted heel

# A shoe seen from above, the toe tip at y = 0, in foot lengths: its sole's edge, the edge of its upper, its top.
_SOLE = [(-.02, 0), (-.13, -.08), (-.165, -.30), (-.125, -.86), (0, -1.0), (.125, -.86), (.185, -.32), (.13, -.09)]
_UPPER = [(-.02, -.08, .13), (-.09, -.15, .16), (-.115, -.34, .22), (-.09, -.83, .25), (0, -.94, .26), (.09, -.83, .25),
          (.12, -.36, .20), (.09, -.16, .15)]
_TOP = (0, -.60, .33)


def folds(deal: np.ndarray, deep: float) -> tuple:
    """(how far each column stands out for a fold 1 m deep, radians it is moved by), no two folds alike: `deal` holds
    two rows of numbers from -1 to 1."""
    return deep * np.where(np.isin(np.arange(N), VALLEYS), -1.0, 1.0) * (1.0 + 0.5 * deal[0]), 0.1 * deal[1]


# --- rows of points -----------------------------------------------------------------------------------

def ring(c, u, v, n: int = N, square: float = 2.0, start: float = 0.0) -> np.ndarray:
    """n points round c from +u over +v (the first one `start` radians on), half axes u and v; `square` over 2 fills the
    corners (a chest, a belt)."""
    t = start + np.arange(n) * 2 * math.pi / n
    cos, sin = (np.sign(w) * np.abs(w) ** (2 / square) for w in (np.cos(t), np.sin(t)))
    return np.asarray(c, dtype=np.float64) + cos[:, None] * np.asarray(u, dtype=np.float64) \
        + sin[:, None] * np.asarray(v, dtype=np.float64)


def level(sk: dict, z: float, hw: float, hd: float, y: float = 0.0, fold: tuple | None = None,
          deep: float = 0.0) -> np.ndarray:
    """A level row of a garment on the upper body, turned with it, its folds `deep` m."""
    w = min(max((z - sk["hip_z"]) / max(sk["z"]["chest"] - sk["hip_z"], 1e-6), 0.0), 1.0)
    p = ring((0.0, y, z), (hw, 0.0, 0.0), (0.0, hd, 0.0), square=2.3)
    if fold:
        out = p - (0.0, y, z)
        p = p + out / np.linalg.norm(out, axis=1)[:, None] * (deep * fold[0])[:, None]
    return sk["up"](p, w)


def _legs_at(sk: dict, z: float, room: float) -> np.ndarray:
    """(x, y, radius with `room`) of the legs at height z and just above: cloth hangs from the knee down."""
    out, h, shin_r = [], sk["h"], 1.5 * sk["ankle_r"]
    for hip, knee, ankle in sk["legs"].values():
        for p, q, r0, r1 in ((hip, knee, sk["thigh_r"], sk["knee_r"]), (knee, ankle, sk["knee_r"], shin_r)):
            for t in np.linspace(0.0, 1.0, 9):
                at = p + (q - p) * t
                if z - 0.02 * h <= at[2] <= z + 0.14 * h:
                    out.append((at[0], at[1], r0 + (r1 - r0) * t + room))
    return np.array(out)


def _shoes_at(sk: dict, z: float, hem: float) -> np.ndarray:
    """(x, y) where the shoes push the cloth at height z, as far as they are lifted over its `hem`: cloth leans over a
    heel, `LEAN` m further out for each meter below it and further in above."""
    out, k = [], sk["foot"]
    for side, ((x, y, up), pitch) in sk["feet"].items():
        c, s = math.cos(pitch), math.sin(pitch)
        for a, b, t in [(*p, 0.0) for p in _SOLE] + _UPPER + [_TOP]:
            over = up + (t * c - b * s) * k
            if over >= hem - 0.006 * sk["h"]:
                at = y + (b * c + t * s) * k
                out.append((x + side * a * k, math.copysign(max(abs(at) + LEAN * (over - z), 0.0), at)))
    return np.array(out).reshape(-1, 2)


def hull(sk: dict, z: float, hw: float, hd: float, ahead: float, hem: float, room: float, fold: tuple,
         deep: float) -> np.ndarray:
    """A level row of a robe or a skirt at height z: an ellipse, its middle `ahead` m before the hips, stretched over
    the legs and the shoes where they are lifted over its `hem`, `room` m clear of them; its folds `deep` m."""
    feet, a = _shoes_at(sk, z, hem), np.arange(72) * math.pi / 36
    legs = np.concatenate([_legs_at(sk, z, room), np.column_stack([feet, np.full(len(feet), room)])])
    hold = np.maximum(np.hypot(hw * np.cos(a), hd * np.sin(a)) + ahead * np.sin(a),
                      (legs[:, :1] * np.cos(a) + legs[:, 1:2] * np.sin(a) + legs[:, 2:]).max(axis=0))
    t = np.arange(N) * 2 * math.pi / N + fold[1]
    way = np.arctan2(max(hold[18], hold[54]) * np.sin(t), max(hold[0], hold[36]) * np.cos(t))
    along = np.cos(way[:, None] - a)
    far = np.min(np.where(along > 0.05, hold / np.maximum(along, 0.05), 9.0), axis=1)

    def leg(w):                                                # how far a leg reaches that way
        c, s = np.cos(w)[:, None], np.sin(w)[:, None]
        rest = legs[:, 2] ** 2 - (c * legs[:, 1] - s * legs[:, 0]) ** 2
        far_side = c * legs[:, 0] + s * legs[:, 1] + np.sqrt(np.maximum(rest, 0.0))
        return np.where(rest > 0.0, far_side, 0.0).max(axis=1)

    tight = np.max([leg(way + off) for off in np.linspace(-0.35, 0.35, 7)], axis=0)
    r = np.maximum(far + deep * fold[0], np.minimum(far, tight))
    for x, y in feet:                                          # no straight edge between two columns cuts a heel off
        i, j, u, wide = _between(way, math.atan2(y, x))
        for k, d in ((i, u), (j, 1.0 - u)):
            r[k] = max(r[k], (math.hypot(x, y) + room) / math.cos(wide / 2) * (1.0 + 0.45 * d * (1.0 - 2.0 * d)))
    return np.column_stack([r * np.cos(way), r * np.sin(way), z - 0.15 * deep * fold[0]])


def _between(way: np.ndarray, angle: float) -> tuple:
    """The two columns an angle lies between, how far it is from the first to the second (0 to 1), and the angle they
    are apart."""
    past = (angle - way) % (2 * math.pi)
    i = int(past.argmin())
    j = (i + 1) % len(way)
    wide = float((way[j] - way[i]) % (2 * math.pi))
    return i, j, float(past[i]) / wide, wide


def axes(along, side: float) -> tuple:
    """(outward, forward) across a limb that runs along `along` on `side`."""
    s = np.array([side, 0.0, 0.0])
    u = unit(s - np.dot(s, along) * along)
    return u, np.cross(u, along) * side


def limb(s: Surface, first: list | None, joint: tuple, rows: list, h: float, side: float, n: int, mat: str) -> list:
    """A sleeve or a trouser leg along three joints, sewn to the row `first`: each of `rows` is (place 0 to 2 along the
    joints, half width, half depth, how far it hangs out, how far forward). Returns its last row."""
    a, b, c = (np.asarray(p, dtype=np.float64) for p in joint)
    d1, d2, last = unit(b - a), unit(c - b), first
    for t, *cut in rows:
        wide, deep, out, fore = (h * v for v in cut)
        u, v = axes(unit(d1 + d2) if abs(t - 1.0) < 0.08 else (d1 if t < 1.0 else d2), side)
        at = a + (b - a) * t if t <= 1.0 else b + (c - b) * (t - 1.0)
        row = s.row(ring(at + u * out + v * fore, u * wide, v * deep, n))
        if last is not None:
            s.band(row, last, mat, flip=side < 0)
        last = row
    return last


# --- garments -----------------------------------------------------------------------------------------

def _around(q: list) -> np.ndarray:
    """A whole row from its right half: the side, two points on the way to the front, the middle of the front, then the
    middle of the back and two points on the way back to the side."""
    return np.array(q[:4] + [(-x, y, z) for x, y, z in (q[2], q[1], q[0], q[6], q[5])] + q[4:])


def trunk(s: Surface, sk: dict, mat: str, rows: list, room: float, hole: float, neck: tuple | None = None,
          trim: tuple | None = None, lining: str | None = None) -> dict:
    """A garment on the upper body: `rows` (points, creases) from the hem up, then the chest with two armholes of radius
    `hole` and the shoulders, up to the `neck` (half width, height over the shoulders, how low it opens in front) unless
    a scarf hides it, edged with a `trim` (color, width) and shut inside by a `lining`. `room`: how loose it is. Returns
    the armholes by side and the points down its `front`."""
    ids = [s.row(*row) for row in rows]
    for low, high in zip(ids, ids[1:]):
        s.band(low, high, mat)
    x, z, r = sk["sw"] - 1.1 * sk["arm_r"], sk["z"]["shoulder"] - 0.5 * sk["arm_r"], hole
    f, b = sk["chest_d"] * 1.04 + room, sk["chest_d"] * 0.98 + room
    # their side is the armhole: its lowest and its highest point, the next ones its front and back edge
    pit = [(x - .45 * r, -.1 * r, z - 1.75 * r),
           (x - .25 * r, .95 * r, z - 1.2 * r), (x * .62, f, z - 1.35 * r), (0, f * .97, z - 1.4 * r),
           (0, -b * .95, z - 1.3 * r), (x * .60, -b, z - 1.3 * r), (x - .25 * r, -.95 * r, z - 1.2 * r)]
    top = [(x + .08 * r, -.10 * r, z + .52 * r),
           (x - .08 * r, .80 * r, z + .02 * r), (x * .58, f * .88, z + .1 * r), (0, f * .84, z - .1 * r),
           (0, -b * .98, z + .35 * r), (x * .58, -b * .97, z + .35 * r), (x - .08 * r, -.84 * r, z + .06 * r)]
    low, high = (s.row(sk["up"](_around(q))) for q in (pit, top))
    s.band(ids[-1], low, mat)
    for a in (1, 7):                                           # front and back between the armholes
        s.band(low[a:a + 5], high[a:a + 5], mat, closed=False)
    out = {1.0: [high[0], high[1], low[1], low[0], low[11], high[11]],
           -1.0: [high[6], high[5], low[5], low[6], low[7], high[7]]}
    middle = [high[3], low[3]]
    if neck:
        wide, up, vee = neck
        cuts = [(wide, up, mat)] if trim is None else [(wide + trim[1], up - 0.4 * trim[1], mat), (wide, up, trim[0])]
        for rn, zn, color in cuts:
            edge = ring((0.0, NECK * sk["h"], sk["z"]["shoulder"] + zn), (rn, 0, 0), (0, rn * 1.05, 0))
            edge[:, 2] -= 0.35 * (edge[:, 1] + 0.3 * rn)       # low in front, high at the nape
            edge[3] += (0.0, 0.25 * vee, -vee)
            row = s.row(sk["up"](edge))
            s.band(high, row, color)
            high = row
        middle = [high[3], *middle]
        if lining:
            shut = s.row([s.pos[i] for i in high])
            s.fan(shut, s.row([sk["up"](np.array([0.0, 0.0, sk["z"]["shoulder"] + up + 0.3 * wide]))])[0], lining)
    return {**out, "front": [s.pos[i] for i in middle]}


def sleeves(s: Surface, sk: dict, holes: dict | None, limbs: dict, rows: list, mat: str) -> dict:
    """Both sleeves (or bare arms), sewn into the armholes. Returns their last rows by side."""
    return {side: limb(s, holes and holes[side], limbs[side], rows, sk["h"], side, 6, mat) for side in SIDES}


def underside(s: Surface, sk: dict, mat: str) -> None:
    """Shuts a skirt or a robe a little above its hem, its first row: from below nobody looks into an empty shell."""
    hem = np.array(s.pos[:N]) * (0.97, 0.97, 1.0) + (0.0, 0.0, 0.004 * sk["h"])
    s.fan(s.row(hem)[::-1], s.row([hem.mean(axis=0) + (0.0, 0.0, 0.03 * sk["h"])])[0], mat)


def collar(sk: dict, neck: tuple, mat: str, under: Surface, wide: float, points: float = 0.0, ahead: float = 1.0,
           stand: float = 0.016) -> Surface:
    """A turned-down collar: from its fold round the neck, `stand` over the garment's edge, down to its own edge `wide`
    out on the cloth `under` it (in front `ahead` times that), with two `points` in front."""
    s, h, rn, top = Surface(), sk["h"], neck[0], sk["z"]["shoulder"] + neck[1] + stand * sk["h"]
    t = np.radians(np.linspace(106.0, 434.0, 9))
    cos, sin = np.cos(t), np.sin(t)
    fold = np.column_stack([rn * 0.98 * cos, NECK * h + rn * 1.03 * sin, top - 0.32 * rn * sin])
    out = wide * h * np.where(sin > 0.0, ahead, 1.0)
    edge = np.column_stack([(rn + wide * h) * cos, NECK * h + (rn * 1.05 + out) * sin, np.zeros(9)])
    edge[[0, -1], :2] += np.array([[-1.0, 0.35], [1.0, 0.35]]) * points * h
    edge = sk["up"](edge)
    for p in edge:                                             # as high as the cloth is there
        p[2] = sk["z"]["chest"]
        p[2] += float(reach(under, p, np.array([[0.0, 0.0, 1.0]]))[0]) + 0.004 * h
    ids = s.row(edge)
    s.band(ids, s.row(sk["up"](fold)), mat, closed=False)
    lay(s, 0, ids, under, sk["up"](np.array([0.0, 0.0, sk["z"]["shoulder"] - 0.07 * h])), 0.003 * h)
    return s


def placket(sk: dict, front: list, mat: str) -> Surface:
    """The braid down the front of a jebba, on the middle of its chest (`front`: those points, from the neck down)."""
    s, h = Surface(), sk["h"]
    rows = [s.row([p + (x * h, 0.0035 * h, 0.001 * h) for x in (0.0065, -0.0065)]) for p in front]
    for high, low in zip(rows, rows[1:]):
        s.band(low, high, mat, closed=False)
    return s


def trousers(sk: dict, mat: str) -> Surface:
    """Trousers from under the shirt: one surface, the legs joined at the crotch, down over the shoes."""
    s, h, d = Surface(), sk["h"], sk["chest_d"]
    fork = sk["hip_z"] - 0.045 * h
    c, belt = (s.row(sk["up"](ring((0.0, y, z), (hw, 0, 0), (0, hd, 0), square=2.4), 0.0)) for z, hw, hd, y in (
        (fork, sk["hip_w"] * 1.02, d, -0.004 * h), (sk["hip_z"] + 0.03 * h, sk["hip_w"] * 0.95, d * 0.98, 0.0)))
    s.band(c, belt, mat)
    mid = s.row([(0.0, -0.004 * h, fork - 0.014 * h)])[0]
    rows = [(0.52, .044, .049, .002, .001), (0.97, .035, .039, 0, .003), (2.05, .0335, .041, 0, .005)]
    for side, loop in ((1.0, [*c[:4], mid, *c[9:]]), (-1.0, [*c[6:2:-1], mid, *c[9:6:-1]])):
        limb(s, loop, sk["legs"][side], rows, h, side, 8, mat)
    return s


def shoes(sk: dict, look: dict, shaft: float = 0.0, slipper: bool = False) -> list:
    """Shoes with a sole whose edge stands out all round, and a stocking up to `shaft` of the shin (color `legs`)."""
    out, thick, low = [], .03 if slipper else .055, 0.72 if slipper else 1.0
    for side in SIDES:
        (x, y, z), pitch = sk["feet"][side]
        c, s, flip = math.cos(pitch), math.sin(pitch), side < 0

        def put(points):
            p = np.array(points, dtype=np.float64) * sk["foot"]
            return np.column_stack([x + side * p[:, 0], y + p[:, 1] * c + p[:, 2] * s, z - p[:, 1] * s + p[:, 2] * c])

        sole, upper = Surface(), Surface()
        ground = sole.row(put([(a * .97, b * .985 - .005, 0) for a, b in _SOLE]))
        sole.band(ground, sole.row(put([(a, b, thick) for a, b in _SOLE])), look["sole"], flip=flip)
        if sk["pose"] != "stand":                              # a lifted heel shows the sole
            for k in range(1, 7):
                sole.face(ground[0], ground[k + 1], ground[k], look["sole"], flip)
        edge = upper.row(put([(a, b, z * low) for a, b, z in _UPPER]))
        welt = upper.row(put([(a * .97, b * .985 - .008, thick * .5) for a, b in _SOLE]))
        upper.band(welt, edge, look["shoes"], flip=flip)
        upper.fan(edge, upper.row(put([(_TOP[0], _TOP[1], _TOP[2] * low)]))[0], look["shoes"], flip)
        out += [sole, upper]
        if shaft:
            leg, (_, knee, ankle), thin, calf = Surface(), sk["legs"][side], sk["ankle_r"], sk["knee_r"] - sk["ankle_r"]
            u, v = axes(unit(ankle - knee), side)
            rows = [leg.row(ring(ankle + (knee - ankle) * t, u * r, v * r, 6))
                    for t, r in ((-.05, thin * 1.1), (shaft, thin + calf * min(1.6 * shaft, 1.0)))]
            leg.band(*rows, look["legs"], flip=flip)
            out.append(leg)
    return out


# --- cloth on cloth -----------------------------------------------------------------------------------

# A headscarf's cloth on the shoulders, per column of its foot (right front, right, middle, left, left front, left side,
# back (3), right side): how high its rows lie, in degrees seen from inside the chest, then which of them are ridges.
_DRAPE = [[58, 54, 50, 50, 55, 60, 56, 54, 56, 60], [40, 27, 18, 14, 34, 46, 38, 30, 38, 46],
          [24, 6, -10, -26, 12, 31, 18, 12, 18, 31]]
_RIDGES = np.array([1, 0, 1, 0, 1, 1, 0, 1, 0, 1])


def drape(sk: dict, scarf: tuple, under: Surface, mat: str) -> None:
    """A headscarf (its surface, its points by name right and left) from the neck down: over the shoulders of the
    garment `under` it, its end on the chest."""
    s, (right, left) = scarf
    foot = [right[n] for n in SCARF_FOOT[2::-1]] + [left[n] for n in SCARF_FOOT[1:]]
    foot += [right[n] for n in SCARF_FOOT[-2:2:-1]]
    h, eye = sk["h"], sk["up"](np.array([0.0, 0.0, sk["z"]["shoulder"] - 0.07 * sk["h"]]))
    at = np.array([s.pos[i] for i in foot]) - eye
    way = np.arctan2(at[:, 1], at[:, 0])
    first, last, ids, off = len(s.faces), foot, [], (0.004 + 0.007 * _RIDGES) * h
    for high in _DRAPE:
        e = np.radians(high)
        dirs = np.column_stack([np.cos(e) * np.cos(way), np.cos(e) * np.sin(way), np.sin(e)])
        row = s.row(eye + dirs * (reach(under, eye, dirs) + off)[:, None], np.flatnonzero(_RIDGES == 0))
        s.band(row, last, mat)
        ids, last = ids + row, row
    lay(s, first, ids, under, eye, 0.004 * h)


def dummy(sk: dict, rows: list, room: float, hole: float) -> Surface:
    """A garment without arms and shut everywhere, like a tailor's dummy: what a scarf or a shawl lies on."""
    s, h = Surface(), sk["h"]
    holes = trunk(s, sk, "", rows, room, hole, (sk["neck_r"] * 1.2, 0.034 * h, 0.0))
    neck = list(range(len(s.pos) - N, len(s.pos)))
    s.fan(neck, s.row([sk["up"](np.array([0.0, 0.0, sk["z"]["shoulder"] + 0.05 * h]))])[0], "")
    for side in SIDES:                                         # the head of the arm stands out of its hole
        tip = np.mean([s.pos[i] for i in holes[side]], axis=0) + (side * 0.55 * hole, 0.0, 0.3 * hole)
        s.fan(holes[side], s.row([tip])[0], "")
    return s


def lay(s: Surface, first: int, ids: list, under: Surface, eye, room: float) -> None:
    """Cloth laid over cloth: the points `ids` of a surface move away from `eye` until all its faces from the `first` on
    are `room` m over the surface below."""
    share = np.array([(i, j, 5 - i - j) for i in range(6) for j in range(6 - i)]) / 5.0
    faces = np.array(s.faces[first:])
    for _ in range(4):
        pos = np.array(s.pos)
        at = np.einsum("kc,fcx->fkx", share, pos[faces] - eye).reshape(-1, 3)
        size = np.linalg.norm(at, axis=1)
        lack = (reach(under, eye, at / size[:, None]) + room - size).reshape(len(faces), -1)
        more = np.zeros(len(pos))
        for c in range(3):
            np.maximum.at(more, faces[:, c], np.where(share[:, c] > 0.0, lack, 0.0).max(axis=1))
        for i in ids:
            both = [i, s.twin[i]] if i in s.twin else [i]
            for k in both:
                s.pos[k] = pos[i] + unit(pos[i] - eye) * 0.8 * max(more[j] for j in both)
