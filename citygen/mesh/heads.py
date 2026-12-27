"""Heads of the finer people (mesh/figures.py): one face, shaped by age and sex, and what grows or sits on it.

Head axes: x to its right (the left half is the mirror image), y to the front, z up, the origin between the ears; the
unit is half the head's height (chin -1, crown 1), so all of it grows with the head. `_FACE` is a man of thirty with
real measures: eyes at half height, the nose's foot at -0.4, the mouth at -0.6. `_KEYS` are shape keys, as in Blender:
each moves some points for a weight of 1. A head in `[dressing.people.heads]` is a list of weights, its features (eyes,
brows, mouth: small dark patches that follow the skin's folds, no whites, no teeth) and what it `wears`: `short` or
`long` hair, `plaits`, `beard`, `fringe` (hair under a cap), `cap` (the chechia), `scarf`. Hair, beard and scarf are
shells with a rolled edge that stands off the skin; skin that nobody can see under them is not drawn (`_COVERED`).
"""
from __future__ import annotations

import math

import numpy as np

from .gait import turned
from .sculpt import Surface

_FACE = {
    # hairline
    "a0": (0, .72, .65), "a1": (.28, .65, .64), "a2": (.485, .455, .62),
    # forehead and temple
    "b0": (0, .835, .37), "b1": (.26, .795, .37), "b2": (.47, .62, .32), "b3": (.6, .33, .3),
    # brow
    "c0": (0, .835, .165), "c1": (.13, .835, .16), "c2": (.29, .805, .19), "c3": (.455, .655, .155),
    "c4": (.625, .24, .04),
    # eye: inner end, inner corner, over, outer corner, under
    "e0": (0, .795, .03), "e1": (.125, .725, .0), "e2": (.27, .735, .075), "e3": (.425, .6, .005),
    "e4": (.27, .71, -.085),
    # nose: root, side, tip, nostril, wing, foot
    "n0": (0, .895, -.14), "n1": (.115, .78, -.15), "n2": (0, 1.0, -.3), "n3": (.075, .955, -.325),
    "n4": (.15, .85, -.345), "n5": (0, .885, -.4),
    # cheek
    "k0": (.24, .77, -.45), "k1": (.36, .69, -.23), "k2": (.6, .27, -.11), "k3": (.42, .56, -.5),
    # lips
    "l0": (0, .885, -.53), "l1": (.215, .775, -.6), "l2": (0, .866, -.605), "l3": (0, .868, -.68),
    # chin
    "p0": (0, .805, -.78), "p1": (.17, .765, -.77), "h0": (0, .81, -.9), "h1": (.16, .77, -.91),
    # jaw, and the skin under it
    "u0": (0, .69, -1.0), "u1": (.16, .64, -.99), "j0": (.505, .09, -.58), "j1": (.39, .44, -.81),
    "g0": (0, .33, -.98), "g1": (.28, .2, -.9),
    # round the ear
    "o0": (.625, .03, .22), "o1": (.61, .04, -.32), "o2": (.6, -.22, -.02),
    # nape
    "w0": (.4, -.16, -.72), "w1": (.27, -.45, -.5), "w2": (0, -.54, -.5),
    # neck
    "v0": (0, .46, -1.9), "v1": (.36, .2, -1.75), "v2": (.46, -.16, -1.45), "v3": (.33, -.42, -1.34),
    "v4": (0, -.52, -1.32),
}

