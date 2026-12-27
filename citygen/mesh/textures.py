"""Generated base-color textures for the 3D materials (prompt 18).

A palette entry may name a texture (`texture = "plaster"`) and the size in meters one repeat
covers (`texture_size = [3.0, 3.0]`). The .glb writer turns that into a base-color texture with
`KHR_texture_transform`, so the meter UVs of every mesh keep working unchanged.

Every image is square and seamless. Most are near-neutral grey: the palette color multiplies
the texture (glTF `baseColorFactor` x `baseColorTexture`), so one plaster serves every wall
color. Glazed patterns carry their own colors on a white material.

Each texture owns its random stream (`stream(seed, "texture", name)`), so adding or reworking one
surface never changes another. Numbers (pixel size, noise strengths) live in the `[textures]`
table of the style (`styles/<style>.toml`); `texture(name, seed)` uses the built-in defaults.
Images are encoded as PNG or JPEG, whichever is smaller.
"""
from __future__ import annotations

import io
import math
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from ..noise import smoothstep
from ..rng import stream

PIXELS = (256, 512)   # allowed image sides (see the [textures] table)
LARGE = {"limewash": 1024, "limewash_foot": 1024, "stone": 1024, "paving": 1024}   # what people stand close to

# Wall, roof and ground surfaces, in the order the texture sheet shows them.
NAMES = ("plaster", "limewash", "limewash_foot", "render", "render_cream", "stone", "concrete",
         "roof_tile", "roof_flat", "paving", "asphalt", "earth", "sand", "grass",
         "rock", "scrub", "ballast", "cedar", "star_tile", "claustra")

# Fallbacks when the style does not name a value; the style table wins.
DEFAULTS = {"pixels": 512, "grain": 0.45, "mottle": 0.4, "stain": 0.35, "band": 0.6}

OVER = {"limewash_foot": "limewash"}   # an image painted over another, with that one's stream and numbers

# The lime wash covers WASH x WASH meters. Its foot is WASH wide and one band of BAND meters high for each kind in
# FEET, top to bottom: a band shows the wall from UNDER m below the ground line up, the paint ends EDGE m over the
# line, and from JOIN m up it is the plain lime wash, where the wall above takes over (`mesh/bases.py`).
WASH, BAND, UNDER, EDGE, JOIN = 6.0, 1.5, 0.32, 0.85, 1.08
FEET = ("plain", "blue", "ochre", "green", "stone")

# Blocks in courses: courses in one image, blocks in each on average, a block's length and height and the rounding of
# its edges in meters (as the ramparts and the lanes show them; other surfaces scale the image).
STONE = (8, 6, 0.8, 0.45, 0.035)
PAVING = (8, 8, 0.8, 0.8, 0.02)
TERRACE = 6.0              # meters of roof in one image


@dataclass(frozen=True)
class Encoded:
    """One image file: its bytes, MIME type and extension."""
    data: bytes
    mime: str
    ext: str


# --- small tileable-noise helpers -------------------------------------------------

def _upsample(lattice: np.ndarray, size: int) -> np.ndarray:
    """Smooth periodic interpolation of a small square lattice of random values."""
    cells = lattice.shape[0]
    t = np.arange(size, dtype=np.float64) * (cells / size)
    base = np.floor(t)
    f = t - base
    i0 = base.astype(np.int64) % cells
    i1 = (i0 + 1) % cells
    s = f * f * (3.0 - 2.0 * f)
    rows = lattice[:, i0] * (1.0 - s) + lattice[:, i1] * s
    return rows[i0, :] * (1.0 - s)[:, None] + rows[i1, :] * s[:, None]


def _noise(rng, size: int, cells: int = 4, octaves: int = 4, gain: float = 0.55) -> np.ndarray:
    """Fractal value noise in [0, 1] that wraps at every edge."""
    total = np.zeros((size, size), dtype=np.float64)
    amp, norm = 1.0, 0.0
    for o in range(octaves):
        total += amp * _upsample(rng.random((cells << o, cells << o)), size)
        norm += amp
        amp *= gain
    return total / norm


def _line_noise(rng, size: int, cells: int = 4, octaves: int = 3) -> np.ndarray:
    """The same idea in one dimension: smooth noise across x, the same for every row."""
    total = np.zeros(size, dtype=np.float64)
    amp, norm = 1.0, 0.0
    for o in range(octaves):
        c = cells << o
        values = rng.random(c)
        t = np.arange(size, dtype=np.float64) * (c / size)
        base = np.floor(t)
        f = t - base
        i0 = base.astype(np.int64) % c
        i1 = (i0 + 1) % c
        s = f * f * (3.0 - 2.0 * f)
        total += amp * (values[i0] * (1.0 - s) + values[i1] * s)
        norm += amp
        amp *= 0.5
    return total / norm


def _blur(a: np.ndarray, radius: float) -> np.ndarray:
    """Gaussian blur that wraps (a Fourier blur, so the edges join exactly)."""
    if radius < 0.25:
        return a
    h, w = a.shape
    fy = np.fft.fftfreq(h)[:, None]
    fx = np.fft.rfftfreq(w)[None, :]
    kernel = np.exp(-2.0 * (np.pi * radius) ** 2 * (fx ** 2 + fy ** 2))
    return np.fft.irfft2(np.fft.rfft2(a) * kernel, s=(h, w))


def _stains(rng, size: int, cells: int = 3, octaves: int = 3,
            radius: float | None = None) -> np.ndarray:
    """Soft, irregular 0-1 patches: damp marks, lichen, worn paint."""
    a = _noise(rng, size, cells, octaves)
    return smoothstep(0.52, 0.70, _blur(a, size / 64.0 if radius is None else radius))


class _WrapCanvas:
    """A stroke mask that wraps: every stroke is drawn at nine offsets."""

    def __init__(self, size: int):
        self.size = size
        self.img = Image.new("L", (3 * size, 3 * size), 0)
        self.draw = ImageDraw.Draw(self.img)

    def _copies(self, xy):
        s = self.size
        for dx, dy in ((0, 0), (-s, 0), (s, 0), (0, -s), (0, s),
                       (-s, -s), (-s, s), (s, -s), (s, s)):
            yield [(x + s + dx, y + s + dy) for x, y in xy]

    def line(self, xy, value: int, width: int = 1) -> None:
        fill = int(np.clip(value, 0, 255))     # once, not for each of the nine copies
        for pts in self._copies(xy):
            self.draw.line(pts, fill=fill, width=width)

    def ellipse(self, x: float, y: float, rx: float, ry: float, value: int) -> None:
        s = self.size
        for dx in (-s, 0, s):
            for dy in (-s, 0, s):
                cx, cy = x + s + dx, y + s + dy
                self.draw.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=int(value))

    def mask(self) -> np.ndarray:
        s = self.size
        return np.asarray(self.img.crop((s, s, 2 * s, 2 * s)), dtype=np.float64) / 255.0


def _cracks(canvas: _WrapCanvas, rng, n: int, count: int, steps=(4, 12), value: int = 150,
            width: int = 1) -> None:
    """Random-walk hairline cracks; a jump across an edge starts a new wrapped segment."""
    for _ in range(count):
        x, y = rng.uniform(0.0, n, 2)
        angle = rng.uniform(0.0, 2.0 * np.pi)
        pts = [(x, y)]
        for _ in range(int(rng.integers(*steps))):
            angle += rng.normal(0.0, 0.45)
            step = rng.uniform(3.0, 9.0) * n / 512.0
            x, y = (x + np.cos(angle) * step) % n, (y + np.sin(angle) * step) % n
            if abs(x - pts[-1][0]) > n / 2 or abs(y - pts[-1][1]) > n / 2:
                canvas.line(pts, value, width)
                pts = [(x, y)]
            else:
                pts.append((x, y))
        if len(pts) > 1:
            canvas.line(pts, value, width)


