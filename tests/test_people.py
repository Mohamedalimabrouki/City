"""The finer people (mesh/figures.py): a face, hands and cloth, in the boxes of the plain figures."""
import copy
import hashlib
import os
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

from citygen.config import load_config, load_style
from citygen.mesh import figures
from citygen.mesh.people import figure, people_pieces

TRIANGLES, CORNERS = 850, 1000                       # a tile stores up to 22 kinds of people, a street shows hundreds
KEYS = ("pos", "nrm", "idx")
ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def style():
    return load_style(load_config()["world"]["style"])


def _finer(cfg: dict) -> dict:
    return {key: spec for key, spec in cfg["pieces"].items() if "head" in spec}


def _points(parts: dict) -> np.ndarray:
    return np.concatenate([part["pos"] for part in parts.values()])


def test_a_face_moves_nobody(style):
    """The crowd places people by their boxes, and the figures without a head stay as they are."""
    cfg = style["dressing"]["people"]
    plain = copy.deepcopy(cfg)
    for spec in plain["pieces"].values():
        spec.pop("head", None)
    new, old, finer = people_pieces(42, cfg), people_pieces(42, plain), _finer(cfg)
    assert len(finer) >= 4 and {spec["head"] for spec in finer.values()} <= set(cfg["heads"])
    for name, parts in new.items():
        if name[len("person_"):] not in finer:
            assert all(np.array_equal(part[k], old[name][m][k]) for m, part in parts.items() for k in KEYS), name
            continue
        a, b = _points(parts), _points(old[name])
        assert np.abs(a.min(axis=0) - b.min(axis=0)).max() < 1e-9 and np.abs(a.max(axis=0) - b.max(axis=0)).max() < 1e-9
        assert sum(len(part["idx"]) for part in parts.values()) <= 3 * TRIANGLES and len(a) <= CORNERS, name
        for mat, part in parts.items():
            t = part["pos"][part["idx"].reshape(-1, 3)].astype(np.float64)
            assert mat in style["palette"], (name, mat)
            assert np.abs(np.linalg.norm(part["nrm"], axis=1) - 1.0).max() < 1e-5, (name, mat)
            assert np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1).min() > 2e-7, (name, mat)


def test_the_box_squeezes_no_head(style, monkeypatch):
    """Clothes are cut for the plain figure's box: what is left to stretch stays within a tenth, in other worlds too."""
    cfg, fit, seen = style["dressing"]["people"], figures._fit, []

    def spy(parts, box):
        pos = np.concatenate([np.array(part.pos) for part in parts])
        seen.append([box[0][:2] / pos.min(axis=0)[:2], box[1][:2] / pos.max(axis=0)[:2]])
        return fit(parts, box)

    monkeypatch.setattr(figures, "_fit", spy)
    for seed in (42, 1, 7):
        people_pieces(seed, {**cfg, "pieces": _finer(cfg)})
    assert len(seen) == 3 * len(_finer(cfg))
    assert 0.9 < np.min(seen) and np.max(seen) < 1.1, (np.min(seen), np.max(seen))


def test_a_step_of_the_walk_only_moves_points(style):
    """At every moment of the walk a figure has the same corners in the same order: a later step can move them."""
    cfg = style["dressing"]["people"]
    walkers = {key: spec for key, spec in _finer(cfg).items() if spec["pose"] in ("walk", "carry")}
    assert walkers
    for key, spec in walkers.items():
        moments = [figure("person_" + key, spec, cfg, 42, step).gltf_parts() for step in (0.0, 0.2, 0.5, 0.75, 1.0)]
        first, *rest = moments
        for parts in rest:
            assert list(parts) == list(first)
            assert all(np.array_equal(part["idx"], first[m]["idx"]) and len(part["pos"]) == len(first[m]["pos"])
                       for m, part in parts.items()), key
            assert -0.002 < _points(parts)[:, 1].min() < 0.001, key          # one foot on the ground, none in it
        assert np.array_equal(_points(rest[-1]), _points(first))
        assert np.abs(_points(rest[1]) - _points(first)).max() > 0.3, key    # half a walk later the other foot leads


def test_the_finer_people_are_the_same_in_another_process(style):
    code = ("import sys; sys.path[:0] = [r'%s', r'%s']; from test_people import digest; print(digest())"
            % (ROOT, ROOT / "tests"))
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, check=True,
                         env={**os.environ, "PYTHONHASHSEED": "7"})
    assert out.stdout.strip() == digest()


def digest() -> str:
    """One number for all finer people of seed 42."""
    cfg = load_style(load_config()["world"]["style"])["dressing"]["people"]
    h = hashlib.sha256()
    for name, parts in people_pieces(42, {**cfg, "pieces": _finer(cfg)}).items():
        for mat, part in parts.items():
            h.update(f"{name} {mat}".encode() + b"".join(part[k].tobytes() for k in KEYS))
    return h.hexdigest()