_FACE_FACES = """a0 b1 b0,a0 a1 b1,a1 b2 b1,a1 a2 b2,a2 b3 b2,b0 c1 c0,b0 b1 c1,b1 c2 c1,b1 c3 c2,b1 b2 c3,b2 b3 c3,
b3 c4 c3,c0 e1 e0,c0 c1 e1,c1 e2 e1,c1 c2 e2,c2 e3 e2,c2 c3 e3,e1 e2 e4,e2 e3 e4,c3 c4 e3,e3 c4 k2,e0 n1 n0,
e0 e1 n1,n0 n1 n4,n0 n4 n3,n0 n3 n2,e1 e4 n1,n1 e4 k1,e4 e3 k1,e3 k2 k1,n1 k1 n4,n4 k1 k0,n5 n4 l0,n4 l1 l0,
n4 k0 l1,l0 l1 l2,l2 l1 l3,l3 p1 p0,l3 l1 p1,k0 k3 l1,k1 k3 k0,k1 k2 k3,k2 j0 k3,k2 o1 j0,c4 o1 k2,c4 o0 o1,
k3 j0 j1,k3 j1 p1,l1 k3 p1,p1 j1 h1,p0 h1 h0,p0 p1 h1,h0 u1 u0,h0 h1 u1,h1 j1 u1,u0 g1 g0,u0 u1 g1,u1 j1 g1,
j1 w0 g1,j1 j0 w0,o1 w0 j0,o0 o2 o1,o1 o2 w0,w0 o2 w1,g0 v1 v0,g0 g1 v1,g1 v2 v1,g1 w0 v2,w0 v3 v2,w0 w1 v3,
w1 v4 v3,w1 w2 v4"""

_NOSE_FACES = "n2 n3 n5,n3 n4 n5"          # its underside, with corners of its own: the light breaks at its edge

_KEYS = {
    "jaw": {"j0": (.05, 0, -.03), "j1": (.05, 0, .01), "k3": (.03, 0, 0), "h1": (.04, 0, 0), "u1": (.05, 0, 0),
            "g1": (.03, 0, 0)},
    "chin": {"h0": (0, .05, -.02), "h1": (0, .04, -.02), "u0": (0, .04, -.04), "u1": (0, .04, -.04),
             "j1": (0, .01, -.02)},
    "cheeks": {"k1": (.02, .035, -.03), "k3": (.05, .06, 0), "k0": (.02, .02, 0), "k2": (.01, .04, -.04),
               "j1": (.03, .03, .01)},
    "hollow": {"k3": (-.05, -.07, .02), "k2": (.01, .03, .02), "k1": (.01, .01, .02), "j1": (-.02, -.01, 0),
               "b3": (-.03, -.02, 0), "k0": (0, .02, 0)},
    "nose_long": {"n0": (0, 0, -.02), "n2": (0, 0, -.06), "n3": (0, 0, -.06), "n4": (0, 0, -.045), "n5": (0, 0, -.05)},
    "nose_out": {"n0": (0, .05, 0), "n2": (0, .07, 0), "n3": (0, .06, 0), "e0": (0, .01, 0)},
    "nose_wide": {"n3": (.02, 0, 0), "n4": (.035, 0, 0)},
    "brow": {"c0": (0, .03, -.01), "c1": (0, .035, -.015), "c2": (0, .04, -.02), "c3": (.01, .035, -.015),
             "e1": (0, -.01, 0), "e2": (0, -.015, -.01), "e3": (0, -.01, 0)},
    "lips": {"l0": (0, .02, 0), "l3": (0, .025, 0), "l2": (0, .01, 0), "l1": (.01, 0, 0)},
    "round": {"a0": (0, .03, 0), "a1": (.03, .03, 0), "a2": (.04, .03, 0), "b0": (0, .04, 0), "b1": (.02, .045, 0),
              "b2": (.035, .04, 0), "b3": (.035, .03, 0), "c4": (.02, .03, 0)},
    # a child: every feature lower in the face, round cheeks, a small round chin
    "young": {"b0": (0, .02, -.05), "b1": (0, .02, -.05), "b2": (.02, .03, -.05), "b3": (0, .02, 0),
              "c0": (0, -.02, -.15), "c1": (0, -.01, -.15), "c2": (.01, 0, -.15), "c3": (.02, .02, -.15),
              "c4": (0, .05, -.12), "e0": (0, -.02, -.18), "e1": (.01, .02, -.18), "e2": (.01, .02, -.18),
              "e3": (.02, .03, -.18), "e4": (.01, .02, -.18), "n0": (0, -.02, -.16), "n1": (.01, .01, -.15),
              "n2": (0, 0, -.08), "n3": (0, 0, -.095), "n4": (0, .01, -.11), "n5": (0, 0, -.1), "k0": (.03, .01, -.1),
              "k1": (.04, .04, -.16), "k2": (.0, .09, -.17), "k3": (.07, .07, -.05), "l0": (0, 0, -.09),
              "l1": (0, .01, -.09), "l2": (0, 0, -.09), "l3": (0, 0, -.085), "p0": (0, 0, -.05),
              "p1": (-.01, 0, -.045), "h1": (-.03, -.02, .01), "u1": (-.03, 0, 0), "j0": (-.05, .02, -.02),
              "j1": (-.05, .03, .02), "g1": (-.04, 0, 0)},
    # a slim neck
    "slim": {"v0": (0, -.05, 0), "v1": (-.05, 0, 0), "v2": (-.09, 0, 0), "v3": (-.05, .02, 0), "v4": (0, .06, 0),
             "w0": (-.02, 0, 0), "g1": (-.02, 0, 0)},
}