def _pebbles(rng, n: int, count: int, rmin: float, rmax: float):
    """Small stones: a lit top and a shadow under it, as two masks."""
    light, dark = _WrapCanvas(n), _WrapCanvas(n)
    for _ in range(max(0, count)):
        x, y = rng.uniform(0.0, n, 2)
        r = rng.uniform(rmin, rmax)
        light.ellipse(x, y, r, r * 0.75, 150)
        dark.ellipse(x + r * 0.2, y + r * 1.05, r * 1.1, r * 0.5, 70)
    return light.mask(), dark.mask()


# --- surfaces ---------------------------------------------------------------------

def _plaster(rng, n: int, s: dict) -> np.ndarray:
    """Lime plaster: uneven wash, trowel grain, a few soft damp marks."""
    k = n / 512.0
    broad = _noise(rng, n, 2, 4) - 0.5
    trowel = _noise(rng, n, 12, 3) - 0.5
    v = 0.925 + 0.10 * s["mottle"] * broad + 0.055 * s["grain"] * trowel
    v += 0.012 * rng.normal(0.0, 1.0, (n, n))
    v -= 0.09 * s["stain"] * _stains(rng, n, 3, 3, radius=5 * k)
    v -= 0.05 * s["mottle"] * _stains(rng, n, 7, 2, radius=2 * k)
    return v


# --- the outside walls: lime wash and its foot ------------------------------------

def _hills(rng, shape: tuple, radius: float, flat: float = 1.0, finer: tuple = ()) -> np.ndarray:
    """Random soft hills about `radius` pixels wide, `flat` times wider than high, with smaller ones on them (`finer`:
    their strength and radius): mean 0, strength (standard deviation) 1, nothing broader than a few of them, so no part
    of the image is darker than another. Wraps."""
    h, w = shape
    f2 = np.fft.fftfreq(h)[:, None] ** 2 + (flat * np.fft.rfftfreq(w)[None, :]) ** 2
    keep = np.zeros(f2.shape)
    for much, r in ((1.0, radius), *finer):
        band = np.exp(-2.0 * (np.pi * r) ** 2 * f2) - np.exp(-2.0 * (np.pi * 2.5 * r) ** 2 * f2)
        keep += much * band / np.sqrt((band ** 2).sum())
    a = np.fft.irfft2(np.fft.rfft2(rng.normal(0.0, 1.0, shape)) * keep, s=shape)
    return a / a.std()


def _islands(rng, shape: tuple, radius: float, share: float, soft: float = 0.25) -> np.ndarray:
    """0-1 islands with ragged shores over `share` of the image, spread evenly."""
    a = _hills(rng, shape, radius, finer=((0.5, radius / 3.0), (0.2, radius / 9.0)))
    shore = np.quantile(a, 1.0 - share)
    return smoothstep(shore, shore + soft, a)


def _sweep(coat: np.ndarray, rng, x: float, y: float, angle: float, length: float, width: float,
           bend: float, tone: float) -> None:
    """One pull of a wide brush over `coat` (pixels, wraps): an arc covering what was there, with the marks of its
    bristles, ragged where the brush lifts."""
    h, w = coat.shape
    c, s = math.cos(angle), math.sin(angle)
    half = width / 2.0 + abs(bend) * length ** 2 / 4.0
    rx, ry = int(abs(c) * length / 2.0 + abs(s) * half) + 2, int(abs(s) * length / 2.0 + abs(c) * half) + 2
    ix, iy = np.arange(int(x) - rx, int(x) + rx + 1), np.arange(int(y) - ry, int(y) + ry + 1)
    dx, dy = (ix - x)[None, :], (iy - y)[:, None]
    along = dx * c + dy * s
    across = (dy * c - dx * s + bend * along ** 2) / width + 0.5            # 0 to 1 across the brush
    marks = rng.random(max(4, int(width)))
    hair = np.interp(across, np.linspace(0.0, 1.0, len(marks)), marks)
    cover = smoothstep(0.0, 1.6 / width, np.minimum(across, 1.0 - across))
    cover = cover * smoothstep(0.0, 0.25, 1.0 - np.abs(along) * (0.8 + 0.4 * hair) / (length / 2.0))
    at = np.ix_(iy % h, ix % w)
    coat[at] += cover * (0.55 + 0.45 * hair) * (tone + 0.9 * (hair - 0.5) - coat[at])


def _brushed(rng, shape: tuple, px: float, step: float, length: tuple, width: tuple, turn) -> np.ndarray:
    """A coat laid with a wide brush, one pull about every `step` meters each way: how thick it lies, mean 0 and
    strength 1. `turn(rng)` gives a pull's direction; `px` is pixels per meter."""
    rows, cols = max(1, round(shape[0] / px / step)), max(1, round(shape[1] / px / step))
    coat = np.zeros(shape)
    for k in rng.permutation(rows * cols):                                  # a jittered grid: evenly spread
        y, x = (np.array(divmod(int(k), cols)) + rng.uniform(0.0, 1.0, 2)) * (shape[0] / rows, shape[1] / cols)
        _sweep(coat, rng, x, y, turn(rng), rng.uniform(*length) * px, rng.uniform(*width) * px,
               rng.normal(0.0, 0.3) / px, rng.uniform(-1.0, 1.0))
    return (coat - coat.mean()) / coat.std()


def _relief(height: np.ndarray) -> np.ndarray:
    """What a small relief does to the light of the sky: its upper slopes lighter, its lower ones darker."""
    return np.roll(height, -1, axis=0) - np.roll(height, 1, axis=0)


def _even(a: np.ndarray, radius: float, keep: float) -> np.ndarray:
    """`a` with its broad shapes weakened to `keep` and none of them lighter or darker than the others, and its detail
    at one strength everywhere: the eye finds nothing in a repeating image that it could meet again."""
    broad = _blur(a, radius)
    fine = a - broad
    broad = broad - broad.mean()
    most = 1.2 * broad.std()
    power = np.sqrt(np.maximum(_blur(fine ** 2, radius), 1e-12))
    return keep * most * np.tanh(broad / most) + fine * (power.mean() / power)


def _calm(a: np.ndarray, keep: float) -> np.ndarray:
    """A ground with its broad patches weakened to `keep`: they would come back with every repeat, all over a plain. The
    tiles' own tint (`[ground_tint]`) draws patches that do not."""
    broad = _blur(a, 0.05 * len(a))
    return a - (1.0 - keep) * (broad - broad.mean())


def _limewash(rng, n: int, s: dict) -> np.ndarray:
    """Lime wash on an old wall: many coats, so the plaster under them is soft and lumpy; the marks of a wide brush
    pulled criss-cross, the edges of older layers, a few hairline cracks and small whiter repairs."""
    px, shape = n / WASH, (n, n)
    coat = _brushed(rng, shape, px, 0.19, (0.5, 1.1), (0.10, 0.17),
                    lambda r: r.normal(0.5 * np.pi * r.integers(2), 0.4))
    layers = _islands(rng, shape, 0.055 * px, 0.09)
    repairs = _islands(rng, shape, 0.07 * px, 0.03, 0.5)
    cracks = _WrapCanvas(n)
    _cracks(cracks, rng, n, count=9, steps=(6, 16), value=255)
    crack = _blur(cracks.mask(), 0.4)
    rough = 0.45 + 0.55 * _islands(rng, shape, 0.16 * px, 0.5, 1.2)          # the trowel left some of it smooth
    lumps = rough * (1.7 * _hills(rng, shape, 0.03 * px, 0.7) + 0.6 * _hills(rng, shape, 0.008 * px))
    height = lumps * (1.0 - 0.6 * repairs) + 0.55 * coat - 1.2 * _blur(layers, 0.5) - 1.5 * crack
    v = 0.013 * s["mottle"] * coat + 0.010 * s["mottle"] * _hills(rng, shape, 0.30 * px)
    v += 0.018 * s["grain"] * _relief(height) + 0.012 * s["grain"] * rng.normal(0.0, 1.0, shape)
    v += s["stain"] * (0.024 * repairs - 0.012 * layers - 0.05 * crack)
    v = _even(v, 0.16 * px, 0.8)
    most = 2.4 * v.std()
    v = most * np.tanh((v - v.mean()) / most)                               # nothing shines or gapes
    return 0.905 + v - v.mean()


