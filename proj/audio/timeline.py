# Picture timeline mirrored (read-only) from proj/src/videos/curing/story.ts + cast.ts so every sound lands on
# the frame: 13 shots, story time tau per shot (shot 1 is a flash-forward to tau 27.2+), key word times from
# out/voice/words.json (KEY), the boot drag window and the flake burst at 32.36 s.
import math
import numpy as np

FPS = 30
TOTAL = 2302
DUR = TOTAL / FPS            # 76.733 s
fr = lambda f: f / FPS

FLASH = fr(205)              # white flash out of the hook

# id: (first frame, end frame, light, crowd)
SHOTS = {
    1: (0, 205, "day", "hose"), 2: (205, 380, "day", "site"), 3: (380, 510, "day", "hose"),
    4: (510, 622, "day", "hose"), 5: (622, 733, "day", "hose"), 6: (733, 830, "golden", "hose"),
    7: (830, 1012, "day", "boot"), 8: (1012, 1200, "day", "none"), 9: (1200, 1302, "day", "none"),
    10: (1302, 1532, "day", "none"), 11: (1532, 1832, "day", "none"), 12: (1832, 2082, "day", "burlap"),
    13: (2082, TOTAL, "golden", "water"),
}
XFADE = {6: 8, 7: 8, 12: 8, 13: 8}


def shot_t(i):
    a, b = SHOTS[i][:2]
    return fr(a), fr(b)


def shot_at(t):
    f = t * FPS
    for i, (a, b, *_r) in SHOTS.items():
        if a <= f < b:
            return i
    return 13


def tau_of(shot, t):
    return 27.2 + t if shot == 1 else t


# key word times (s) from out/voice/words.json (first occurrences)
class KEY:
    grabs = 15.84
    watering = 17.57
    no = 20.65
    keepwet = 23.27
    soak = 25.93
    sunday = 27.63
    drags = 28.61
    boot = 29.51
    top = 31.64
    comes = 32.46
    cornflakes = 33.38
    crystals = 45.21
    walks = 39.63
    drinks = 42.56
    halfway = 50.56
    skin = 54.59
    hungry = 60.92
    mist = 63.73
    heat = 68.55
    wave = 69.04
    hundred = 75.22
    years = 75.76


FLAKE_T = KEY.comes - 0.1    # 32.36: the top lets go just before "comes off"


def hh(i, s=0):
    """same hash as cast.ts (IEEE doubles, so it reproduces the JS values)"""
    v = math.sin(i * 127.1 + s * 311.7) * 43758.5453
    return v - math.floor(v)


def words(path):
    import json
    ws = json.load(open(path, encoding="utf-8"))
    return [{"w": w.get("word", w.get("w", "")), "s": w.get("start", w.get("s", 0.0)), "e": w.get("end", w.get("e", 0.0))} for w in ws]
