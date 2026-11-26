#!/usr/bin/env python3
"""Shot plan: which keyframe, when, and the camera move through it.

Camera keys are (u, z, cx, cy, roll) with u the normalised shot progress,
z the crop factor (1 = whole frame, 2 = half), cx/cy the centre of the crop in
normalised source coordinates and roll in degrees.  z and the centre are
interpolated with a smootherstep so every hold creeps and every push eases.
"""
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ART = os.path.join(ROOT, "assets")
DER = os.path.join(ROOT, "render", "derived")


def src(p):
    return os.path.join(ART, p)


def der(p):
    return os.path.join(DER, p)


# (id, file, start, end, keys, grade, flags)
SHOTS = [
    ("hook", src("shots/s01_hook_lockbox.png"), 0.00, 6.10,
     [(0, 1.02, 0.50, 0.52, -1.2), (1, 1.16, 0.47, 0.56, -2.0)],
     dict(sat=1.05, contrast=1.08, lift=-0.01, warm=0.02), dict()),

    ("aerial", src("shots/s02_aerial_rings.png"), 6.10, 10.03,
     [(0, 3.05, 0.46, 0.41, 2.6), (1, 1.00, 0.50, 0.47, 0.0)],
     dict(sat=1.10, contrast=1.05, lift=0.0, warm=0.01), dict(ease="out")),

    ("town", src("shots/s03_townspeople.png"), 10.03, 14.55,
     [(0, 1.06, 0.52, 0.55, 1.0), (1, 1.15, 0.60, 0.52, -1.4)],
     dict(sat=1.04, contrast=1.06, lift=0.0, warm=0.015), dict()),

    ("skyring", src("shots/s04_sky_ring.png"), 14.55, 19.84,
     [(0, 1.14, 0.50, 0.62, -1.0), (1, 1.01, 0.50, 0.40, 1.2)],
     dict(sat=0.98, contrast=1.06, lift=-0.02, warm=0.0), dict(dim=True)),

    ("carrier", der("s05_portrait.jpg"), 19.84, 23.37,
     [(0, 1.00, 0.50, 0.46, 0.8), (1, 1.12, 0.52, 0.44, -0.8)],
     dict(sat=1.02, contrast=1.06, lift=-0.01, warm=0.03), dict()),

    ("keyhole108", src("shots/s05_keyhole_108.png"), 23.37, 26.64,
     [(0, 1.02, 0.50, 0.58, -0.8), (1, 1.30, 0.50, 0.60, 1.4)],
     dict(sat=1.02, contrast=1.05, lift=0.00, warm=0.03), dict()),

    ("tablet", src("shots/s06_settler_tablet.png"), 26.64, 30.26,
     [(0, 1.06, 0.48, 0.50, 1.2), (1, 1.46, 0.47, 0.47, -1.0)],
     dict(sat=1.02, contrast=1.08, lift=0.0, warm=0.03), dict()),

    ("dare", src("shots/s07_dare.png"), 30.26, 34.72,
     [(0, 1.00, 0.52, 0.58, -1.6), (1, 1.16, 0.62, 0.60, 1.2)],
     dict(sat=1.02, contrast=1.08, lift=-0.01, warm=0.01), dict()),

    ("sneak", src("shots/s08_sneak_230am.png"), 34.72, 38.73,
     [(0, 1.14, 0.33, 0.55, 1.4), (1, 1.06, 0.42, 0.53, -1.0)],
     dict(sat=0.94, contrast=1.10, lift=-0.02, warm=-0.01), dict()),

    ("twist", src("shots/s09_twist_back.png"), 38.73, 40.52,
     [(0, 1.02, 0.54, 0.58, -1.0), (1, 1.34, 0.55, 0.56, 1.8)],
     dict(sat=0.96, contrast=1.12, lift=-0.02, warm=0.01), dict(ease="out", kick=True)),

    ("twist_hold", src("shots/s09_twist_back.png"), 40.52, 43.45,
     [(0, 1.36, 0.55, 0.55, 1.2), (1, 1.44, 0.54, 0.54, 0.4)],
     dict(sat=0.92, contrast=1.12, lift=-0.03, warm=0.0), dict()),

    ("blaze", der("s10_blaze.jpg"), 43.45, 46.03,
     [(0, 1.32, 0.50, 0.34, 1.6), (1, 1.02, 0.50, 0.44, -0.8)],
     dict(sat=1.10, contrast=1.04, lift=0.01, warm=0.03), dict(flash=0.85, bloom=True)),

    ("wake", der("s11_wake.jpg"), 46.03, 48.84,
     [(0, 1.00, 0.44, 0.60, -1.0), (1, 1.26, 0.44, 0.62, 0.8)],
     dict(sat=0.98, contrast=1.05, lift=0.0, warm=0.02), dict()),

    ("empty", der("s15_empty.jpg"), 48.84, 51.87,
     [(0, 1.08, 0.40, 0.62, 1.0), (1, 1.12, 0.62, 0.58, -0.6)],
     dict(sat=0.96, contrast=1.04, lift=0.01, warm=0.01), dict()),

    ("circle", der("s12_circle.jpg"), 51.87, 58.83,
     [(0, 1.02, 0.58, 0.44, -1.0), (1, 1.18, 0.62, 0.38, 1.4)],
     dict(sat=0.94, contrast=1.06, lift=0.0, warm=0.01), dict()),

    ("scratches109", der("s13_109.jpg"), 58.83, 60.58,
     [(0, 1.02, 0.50, 0.60, -1.2), (1, 1.26, 0.52, 0.60, 1.0)],
     dict(sat=1.00, contrast=1.05, lift=0.00, warm=0.03), dict(kick=True)),

    ("crowdclose", der("s12_circle.jpg"), 60.58, 62.22,
     [(0, 1.24, 0.44, 0.66, 1.6), (1, 1.52, 0.48, 0.64, 0.6)],
     dict(sat=0.92, contrast=1.08, lift=0.0, warm=0.01), dict(ease="out")),

    ("rule", der("s16_rule.jpg"), 62.22, 66.57,
     [(0, 1.00, 0.47, 0.60, -1.0), (1, 1.16, 0.45, 0.62, 0.6)],
     dict(sat=0.96, contrast=1.06, lift=-0.01, warm=0.02), dict(title=True)),
]

# white flashes / dark dips at a cut: (time, kind, strength, frames)
FLASHES = [
    (43.45, "white", 0.85, 7),
    (46.03, "white", 0.30, 5),
    (0.05, "white", 0.22, 4),
    (58.83, "white", 0.16, 4),
]

TITLE = ("THE LOCKBOX UNDER THE SUNDIAL", 64.95, 66.57)