_EAR = {
    "f": (.645, .05, .13), "t": (.7, -.07, .19), "b": (.755, -.21, .11), "c": (.73, -.19, -.16),
    "l": (.65, -.05, -.32), "g": (.625, .04, -.14), "i": (.665, -.06, -.06), "s": (.62, -.16, .12),
    "r": (.58, -.16, -.24),
}
_EAR_FACES = "i f t,i t b,i b c,i c l,i l g,i g f,t s b,b s c,c s r,c r l"

# Hair: from the edge in the skin (a) over a rolled rim (b) and the sides (c) to the crown (d). Both cuts share faces.
_SHORT = {
    "a0": (0, .7, .6), "a1": (.28, .645, .585), "a2": (.45, .485, .49), "a3": (.55, .385, .28),
    "a4": (.605, .21, -.12), "a5": (.625, 0, .16), "a6": (.585, -.24, -.12), "a7": (.28, -.43, -.6),
    "a8": (0, -.53, -.66),
    "b0": (0, .81, .7), "b1": (.3, .745, .68), "b2": (.505, .555, .56), "b3": (.615, .42, .36),
    "b4": (.665, .18, .06), "b5": (.7, -.04, .28), "b6": (.675, -.31, 0), "b7": (.47, -.66, -.2),
    "b8": (0, -.84, -.22),
    "c0": (0, .62, .91), "c1": (.29, .59, .87), "c2": (.54, .34, .74), "c3": (.668, .04, .49),
    "c4": (.655, -.44, .42), "c5": (.45, -.78, .3), "c6": (0, -.93, .33),
    "d0": (0, .12, 1.0), "d1": (.34, .02, .94), "d2": (.39, -.5, .78), "d3": (0, -.63, .83),
}
_LONG = {
    "a0": (0, .73, .66), "a1": (.24, .745, .42), "a2": (.46, .565, .23), "a3": (.57, .385, -.02),
    "a4": (.6, .2, -.36), "a5": (.6, 0, -.52), "a6": (.52, -.24, -.66), "a7": (.32, -.42, -.74), "a8": (0, -.5, -.76),
    "b0": (0, .78, .75), "b1": (.27, .84, .52), "b2": (.52, .66, .32), "b3": (.655, .43, .05), "b4": (.7, .2, -.28),
    "b5": (.71, -.04, -.42), "b6": (.62, -.33, -.54), "b7": (.45, -.66, -.3), "b8": (0, -.82, -.3),
    "c0": (0, .62, .93), "c1": (.3, .64, .84), "c2": (.57, .44, .64), "c3": (.735, .06, .3), "c4": (.72, -.46, .18),
    "c5": (.46, -.8, .26), "c6": (0, -.95, .29),
    "d0": (0, .14, 1.0), "d1": (.37, .06, .92), "d2": (.42, -.5, .79), "d3": (0, -.64, .84),
}
_HAIR_FACES = """a0 b0 b1,a0 b1 a1,a1 b1 b2,a1 b2 a2,a2 b2 b3,a2 b3 a3,a3 b3 b4,a3 b4 a4,a4 b4 b5,a4 b5 a5,a5 b5 b6,
a5 b6 a6,a6 b6 b7,a6 b7 a7,a7 b7 b8,a7 b8 a8,b0 c0 c1,b0 c1 b1,b1 c1 c2,b1 c2 b2,b2 c2 b3,b3 c2 c3,b3 c3 b4,
b4 c3 b5,b5 c3 c4,b5 c4 b6,b6 c4 c5,b6 c5 b7,b7 c5 c6,b7 c6 b8,c0 d0 d1,c0 d1 c1,c1 d1 c2,c2 d1 c3,c3 d1 d2,
c3 d2 c4,c4 d2 c5,c5 d2 d3,c5 d3 c6,d0 d3 d2,d0 d2 d1"""

