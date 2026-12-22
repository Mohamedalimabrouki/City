"""Sitting street cats: smooth lofted bodies, a wedge face, pointed ears and a wrapped tail."""
import math

import numpy as np

from .builder import MeshBuilder
from .plants import smooth_add, smooth_normals

INNER, NOSE, PUPIL = "cats_pink", "cats_pink", "paint_black"


def _loft(path, radii, sides: int, paint, flat: bool = False):
    """Rings swept along `path`; `radii` are (across, other) per ring, (0, 0) closes it to a point.

    `flat` marks a path lying on the ground. `paint(band, angle)` names each face's material.
    """
    path = np.asarray(path, dtype=np.float64)
    pos, rings = [], []
    for k, (p, (ra, rb)) in enumerate(zip(path, radii)):
        t = path[min(k + 1, len(path) - 1)] - path[max(k - 1, 0)]
        t = t / np.linalg.norm(t)
        u = np.cross([0.0, 0.0, 1.0], t) if flat else np.array([1.0, 0.0, 0.0]) - t[0] * t
        u = u / np.linalg.norm(u)
        v = np.cross(t, u)
        n = 1 if ra == 0 else sides
        a = np.arange(n) * 2 * math.pi / sides
        rings.append([len(pos) + (j % n) for j in range(sides)])
        pos += list(p + np.cos(a)[:, None] * u * ra + np.sin(a)[:, None] * v * rb)
    faces, mats = [], []
    for k in range(len(path) - 1):
        for j in range(sides):
            a, b = rings[k][j], rings[k][(j + 1) % sides]
            c, d = rings[k + 1][(j + 1) % sides], rings[k + 1][j]
            for f in ((a, b, c), (a, c, d)):
                if len(set(f)) == 3:
                    faces.append(f)
                    mats.append(paint(k, (j + 0.5) * 360 / sides))
    return np.array(pos), np.array(faces), mats


def _blob(center, rx: float, ry: float, rz: float, sides: int, mat: str, dome: bool = False):
    """A rounded form standing on its vertical axis; a `dome` has no underside (it sits on the ground)."""
    x, y, z = center
    if dome:
        levels = [(0.0, 1.0), (0.65, 0.8), (1.0, 0.0)]
    else:
        levels = [(-1.0, 0.0), (-0.5, 0.85), (0.45, 0.87), (1.0, 0.0)]
    return _loft([(x, y, z + h * rz) for h, _ in levels], [(s * rx, s * ry) for _, s in levels], sides,
                 lambda k, a: mat)


def _front_y(pos, faces, x: float, z: float) -> float:
    """The frontmost y of a mesh at (x, z): where a face feature has to sit."""
    best = -1.0
    for tri in pos[faces]:
        a, b, c = tri[:, [0, 2]]
        m = np.array([b - a, c - a]).T
        if abs(np.linalg.det(m)) < 1e-12:
            continue
        s, t = np.linalg.solve(m, np.array([x, z]) - a)
        if s >= -1e-6 and t >= -1e-6 and s + t <= 1 + 1e-6:
            best = max(best, tri[0, 1] + s * (tri[1, 1] - tri[0, 1]) + t * (tri[2, 1] - tri[0, 1]))
    return best


def _body(c: dict):
    """Rump to neck: round hips, a narrow waist, a full chest; tabby bands on the back, a bib in front."""
    path = [(0, -0.045, 0.004), (0, -0.048, 0.05), (0, -0.035, 0.105), (0, -0.01, 0.16),
            (0, 0.018, 0.215), (0, 0.035, 0.265), (0, 0.042, 0.31), (0, 0.045, 0.36)]
    radii = [(0.07, 0.065), (0.092, 0.084), (0.08, 0.076), (0.064, 0.066),
             (0.063, 0.064), (0.055, 0.054), (0.039, 0.039), (0.036, 0.036)]

    def paint(k, a):
        if 36 < a < 144 and 2 <= k <= 5:
            return c["bib"]
        return c["stripe"] if a > 180 and k in (1, 3, 5) else c["base"]
    return _loft(path, radii, 10, paint)


def _head(c: dict):
    """A wedge head: broad at the cheeks, narrowing to the muzzle, with a tabby mark on the crown."""
    path = [(0, 0.0, 0.378), (0, 0.016, 0.378), (0, 0.048, 0.378), (0, 0.078, 0.375),
            (0, 0.101, 0.367), (0, 0.112, 0.363)]
    radii = [(0, 0), (0.046, 0.043), (0.069, 0.054), (0.058, 0.049), (0.033, 0.031), (0, 0)]

    def paint(k, a):
        if k >= 3 and 20 < a < 160:                 # v points down on a head lofted toward +y
            return c["bib"]
        return c["stripe"] if k in (1, 3) and 216 < a < 324 else c["base"]
    return _loft(path, radii, 10, paint)


