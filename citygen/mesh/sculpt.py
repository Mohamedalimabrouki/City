"""Smooth surfaces made by hand: rows of points stitched into one mesh whose faces share their corners, so the light
runs over it without a seam. Where cloth folds, a column of points is a crease: the light breaks there, so a fold has a
soft ridge and a sharp valley. A face keeps its own material (a sleeve that ends in a hand). Generator axes, meters.
"""
from __future__ import annotations

import numpy as np

from .builder import MeshBuilder


class Surface:
    def __init__(self):
        self.pos, self.faces, self.mats, self.twin = [], [], [], {}

    def row(self, points, creases=()) -> list:
        """Add points and return their numbers; at the columns in `creases` the faces that follow get a corner of their
        own, so the light breaks there."""
        first = len(self.pos)
        self.pos += [np.asarray(p, dtype=np.float64) for p in points]
        out = list(range(first, len(self.pos)))
        for c in creases:
            self.twin[out[c]] = len(self.pos)
            self.pos.append(self.pos[out[c]])
        return out

    def face(self, a: int, b: int, c: int, mat: str, flip: bool = False) -> None:
        if a != b and b != c and a != c:                  # rows may share points: no triangle without a surface
            self.faces.append((a, c, b) if flip else (a, b, c))
            self.mats.append(mat)

    def band(self, low: list, high: list, mat: str, closed: bool = True, flip: bool = False) -> None:
        """The strip between two rows of equally many points, `low` under `high`, both counter-clockwise seen from above
        (then its faces look outward; `flip` for a mirrored part). Left and right halves are cut alike, so that a
        figure is as even as its points."""
        n = len(low)
        for i in range(n if closed else n - 1):
            j, twin = (i + 1) % n, self.twin
            a, b, c, d = twin.get(low[i], low[i]), low[j], high[j], twin.get(high[i], high[i])
            for t in ((a, b, d), (b, c, d)) if closed and n <= 4 * i < 3 * n else ((a, b, c), (a, c, d)):
                self.face(*t, mat, flip)

    def fan(self, ring: list, tip: int, mat: str, flip: bool = False) -> None:
        """A closed row shut by one point (above a row that runs counter-clockwise seen from above)."""
        for a, b in zip(ring, ring[1:] + ring[:1]):
            self.face(a, b, tip, mat, flip)

    def named(self, points: dict, faces: str, mat: str) -> tuple:
        """A half given by names, `{name: (x, y, z)}` with x >= 0 and faces "a b c,b d c": added with its mirror image;
        points on x = 0 are shared. Returns {name: number} of the right half and of the left one."""
        right = dict(zip(points, self.row(points.values())))
        aside = [n for n, p in points.items() if p[0] != 0.0]
        left = {**right, **dict(zip(aside, self.row([(-points[n][0], *points[n][1:]) for n in aside])))}
        for t in faces.replace("\n", "").split(","):
            a, b, c = t.split()
            self.face(right[a], right[b], right[c], mat)
            self.face(left[a], left[b], left[c], mat, flip=True)
        return right, left

    def move(self, f) -> "Surface":
        """Every point p moved to f(p) (an array in, an array out)."""
        self.pos = list(f(np.array(self.pos)))
        return self


def normals(pos: np.ndarray, faces: np.ndarray) -> np.ndarray:
    """Vertex normals weighted by each face's angle there: a long thin triangle counts no more than its corner fills."""
    t = pos[faces]
    n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
    n /= np.maximum(np.linalg.norm(n, axis=1), 1e-12)[:, None]
    out = np.zeros_like(pos)
    for k in range(3):
        a, b = t[:, (k + 1) % 3] - t[:, k], t[:, (k + 2) % 3] - t[:, k]
        size = np.maximum(np.linalg.norm(a, axis=1) * np.linalg.norm(b, axis=1), 1e-12)
        np.add.at(out, faces[:, k], n * np.arccos(np.clip((a * b).sum(axis=1) / size, -1.0, 1.0))[:, None])
    return out / np.maximum(np.linalg.norm(out, axis=1), 1e-12)[:, None]


def reach(surface: Surface, eye, dirs: np.ndarray) -> np.ndarray:
    """How far a surface reaches from `eye` along each direction (0 where it is not met): what cloth lies on."""
    t = np.array(surface.pos)[np.array(surface.faces)] - np.asarray(eye, dtype=np.float64)
    a, e1, e2 = -t[:, 0], t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]
    dirs, side = np.asarray(dirs, dtype=np.float64), np.cross(a, e1)
    det = dirs @ np.cross(e2, e1).T
    safe = np.where(np.abs(det) < 1e-14, 1.0, det)
    u, v, far = (dirs @ np.cross(e2, a).T) / safe, (dirs @ side.T) / safe, (side * e2).sum(axis=1) / safe
    hit = (np.abs(det) >= 1e-14) & (u >= -1e-6) & (v >= -1e-6) & (u + v <= 1.0 + 1e-6)
    return np.maximum(np.where(hit, far, 0.0).max(axis=1), 0.0)


def add_surfaces(mb: MeshBuilder, surfaces: list) -> None:
    """Put surfaces into a builder, each with its own smooth normals, split by material."""
    for s in surfaces:
        pos, faces = np.array(s.pos), np.array(s.faces)
        nrm = normals(pos, faces)
        for mat in dict.fromkeys(s.mats):
            own = faces[[m == mat for m in s.mats]]
            used, index = np.unique(own, return_inverse=True)
            mb.add(mat, pos[used], nrm[used], pos[used][:, :2], index.reshape(-1, 3))
