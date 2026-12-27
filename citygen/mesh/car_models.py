"""The parked cars' shapes (mesh/vehicles.py), from the numbers of `[dressing.vehicles.shapes]`: hatchback,
sedan, yellow taxi, small van, louage, one-ton pickup and the old pickup with a canvas cover (bache).
Without that table vehicles.py keeps its plain shapes.

Generator axes as in mesh/props.py: x along the car (nose toward +x), y across, z up, the origin on the
ground under the middle. A body is lofted from cross sections along x: on each side a bottom line that
rises round the wheels (the arches), a crisp shoulder line and the belt under the glass; rounded faces
close nose and tail; bonnet and boot have a crown; the glass house has pillars, dark seals, a curved
windscreen and roof. Wheels, lamps, grille, plates, door lines, handles, mirrors and wipers lie on those
surfaces. Every corner carries its own normal, so painted curves shade smoothly and folds stay sharp.
BODY and STRIPE are renamed to each piece's colors (vehicles.py).
"""
from __future__ import annotations

import math

import numpy as np

from .builder import MeshBuilder

BODY, STRIPE = "BODY", "STRIPE"
TRIM, GLASS, LIGHT, TAIL = "car_trim", "glass_dark", "car_light", "car_tail"
AMBER, RIM, SIGN, TARP, WOOD = "car_amber", "car_rim", "taxi_sign", "car_tarp", "car_wood"

ACROSS = (-1.0, -0.86, 0.0, 0.86, 1.0)          # a cross section of bonnet, roof and faces, side to side
UP = (0.0, 0.08, 0.9, 1.0)                      # up a pillar: belt, dark seal, glass, roof rail
SIDE = np.array([1.0, -1.0, 1.0])               # the other side of the car
GLYPHS = {"T": [((0, 1), (1, 1)), ((0.5, 0), (0.5, 1))], "X": [((0, 0), (1, 1)), ((0, 1), (1, 0))],
          "A": [((0, 0), (0.5, 1)), ((0.5, 1), (1, 0)), ((0.2, 0.34), (0.8, 0.34))], "I": [((0.5, 0), (0.5, 1))]}


def shapes(table: dict) -> tuple:
    """({type: mesh}, {type: mesh of what some of them carry}) from the shapes table: each type's own numbers
    over the shared ones (`like` takes another type's numbers first: the taxi is a sedan)."""
    shared = {k: v for k, v in table.items() if not isinstance(v, dict)}
    cars, loads = {}, {}
    for kind, own in table.items():
        if not isinstance(own, dict):
            continue
        spec = {**shared, **table.get(own.get("like", ""), {}), **own}
        cars[kind] = _Car(spec).body().mesh()
        if "rack" in spec or "crates" in spec:
            loads[kind] = _Car(spec).load().mesh()
    return cars, loads


def _unit(v) -> np.ndarray:
    v = np.asarray(v, dtype=float)
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)


def _smooth(pos: np.ndarray, out) -> np.ndarray:
    """Smooth normals of a grid of points (n, m, 3), turned toward `out` (a direction, or one per point)."""
    n = _unit(np.cross(np.gradient(pos, axis=0), np.gradient(pos, axis=1)))
    out = np.broadcast_to(np.asarray(out, dtype=float), pos.shape)
    flat = np.linalg.norm(n, axis=2) < 0.5
    n[flat] = _unit(out[flat])
    n[np.sum(n * out, axis=2) < 0] *= -1
    return n