def _hand_line(rng, n: int, off: float) -> np.ndarray:
    """The top of a base painted without a ruler, in meters along the wall: pull after pull of the brush, each up to
    about `off` higher or lower than the last and a little askew. Wraps."""
    x = (np.arange(n) + 0.5) / n * WASH
    top, pulls = np.full(n, -9.0), 13
    for k in range(pulls):
        d = (x - (k + rng.uniform(0.2, 0.8)) * WASH / pulls + WASH / 2.0) % WASH - WASH / 2.0
        half = rng.uniform(0.40, 0.55)
        line = rng.normal(0.0, off) + d * rng.normal(0.0, 0.012) - 3.0 * off * smoothstep(half - 0.06, half, np.abs(d))
        top = np.maximum(top, np.where(np.abs(d) < half, line, -9.0))
    return top + 0.25 * off * _hills(rng, (1, n), 0.012 * n / WASH)[0]


def _on_wall(color: str, wall: str) -> np.ndarray:
    """The image value that shows `color` on a wall of palette color `wall` (glTF multiplies them as light)."""
    lin = [np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4) for c in (_hex(color), _hex(wall))]
    c = np.clip(lin[0] / lin[1], 0.0, 1.0)
    return np.where(c <= 0.0031308, 12.92 * c, 1.055 * c ** (1.0 / 2.4) - 0.055)


def _paint(rng, h: np.ndarray, wash: np.ndarray, color: np.ndarray, s: dict) -> np.ndarray:
    """A base painted by hand over the wash, `h` meters up: level pulls of the brush, chalky here and there, thin along
    its edge, the edge of an older coat a hand higher in places."""
    n, px = wash.shape[1], wash.shape[1] / WASH
    shape = (len(h), n)
    coat = _brushed(rng, shape, px, 0.17, (0.5, 1.0), (0.08, 0.12), lambda r: r.normal(0.0, 0.10))
    hair = _hills(rng, shape, 0.7, 14.0)
    tone = 1.0 + 0.040 * s["mottle"] * coat + 0.018 * s["mottle"] * _hills(rng, shape, 0.09 * px, 1.6)
    chalk = 0.09 * _islands(rng, shape, 0.05 * px, 0.25, 1.0)
    paint = color * (tone * wash / 0.905)[:, :, None]
    paint += chalk[:, :, None] * (wash[:, :, None] - paint)
    deep = EDGE + _hand_line(rng, n, 0.008) - h + 0.004 * hair               # meters of paint above this dot
    cover = smoothstep(-0.005, 0.004, deep) * (1.0 - smoothstep(0.05, 0.0, deep) * np.clip(0.2 + 0.25 * hair, 0.0, 0.6))
    older = EDGE + 0.045 + _hand_line(rng, n, 0.016) - h
    some = smoothstep(0.1, 0.7, _hills(rng, (1, n), 0.5 * px)[0])
    cover = np.maximum(cover, 0.16 * some * smoothstep(-0.004, 0.004, older))
    return wash[:, :, None] + cover[:, :, None] * (paint - wash[:, :, None])


def _bare_stone(rng, h: np.ndarray, wash: np.ndarray, tones: dict, s: dict) -> np.ndarray:
    """A base of big bare stones in courses, `h` meters up, bedded in dusty lime, the wash of the wall lapping over."""
    n, px = wash.shape[1], wash.shape[1] / WASH
    shape = (len(h), n)
    x = ((np.arange(n) + 0.5) / px + 0.004 * _hills(rng, shape, 0.05 * px)) % WASH      # hand-cut, not quite straight
    y = h + 0.004 * _hills(rng, shape, 0.06 * px, 2.0)
    beds = np.cumsum(rng.uniform(0.21, 0.34, 8)) - UNDER - 0.5
    row = np.clip(np.searchsorted(beds, y) - 1, 0, len(beds) - 2)
    gap = np.minimum(y - beds[row], beds[row + 1] - y)
    face, tone, hue = np.zeros(shape), np.zeros(shape), np.zeros(shape)
    for k in range(len(beds) - 1):
        wide = rng.uniform(0.32, 0.95, 10)
        ends = np.concatenate([[0.0], np.cumsum(wide) / wide.sum() * WASH])
        along = (x + rng.uniform(0.0, WASH)) % WASH
        col = np.clip(np.searchsorted(ends, along) - 1, 0, len(wide) - 1)
        side = np.minimum(along - ends[col], ends[col + 1] - along)
        here = row == k
        face[here] = (-0.007 * np.log(np.exp(-side / 0.007) + np.exp(-gap / 0.007)))[here]   # round corners
        tone[here], hue[here] = rng.normal(0.0, 0.045, 10)[col][here], rng.random(10)[col][here]
    height = 5.0 * smoothstep(0.0, 0.035, face)
    height += 0.9 * _hills(rng, shape, 0.022 * px) + 0.7 * _hills(rng, shape, 0.007 * px)
    shade = 0.030 * _relief(height) + 0.035 * _hills(rng, shape, 0.07 * px)
    shade -= 0.12 * _islands(rng, shape, 0.006 * px, 0.04)                                   # open pores
    stone = tones["stone"] + hue[:, :, None] * (tones["stone_2"] - tones["stone"])
    stone = stone * (1.0 + tone + s["grain"] * shade)[:, :, None]
    bed = 0.35 * wash[:, :, None] + 0.62 * tones["dust"] * (1.0 + s["grain"] * shade)[:, :, None]
    out = bed + smoothstep(0.003, 0.008, face)[:, :, None] * (stone - bed)
    deep = EDGE + _hand_line(rng, n, 0.012) - h + 0.003 * _hills(rng, shape, 0.7, 6.0)
    film = smoothstep(0.09, 0.0, deep) * _islands(rng, shape, 0.04 * px, 0.6, 1.4)           # wash that ran over them
    cover = smoothstep(-0.004, 0.005, deep) * (1.0 - 0.6 * film)
    return wash[:, :, None] + cover[:, :, None] * (out - wash[:, :, None])


def _trodden(rng, h: np.ndarray, base: np.ndarray, dust: np.ndarray, share: float) -> np.ndarray:
    """What the street does to a wall's foot: dust, thickest at the ground and gone at a hip's height, dried splashes a
    hand or two high, and the ground's damp in the last centimeters."""
    n, px = base.shape[1], base.shape[1] / WASH
    shape = (len(h), n)
    up = np.maximum(h, 0.0) * np.exp(0.25 * _hills(rng, shape, 0.09 * px, 2.0))
    thick = 0.35 * np.exp(-up / 0.07) + 0.70 * np.maximum(np.exp(-up / 0.28) - 0.12, 0.0)
    for size, count, much in ((0.55, 900, 1.5), (1.1, 240, 5.0)):           # small drops and bigger ones
        drops, count = np.zeros(shape), int(count * (n / 1024) ** 2)
        y = np.searchsorted(-h[:, 0], -rng.exponential(0.14, count)) % len(h)
        np.add.at(drops, (y, rng.integers(0, n, count)), rng.uniform(0.3, 1.0, count))
        thick += much * _blur(drops, size * n / 1024)
    thick = np.clip(share * thick, 0.0, 0.7)
    damp = 0.05 * smoothstep(0.16, 0.0, h + 0.03 * _hills(rng, (1, n), 0.12 * px))
    return (base + thick[:, :, None] * (dust - base)) * (1.0 - damp[:, :, None])