_FRINGE = {  # hair under a cap, from its edge up into the cap
    "a0": (.6, .26, -.02), "a1": (.625, 0, .16), "a2": (.585, -.24, -.12), "a3": (.28, -.43, -.58),
    "a4": (0, -.53, -.62),
    "b0": (.62, .29, .13), "b1": (.695, -.02, .29), "b2": (.67, -.31, 0), "b3": (.47, -.64, -.2),
    "b4": (0, -.82, -.22),
    "c0": (.49, .49, .5), "c1": (.68, -.02, .52), "c2": (.66, -.38, .48), "c3": (.38, -.8, .42), "c4": (0, -.92, .4),
}
_FRINGE_FACES = """a0 b0 b1,a0 b1 a1,a1 b1 b2,a1 b2 a2,a2 b2 b3,a2 b3 a3,a3 b3 b4,a3 b4 a4,b0 c0 c1,b0 c1 b1,
b1 c1 c2,b1 c2 b2,b2 c2 c3,b2 c3 b3,b3 c3 c4,b3 c4 b4"""

_BEARD = {
    # the edge on the cheek
    "u0": (.6, .22, 0), "u1": (.585, .3, -.26), "u2": (.42, .575, -.42), "u3": (.26, .745, -.455),
    # the moustache, and the mouth it leaves free
    "m0": (0, .9, -.425), "m1": (.13, .86, -.42), "m2": (0, .95, -.54), "m3": (.15, .89, -.55),
    "x0": (.2, .815, -.598), "x1": (.115, .885, -.65), "x2": (0, .905, -.655),
    # the full part
    "f0": (.655, .17, -.12), "f1": (.6, .22, -.55), "f2": (.44, .52, -.8), "f3": (.21, .8, -.96),
    "f4": (0, .86, -.98), "f5": (.36, .7, -.6),
    # the edge under the jaw
    "l0": (.6, .08, -.2), "l1": (.48, .05, -.62), "l2": (.29, .24, -.92), "l3": (.15, .36, -1.02),
    "l4": (0, .4, -1.05),
}
_BEARD_FACES = """u0 f0 u1,u1 f0 f1,u1 f1 u2,u2 f1 f5,f1 f2 f5,u2 f5 u3,u3 f5 x0,f5 f2 x0,x0 f2 f3,x0 f3 x1,
x1 f3 f4,x1 f4 x2,u3 x0 m3,u3 m3 m1,m1 m3 m2,m1 m2 m0,f0 l0 f1,l0 l1 f1,f1 l1 l2,f1 l2 f2,f2 l2 l3,f2 l3 f3,
f3 l3 l4,f3 l4 f4"""

