"""The joints of a finer figure (mesh/figures.py), standing or at any moment of its walk: `step` runs from 0 to 1 over
two steps (the left foot lands ahead at 0, the right one at 0.5; 1 is 0 again). At 0 the walk is the stride of
mesh/people.py, the feet at the same places. The figure faces +y, its right hand is on +x, z up, meters; it walks on
the spot: the ground runs back under it.

A foot lands on its heel (`toe` degrees up) and stands for 0.6 of the time, its heel rising at the end (`heel` degrees
when the other foot lands, `push` as it leaves), then it swings forward (`lift` of the height up). The hips ride over
the standing leg (`bounce` of the full rise), shoulders and hips turn against each other (`twist` degrees), the arms
swing against the legs. The numbers are in `[dressing.people.gait]`.
"""
from __future__ import annotations

import math

import numpy as np

SIDES = (-1.0, 1.0)                 # left, right


def unit(v) -> np.ndarray:
    v = np.asarray(v, dtype=np.float64)
    return v / max(float(np.linalg.norm(v)), 1e-12)


def _ease(t: float) -> float:
    t = min(max(t, 0.0), 1.0)
    return t * t * (3.0 - 2.0 * t)


def middle(top, end, l1: float, l2: float, bend) -> np.ndarray:
    """The knee or elbow between two joints, bent toward `bend`."""
    top, end, bend = (np.asarray(p, dtype=np.float64) for p in (top, end, bend))
    d = end - top
    dist = min(float(np.linalg.norm(d)), l1 + l2 - 1e-6)
    u = unit(d)
    a = (l1 * l1 - l2 * l2 + dist * dist) / (2 * dist)
    return top + u * a + unit(bend - np.dot(bend, u) * u) * math.sqrt(max(l1 * l1 - a * a, 0.0))


def _foot(phase: float, half: float, toe: float, length: float, lift: float, g: dict) -> tuple:
    """(y and z of the toe tip, pitch in radians: the heel up) of a foot `phase` after it landed ahead."""
    p = phase % 1.0
    if p <= 0.6:
        y, z = half + toe - 4.0 * half * p, 0.0
        pitch = g["heel"] * _ease((p - 0.3) / 0.2) + (g["push"] - g["heel"]) * max(p - 0.5, 0.0) / 0.1
        pitch -= g["toe"] * (1.0 - _ease(p / 0.12))
    else:
        q = (p - 0.6) / 0.4
        y, z = half + toe - 2.4 * half * (1.0 - _ease(q)), lift * math.sin(math.pi * q)
        pitch = g["push"] * (1.0 - _ease(q / 0.7)) - g["toe"] * _ease((q - 0.5) / 0.5)
    pitch = math.radians(pitch)
    return y, z + length * math.sin(max(-pitch, 0.0)), pitch


def turned(degrees: float, stoop: float) -> np.ndarray:
    """The turn of a body part to its left about the upright axis, then forward by `stoop` degrees."""
    a, b = math.radians(degrees), math.radians(-stoop)
    ca, sa, cb, sb = math.cos(a), math.sin(a), math.cos(b), math.sin(b)
    forward = np.array([[1.0, 0.0, 0.0], [0.0, cb, -sb], [0.0, sb, cb]])
    return forward @ np.array([[ca, -sa, 0.0], [sa, ca, 0.0], [0.0, 0.0, 1.0]])


def joints(b: dict, h: float, pose: str, step: float, shoulders: float, belly: float, g: dict) -> dict:
    """Joints and sizes of a figure of height h: `b` holds its proportions (`_BODIES` of mesh/people.py), `pose` is
    stand, walk or carry (walking, the right arm still), `g` the numbers of the walk (`[dressing.people.gait]`) and
    `stoop`, the degrees the back leans forward."""
    k = {key: v * h for key, v in b.items()}
    thigh, shin, hx, az, foot = k["hip"] - k["knee"], k["knee"] - k["ankle"], k["hip_x"], k["ankle"], k["foot"]
    toe, walks = 0.78 * foot, pose in ("walk", "carry")
    swing = math.cos(2.0 * math.pi * step)
    legs, feet, reach = {}, {}, []
    for side in SIDES:
        if walks:
            half, phase = k["stride"] / 2, step + (0.5 if side > 0 else 0.0)
            ty, tz, pitch = _foot(phase, half, toe, foot, g["lift"] * h, g)
            cp, sp = math.cos(pitch), math.sin(pitch)
            ankle = np.array([side * hx * 0.75, ty - toe * cp + az * sp, tz + toe * sp + az * cp])
            if phase % 1.0 < 0.6:
                reach.append(ankle[2] + math.sqrt((0.995 * (thigh + shin)) ** 2 - ankle[1] ** 2))
        else:
            ty, tz, pitch, ankle = 0.004 * h + toe, 0.0, 0.0, np.array([side * (hx + 0.006 * h), 0.004 * h, az])
        feet[side], legs[side] = (np.array([ankle[0], ty, tz]), pitch), ankle
    if walks:                                         # never higher than both standing legs reach
        low = az + math.sqrt((0.995 * (thigh + shin)) ** 2 - (k["stride"] / 2) ** 2)
        hip_z = low + g["bounce"] * (min(reach) - low)
    else:
        hip_z = k["hip"]
    for side, ankle in legs.items():
        hip = np.array([side * hx, 0.0, hip_z])
        legs[side] = (hip, middle(hip, ankle, thigh, shin * (1.0 if walks else 1.003), (0.0, 1.0, 0.0)), ankle)
    dz, twist = hip_z - k["hip"], g["twist"] * swing if walks else 0.0
    pivot = np.array([0.0, 0.0, hip_z])
    chest, hips = turned(twist, g["stoop"]), turned(-0.6 * twist, 0.0)
    sw = k["shoulder_w"] * shoulders
    sk = {**k, "h": h, "pose": pose, "belly": belly, "sw": sw, "hip_z": hip_z, "legs": legs, "feet": feet,
          "swing": swing if walks else 0.0, "z": {key: k[key] + dz for key in ("shoulder", "chest", "waist")},
          # a point of the upright body, turned with it: `w` 0 at the hips, 1 at the shoulders
          "up": lambda p, w=1.0: pivot + (np.asarray(p, dtype=np.float64) - pivot) @ (chest * w + hips * (1.0 - w)).T}
    rz = k["head"] / 2
    sk["head_r"], sk["head_c"] = rz, sk["up"](np.array([0.0, 0.012 * h, h - rz + dz]))
    top = k["shoulder"] + dz - 0.5 * k["arm_r"]
    sk["shoulder"] = {s: sk["up"](np.array([s * (sw - 1.1 * k["arm_r"]), 0.0, top])) for s in SIDES}
    return sk


def arms(sk: dict, spread: float = 0.16) -> dict:
    """{side: (shoulder, elbow, wrist)} of arms that hang (stand) or swing against the legs."""
    out = {}
    for side in SIDES:
        s = side * sk["swing"]
        swing, flex = (0.03 + 0.35 * s, 0.26 + 0.14 * s) if sk["pose"] != "stand" else (0.04, 0.2)
        top = sk["shoulder"][side]
        d1 = unit([side * math.sin(spread), math.sin(swing) * math.cos(spread), -math.cos(swing) * math.cos(spread)])
        d2 = unit([side * math.sin(spread) * 0.6, math.sin(swing + flex), -math.cos(swing + flex)])
        elbow = top + sk["upper_arm"] * d1
        out[side] = (top, elbow, elbow + sk["forearm"] * d2)
    return out
