"""The images of walls, roofs and grounds (mesh/textures.py): seen again and again along a wall or over a plain, they
must not show a pattern, and they must not change the colors of the palette."""
import numpy as np
import pytest

from citygen.config import load_style
from citygen.mesh import textures as T
from citygen.rng import stream

SEED = 42
EVEN = ("limewash", "render", "stone", "concrete", "roof_flat", "paving", "asphalt", "earth", "sand", "grass", "scrub", "rock")


@pytest.fixture(scope="module")
def images():
    """{name: light of the image (n, n, 3)} at 256 px (512 where joints are read), with the numbers of the style."""
    style = load_style("maghreb")
    size = lambda name: 512 if name in ("stone", "paving") else 256
    values = {name: np.asarray(T.texture(name, SEED, {**T.spec_for(style, name), "pixels": size(name)}), dtype=float) / 255.0
              for name in EVEN}
    return {name: np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4) for name, a in values.items()}


def test_no_part_of_a_surface_is_darker_than_another(images):
    """What stands out comes back every few meters: the first paving and stone (0.14, 0.12) looked like camouflage."""
    for name, a in images.items():
        n = len(a) // 4
        quarters = a.mean(axis=2).reshape(4, n, 4, n).mean(axis=(1, 3)) / a.mean()
        assert quarters.std() < 0.035, (name, quarters.std())


def test_the_images_keep_the_color_of_the_palette(images):
    for name, a in images.items():
        assert np.ptp(a.mean(axis=(0, 1))) < 0.003 and 0.55 < a.mean() < 0.85, name


def test_courses_lie_where_the_meters_say(images):
    """Eight courses from the edge of the image, as gates and battlements count them: a dark joint between two. Those of
    a wall are level, those of a lane lie across it."""
    for name, along in (("stone", 1), ("paving", 0)):
        rows = images[name].mean(axis=(along, 2))
        joints = [min(rows[(k * 64 + d) % 512] for d in (-2, -1, 0, 1)) for k in range(8)]
        middle = [rows[k * 64 + 20: k * 64 + 44].mean() for k in range(8)]
        assert max(joints) < 0.8 * min(middle), name


def test_blocks_are_uneven_and_bonded():
    for seed in range(12):
        joints = T._bond(stream(seed, "test", "bond"), 8, 6)
        length = (np.roll(joints, -1, axis=1) - joints) % 6.0
        assert np.allclose(length.sum(axis=1), 6.0) and length.min() > 0.45 and length.max() < 1.6
        apart = np.abs((joints[:, :, None] - np.roll(joints, -1, axis=0)[:, None, :] + 3.0) % 6.0 - 3.0)
        assert apart.min() > 0.1                                    # no joint runs on through two courses