_CAP = [  # half rows of the chechia, front to back: its rim on the head, its side, its round edge; then the top
    [(0, .85, .47), (.47, .67, .47), (.7, .2, .46), (.69, -.36, .42), (.4, -.8, .38), (0, -.92, .37)],
    [(0, .8, 1.08), (.44, .61, 1.09), (.665, .17, 1.08), (.655, -.35, 1.05), (.38, -.76, 1.02), (0, -.87, 1.01)],
    [(0, .6, 1.29), (.33, .45, 1.29), (.53, .12, 1.28), (.52, -.32, 1.26), (.3, -.64, 1.24), (0, -.73, 1.23)]]

_SCARF = {
    # its edge on the skin
    "i0": (0, .76, .5), "i1": (.25, .73, .48), "i2": (.44, .575, .36), "i3": (.525, .42, .06), "i4": (.515, .36, -.3),
    "i5": (.42, .43, -.62), "i6": (.235, .59, -.87), "i7": (0, .66, -.935),
    # its rolled rim
    "o0": (0, .87, .585), "o1": (.29, .83, .56), "o2": (.515, .665, .425), "o3": (.625, .475, .07),
    "o4": (.615, .41, -.33), "o5": (.525, .535, -.7), "o6": (.29, .75, -1.01), "o7": (0, .82, -1.1),
    # over the side of the head
    "m0": (0, .74, .95), "m1": (.35, .64, .91), "m2": (.63, .4, .69), "m3": (.75, .12, .16), "m4": (.73, .05, -.42),
    "m5": (.62, .18, -.98), "m6": (.36, .5, -1.36), "m7": (0, .6, -1.46),
    # its back
    "b0": (0, .1, 1.16), "b1": (.42, .02, 1.08), "b2": (.68, -.22, .74), "b3": (.77, -.36, .18),
    "b4": (.71, -.4, -.44), "b5": (.62, -.28, -1.05), "r0": (0, -.66, .92), "r1": (.44, -.72, .66),
    "r2": (.52, -.94, .1), "r3": (0, -1.06, .14), "r4": (.46, -.78, -.52), "r5": (0, -.9, -.58),
    "r6": (.42, -.62, -1.1), "r7": (0, -.7, -1.18),
}
_SCARF_FACES = """i0 o0 o1,i0 o1 i1,i1 o1 o2,i1 o2 i2,i2 o2 o3,i2 o3 i3,i3 o3 o4,i3 o4 i4,i4 o4 o5,i4 o5 i5,
i5 o5 o6,i5 o6 i6,i6 o6 o7,i6 o7 i7,o0 m0 m1,o0 m1 o1,o1 m1 m2,o1 m2 o2,o2 m2 m3,o2 m3 o3,o3 m3 m4,o3 m4 o4,
o4 m4 m5,o4 m5 o5,o5 m5 m6,o5 m6 o6,o6 m6 m7,o6 m7 o7,m0 b0 b1,m0 b1 m1,m1 b1 b2,m1 b2 m2,m2 b2 b3,m2 b3 m3,
m3 b3 b4,m3 b4 m4,m4 b4 b5,m4 b5 m5,b0 r0 r1,b0 r1 b1,b1 r1 b2,b2 r1 r2,b2 r2 b3,b3 r2 r4,b3 r4 b4,b4 r4 r6,
b4 r6 b5,r0 r3 r2,r0 r2 r1,r3 r4 r2,r3 r5 r4,r5 r6 r4,r5 r7 r6"""
SCARF_FOOT = ["m7", "m6", "m5", "b5", "r6", "r7"]          # the row it goes on from over the shoulders (clothes.drape)

# Points of the face whose triangles nobody sees under what is worn, and where the skin's upper edge hides under it.
_COVERED = {"scarf": "a0 a1 a2 b3 c4 k2 j0 j1 u0 u1 g0 g1 o0 o1 o2 w0 w1 w2 v0 v1 v2 v3 v4",
            "beard": "p0 p1 h0 h1 u0 u1 j1 k3 g1", "long": "o0 o1 o2 w0 w1"}