def _face(c: dict, head):
    """Eyes with slit pupils and the nose, laid just proud of the head."""
    pos, faces, _ = head
    meshes = []

    def patch(points, mat, lift):
        p = np.array([(x, _front_y(pos, faces, x, z) + lift, z) for x, z in points])
        tris = [(0, k, k % (len(p) - 1) + 1) for k in range(1, len(p))]
        meshes.append((p, np.array(tris), [mat] * len(tris)))

    for s in (-1, 1):
        x, z = s * 0.027, 0.386
        ring = [(x - 0.015, z - s * 0.002), (x, z - 0.009), (x + 0.015, z + s * 0.002), (x, z + 0.009)]
        patch([(x, z), *ring], c["eye"], 0.003)
        patch([(x, z), (x - 0.0035, z), (x, z - 0.0085), (x + 0.0035, z), (x, z + 0.0085)], PUPIL, 0.0042)
    nose = np.array([(-0.008, 0.128, 0.368), (0.0, 0.13, 0.358), (0.008, 0.128, 0.368)])
    meshes.append((nose, np.array([(0, 2, 1)]), [NOSE]))
    return meshes


def _ears(c: dict):
    """Two pointed ears: a pink hollow in front, the coat behind."""
    meshes = []
    for s in (-1, 1):
        outer = np.array([s * 0.066, 0.045, 0.405])
        inner = np.array([s * 0.014, 0.055, 0.424])
        back = np.array([s * 0.04, 0.022, 0.408])
        tip = np.array([s * 0.058, 0.043, 0.47])
        pts = np.array([outer, inner, back, tip])
        faces = [(0, 3, 1), (1, 3, 2), (2, 3, 0)] if s < 0 else [(0, 1, 3), (1, 2, 3), (2, 0, 3)]
        meshes.append((pts, np.array(faces[1:]), [c["base"]] * 2))
        front = [tuple(pts[i]) for i in faces[0]]
        mid = np.mean(front, axis=0) - (0.0, 0.006, 0.0)   # the hollow of the ear
        cup = np.array([*front, mid])
        meshes.append((cup, np.array([(0, 1, 3), (1, 2, 3), (2, 0, 3)]), [INNER] * 3))
    return meshes


def _limbs(c: dict):
    """Folded haunches, hind feet, two straight forelegs and their paws."""
    meshes = []
    for s in (-1, 1):
        meshes.append(_blob((s * 0.072, -0.032, 0.072), 0.047, 0.08, 0.072, 8, c["base"]))
        meshes.append(_blob((s * 0.09, 0.04, 0.0), 0.027, 0.048, 0.032, 6, c["paws"], dome=True))
        meshes.append(_loft([(s * 0.036, 0.04, 0.215), (s * 0.034, 0.072, 0.11), (s * 0.033, 0.082, 0.018)],
                            [(0.03, 0.034), (0.019, 0.021), (0.017, 0.018)], 6,
                            lambda k, a: c["paws"] if k == 1 else c["base"]))
        meshes.append(_blob((s * 0.033, 0.096, 0.0), 0.025, 0.033, 0.03, 6, c["paws"], dome=True))
        meshes.append(_blob((s * 0.014, 0.111, 0.352), 0.018, 0.018, 0.014, 5, c["bib"]))   # whisker pads
    return meshes


def _tail(c: dict):
    """The tail sweeps from the rump round one flank and curls in front of the paws."""
    s = c["tail"]
    path = [(0.0, -0.095, 0.035), (s * 0.06, -0.118, 0.027), (s * 0.109, -0.075, 0.023), (s * 0.116, -0.005, 0.022),
            (s * 0.108, 0.06, 0.021), (s * 0.07, 0.108, 0.019), (s * 0.02, 0.116, 0.024)]
    radii = [(0.026, 0.026), (0.023, 0.023), (0.021, 0.021), (0.019, 0.019), (0.018, 0.018), (0.015, 0.015), (0, 0)]
    return _loft(path, radii, 6, lambda k, a: c["stripe"] if k in (2, 4) else c["base"], flat=True)


def cat(c: dict, box_min, box_max) -> MeshBuilder:
    """One sitting cat with coat `c`, fitted exactly into the box the old piece filled."""
    head = _head(c)
    meshes = [_body(c), head, *_face(c, head), *_ears(c), *_limbs(c), _tail(c)]
    every = np.concatenate([m[0] for m in meshes])
    lo, span = every.min(0), np.ptp(every, axis=0)
    fit = (np.asarray(box_max) - np.asarray(box_min)) / span
    mb = MeshBuilder()
    for pos, faces, mats in meshes:
        pos = np.asarray(box_min) + (pos - lo) * fit
        nrm = smooth_normals(pos, faces)
        for mat in dict.fromkeys(mats):
            own = faces[[m == mat for m in mats]]
            used, index = np.unique(own, return_inverse=True)
            smooth_add(mb, mat, pos[used], index.reshape(-1, 3), nrm[used])
    return mb


def pieces(seed: int, cfg: dict) -> dict:
    """The four street cats. No random draws: each coat is set in the style."""
    return {name: cat(cfg[name], cfg["box_min"], cfg["box_max"])
            for name in ("cat_black", "cat_ginger", "cat_grey", "cat_white")}