def _limewash_foot(rng, n: int, s: dict) -> np.ndarray:
    """The foot of the lime-washed walls, one band for each of FEET (`s["wall"]` is the lime wash itself): the same
    wash, dusty near the ground, under a base painted by hand or of bare stone. Colors as they show on a wall of the
    color `lime`: a colored wall tints them. The buried rows go back to the plain wash: no band shows in the next."""
    down = (np.arange(n) + 0.5) / n * len(FEET) * BAND
    up = BAND - UNDER - down % BAND
    y = (-up / WASH * n - 0.5) % n
    f = (y % 1.0)[:, None]
    wash = s["wall"][y.astype(int)] * (1.0 - f) + s["wall"][(y.astype(int) + 1) % n] * f
    wall = str(s.get("lime", "#FFFFFF"))
    tones = {k: _on_wall(str(s.get(k, "#A0A0A0")), wall)
             for k in ("blue", "ochre", "green", "stone", "stone_2", "dust")}
    out = np.repeat(wash[:, :, None], 3, axis=2)
    deep = len(FEET) * BAND / n - UNDER                                    # a band's last row is the plain wash again
    for k, name in enumerate(FEET):
        rows = (down // BAND).astype(int) == k
        h, plain = up[rows][:, None], wash[rows]
        if name == "plain":
            base = plain[:, :, None]
        elif name == "stone":
            base = _bare_stone(rng, h, plain, tones, s)
        else:
            base = _paint(rng, h, plain, tones[name], s)
        base = _trodden(rng, h, base, tones["dust"], s["stain"] * (1.0 if name == "plain" else 0.7))
        out[rows] += smoothstep(deep, deep + 0.03, h)[:, :, None] * (base - out[rows])
    return out


def _render(rng, n: int, s: dict) -> np.ndarray:
    """Render of 3 m, flatter and finer than the lime wash: the sweeps of a wooden float, sand, what the rain has washed
    down. As even as the lime wash, so a long front shows no pattern."""
    px, shape = n / 3.0, (n, n)
    sweeps = _brushed(rng, shape, px, 0.20, (0.35, 0.7), (0.12, 0.22), lambda r: r.uniform(0.0, np.pi))
    rain = _hills(rng, shape, 0.11 * px, 0.22)
    v = s["mottle"] * (0.011 * sweeps + 0.009 * _hills(rng, shape, 0.2 * px)) - 0.012 * s["stain"] * np.maximum(rain, 0.0)
    v += s["grain"] * (0.007 * _relief(0.5 * sweeps + _hills(rng, shape, 0.012 * px)) + 0.012 * rng.normal(0.0, 1.0, shape))
    v = _even(v, 0.18 * px, 0.7)
    return 0.902 + v - v.mean()


def _render_cream(rng, n: int, s: dict) -> np.ndarray:
    """Colonial render with one moulded string course per repeat (bottom = floor line).

    The palette gives this texture `texture_size = [3.0, 3.6]`, the colonial floor height, so
    the band lands on every floor line. Wall UVs put v = 0 at the ground (prompt 19), and glTF
    viewers flip images vertically, so "bottom" is the last image row.
    """
    v = _render(rng, n, s)
    rows = (n - 1 - np.arange(n, dtype=np.float64)) / n      # 0 at the bottom row, 1 at the top
    profile = np.zeros(n)
    profile += 0.09 * np.exp(-((rows - 0.052) / 0.012) ** 2)   # lit top of the moulding
    profile -= 0.13 * np.exp(-((rows - 0.030) / 0.010) ** 2)   # shadow under it
    profile -= 0.05 * np.exp(-((rows - 0.010) / 0.005) ** 2)   # dirt just above the floor line
    return v + s["band"] * profile[:, None]


def _bond(rng, rows: int, cols: int) -> np.ndarray:
    """(rows, cols) places of the upright joints of each course, in mean block lengths: blocks of uneven length, and no
    joint close above one of the course below it (the last course lies on the first of the next repeat)."""
    out = []
    for r in range(rows):
        beside = out[-1:] + (out[:1] if r == rows - 1 else [])
        best, room = None, -1.0
        for _ in range(40):
            size = rng.uniform(0.66, 1.34, cols)
            at = np.sort((np.cumsum(size) * cols / size.sum() + rng.uniform(0.0, cols)) % cols)
            gap = min((np.abs((at[:, None] - other + cols / 2) % cols - cols / 2).min() for other in beside), default=1.0)
            if gap > room:
                best, room = at, gap
        out.append(best)
    return np.array(out)


def _blocks(rng, n: int, courses: int, blocks: int, length: float, height: float, rounded: float) -> tuple:
    """Which block each pixel lies in, and how far inside: (course, block, meters to its edge up to `rounded`). The
    edges wander a little and the corners are worn round."""
    y, x = (np.mgrid[0:n, 0:n] + 0.5) / n
    ragged = lambda: _hills(rng, (n, n), 0.055 / length * n / blocks, finer=((0.25, 0.016 / length * n / blocks),))
    u = (x * blocks + 0.0055 / length * ragged()) % blocks
    v = (y * courses + 0.0055 / height * ragged()) % courses
    course = v.astype(np.int64) % courses
    joints, block = _bond(rng, courses, blocks), np.zeros((n, n), np.int64)
    for r in range(courses):
        here = course == r
        block[here] = np.searchsorted(joints[r], u[here]) % blocks
    left, right = joints[course, block - 1], joints[course, block]
    across = np.minimum((u - left) % blocks, (right - u) % blocks) * length
    up = np.minimum(v % 1.0, 1.0 - v % 1.0) * height
    corner = rounded - np.hypot(np.maximum(rounded - across, 0.0), np.maximum(rounded - up, 0.0))
    return course, block, np.minimum(np.minimum(across, up), corner)


def _toned(value: np.ndarray, warmth: np.ndarray, mean: float) -> np.ndarray:
    """(n, n, 3) colors of `value`, yellower where `warmth` is above 0 and greyer below, each channel with the mean
    `mean` (as light), so the palette color stays the color of the wall."""
    out = value[:, :, None] * (1.0 + warmth[:, :, None] * np.array([0.35, 0.0, -0.9]))
    for c in range(3):
        for _ in range(4):
            out[:, :, c] *= (mean / (np.clip(out[:, :, c], 0.0, 1.0) ** 2.2).mean()) ** (1.0 / 2.2)
    return out


def _stone(rng, n: int, s: dict) -> np.ndarray:
    """Old cut stone in courses: blocks of uneven length, worn round at the edges, each with its own tone, some still
    showing the mason's chisel, some eaten by wind and salt; lime and dust in the joints. No part of it is darker than
    another, so a long wall shows no pattern."""
    courses, blocks, length, _, rounded = STONE
    shape, px = (n, n), n / (blocks * length)                                # pixels per meter along the wall
    course, block, edge = _blocks(rng, n, *STONE)
    each = lambda: rng.uniform(-1.0, 1.0, (courses, blocks))[course, block]  # no block stands out
    tone, warmth, wear = each(), each(), 0.5 + 0.5 * each()
    broken = _islands(rng, shape, 0.03 * px, 0.05, 0.5)                      # corners and edges knocked off
    joint = 1.0 - smoothstep(0.003, 0.010, edge - 0.012 * broken + 0.002 * _hills(rng, shape, 0.03 * px))
    worn = smoothstep(0.0, rounded, edge)
    chisel = _hills(rng, shape, 0.004 * px, 5.0) * (1.0 - wear)
    eaten = _islands(rng, shape, 0.006 * px, 0.24, 0.5) * smoothstep(0.5, 0.95, wear)
    lumps = (0.3 + wear) * (1.6 * _hills(rng, shape, 0.05 * px, 1.4) + 0.8 * _hills(rng, shape, 0.015 * px))
    height = 15.0 * worn + lumps + 0.35 * chisel - 2.6 * eaten - 7.0 * broken * (1.0 - worn)
    v = 0.024 * s["grain"] * _relief(height) + 0.018 * s["grain"] * rng.normal(0.0, 1.0, shape)
    v += s["mottle"] * (0.115 * tone + 0.030 * _hills(rng, shape, 0.09 * px, 1.5)) - 0.05 * s["grain"] * eaten
    v -= s["stain"] * 0.10 * _islands(rng, shape, 0.10 * px, 0.12, 0.8)      # grey weathering
    v = _even(v, 0.40 * px, 0.35)
    lime = 0.5 + 0.5 * np.tanh(_hills(rng, shape, 0.16 * px, 2.0))           # what is left of the mortar
    v = (0.88 + v) * (1.0 - joint * (0.42 - 0.24 * lime))
    warm = _even(0.075 * warmth + 0.03 * _hills(rng, shape, 0.12 * px, 1.6), 0.40 * px, 0.5) * (1.0 - joint)
    return _toned(v, s["mottle"] * warm, 0.76)


def _concrete(rng, n: int, s: dict) -> np.ndarray:
    """Modern concrete: aggregate, vertical formwork seams, tie holes and rain streaks."""
    k = n / 512.0
    y, x = np.mgrid[0:n, 0:n]
    v = 0.06 * s["mottle"] * (_noise(rng, n, 5, 3) - 0.5) * 2.0
    v += 0.045 * s["grain"] * (_noise(rng, n, 64, 2) - 0.5) * 2.0
    v += 0.016 * rng.normal(0.0, 1.0, (n, n))
    v -= 0.06 * s["stain"] * _stains(rng, n, 7, 3, radius=6 * k)
    v = 0.880 + _even(v, 0.07 * n, 0.5)                                       # no smudge that would come back every repeat
    seam = (x + 0.5) % (n // 4)
    seam = np.minimum(seam, n // 4 - seam)
    w1, w2 = max(1.4 * k, 1.0), max(1.0 * k, 0.8)
    v -= 0.12 * np.exp(-(seam ** 2) / (2.0 * w1 ** 2))
    v += 0.035 * np.exp(-((seam - 3.0 * k) ** 2) / (2.0 * w2 ** 2))
    for cx in (n // 8, 3 * n // 8, 5 * n // 8, 7 * n // 8):
        for cy in (n // 8, 3 * n // 8, 5 * n // 8, 7 * n // 8):
            r2 = (x - cx) ** 2 + (y - cy) ** 2
            v -= 0.22 * np.exp(-r2 / (2.0 * (2.8 * k) ** 2))
            v += 0.06 * np.exp(-((np.sqrt(r2) - 5.5 * k) ** 2) / (2.0 * (1.4 * k) ** 2))
    streak = np.clip((_line_noise(rng, n, 8, 3) - 0.55) * 3.0, 0.0, 1.0)
    return v - 0.07 * s["stain"] * streak[:, None]


def _roof_tile(rng, n: int, s: dict) -> np.ndarray:
    """Barrel pantiles running down the slope: eight tiles across, four rows of overlaps."""
    k = n / 512.0
    y, x = np.mgrid[0:n, 0:n]
    cols, rows = 8, 4
    fu = (x * cols / n + 0.5) % 1.0
    fv = (y * rows / n + 0.5) % 1.0                 # tile edges sit inside the image, not on it
    col = np.floor(x * cols / n + 0.5).astype(np.int64) % cols
    row = np.floor(y * rows / n + 0.5).astype(np.int64) % rows
    # alternate rows sit a hair to the left or right: hand-laid tiles never form a perfect sheet
    fu = (fu + np.where(row % 2 == 0, -0.030, 0.030)) % 1.0
    barrel = np.sin(np.pi * fu) ** 0.55
    tone = rng.normal(0.0, 0.060, (rows, cols))[row, col]
    butt = smoothstep(0.0, 0.22, fv)
    v = (0.800 + 0.155 * barrel + tone) * (0.78 + 0.22 * butt)
    v += 0.065 * np.exp(-((fv - 0.03) / 0.030) ** 2)          # worn, lighter lower lip
    # the side lap of each tile: a thin shadow at the valley
    lap = np.exp(-(np.minimum(fu, 1.0 - fu) / 0.014) ** 2)
    v -= 0.11 * lap * (0.55 + 0.45 * smoothstep(0.0, 0.25, fv))
    chips = _WrapCanvas(n)
    for _ in range(max(2, int(34 * k * k))):
        chips.ellipse(rng.uniform(0.0, n), rng.uniform(0.0, n),
                      rng.uniform(1.0, 2.6) * k, rng.uniform(0.8, 2.0) * k, 160)
    v -= 0.07 * chips.mask()
    v += 0.04 * s["mottle"] * (_noise(rng, n, 2, 4) - 0.5) * 2.0
    v += 0.022 * s["grain"] * rng.normal(0.0, 1.0, (n, n))
    v -= 0.12 * s["stain"] * _stains(rng, n, 4, 3, radius=4 * k)
    return v


def _roof_flat(rng, n: int, s: dict) -> np.ndarray:
    """A roof terrace of TERRACE meters: lime laid with a broom coat over coat, cracks closed again and again with a
    brush of fresh lime, and what the rain leaves. As even as the walls: seen from the air no roof shows a pattern."""
    px, shape = n / TERRACE, (n, n)
    coat = _brushed(rng, shape, px, 0.34, (0.9, 1.9), (0.22, 0.38), lambda r: r.normal(0.25 * np.pi * r.integers(4), 0.25))
    cracks, mended = _WrapCanvas(n), _WrapCanvas(n)
    _cracks(cracks, rng, n, count=26, steps=(8, 26), value=255)
    _cracks(mended, rng, n, count=11, steps=(10, 28), value=255, width=max(2, round(0.07 * px)))
    crack = _blur(cracks.mask(), 0.35)
    lime = _blur(mended.mask(), 0.012 * px) * (0.75 + 0.25 * _hills(rng, shape, 0.04 * px))
    rain = _islands(rng, shape, 0.13 * px, 0.22, 1.0)
    lumps = 0.9 * _hills(rng, shape, 0.05 * px) + 0.5 * _hills(rng, shape, 0.018 * px)
    v = s["mottle"] * (0.015 * coat + 0.016 * _hills(rng, shape, 0.22 * px)) + 0.05 * lime
    v += s["grain"] * (0.010 * _relief(lumps + 0.4 * coat + 2.0 * lime - 1.5 * crack) + 0.016 * rng.normal(0.0, 1.0, shape))
    v -= s["stain"] * (0.045 * rain + 0.11 * crack)
    v = _even(v, 0.3 * px, 0.6)
    return 0.89 + v - v.mean()


def _paving(rng, n: int, s: dict) -> np.ndarray:
    """Old paving slabs in courses, of uneven length: each has its own tone, feet have worn it smooth and lighter in its
    middle, dust lies in the joints and along them. As even as the walls: a long lane shows no pattern."""
    courses, slabs, length, _, rounded = PAVING
    shape, px = (n, n), n / (slabs * length)
    course, slab, edge = _blocks(rng, n, *PAVING)
    each = lambda: rng.uniform(-1.0, 1.0, (courses, slabs))[course, slab]    # no slab stands out
    tone, warmth, wear = each(), each(), 0.5 + 0.5 * each()
    broken = _islands(rng, shape, 0.025 * px, 0.04, 0.5)
    joint = 1.0 - smoothstep(0.002, 0.008, edge - 0.010 * broken + 0.0015 * _hills(rng, shape, 0.03 * px))
    holes = _islands(rng, shape, 0.007 * px, 0.05, 0.4) * (1.0 - 0.7 * wear)
    lumps = (1.2 - wear) * (1.2 * _hills(rng, shape, 0.05 * px) + 0.7 * _hills(rng, shape, 0.014 * px))
    height = 6.0 * smoothstep(0.0, rounded, edge) + lumps - 2.4 * holes
    v = 0.022 * s["grain"] * _relief(height) + 0.014 * s["grain"] * rng.normal(0.0, 1.0, shape)
    v += s["mottle"] * (0.105 * tone + 0.026 * _hills(rng, shape, 0.13 * px)) - 0.05 * s["grain"] * holes
    v -= s["stain"] * 0.07 * _islands(rng, shape, 0.12 * px, 0.12, 0.8)
    v = _even(v, 0.45 * px, 0.35)
    dust = 0.5 + 0.5 * np.tanh(_hills(rng, shape, 0.2 * px))
    v = (0.88 + v) * (1.0 - joint * (0.40 - 0.18 * dust))
    warm = _even(0.075 * warmth + 0.02 * _hills(rng, shape, 0.15 * px), 0.45 * px, 0.5) * (1.0 - joint)
    return _toned(v, s["mottle"] * warm, 0.73).transpose(1, 0, 2)            # courses lie across the lane, u runs along it


def _asphalt(rng, n: int, s: dict) -> np.ndarray:
    """Sun-bleached asphalt: coarse aggregate, patches and a few fine cracks."""
    k = n / 512.0
    chance = rng.random((n, n))
    chips = _blur((chance > 0.930).astype(np.float64), 1.1 * k)
    pits = _blur((chance < 0.070).astype(np.float64), 1.2 * k)
    v = 0.850 + 0.18 * chips - 0.11 * pits
    v += 0.04 * s["grain"] * rng.normal(0.0, 1.0, (n, n))
    v += 0.08 * s["mottle"] * (_noise(rng, n, 3, 4) - 0.5) * 2.0
    v -= 0.11 * s["stain"] * _stains(rng, n, 3, 3, radius=8 * k)
    cracks = _WrapCanvas(n)
    _cracks(cracks, rng, n, count=max(2, int(7 * k)), steps=(8, 20), value=105, width=2)
    v -= 0.07 * cracks.mask()
    return _calm(v, 0.25)


def _earth(rng, n: int, s: dict) -> np.ndarray:
    """Packed earth: clods, small stones, scuffed patches and damp shadows."""
    k = n / 512.0
    v = 0.870 + 0.10 * s["mottle"] * (_noise(rng, n, 2, 4) - 0.5) * 2.0
    v += 0.05 * s["grain"] * (_noise(rng, n, 8, 4) - 0.5) * 2.0
    v += 0.014 * rng.normal(0.0, 1.0, (n, n))
    light, dark = _pebbles(rng, n, count=int(140 * k * k), rmin=1.1 * k, rmax=2.8 * k)
    v += 0.09 * light - 0.08 * dark
    scuffs = _WrapCanvas(n)
    for _ in range(int(26 * k * k)):
        x, y = rng.uniform(0.0, n, 2)
        angle = rng.uniform(0.0, 2.0 * np.pi)
        length = rng.uniform(8.0, 22.0) * k
        scuffs.line([(x, y), (x + np.cos(angle) * length * 0.6, y + np.sin(angle) * length * 0.6),
                     (x + np.cos(angle + 0.2) * length, y + np.sin(angle + 0.2) * length)], 120)
    v += 0.045 * scuffs.mask()
    v -= 0.07 * s["stain"] * _stains(rng, n, 4, 3, radius=6 * k)
    return _calm(v, 0.35)


def _sand(rng, n: int, s: dict) -> np.ndarray:
    """Dry sand: wind ripples a hand apart that bend, fork and fade out, grains, a few dark specks and bits of shell."""
    k, shape = n / 512.0, (n, n)
    y, x = np.mgrid[0:n, 0:n] / n
    bend = 0.55 * _hills(rng, shape, 0.055 * n) + 0.22 * _hills(rng, shape, 0.02 * n)
    phase = (33.0 * x + 6.0 * y + bend) % 1.0                                 # whole numbers, so that it wraps
    ripple = np.where(phase < 0.68, phase / 0.68, (1.0 - phase) / 0.32)       # a long slope to the wind, a short one behind
    blown = 0.25 + 0.75 * _islands(rng, shape, 0.09 * n, 0.55, 1.2)
    v = 0.055 * s["mottle"] * blown * (_blur(ripple, 0.8 * k) - 0.5) * 2.0
    v += 0.020 * s["mottle"] * _hills(rng, shape, 0.07 * n) + 0.040 * s["grain"] * rng.normal(0.0, 1.0, shape)
    v -= 0.14 * s["stain"] * _blur((rng.random(shape) < 0.0010).astype(np.float64), 0.7 * k) * 6.0
    v += 0.10 * s["stain"] * _blur((rng.random(shape) < 0.0004).astype(np.float64), 0.8 * k) * 6.0
    return 0.913 + _calm(v - v.mean(), 0.35)


def _grass(rng, n: int, s: dict) -> np.ndarray:
    """Dry Mediterranean grass: tufts of blades with worn, pale patches between them."""
    k = n / 512.0
    clump = smoothstep(0.25, 0.65, _noise(rng, n, 4, 4))
    dark, light = _WrapCanvas(n), _WrapCanvas(n)
    for _ in range(int(3000 * k * k)):
        x0, y0 = rng.uniform(0.0, n, 2)
        density = clump[int(y0) % n, int(x0) % n]
        if rng.random() > 0.35 + 0.65 * density:
            continue
        leaning = rng.uniform(0.0, 2.0 * np.pi)      # a tuft leans the same way
        for _ in range(int(rng.integers(5, 12))):
            angle = leaning + rng.normal(0.0, 0.55)
            length = rng.uniform(6.0, 20.0) * k * (0.65 + 0.7 * density)
            x = x0 + rng.normal(0.0, 2.0 * k)
            y = y0 + rng.normal(0.0, 2.0 * k)
            tip = (x + np.cos(angle + rng.normal(0.0, 0.2)) * length,
                   y + np.sin(angle + rng.normal(0.0, 0.2)) * length)
            mid = (x + np.cos(angle) * length * 0.5, y + np.sin(angle) * length * 0.5)
            target = dark if rng.random() < 0.64 else light
            target.line([(x, y), mid, tip], int(rng.uniform(70, 220)),
                        width=2 if rng.random() < 0.35 else 1)
    v = 0.880 + 0.10 * s["mottle"] * (clump - 0.45) * 2.0
    v -= 0.17 * dark.mask()
    v += 0.08 * light.mask()
    v -= 0.06 * _blur(dark.mask(), 2.0 * k)          # shadow between the blades of a tuft
    v += 0.07 * _stains(rng, n, 3, 3, radius=7 * k)  # dry, bare patches
    v += 0.014 * rng.normal(0.0, 1.0, (n, n))
    v -= 0.05 * s["stain"] * _stains(rng, n, 4, 2, radius=4 * k)
    return _calm(v, 0.2)


def _rock(rng, n: int, s: dict) -> np.ndarray:
    """Weathered limestone: ledges and hollows, smaller and smaller, with the light from above; splits that run a little
    way and end, pits, pale and rusty patches."""
    shape = (n, n)
    crag = _hills(rng, shape, 0.026 * n, 2.0, ((0.8, 0.011 * n), (0.55, 0.0045 * n), (0.3, 0.002 * n)))
    split = np.abs(_hills(rng, shape, 0.04 * n, 1.6, ((0.3, 0.010 * n), (0.12, 0.004 * n))))
    crack = (1.0 - smoothstep(0.0, 0.055, split)) * _islands(rng, shape, 0.05 * n, 0.45, 0.6)
    pits = _islands(rng, shape, 0.004 * n, 0.07, 0.5)
    height = 1.0 * crag + 0.35 * np.abs(crag) - 1.1 * crack - 0.5 * pits
    v = 0.115 * s["grain"] * _relief(height) + 0.020 * s["grain"] * rng.normal(0.0, 1.0, shape)
    v += 0.045 * s["mottle"] * crag - 0.16 * crack - 0.07 * pits
    v -= 0.10 * s["stain"] * _islands(rng, shape, 0.03 * n, 0.14, 0.8)
    v = _even(v, 0.06 * n, 0.45)
    warm = _even(0.05 * _hills(rng, shape, 0.03 * n, 1.8), 0.06 * n, 0.6)
    return _toned(0.80 + v, s["mottle"] * warm, 0.60)


def _scrub(rng, n: int, s: dict) -> np.ndarray:
    """Dry scrub floor: packed earth under leaf litter, twigs and small stones."""
    k = n / 512.0
    v = _earth(rng, n, s)
    dark, light = _WrapCanvas(n), _WrapCanvas(n)
    for _ in range(int(2400 * k * k)):
        x, y = rng.uniform(0.0, n, 2)
        angle = rng.uniform(0.0, 2.0 * np.pi)
        length = rng.uniform(2.5, 6.0) * k
        if rng.random() < 0.55:                 # small dry leaves
            target = dark if rng.random() < 0.70 else light
            target.ellipse(x, y, length * 0.9, length * 0.5, int(rng.uniform(80, 190)))
        else:                                   # twigs
            target = dark if rng.random() < 0.55 else light
            target.line([(x, y), (x + np.cos(angle) * length * 1.6,
                                  y + np.sin(angle) * length * 1.6)],
                        int(rng.uniform(90, 200)))
    v -= 0.15 * dark.mask()
    v += 0.07 * light.mask()
    v -= 0.04 * _blur(dark.mask(), 1.4 * k)
    v -= 0.05 * s["stain"] * _stains(rng, n, 4, 3, radius=5 * k)
    return _calm(v, 0.3)


def _ballast(rng, n: int, s: dict) -> np.ndarray:
    """A railway sleeper bed seen from above (prompt 33): x runs along the track, y across it, one track per
    repeat with its middle on the first row. Four timber sleepers (2.6 m of the 4 m across, 0.25 m wide,
    grain and worn ends) lie on coarse grey ballast, darker where it is oiled between the rails."""
    k = n / 256.0
    v = 0.80 + 0.08 * s["mottle"] * (_noise(rng, n, 4, 3) - 0.5) * 2.0
    v += 0.10 * s["grain"] * (_noise(rng, n, 32, 2) - 0.5) * 2.0
    v += 0.05 * rng.normal(0.0, 1.0, (n, n))
    light, dark = _pebbles(rng, n, count=int(900 * k * k), rmin=0.9 * k, rmax=2.2 * k)
    v += 0.12 * light - 0.12 * dark
    y, x = np.mgrid[0:n, 0:n]
    across = np.abs(((y + n / 2) % n) - n / 2) / n          # 0 on the track's middle, 0.5 at the bed's edges
    v -= 0.10 * smoothstep(0.24, 0.12, across)               # oil and dust between the rails
    v -= 0.06 * smoothstep(0.40, 0.5, across)                # the bed's shoulders sink into the ground
    wood = 0.52 + 0.06 * (_line_noise(rng, n, 16, 3) - 0.5) * 2.0 + 0.03 * rng.normal(0.0, 1.0, (n, n))
    half = 0.25 / 2.6 * n / 2
    for i in range(4):
        cx = (i + 0.5) * n / 4 + rng.uniform(-0.6, 0.6) * k
        end = 1.3 / 4.0 + rng.uniform(-0.006, 0.006)
        mask = (np.abs(x - cx) <= half) & (across <= end)
        edge = (np.abs(np.abs(x - cx) - half) < 1.0) | (np.abs(across - end) < 1.0 / n)
        v = np.where(mask, wood - 0.08 * edge, v)
        v = np.where((np.abs(x - cx - half - 1.0) < 1.0) & (across <= end), v - 0.10, v)   # its shadow
    return v


def _hex(color: str) -> np.ndarray:
    c = color.lstrip("#")
    return np.array([int(c[i:i + 2], 16) for i in (0, 2, 4)], dtype=np.float64) / 255.0


def _cedar(rng, n: int, s: dict) -> np.ndarray:
    """Warp vertical fibres round the slower variations in the painted boards."""
    growth = _noise(rng, n, 3, 3) - 0.5
    x = np.arange(n) + growth * (n / 30)
    grain = np.interp(x, np.arange(n), _line_noise(rng, n, 46, 3), period=n)
    fibres = 0.30 * (grain - 0.5) + 0.03 * rng.standard_normal(x.shape)
    return 0.91 + s["grain"] * fibres + 0.18 * s["mottle"] * growth


def _star_tile(rng, n: int, s: dict) -> np.ndarray:
    """One eight-petal rosette. Four quarter flowers join across the grout to form another."""
    ink, sea, honey, clay, white = [_hex(s.get(k, "#FFFFFF")) for k in ("ink", "sea", "honey", "clay", "white")]
    y, x = abs((np.mgrid[:n, :n] + 0.5) / n - 0.5)
    out = np.broadcast_to(white, (n, n, 3)).copy()

    def paint(dist, color, edge):
        out[dist < edge] = ink
        out[dist < 0] = color

    def flower(u, v, outer, inner):
        # Fold into one eighth of a turn, then draw the petal and its tapering heart.
        r = np.hypot(u, v)
        a = (np.arctan2(v, u) + np.pi / 8) % (np.pi / 4) - np.pi / 8
        p, q = r * np.cos(a), abs(r * np.sin(a))
        paint(abs(p - 0.31) + 1.65 * q - 0.148, outer, 0.014)
        paint(abs(p - 0.31) + 2.1 * q - 0.089, white, 0.010)
        paint(np.hypot(p - 0.31, q) - 0.020, inner, 0.007)
        star = np.minimum(np.maximum(u, v), (u + v) / np.sqrt(2))
        paint(star - 0.175, white, 0.014)
        paint(star - 0.139, inner, 0.010)
        paint(star - 0.076, honey, 0.011)
        paint(r - 0.028, ink, 0)

    flower((0.5 - x) * 2.2, (0.5 - y) * 2.2, clay, sea)
    flower(x, y, sea, ink)
    paint(abs(np.maximum(x, y) - 0.39) + abs(np.minimum(x, y) - 0.16) - 0.069, honey, 0.010)
    shade = 0.95 + s["mottle"] * 0.18 * (_noise(rng, n, 8, 3) - 0.5)
    shade[np.maximum(x, y) > 0.493] *= 0.58
    return out * shade[:, :, None]


def _zellige(rng, n: int, s: dict) -> np.ndarray:
    """Glazed tiles (prompt 48, interiors only): the star-and-cross pattern, `cells` eight-point stars a
    side, the stars in two glazes on a checkerboard round a small heart, the crosses between them in a
    pale glaze, dark grout lines. Colored (n, n, 3) values, unlike the grey surfaces: the palette entry
    naming it is white. Each tile's glaze varies a little in tone (`grain`), as hand-cut zellige does."""
    cells = int(s.get("cells", 2))
    unit = n / cells
    y, x = np.mgrid[0:n, 0:n] + 0.5
    i, j = (x // unit).astype(np.int64), (y // unit).astype(np.int64)
    dx, dy = (x % unit) / unit - 0.5, (y % unit) / unit - 0.5
    a = float(s.get("star", 0.3))
    star = np.minimum(np.maximum(np.abs(dx), np.abs(dy)) - a,
                      np.maximum(np.abs(dx + dy), np.abs(dx - dy)) / np.sqrt(2.0) - a)   # < 0 inside the star
    heart = np.maximum(np.abs(dx + dy), np.abs(dx - dy)) / np.sqrt(2.0) - float(s.get("heart", 0.07))
    glazes = [_hex(str(s.get(k, "#808080"))) for k in ("glaze", "glaze_2", "field", "heart_glaze", "grout")]
    odd = ((i + j) % 2 == 1)[:, :, None]
    out = np.where(odd, glazes[1], glazes[0])
    out = np.where((heart < 0.0)[:, :, None], glazes[3], out)
    field = star >= 0.0
    out = np.where(field[:, :, None], glazes[2], out)
    tone = 1.0 + s["grain"] * 0.08 * rng.uniform(-1.0, 1.0, (cells, cells, 3))   # star tiles, by cell
    across = 1.0 + s["grain"] * 0.08 * rng.uniform(-1.0, 1.0, (cells, cells))   # cross tiles, by corner
    ci, cj = ((x + unit / 2) // unit).astype(np.int64) % cells, ((y + unit / 2) // unit).astype(np.int64) % cells
    shade = np.where(field, across[cj, ci], tone[j % cells, i % cells, 0])
    out = out * shade[:, :, None]
    out = out * (1.0 + 0.04 * s["mottle"] * (_noise(rng, n, 8, 2) - 0.5) * 2.0)[:, :, None]
    line = float(s.get("grout_width", 0.018))
    grout = (np.abs(star) < line) | (np.abs(heart) < line * 0.7)
    out = np.where(grout[:, :, None], glazes[4], out)
    return out


def _terrazzo(rng, n: int, s: dict) -> np.ndarray:
    """Terrazzo (prompt 49, interiors only): `chips` chips of marble in the colors `chip_1`, `chip_2`, ...
    set in a pale cement (`field`), ground flat and polished. Colored, like zellige."""
    field = _hex(str(s.get("field", "#D8D2C6")))
    out = np.ones((n, n, 3)) * field
    out = out * (1.0 + 0.05 * s["mottle"] * (_noise(rng, n, 6, 3) - 0.5) * 2.0)[:, :, None]
    colors = [_hex(str(s[k])) for k in sorted(s) if k.startswith("chip_")] or [_hex("#8C8579"), _hex("#4F4A44")]
    k = n / 256.0
    for color in colors:
        canvas = _WrapCanvas(n)
        for _ in range(int(s.get("chips", 900)) // max(len(colors), 1)):
            x, y = rng.uniform(0.0, n, 2)
            r = rng.uniform(0.6, 2.4) * k
            canvas.ellipse(x, y, r, r * rng.uniform(0.5, 1.0), 255)
        m = canvas.mask()[:, :, None]
        out = out * (1.0 - m) + color * m * (1.0 + 0.06 * s["grain"] * rng.uniform(-1.0, 1.0))
    return out


def _tiles(rng, n: int, s: dict) -> np.ndarray:
    """Glazed floor tiles (prompt 49, interiors only): `cells` square tiles a side in two glazes on a
    checkerboard (`glaze`, `glaze_2`), each a little different in tone, thin `grout` lines. Colored."""
    cells = int(s.get("cells", 4))
    unit = n / cells
    y, x = np.mgrid[0:n, 0:n] + 0.5
    i, j = (x // unit).astype(np.int64), (y // unit).astype(np.int64)
    glaze, glaze_2, grout = (_hex(str(s.get(k, "#808080"))) for k in ("glaze", "glaze_2", "grout"))
    out = np.where(((i + j) % 2 == 1)[:, :, None], glaze_2, glaze)
    tone = 1.0 + s["grain"] * 0.08 * rng.uniform(-1.0, 1.0, (cells, cells))
    out = out * tone[j % cells, i % cells][:, :, None]
    out = out * (1.0 + 0.04 * s["mottle"] * (_noise(rng, n, 8, 2) - 0.5) * 2.0)[:, :, None]
    line = float(s.get("grout_width", 0.02)) * unit
    du, dv = x % unit, y % unit
    edge = (np.minimum(du, unit - du) < line / 2) | (np.minimum(dv, unit - dv) < line / 2)
    return np.where(edge[:, :, None], grout, out)


_MAKERS = {
    "plaster": _plaster, "limewash": _limewash, "limewash_foot": _limewash_foot,
    "render": _render, "render_cream": _render_cream,
    "stone": _stone, "concrete": _concrete,
    "roof_tile": _roof_tile, "roof_flat": _roof_flat,
    "paving": _paving, "asphalt": _asphalt, "earth": _earth, "sand": _sand,
    "grass": _grass, "rock": _rock, "scrub": _scrub, "ballast": _ballast,
    "cedar": _cedar, "star_tile": _star_tile,
    "zellige": _zellige,     # interiors only ([interiors.palette], [interiors.textures]), not in NAMES
    "terrazzo": _terrazzo, "tiles": _tiles,   # interiors only (prompt 49)
    "claustra": _zellige,    # the pierced stucco screens of the mosques: its stars are the holes
}


# --- provider ---------------------------------------------------------------------

@lru_cache(maxsize=2)
def _under(name: str, seed: int, size: int, grain: float, mottle: float, stain: float) -> np.ndarray:
    """The values of an image others are painted over (`OVER`), kept so that a build makes them once."""
    return _MAKERS[name](stream(seed, "texture", name), size, {"grain": grain, "mottle": mottle, "stain": stain})


def texture(name: str, seed: int, spec: dict | None = None) -> Image.Image:
    """The image for texture `name`: the same pixels for the same seed and name.

    `spec` is a `[textures]` entry from the style (pixels, grain, mottle, stain, band); the
    built-in defaults fill whatever it leaves out.
    """
    if name not in _MAKERS:
        raise ValueError(f"unknown texture {name!r}; known: {', '.join(NAMES)}")
    values = {**DEFAULTS, **(spec or {})}
    size = int(values["pixels"])
    if name in OVER:
        values["wall"] = _under(OVER[name], seed, size, values["grain"], values["mottle"], values["stain"])
    if name in OVER.values():
        value = _under(name, seed, size, values["grain"], values["mottle"], values["stain"])
    else:
        value = _MAKERS[name](stream(seed, "texture", name), size, values)
    value = np.clip(value, 0.0, 1.0)
    if value.ndim == 2:
        value = np.repeat(value[:, :, None], 3, axis=2)
    rgb = (value * 255.0 + 0.5).astype(np.uint8)
    return Image.fromarray(rgb, "RGB")


def png_bytes(image: Image.Image) -> bytes:
    """PNG file content, exactly the same bytes for the same pixels."""
    buf = io.BytesIO()
    image.save(buf, format="PNG", optimize=False)
    return buf.getvalue()


def encode(image: Image.Image, quality: int = 90) -> Encoded:
    """The smaller of PNG and JPEG, so a build packs its shared textures in under 2 MB."""
    png = png_bytes(image)
    buf = io.BytesIO()
    image.save(buf, format="JPEG", quality=quality, optimize=True)
    jpg = buf.getvalue()
    if len(jpg) < len(png):
        return Encoded(jpg, "image/jpeg", "jpg")
    return Encoded(png, "image/png", "png")


@lru_cache(maxsize=64)
def _encoded(name: str, seed: int, spec_items: tuple) -> Encoded:
    return encode(texture(name, seed, dict(spec_items)))


_HANDED: dict = {}   # images a parent process already made, handed to its tile workers (build.TilePool)


def encoded(name: str, seed: int, spec: dict | None = None) -> Encoded:
    """File bytes, MIME type and extension for one texture; cached per process and settings."""
    key = (name, seed, tuple(sorted((spec or {}).items())))
    return _HANDED.get(key) or _encoded(*key)


def style_images(style: dict, seed: int) -> dict:
    """Every image the style's tiles use, keyed as `encoded` looks them up: a parent makes them once
    and hands them to its workers (`take_images`), which would otherwise each make them again."""
    return {(name, seed, tuple(sorted(spec_for(style, name).items()))): encoded(name, seed, spec_for(style, name))
            for name in image_names(style)}


def take_images(images: dict) -> None:
    """Use images made by the parent process (`style_images`): the same bytes, not made twice."""
    _HANDED.update(images)


def spec_for(style: dict, name: str) -> dict:
    """The style's `[textures]` entry for `name`, filled with the defaults (and first with the numbers of the image
    it is painted over, `OVER`)."""
    table = style.get("textures", {})
    return {**DEFAULTS, **table.get(OVER.get(name), {}), **table.get(name, {})}


def texture_names(style: dict) -> list[str]:
    """Every texture the style declares, in catalogue order (all of them when it declares none)."""
    declared = style.get("textures", {})
    if not declared:
        return list(NAMES)
    return [n for n in NAMES if n in declared] + sorted(n for n in declared if n not in NAMES)


def image_names(style: dict) -> list[str]:
    """Every texture name the palette asks for, sorted."""
    return sorted({spec["texture"] for spec in style.get("palette", {}).values() if spec.get("texture")})


def write_shared_textures(style: dict, seed: int, folder) -> list[str]:
    """Write each image once into `folder/textures/` before any tile; returns the file names.

    Tiles reference them with a relative URI, so parallel workers never write the same image.
    """
    out = Path(folder) / "textures"
    names = image_names(style)
    if names:
        out.mkdir(parents=True, exist_ok=True)
    written = []
    for name in names:
        enc = encoded(name, seed, spec_for(style, name))
        file = f"{name}.{enc.ext}"
        (out / file).write_bytes(enc.data)
        written.append(file)
    return written


def images_for(style: dict, seed: int, mode: str) -> dict:
    """The writer's image table: {texture name: {"uri": path} or {"bytes": data, "mime": type}}.

    "shared": one file per image under the tiles folder, written by the parent process.
    "embedded": the bytes go inside every .glb (single-file exports such as hero scenes).
    "off": no texture at all, flat palette colors.
    """
    names = image_names(style)
    if mode == "shared":
        return {name: {"uri": f"textures/{name}.{encoded(name, seed, spec_for(style, name)).ext}"}
                for name in names}
    if mode == "embedded":
        out = {}
        for name in names:
            enc = encoded(name, seed, spec_for(style, name))
            out[name] = {"bytes": enc.data, "mime": enc.mime}
        return out
    return {}