_TUCKED = {"long": {"a0": (0, .7, .68), "a1": (.22, .66, .58), "a2": (.42, .46, .5), "b3": (.53, .37, .26)},
           "cap": {"a2": (.46, .47, .54)}}

# What a head can wear: points, faces.
_WORN = {"short": (_SHORT, _HAIR_FACES), "long": (_LONG, _HAIR_FACES), "fringe": (_FRINGE, _FRINGE_FACES),
         "beard": (_BEARD, _BEARD_FACES)}


def head(spec: dict, look: dict, sk: dict) -> tuple:
    """The surfaces of one head, and its scarf (surface, its points by name right and left) or None: `spec` from
    `[dressing.people.heads]`, `look` with its colors, `sk` with its place and size (`head_c`, `head_r`)."""
    wears, points, scarf = spec["wears"], _shaped(spec["keys"]), None
    for w in wears:
        points.update({n: np.array(p, dtype=np.float64) for n, p in _TUCKED.get(w, {}).items()})
    covered = {n for w in wears for n in _COVERED.get(w, "").split()}
    faces = ",".join(t for t in _FACE_FACES.replace("\n", "").split(",") if not set(t.split()) <= covered)
    face = Surface()
    for some in (faces, _NOSE_FACES):
        used = set(some.replace(",", " ").split())
        face.named({n: p for n, p in points.items() if n in used}, some, look["skin"])
    out = [face, *_features(spec, look, points, face)]
    if spec["ears"]:
        k, out = float(spec["ears"]), out + [Surface()]
        ear = {n: (.64 + (x - .64) * k, y * k, z * k) for n, (x, y, z) in _EAR.items()}
        out[-1].named(ear, _EAR_FACES, look["skin"])
    for w in wears:
        out.append(Surface())
        if w == "scarf":
            scarf = (out[-1], out[-1].named(_SCARF, _SCARF_FACES, look["scarf"]))
        elif w == "cap":
            _cap(out[-1], look["cap"])
        elif w == "plaits":
            _plaits(out[-1], look)
        else:
            out[-1].named(*_WORN[w], look["hair"])
    turn, pivot = turned(float(spec.get("turn", 0.0)), float(spec.get("nod", 0.0))), np.array([0.0, -0.15, -0.95])
    for part in out:                                           # it turns and nods on the neck
        part.move(lambda p: ((p - pivot) @ turn.T + pivot) * sk["head_r"] + sk["head_c"])
    return out, scarf


def _shaped(keys: dict) -> dict:
    """The points of the face, moved by shape `keys` with their weights."""
    points = {n: np.array(p, dtype=np.float64) for n, p in _FACE.items()}
    for key, weight in keys.items():
        for n, d in _KEYS[key].items():
            points[n] = points[n] + float(weight) * np.array(d)
    return points


def _front(face: Surface, x: float, z: float, lift: float) -> tuple:
    """The point `lift` in front of the skin at (x, z)."""
    t = np.array(face.pos)[np.array(face.faces)]
    a, u, v = t[:, 0], t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]
    det = u[:, 0] * v[:, 2] - v[:, 0] * u[:, 2]
    safe = np.where(np.abs(det) < 1e-9, 1.0, det)
    s = ((x - a[:, 0]) * v[:, 2] - v[:, 0] * (z - a[:, 2])) / safe
    w = (u[:, 0] * (z - a[:, 2]) - (x - a[:, 0]) * u[:, 2]) / safe
    hit = (np.abs(det) >= 1e-9) & (s >= -1e-6) & (w >= -1e-6) & (s + w <= 1 + 1e-6)
    return x, float((a[:, 1] + s * u[:, 1] + w * v[:, 1])[hit].max()) + lift, z