class _Car:
    """One type's numbers, the surfaces its parts lie on, and its triangles by material."""

    def __init__(self, spec: dict):
        self.s = s = spec
        self.soup: dict = {}                             # material -> [(T, 3, 6): corner and normal]
        self.hw = s["width"] / 2 - 0.008                 # the body; the arch lips stand 1.2 cm prouder
        self.r = float(s["wheel"])
        self.zc = self.r * math.cos(math.pi / s["wheel_sides"])   # a flat bottom face stands on the ground
        self.ra = self.r + float(s["arch_gap"])
        self.th0 = math.asin(max(s["sill"] - self.zc, 0.0) / self.ra)   # a half round, less over a high sill
        self.arch = self.ra * math.cos(self.th0)         # half the arch's length along the sill
        self.ends = {1: s["nose"], -1: s["tail"]}        # [bumper bottom, roundness, width there, lean back]
        self.corner = {e: s["length"] / 2 - s["proud"] - self.ends[e][1] for e in (1, -1)}
        front, rear = s["cabin"][1], s["cabin"][2]     # the roof's middle point: on a window's edge
        self.mid = min((v for w in s["windows"] for v in (w[1] + s["seal"], w[3] - s["seal"])),
                       key=lambda v: abs(v - (front + rear) / 2))
        self.x, self.flat = self._stations()
        self.rail = np.array([self._rail(x) for x in self.x])    # (stations, 3 lines, (y, z))
        self.at = np.array([[self._face_x(self._end(x), y, z) if self._end(x) else x for y, z in lines]
                            for x, lines in zip(self.x, self.rail)])     # where each corner stands along x

    def mesh(self) -> MeshBuilder:
        """The triangles as a builder, corners shared where place and normal agree."""
        mb = MeshBuilder()
        for mat in sorted(self.soup):
            v = np.concatenate(self.soup[mat]).reshape(-1, 6)
            _, first, back = np.unique(np.round(v, 4), axis=0, return_index=True, return_inverse=True)
            mb.add(mat, v[first, :3], v[first, 3:], np.zeros((len(first), 2)), back.reshape(-1, 3))
        return mb

    def body(self) -> "_Car":
        s = self.s
        self._sides()
        self._faces()
        self._tops()
        screen = self._glass_house()
        self._wheels()
        self._arches()
        self._ends()
        self._doors()
        self._mirrors()
        self._wipers(screen)
        for key, part in (("stripe", self._stripe), ("bed", self._bed), ("canvas", self._canvas), ("sign", self._sign)):
            if key in s:
                part()
        return self

    def load(self) -> "_Car":
        """What only some pieces of a type carry: the louage's roof luggage, the pickup's crates."""
        if "rack" in self.s:
            self._rack()
        if "crates" in self.s:
            self._crates()
        return self

    # --- triangles ----------------------------------------------------------------------------------
    def _tris(self, mat: str, pos: np.ndarray, nrm: np.ndarray, idx: np.ndarray) -> None:
        """Triangles idx over corners pos with normals nrm, wound to face their normals, empty ones left out."""
        p, n = pos[idx], nrm[idx]
        face = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])
        keep = np.linalg.norm(face, axis=1) > 1e-8
        p, n, face = p[keep], n[keep], face[keep]
        back = np.sum(face * n.sum(axis=1), axis=1) < 0
        p[back], n[back] = p[back][:, ::-1], n[back][:, ::-1]
        self.soup.setdefault(mat, []).append(np.concatenate([p, n], axis=2))

    def _grid(self, pos, nrm, mats) -> None:
        """Quads between the rows and columns of pos (n, m, 3), in `mats` (one name, or rows of names;
        None: left out)."""
        pos, nrm = np.asarray(pos, dtype=float), np.asarray(nrm, dtype=float)
        n, m = pos.shape[:2]
        a = (np.arange(n - 1)[:, None] * m + np.arange(m - 1)).reshape(-1)
        quads = np.stack([a, a + m, a + m + 1, a + 1], axis=1)
        names = np.full((n - 1, m - 1), mats, dtype=object) if isinstance(mats, str) else np.array(mats, dtype=object)
        names = names.reshape(-1)
        for mat in sorted({str(v) for v in names if v is not None}):
            q = quads[names == mat]
            self._tris(mat, pos.reshape(-1, 3), np.broadcast_to(nrm, pos.shape).reshape(-1, 3),
                       np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]]))

    def _both(self, pos, nrm, mats) -> None:
        """A grid on the + side and its mirror image on the other."""
        self._grid(pos, nrm, mats)
        self._grid(np.asarray(pos) * SIDE, np.asarray(nrm) * SIDE, mats)

    def _quad(self, mat: str, pts, out) -> None:
        """A flat four-cornered face, its normal turned toward `out`."""
        p = np.asarray(pts, dtype=float)
        n = _unit(np.cross(p[2] - p[0], p[3] - p[1]))
        if n @ np.asarray(out, dtype=float) < 0:
            n = -n
        self._tris(mat, p, np.tile(n, (4, 1)), np.array([[0, 1, 2], [0, 2, 3]]))

    def _solid(self, mat: str, low, high, faces=("front", "back", "left", "right", "top")) -> None:
        """A six-sided solid from its bottom and top corners, each counter-clockwise from above, starting
        at the rear right (-x, -y)."""
        c = np.array(list(low) + list(high), dtype=float)
        sides = {"bottom": (0, 1, 2, 3), "top": (4, 5, 6, 7), "right": (0, 1, 5, 4), "front": (1, 2, 6, 5),
                 "left": (2, 3, 7, 6), "back": (3, 0, 4, 7)}
        for name in faces:
            q = c[list(sides[name])]
            self._quad(mat, q, q.mean(axis=0) - c.mean(axis=0))

    def _box(self, mat: str, x0, x1, y0, y1, z0, z1, faces=("front", "back", "left", "right", "top")) -> None:
        low = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0)]
        self._solid(mat, low, [(x, y, z1) for x, y, _ in low], faces)

    # --- the shape's lines ----------------------------------------------------------------------------
    def _stations(self) -> tuple:
        """(x of every cross section, x of the ones bonnet and boot use). The arches take most of them."""
        s, a = self.s, self.arch
        rounds = np.linspace(math.pi - self.th0, self.th0, int(s["arch_segments"]) + 1)
        arches = [xa + self.ra * math.cos(t) for xa in s["axles"] for t in rounds]
        more = [x for x, _ in s["belt"]] + [s["cabin"][0], s["cabin"][3]]
        for e, xa in zip((-1, 1), s["axles"]):
            mid = e * (abs(xa) + a + self.corner[e]) / 2
            more += [mid] if all(abs(mid - x) > 0.15 for x in more) else []
        # none too close to the ends: nose and tail lean back, and a section there would fold the side
        more = [x for x in more if 0.12 - self.corner[-1] < x < self.corner[1] - 0.12]
        more += [-self.corner[-1], self.corner[1]]
        ends = [xa + side * a for xa in s["axles"] for side in (-1, 1)]
        return np.unique(np.round(arches + more, 4)), np.unique(np.round(more + ends, 4))

    def _end(self, x: float) -> int:
        """1 at the nose's last cross section, -1 at the tail's, else 0."""
        return next((e for e in (1, -1) if abs(x - e * self.corner[e]) < 1e-3), 0)

    def _half(self, x: float) -> tuple:
        """(the body's half width at x, how fast it changes): it narrows beyond the wheels."""
        e = 1 if x > 0 else -1
        start = abs(self.s["axles"][1 if e > 0 else 0]) + self.arch
        span = self.corner[e] - start
        t = min(max((abs(x) - start) / span, 0.0), 1.0)
        less = self.hw * (1.0 - self.ends[e][2])
        return self.hw - less * t * t, -e * 2.0 * less * t / span

    def _bottom(self, x: float) -> float:
        """The body's lower edge: round the wheels, the sill between them, rising to the bumpers."""
        s = self.s
        for xa in s["axles"]:
            if abs(x - xa) < self.arch - 1e-3:
                return max(s["sill"], self.zc + math.sqrt(self.ra ** 2 - (x - xa) ** 2))
            if abs(x - xa) <= self.arch + 1e-3:          # the arch's ends come down to the sill
                return s["sill"]
        e = 1 if x > s["axles"][1] else -1 if x < s["axles"][0] else 0
        if not e:
            return s["sill"]
        start = abs(s["axles"][1 if e > 0 else 0]) + self.arch
        t = min(max((abs(x) - start) / (self.corner[e] - start), 0.0), 1.0)
        return s["sill"] + (self.ends[e][0] - s["sill"]) * t

    def _belt(self, x: float) -> float:
        xs, zs = zip(*sorted(self.s["belt"]))
        return float(np.interp(x, xs, zs))

    def _top(self, x: float) -> float:
        """The middle line of bonnet (ahead of the windscreen) or boot (behind the rear window)."""
        line = self.s["hood"] if x >= self.s["cabin"][0] - 1e-3 else self.s.get("boot")
        if not line:
            return self._belt(x)
        xs, zs = zip(*sorted(line))
        return float(np.interp(x, xs, zs))

    def _rail(self, x: float) -> list:
        """The cross section at x, one side: [(y, z) of the bottom, the shoulder line, the belt]."""
        s = self.s
        half, zb, belt = self._half(x)[0], self._bottom(x), self._belt(x)
        waist = max(min(s["waist"], belt - 0.07), zb + 0.03)
        tuck = s["tuck"] * min(max((s["waist"] - zb) / (s["waist"] - s["sill"]), 0.0), 1.0)
        return [(half - tuck, zb), (half, waist), (half - s["lean"], belt)]

    def _edge(self, x: float, k: int = 2) -> tuple:
        """(y, z) of line k (2: the belt) at x, as the mesh draws it."""
        return (float(np.interp(x, self.at[:, k], self.rail[:, k, 0])),
                float(np.interp(x, self.at[:, k], self.rail[:, k, 1])))

    def _side(self, x: float, z: float) -> float:
        """The y of the + side at (x, z), as the mesh draws it."""
        lines = [self._edge(x, k) for k in range(3)]
        return float(np.interp(z, [v[1] for v in lines], [v[0] for v in lines]))

    def _face_x(self, e: int, y: float, z: float) -> float:
        """Where the nose (e 1) or tail (-1) stands at (y, z): round seen from above, leaning back higher up."""
        half = self._half(e * self.corner[e])[0]
        lean = self.ends[e][3] * max(0.0, z - self.s["lean_from"])
        return e * (self.corner[e] + self.ends[e][1] * (1.0 - (y / half) ** 2) - lean)

    def _face_normal(self, e: int, y: float, z: float) -> np.ndarray:
        half = self._half(e * self.corner[e])[0]
        lean = self.ends[e][3] if z > self.s["lean_from"] else 0.0
        return _unit((e, 2.0 * self.ends[e][1] * y / half ** 2, lean))

    # --- painted body -----------------------------------------------------------------------------
    def _side_point(self, i: int, k: int, upper: bool) -> tuple:
        """(corner, normal) of line k at cross section i on the + side. The tilts give the lower side its
        round belly and keep the shoulder line crisp; at the ends the corner is shared with the face."""
        x, (y, z), s = self.x[i], self.rail[i, k], self.s
        low = min(max((s["waist"] - z) / (s["waist"] - s["sill"]), 0.0), 1.0)
        bottom, below, above, top = s["shade"]
        tilt = {(0, False): bottom * low, (1, False): below, (1, True): above, (2, True): top}[(k, upper)]
        n = _unit((-self._half(x)[1], 1.0, tilt))
        e = self._end(x)
        if e:
            n = _unit(n + self._face_normal(e, y, z))
        return (self.at[i, k], y, z), n

    def _sides(self) -> None:
        for upper, lines in ((False, (0, 1)), (True, (1, 2))):
            got = [[self._side_point(i, k, upper) for k in lines] for i in range(len(self.x))]
            self._both([[p for p, _ in row] for row in got], [[n for _, n in row] for row in got], BODY)

    def _faces(self) -> None:
        """Nose and tail, rounded, their corners those of the sides."""
        for e in (-1, 1):
            i = 0 if e < 0 else len(self.x) - 1
            for upper, lines in ((False, (0, 1)), (True, (1, 2))):
                pos, nrm = [], []
                for k in lines:
                    y, z = self.rail[i, k]
                    corner = self._side_point(i, k, upper)[1]
                    row = [(t * y, z if k < 2 else z + (self._top(self.x[i]) - z) * (1.0 - t * t)) for t in ACROSS]
                    pos.append([(self._face_x(e, yy, zz), yy, zz) for yy, zz in row])
                    nrm.append([corner * (1.0, t, 1.0) if abs(t) == 1.0 else self._face_normal(e, yy, zz)
                                for t, (yy, zz) in zip(ACROSS, row)])
                self._grid(pos, nrm, BODY)

    def _tops(self) -> None:
        """Bonnet and boot: crowned, from the belt on one side to the belt on the other."""
        cowl, rear = self.s["cabin"][0], self.s["cabin"][3]
        first, last = -self.corner[-1], self.corner[1]         # the sections past the glass's bulge, then the ends
        hood = [cowl] + [x for x in self.flat if cowl + self.s["sweep"] + 0.03 < x < last - 1e-3] + [last]
        boot = [first] + [x for x in self.flat if first + 1e-3 < x < rear - self.s["rear_sweep"] - 0.03] + [rear]
        if "bed" in self.s:
            boot = []
        for xs in (hood, boot):
            if len(xs) < 2:
                continue
            rows = []
            for x in xs:
                (y, edge), top, e = self._edge(x), self._top(x), self._end(x)
                sweep = (self.s["sweep"] if abs(x - cowl) < 1e-3 else
                         -self.s["rear_sweep"] if abs(x - rear) < 1e-3 else 0.0)     # the glass's bulge
                row = []
                for t in ACROSS:
                    z = top - (top - edge) * t * t
                    row.append((self._face_x(e, t * y, z) if e else x + sweep * (1.0 - t * t), t * y, z))
                rows.append(row)
            rows = np.array(rows)
            self._grid(rows, _smooth(rows, (0.0, 0.0, 1.0)), BODY)

    # --- the glass house --------------------------------------------------------------------------
    def _roof(self, x: float) -> float:
        """The roof's middle height at x."""
        front, rear = self.s["cabin"][1], self.s["cabin"][2]
        z0, z1, z2 = self.s["roof"]
        return float(np.interp(x, [rear, self.mid, front], [z2, z1, z0]))

    def _pillar(self, foot: float, head: float) -> np.ndarray:
        """A line up the + side of the glass house, from the belt at x `foot` to the roof's edge at `head`."""
        y, z = self._edge(foot)
        a, b = np.array([foot, y, z]), np.array([head, self.hw * self.s["roof_width"], self._roof(head) - self.s["drop"]])
        v = np.array(UP)[:, None]
        line = a + (b - a) * v
        line[:, 1] += self.s["glass_bulge"] * np.sin(np.pi * v[:, 0])
        return line

    def _glass_house(self) -> np.ndarray:
        """Side glass between pillars, then windscreen, roof and rear window. Gives the windscreen's grid."""
        self._side_glass()
        cowl, front, rear, foot = self.s["cabin"]
        screen = self._windscreen(cowl, front)
        roof = [self._section(np.array([x, self.hw * self.s["roof_width"], self._roof(x) - self.s["drop"]]),
                              (x, self._roof(x))) for x in (self.mid, rear)]
        top = np.array(list(screen) + roof)
        mats = [[BODY, TRIM, TRIM, BODY], [BODY, GLASS, GLASS, BODY]] + [[BODY] * 4] * (len(top) - 3)
        self._grid(top, _smooth(top, (0.2, 0.0, 1.0)), mats)
        self._rear_window(rear, foot)
        return np.array(screen)

    def _section(self, edge: np.ndarray, middle: tuple) -> list:
        """A cross section of the roof: from the side's edge (+y) round to the other, middle (x, z) on top."""
        x, z = middle
        return [(x + (edge[0] - x) * t * t, edge[1] * t, z + (edge[2] - z) * t * t) for t in ACROSS]

    def _windscreen(self, cowl: float, front: float) -> list:
        line, sweep = self._pillar(cowl, front), self.s["sweep"]
        a, b = (cowl + sweep, self._top(cowl)), (front + 0.6 * sweep, self._roof(front))
        return [self._section(p, (a[0] + (b[0] - a[0]) * v, a[1] + (b[1] - a[1]) * v)) for v, p in zip(UP, line)]

    def _rear_window(self, rear: float, foot: float) -> None:
        """From the roof's rear down to the belt; the glass between the two `rear_glass` shares."""
        line = self._pillar(foot, rear)[::-1]                     # roof first
        up = 1.0 - np.array(UP)[::-1]                             # 0 at the roof, 1 at the belt
        a, b = (rear, self._roof(rear)), (foot - self.s["rear_sweep"], self._top(foot))
        g0, g1 = self.s["rear_glass"]
        rows = []
        for v in (0.0, g0, g1, 1.0):
            edge = np.array([np.interp(v, up, line[:, c]) for c in range(3)])
            rows.append(self._section(edge, (a[0] + (b[0] - a[0]) * v, a[1] + (b[1] - a[1]) * v)))
        rows = np.array(rows)
        nrm = _smooth(rows, (-1.0, 0.0, 0.6))
        self._grid(rows, nrm, [[BODY] * 4, [BODY, GLASS, GLASS, BODY], [BODY] * 4])
        if self.s.get("rear_doors"):                             # the line between the two doors
            middle = rows[:, 2] + nrm[:, 2] * 0.005
            self._grid(np.stack([middle - (0.0, 0.007, 0.0), middle + (0.0, 0.007, 0.0)], axis=1),
                       np.stack([nrm[:, 2], nrm[:, 2]], axis=1), TRIM)

    def _side_glass(self) -> None:
        """Columns along the side: pillars, dark seals and glass, from the rear pillar to the windscreen's."""
        cowl, front, rear, foot = self.s["cabin"]
        seal, windows = self.s["seal"], self.s["windows"]
        painted = self.s["pillar"] == BODY
        edges, kinds = [(foot, rear)], []                    # each column's far edge, and what it is
        for i, (rb, rt, fb, ft) in enumerate(windows):       # rear to front
            if i == 0 or painted:                            # a painted pillar, then the window's seal
                edges.append((rb, rt))
                kinds.append(BODY)
            edges += [(rb + seal, rt + seal), (fb - seal, ft - seal)]   # (a black pillar takes in the seals)
            kinds += [TRIM, GLASS]
            if i == len(windows) - 1 or painted:
                edges.append((fb, ft))
                kinds.append(TRIM)
        edges.append((cowl, front))
        kinds.append(BODY)
        edges, kinds = self._cut(edges, kinds)
        lines = np.array([self._pillar(a, b) for a, b in edges])
        rows = {GLASS: [TRIM, GLASS, BODY], TRIM: [TRIM, TRIM, BODY], BODY: [BODY, BODY, BODY]}
        self._both(lines, _smooth(lines, (0.0, 1.0, 0.2)), [rows[k] for k in kinds])

    def _cut(self, edges: list, kinds: list) -> tuple:
        """The columns cut where the belt bends under them (at the tail's narrowing), so no crack opens."""
        out, names = [edges[0]], []
        for (b0, t0), (b1, t1), kind in zip(edges, edges[1:], kinds):
            a, b = np.array(self._edge(b0)), np.array(self._edge(b1))
            for x in self.flat:
                share = (x - b0) / (b1 - b0) if b1 - b0 > 0.04 else 0.0
                if 0.02 < share < 0.98 and np.abs(self._edge(x) - (a + (b - a) * share)).max() > 0.004:
                    out.append((float(x), t0 + (t1 - t0) * share))
                    names.append(kind)
            out.append((b1, t1))
            names.append(kind)
        return out, names

    # --- wheels -----------------------------------------------------------------------------------
    def _wheels(self) -> None:
        for xa in self.s["axles"]:
            for sign in (1.0, -1.0):
                self._wheel(xa, sign, self.hw - self.s["track"])

    def _wheel(self, xa: float, sign: float, y: float) -> None:
        """A tyre that fills its arch, a domed hubcap with dark holes; the outer face at y on side `sign`."""
        n, r, rim = int(self.s["wheel_sides"]), self.r, self.r * self.s["rim"]
        a = -math.pi / 2 + math.pi / n + 2 * math.pi * np.arange(n + 1) / n
        radial = np.stack([np.cos(a), np.zeros(n + 1), np.sin(a)], axis=1)
        out, hub = np.array([0.0, sign, 0.0]), np.array([xa, sign * y, self.zc])

        def ring(radius: float, off: float) -> np.ndarray:
            points = hub + radial * radius + out * off
            points[:, 2] = np.maximum(points[:, 2], 0.0)       # never below the road (rounding)
            return points

        flat = np.broadcast_to(out, radial.shape)
        self._grid(np.stack([ring(r, 0.0), ring(rim, 0.0)], axis=1),
                   np.stack([_unit(radial * 0.8 + out), flat], axis=1), TRIM)                  # the tyre's wall
        low = [[TRIM] if math.sin((a[i] + a[i + 1]) / 2) < 0.45 else [None] for i in range(n)]  # the top is hidden
        self._grid(np.stack([ring(r, 0.0), ring(r, -0.18)], axis=1), np.stack([radial, radial], axis=1), low)
        self._grid(np.stack([ring(0.0, 0.022), ring(rim, 0.003)], axis=1),
                   np.stack([flat, _unit(radial * 0.45 + out)], axis=1), RIM)
        for k in range(int(self.s["holes"])):
            t = math.pi / 2 + 2 * math.pi * k / self.s["holes"]
            spots = [(0.38, t), (0.82, t - 0.33), (0.82, t + 0.33)]      # a slot near the rim, between two spokes
            pts = np.array([hub + rim * q * np.array([math.cos(v), 0.0, math.sin(v)])
                            + out * (0.022 - 0.019 * q + 0.004) for q, v in spots])
            self._tris(TRIM, pts, np.tile(out, (3, 1)), np.array([[0, 1, 2]]))

    def _arc(self, xa: float, radius: float, t: np.ndarray) -> list:
        """(x, z) round the wheel at xa at the angles t, the ends on the sill, never under the body's edge."""
        out = []
        for i, a in enumerate(t):
            x = xa + radius * math.cos(a)
            z = self.zc + radius * math.sin(a) if 0 < i < len(t) - 1 else self.s["sill"]
            out.append((x, max(self._bottom(x), z)))
        return out

    def _arches(self) -> None:
        """A painted (or black) lip round each wheel, and the dark behind it."""
        s = self.s
        t = np.linspace(math.pi - self.th0, self.th0, int(s["arch_segments"]) + 1)
        c, v = np.cos(t), np.sin(t)
        for xa in s["axles"]:
            edge, lip = self._arc(xa, self.ra, t), self._arc(xa, self.ra + s["lip"], t)
            inner = [(x, self._side(x, z) + 0.012, z) for x, z in edge]
            outer = [(x, self._side(x, z) + 0.001, z) for x, z in lip]
            turn = _unit(np.stack([-0.5 * c, np.ones_like(c), -0.5 * v], axis=1))
            back = _unit(np.stack([0.3 * c, np.ones_like(c), 0.3 * v], axis=1))
            self._both(np.stack([inner, outer], axis=1), np.stack([turn, back], axis=1), s.get("lip_color", BODY))
            a, b, z = xa - self.arch, xa + self.arch, self.zc + self.ra + 0.02      # the well's back and ends
            for sign in (1.0, -1.0):
                deep = sign * (self.hw - s["well"])
                self._quad(TRIM, [(a, deep, s["sill"]), (b, deep, s["sill"]), (b, deep, z), (a, deep, z)], (0, sign, 0))
                for x, into in ((a, 1.0), (b, -1.0)):
                    low, high = (sign * (self._side(x, h) - 0.004) for h in (s["sill"], z))
                    self._quad(TRIM, [(x, deep, s["sill"]), (x, low, s["sill"]), (x, high, z), (x, deep, z)], (into, 0, 0))

    # --- the two ends -----------------------------------------------------------------------------
    def _within(self, e: int, y: float, z: float) -> tuple:
        """(y, z) brought inside the outline of the nose or tail, so nothing hangs past its corners."""
        i = 0 if e < 0 else -1
        (half, belt), top = self.rail[i, 2], self._top(self.x[i])
        y = math.copysign(min(abs(y), self._side(e * self.corner[e], z) - 0.012), y)
        return y, min(z, top - (top - belt) * min(abs(y) / half, 1.0) ** 2 - 0.008)

    def _on_face(self, e: int, lower: list, upper: list, mat: str, off: float) -> None:
        """A strip on the nose (e 1) or tail (-1) between two lines of (y, z), `off` outside the face."""
        lines = [[self._within(e, y, z) for y, z in line] for line in (lower, upper)]
        pos = [[(self._face_x(e, y, z) + e * off, y, z) for y, z in line] for line in lines]
        self._grid(pos, [[self._face_normal(e, y, z) for y, z in line] for line in lines], mat)

    def _lamp(self, e: int, points: list, mat: str, off: float) -> None:
        """A lamp on both corners: its (y from the middle, bottom z, top z) from inside out."""
        for sign in (1.0, -1.0):
            self._on_face(e, [(sign * y, a) for y, a, _ in points], [(sign * y, b) for y, _, b in points], mat, off)

    def _panel(self, e: int, half: float, z0: float, z1: float, mat: str, off: float, at: float = 0.0,
               parts: int = 2) -> None:
        """A flat-topped strip across the face, `half` m either side of y = `at`, in `parts` along the curve."""
        ys = at + half * np.linspace(-1.0, 1.0, parts + 1)
        self._on_face(e, [(y, z0) for y in ys], [(y, z1) for y in ys], mat, off)

    def _ends(self) -> None:
        """Lamps, grille, bumpers and number plates."""
        s, proud = self.s, self.s["proud"]
        for e, key in ((1, "head"), (-1, "back")):
            for k, (mat, points) in enumerate(s[key].items()):     # each color lies a step further out
                self._lamp(e, points, mat, 0.006 + 0.003 * k)
            zb = self.ends[e][0]
            if "bar" in s:                              # a bumper bar standing off the body: chrome or black
                self._bumper_bar(e, zb)
            else:                                       # the painted face with its black lower part
                half = self._edge(e * self.corner[e], 0)[0] * 0.95
                self._panel(e, half, zb + 0.005, zb + s["valance"], TRIM, proud, parts=4)
            z = s["plate"][0 if e > 0 else 1]
            self._panel(e, 0.26, z - 0.055, z + 0.055, TRIM, 0.009)
            for at, half in ((-0.14, 0.08), (0.0, 0.035), (0.145, 0.085)):      # "123 Tunis 4567"
                self._panel(e, half, z - 0.022, z + 0.022, LIGHT, 0.012, at, parts=1)
        if "grille" in s:
            half, z0, z1 = s["grille"]
            self._panel(1, half, z0, z1, TRIM, 0.008)
            for k in range(int(s["bars"])):
                z = z0 + (z1 - z0) * (k + 1) / (s["bars"] + 1)
                self._panel(1, half * 0.92, z - 0.008, z + 0.008, RIM, 0.012)
        if "intake" in s:                               # the lower air intake, wider at the top
            low, high, z0, z1 = s["intake"]
            ys = np.linspace(-1.0, 1.0, 3)
            self._on_face(1, [(low * y, z0) for y in ys], [(high * y, z1) for y in ys], TRIM, 0.006)
        if "round" in s:
            self._round_lamps(*s["round"])
        if s.get("rear_doors"):
            self._panel(-1, 0.007, self.ends[-1][0] + s["valance"], self._belt(-self.corner[-1]) - 0.02, TRIM, 0.006)

    def _bumper_bar(self, e: int, z: float) -> None:
        half, x = self.hw * 0.98, self.s["length"] / 2
        inner = x - self.s["proud"] - 0.03
        near, far = e * inner, e * x
        low = [(near, -half, z), (far, -half * 0.92, z), (far, half * 0.92, z), (near, half, z)]
        low = low if e > 0 else [low[1], low[0], low[3], low[2]]
        self._solid(self.s["bar"], low, [(x_, y, z + 0.11) for x_, y, _ in low],
                    ("front", "back", "left", "right", "top", "bottom"))

    def _round_lamps(self, y: float, z: float, radius: float) -> None:
        """Round headlamps in chrome rings."""
        a = 2 * math.pi * np.arange(11) / 10
        for sign in (1.0, -1.0):
            for q, mat, off in ((radius, RIM, 0.012), (radius * 0.72, LIGHT, 0.02)):
                ring = [(sign * y + q * math.cos(t), z + q * math.sin(t)) for t in a]
                self._on_face(1, [(sign * y, z)] * len(a), ring, mat, off)

    # --- details on the sides -----------------------------------------------------------------------
    def _on_side(self, a: list, b: list, mat: str, off: float = 0.006) -> None:
        """A strip on both sides between two lines of (x, z), `off` outside the body."""
        pos = np.array([[(x, self._side(x, z) + off, z) for x, z in line] for line in (a, b)])
        self._both(pos, _smooth(pos, (0.0, 1.0, 0.15)), mat)

    def _doors(self) -> None:
        """Door lines, handles, a rubbing strip along the doors and the sliding door's rail."""
        s = self.s
        for x in s["seams"]:
            low, top = self._bottom(x) + 0.07, self._belt(x) - 0.012
            for xa in s["axles"]:
                reach = (self.ra + s["lip"]) ** 2 - (x - xa) ** 2
                if reach > 0:
                    low = max(low, self.zc + math.sqrt(reach) + 0.02)
            zs = [low, max(min(s["waist"], top - 0.05), low + 0.02), top]
            self._on_side([(x - 0.006, z) for z in zs], [(x + 0.006, z) for z in zs], TRIM, 0.004)
        for x in s["handles"]:
            z = self._belt(x) - 0.1
            self._on_side([(x - 0.075, z), (x + 0.075, z)], [(x - 0.075, z + 0.035), (x + 0.075, z + 0.035)], TRIM, 0.01)
        if "rub" in s:
            (x0, x1), (z0, z1) = (s["axles"][0] + self.arch + 0.1, s["axles"][1] - self.arch - 0.1), s["rub"]
            self._on_side([(x0, z0), (x1, z0)], [(x0, z1), (x1, z1)], TRIM, 0.008)
        if "slide" in s:
            x0, x1, z = s["slide"]
            xs = [x0] + [x for x in self.flat if x0 + 0.05 < x < x1 - 0.05] + [x1]
            self._on_side([(x, z) for x in xs], [(x, z + 0.028) for x in xs], TRIM, 0.006)

    def _stripe(self) -> None:
        """The louage's stripe; at the nose it follows the belt down."""
        z0, z1 = self.s["stripe"]
        first, last = -self.corner[-1] + 0.02, self.corner[1] - 0.13
        bx, bz = zip(*sorted(self.s["belt"]))
        bends = [float(np.interp(-(z1 + 0.03), [-bz[i], -bz[i + 1]], [bx[i], bx[i + 1]]))
                 for i in range(len(bx) - 1) if bz[i] >= z1 + 0.03 > bz[i + 1]]
        xs = sorted([first, last] + [x for x in list(self.flat) + bends if first + 0.05 < x < last - 0.05])
        tops = [min(z1, self._belt(x) - 0.03) for x in xs]
        self._on_side([(x, t - (z1 - z0)) for x, t in zip(xs, tops)], list(zip(xs, tops)), STRIPE, 0.007)

    def _mirrors(self) -> None:
        """Door mirrors at the windscreen's foot, their tips `mirrors` apart: the car's full width."""
        s = self.s
        x, far = s["mirror"], s["mirrors"] / 2
        y, z = self._edge(x)
        near = y + 0.035
        low = [(x - 0.055, near, z + 0.035), (x + 0.045, near, z + 0.035), (x + 0.03, far, z + 0.05),
               (x - 0.045, far, z + 0.05)]
        high = [(x - 0.05, near, z + 0.16), (x + 0.02, near, z + 0.15), (x + 0.005, far, z + 0.14),
                (x - 0.04, far, z + 0.145)]
        for sign in (1.0, -1.0):
            lo, hi = ([(a, sign * b, c) for a, b, c in pts] for pts in (low, high))
            self._solid(s.get("mirror_color", BODY), lo, hi, ("front", "left", "right", "top", "bottom"))
            self._quad(TRIM, [lo[0], hi[0], hi[3], lo[3]], (-1, 0, 0))                   # the looking glass
            self._quad(TRIM, [(x - 0.02, sign * (y - 0.01), z), (x + 0.02, sign * (y - 0.01), z),
                              (x + 0.02, sign * near, z + 0.06), (x - 0.02, sign * near, z + 0.06)], (0, 0, 1))

    def _wipers(self, screen: np.ndarray) -> None:
        """Two dark blades resting on the windscreen."""
        def at(up: float, across: float) -> np.ndarray:
            row = [[np.interp(across, ACROSS, screen[i, :, c]) for c in range(3)] for i in range(len(UP))]
            return np.array([np.interp(up, UP, [p[c] for p in row]) for c in range(3)])

        lift = _unit((1.0, 0.0, 1.0)) * 0.012
        for a, b in (((0.11, -0.04), (0.2, -0.66)), ((0.11, 0.6), (0.2, -0.0))):
            p, q = at(*a), at(*b)
            up = _unit(at(a[0] + 0.1, a[1]) - p) * 0.022
            self._quad(TRIM, [p + lift, q + lift, q + up + lift, p + up + lift], (1, 0, 1))

    # --- the taxi's sign, the loads and the open beds -----------------------------------------------
    def _sign(self) -> None:
        """A roof sign with TAXI on both faces, and the dark number panel on the front doors."""
        x = self.s["sign"]
        z = self._roof(x) - 0.01
        self._quad(TRIM, [(x - 0.135, -0.31, z + 0.012), (x + 0.135, -0.31, z + 0.012), (x + 0.135, 0.31, z + 0.012),
                          (x - 0.135, 0.31, z + 0.012)], (0, 0, 1))           # its dark seat on the roof
        low = [(x - 0.11, -0.28, z + 0.025), (x + 0.11, -0.28, z + 0.025), (x + 0.11, 0.28, z + 0.025),
               (x - 0.11, 0.28, z + 0.025)]
        high = [(x - 0.07, -0.245, z + 0.2), (x + 0.07, -0.245, z + 0.2), (x + 0.07, 0.245, z + 0.2),
                (x - 0.07, 0.245, z + 0.2)]
        self._solid(SIGN, low, high)
        for e in (1.0, -1.0):
            u = -0.19
            for letter in "TAXI":
                wide = 0.02 if letter == "I" else 0.085
                for (a, b), (c, d) in GLYPHS[letter]:
                    p, q = np.array([u + a * wide, b]), np.array([u + c * wide, d])
                    p, q = (np.array([v[0], z + 0.062 + v[1] * 0.1]) for v in (p, q))
                    side = _unit(np.array([q[1] - p[1], p[0] - q[0]])) * 0.011
                    pts = [(x + e * (0.11 - 0.04 * (w[1] - z - 0.025) / 0.175 + 0.006), e * w[0], w[1])
                           for w in (p - side, q - side, q + side, p + side)]
                    self._quad(TRIM, pts, (e, 0, 0.2))
                u += wide + 0.035
        a, b, z0 = self.s["panel"]
        self._on_side([(a, z0), (b, z0)], [(a, z0 + 0.15), (b, z0 + 0.15)], TRIM, 0.009)
        for k in range(3):
            u = a + (b - a) * (0.12 + 0.28 * k)
            w = (b - a) * 0.18
            self._on_side([(u, z0 + 0.04), (u + w, z0 + 0.04)], [(u, z0 + 0.11), (u + w, z0 + 0.11)], SIGN, 0.012)

    def _rack(self) -> None:
        """A louage's roof rack on short legs, with a tarpaulin bundle, a crate and a straw bale."""
        x0, x1 = self.s["rack"]
        z = max(self.s["roof"]) + 0.05
        half = self.hw * self.s["roof_width"] - 0.06
        for sign in (1.0, -1.0):
            y0, y1 = sorted((sign * half, sign * (half - 0.05)))
            self._box("iron", x0, x1, y0, y1, z, z + 0.05)
            for x in (x0 + 0.1, (x0 + x1) / 2, x1 - 0.12):
                self._box("iron", x, x + 0.04, y0, y1, self._roof(x) - self.s["drop"] - 0.03, z,
                          ("front", "back", "left", "right"))
        for x in np.linspace(x0, x1 - 0.05, 4):
            self._box("iron", float(x), float(x) + 0.05, -half + 0.05, half - 0.05, z, z + 0.04, ("front", "back", "top"))
        z += 0.05
        for mat, (a, b, c, d), h, t in ((TARP, (x0 + 0.35, x0 + 1.5, -half + 0.12, half - 0.2), 0.34, 0.12),
                                        (WOOD, (x0 + 1.65, x0 + 2.25, -half + 0.3, 0.12), 0.25, 0.0),
                                        ("basket_straw", (x1 - 0.95, x1 - 0.3, -0.1, half - 0.12), 0.27, 0.09)):
            low = [(a, c, z), (b, c, z), (b, d, z), (a, d, z)]
            self._solid(mat, low, [(a + t, c + t, z + h), (b - t, c + t, z + h), (b - t, d - t, z + h), (a + t, d - t, z + h)])

    def _bed(self) -> None:
        """A pickup's open bed: the wall tops, the walls inside, the floor, the tailgate, the cab's back."""
        x_front, (floor, wall) = self.s["cabin"][3], self.s["bed"]
        tail = -self.corner[-1]
        xs = [tail] + [x for x in self.flat if tail + 0.05 < x < x_front - 0.05] + [x_front]
        rows = [self._edge(x) for x in xs]
        rims = np.array([[(x if i else self._face_x(-1, y, z), y, z), (x if i else x + wall, y - wall, z),
                          (x if i else x + wall, y - wall, floor)] for i, (x, (y, z)) in enumerate(zip(xs, rows))])
        self._both(rims[:, :2], np.broadcast_to((0.0, 0.0, 1.0), rims[:, :2].shape), BODY)
        self._both(rims[:, 1:], np.broadcast_to((0.0, -1.0, 0.0), rims[:, 1:].shape), BODY)
        y, z = rows[0]
        end = tail + wall
        gate = [[(self._face_x(-1, t * y, z), t * y, z) for t in ACROSS], [(end, t * (y - wall), z) for t in ACROSS]]
        self._grid(gate, np.broadcast_to((0.0, 0.0, 1.0), (2, len(ACROSS), 3)), BODY)
        y -= wall
        self._quad(BODY, [(end, -y, floor), (end, y, floor), (end, y, z), (end, -y, z)], (1, 0, 0))
        deck = np.stack([rims[:, 2], rims[:, 2] * SIDE], axis=1)
        self._grid(deck, np.broadcast_to((0.0, 0.0, 1.0), deck.shape), TRIM)
        y_front, z_front = self._edge(x_front)
        self._quad(BODY, [(x_front, -y_front, floor), (x_front, y_front, floor), (x_front, y_front, z_front),
                          (x_front, -y_front, z_front)], (-1, 0, 0))
        self._on_side([(x_front - 0.012, self.s["sill"] + 0.03), (x_front - 0.012, z_front - 0.01)],
                      [(x_front + 0.012, self.s["sill"] + 0.03), (x_front + 0.012, z_front - 0.01)], TRIM, 0.005)
        if "spare" in self.s:
            self._spare(*self.s["spare"], floor)

    def _spare(self, x: float, y: float, z: float) -> None:
        """A spare wheel lying in the bed."""
        a = 2 * math.pi * np.arange(11) / 10
        radial = np.stack([np.cos(a), np.sin(a), np.zeros(11)], axis=1)
        up = np.broadcast_to((0.0, 0.0, 1.0), radial.shape)
        mid = np.array([x, y, z])

        def ring(q: float, h: float) -> np.ndarray:
            return mid + radial * q + (0.0, 0.0, h)

        self._grid(np.stack([ring(self.r, 0.0), ring(self.r, 0.2)], axis=1), np.stack([radial, radial], axis=1), TRIM)
        self._grid(np.stack([ring(self.r, 0.2), ring(self.r * 0.6, 0.2)], axis=1), np.stack([up, up], axis=1), TRIM)
        self._grid(np.stack([ring(self.r * 0.6, 0.2), ring(0.0, 0.23)], axis=1), np.stack([up, up], axis=1), RIM)

    def _crates(self) -> None:
        """Wooden crates in the bed, heaped with oranges or covered."""
        floor = self.s["bed"][0]
        for x, y, long, wide, high, fill in self.s["crates"]:
            self._box(WOOD, x, x + long, y, y + wide, floor, floor + high, ("front", "back", "left", "right"))
            z = floor + high - 0.025
            self._quad(fill, [(x, y, z), (x + long, y, z), (x + long, y + wide, z), (x, y + wide, z)], (0, 0, 1))
            if fill != TARP:                                      # a heap above the rim
                for i, j in ((0.22, 0.3), (0.52, 0.62), (0.76, 0.34), (0.3, 0.72)):
                    c = np.array([x + long * i, y + wide * j, z])
                    base = [c + d for d in ((-0.09, -0.09, 0.0), (0.09, -0.09, 0.0), (0.09, 0.09, 0.0), (-0.09, 0.09, 0.0))]
                    for k in range(4):
                        tri = [base[k], base[(k + 1) % 4], c + (0.0, 0.0, 0.13)]
                        n = _unit(np.cross(tri[1] - tri[0], tri[2] - tri[0]))
                        self._tris(fill, np.array(tri), np.tile(n if n[2] > 0 else -n, (3, 1)), np.array([[0, 1, 2]]))

    def _canvas(self) -> None:
        """The canvas cover over its hoops: taut on each hoop, sagging between them, open at the back."""
        x0, x1, top, bays, sag = self.s["canvas"]                 # front, rear, height, bays, sag between hoops
        xs = np.linspace(x0, x1, 2 * int(bays) + 1)

        def section(x: float, sag: float) -> np.ndarray:
            y, z = self._edge(x)
            z -= 0.02
            half = [(y, z), (y - 0.02, z + 0.55 * (top - z)), (y * 0.86, top - 0.12), (y * 0.45, top - 0.015), (0.0, top)]
            ring = half + [(-b, c) for b, c in half[-2::-1]]
            return np.array([(x, b * (1.0 - 0.3 * sag), c - sag * (c - z) / (top - z)) for b, c in ring])

        for k in range(int(bays)):
            pos = np.array([section(xs[2 * k + i], sag if i == 1 else 0.0) for i in range(3)])
            away = pos - (0.0, 0.0, self._belt(x1))             # out from the middle of the cover
            away[:, :, 0] = 0.0
            self._grid(pos, _smooth(pos, away), TARP)
        for x, out in ((x0, 1.0), (x1, -1.0)):
            ring = section(x, 0.0)
            mid = ring.mean(axis=0)
            pts = np.vstack([ring, mid])
            idx = np.array([[9, i, (i + 1) % 9] for i in range(9)])
            self._tris(TARP, pts, np.tile((out, 0.0, 0.0), (10, 1)), idx)
        y, z = self._edge(x1)                                # the back flap rolled up over the dark inside
        x, high = x1 - 0.008, z + 0.55 * (top - z)
        self._quad(TRIM, [(x, -(y - 0.17), z + 0.03), (x, y - 0.17, z + 0.03), (x, y - 0.21, high),
                          (x, -(y - 0.21), high)], (-1, 0, 0))
        self._box(TARP, x1 - 0.06, x1, -(y - 0.16), y - 0.16, high - 0.02, high + 0.09,
                  ("back", "left", "right", "top"))
        for t in (-0.45, 0.45):                              # its two straps
            self._quad(TRIM, [(x1 - 0.064, t - 0.02, high - 0.03), (x1 - 0.064, t + 0.02, high - 0.03),
                              (x1 - 0.064, t + 0.02, high + 0.095), (x1 - 0.064, t - 0.02, high + 0.095)], (-1, 0, 0))
