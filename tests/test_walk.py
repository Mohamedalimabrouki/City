"""Walking in the viewer (tools/viewer/walk.mjs) and the viewer's code as a whole, in node.

The project itself needs no node: without it these checks are left out."""
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
NODE = shutil.which("node") or shutil.which("node", path="/opt/homebrew/bin:/usr/local/bin")
pytestmark = pytest.mark.skipif(NODE is None, reason="needs node")


def node(*args) -> str:
    """What node has to complain about; empty when all is well."""
    run = subprocess.run([NODE, *map(str, args)], capture_output=True, text=True, timeout=60)
    return "" if run.returncode == 0 else run.stdout + run.stderr


def test_the_walker_in_a_small_street():
    assert node(ROOT / "tests" / "walk_check.mjs") == ""


def test_the_viewer_and_the_phone_page_are_sound_scripts(tmp_path):
    """One wrong bracket leaves an empty page. The phone page carries the walker's code itself."""
    sys.path.insert(0, str(ROOT / "tools"))
    import make_artifact
    pages = {"viewer": (ROOT / "tools" / "viewer" / "index.html").read_text(encoding="utf-8"),
             "phone": make_artifact.page("T", "aerial")}
    for name, html in pages.items():
        script, = re.findall(r'<script type="module">(.*?)</script>', html, flags=re.S)
        path = tmp_path / f"{name}.mjs"
        path.write_text(script, encoding="utf-8")
        assert node("--check", path) == "", name
        for module, inside in (("walk", "class Walker {"), ("visit", "class Visit {"), ("sound", "class Sound {"),
                               ("sky", "function createSky("), ("flocks", "function flocksOf(")):
            assert (f"import('./{module}.mjs')" in script, inside in script) == (name == "viewer", name == "phone"), module
    for path in (ROOT / "tools" / "viewer").glob("*.mjs"):
        assert node("--check", path) == "", path.name