def _features(spec: dict, look: dict, p: dict, face: Surface) -> list:
    """Eyes, brows and mouth: dark patches just in front of the skin, their corners where the skin folds, so that no
    fold of it comes through. Eyes: width, opening, how far the outer corner rises; brows: thickness, arch, how far the
    inner ends rise (a kind face) or fall (a stern one); mouth: width, height, how far its corners rise."""
    eyes, brows, mouth = Surface(), Surface(), Surface()
    (wide, open_, tilt), (thick, arch, kind) = ([float(v) for v in spec[k]] for k in ("eyes", "brows"))
    fold, level = p["e2"][0], p["e1"][2]
    almond = [(-.102, -.018), (0, .040), (.082, .034), (.142, 0), (0, -.040)]
    c1, c2, c3 = p["c1"], p["c2"], p["c3"]
    arc = [(c1[0] - .03, c1[2] - .005 + kind), (c2[0], c2[2] + arch), (c3[0] - .01, c3[2] + .010)]
    arc += [(arc[0][0], arc[0][1] + thick), (arc[1][0], arc[1][1] + thick * 1.05)]
    for s in (1.0, -1.0):
        e = eyes.row([_front(face, s * (fold + x * wide), level + z * open_ + tilt * x / .14, .014) for x, z in almond])
        b = brows.row([_front(face, s * x, z, .024) for x, z in arc])
        for i, j, k in ((0, 1, 4), (1, 2, 4), (2, 3, 4)):
            eyes.face(e[i], e[k], e[j], look["eyes"], flip=s > 0)
        for i, j, k in ((0, 4, 1), (0, 3, 4), (1, 4, 2)):
            brows.face(b[i], b[j], b[k], look["brows"], flip=s < 0)
    wide, tall, smile = (float(v) for v in spec["mouth"])
    (x, z), mid = p["l1"][[0, 2]], p["l2"][2]
    lips = [(x * wide, z + smile), (0.0, mid + tall * .45), (-x * wide, z + smile), (0.0, mid - tall * .55)]
    m = mouth.row([_front(face, *q, .012) for q in lips])
    mouth.face(m[0], m[3], m[1], look["lips"])
    mouth.face(m[1], m[3], m[2], look["lips"])
    return [eyes, brows, mouth]


def _cap(part: Surface, mat: str) -> None:
    """The chechia: a soft felt cap, its rim on the head, its upper edge round."""
    rows = [part.row(half[::-1][:-1] + [(-x, y, z) for x, y, z in half[:-1]]) for half in _CAP]
    for low, high in zip(rows, rows[1:]):
        part.band(low, high, mat)
    part.fan(rows[-1], part.row([(0, -.05, 1.32)])[0], mat)


# A plait from behind the ear to the front of the shoulder: x, y, z and its radius; its ribbon, its loose end, the tip.
_PLAIT = [(.60, -.12, -.42, .11), (.68, .00, -.66, .15), (.74, .12, -.92, .16), (.77, .24, -1.18, .15),
          (.76, .34, -1.42, .10), (.75, .37, -1.52, .09), (.745, .39, -1.64, .115), (.73, .42, -1.86, 0)]


def _plaits(part: Surface, look: dict) -> None:
    """Two plaits, their ends tied with a ribbon. Each row is a triangle turned against the last one: so the strands
    cross."""
    for s in (1.0, -1.0):
        rows = []
        for k, (x, y, z, r) in enumerate(_PLAIT[:-1]):
            t = (np.arange(3) * 2 + min(k, 5) % 2) * math.pi / 3
            rows.append(part.row(np.column_stack([s * (x + r * np.cos(t)), y + r * np.sin(t), np.full(3, z)])))
        for k, (high, low) in enumerate(zip(rows, rows[1:])):
            low = low if k % 2 else low[-1:] + low[:-1]
            part.band(low, high, look["ribbon"] if k == 4 else look["hair"], flip=s < 0)
        x, y, z, _ = _PLAIT[-1]
        part.fan(rows[-1], part.row([(s * x, y, z)])[0], look["hair"], flip=s > 0)
