# Original light comedic military march for the bridge short, composed and synthesized here (Bb major, 120 bpm:
# one quarter note = one footfall, the beat grid t = k * 0.5 s is the soldiers' step grid in every marching shot).
# Sections follow the picture: hook tutti + whistlers | story march (band) | whistler solo -> column chorus -> nervous
# falter | tension climb, dead stop on "Then," | (silence through the snap, the drop and the deadpan joke) |
# warm sway (84 bpm = the bridge's 0.7 Hz sway) | music-box waltz locked to the swing pushes | golden march + whistlers |
# rule stabs on the hammer blows | lazy swung tourist version ending on "tourists".
import numpy as np
from dsp import SR, ns, rng, pan, place, fades, dbg, make_ir, convolve_st, integrated, lp, hp
import instruments as I
import timeline as T

N = ns(T.DUR)
Q = 0.5  # quarter note (s)

# theme A: (bar, beat, length in quarters, midi)  - whistle / fife register
THEME = [
    (1, 0, 1, 82), (1, 1, .75, 82), (1, 1.75, .25, 84), (1, 2, 1, 86), (1, 3, 1, 82),
    (2, 0, 1, 77), (2, 1, .5, 79), (2, 1.5, .5, 81), (2, 2, 1, 82), (2, 3.5, .5, 77),
    (3, 0, .75, 79), (3, .75, .25, 81), (3, 1, .5, 82), (3, 1.5, .5, 79), (3, 2, 1, 87), (3, 3, .5, 86), (3, 3.5, .5, 84),
    (4, 0, 2, 84), (4, 3.5, .5, 77),
    (5, 0, 1, 82), (5, 1, .75, 82), (5, 1.75, .25, 84), (5, 2, 1, 86), (5, 3, 1, 89),
    (6, 0, .5, 87), (6, .5, .5, 86), (6, 1, .5, 84), (6, 1.5, .5, 82), (6, 2, 1, 81), (6, 3, .5, 82), (6, 3.5, .5, 84),
    (7, 0, .75, 86), (7, .75, .25, 84), (7, 1, .5, 82), (7, 1.5, .5, 81), (7, 2, 1, 79), (7, 3, 1, 84),
    (8, 0, 1, 82), (8, 1, .5, 77), (8, 1.5, .5, 74), (8, 2, 1, 70),
]
PICKUP3 = [(0, 2.5, .5, 74), (0, 3, .5, 75), (0, 3.5, .5, 77)]
CHB = {1: ["Bb"] * 4, 2: ["F", "F", "Bb", "Bb"], 3: ["Cm", "Cm", "Eb", "Eb"], 4: ["F7"] * 4, 5: ["Bb"] * 4,
       6: ["Eb", "Eb", "F", "F"], 7: ["Gm", "Gm", "Cm", "F7"], 8: ["Bb"] * 4}
CH = {
    "Bb": dict(oom=(34, 41), pah=[53, 58, 62], hi=[58, 62, 65]),
    "F": dict(oom=(41, 36), pah=[53, 57, 60], hi=[57, 60, 65]),
    "F7": dict(oom=(41, 36), pah=[51, 57, 60], hi=[57, 60, 63]),
    "Cm": dict(oom=(36, 43), pah=[55, 60, 63], hi=[60, 63, 67]),
    "Eb": dict(oom=(39, 46), pah=[55, 58, 63], hi=[58, 63, 67]),
    "Gm": dict(oom=(43, 38), pah=[55, 58, 62], hi=[58, 62, 67]),
    "F#o7": dict(oom=(42, 42), pah=[54, 57, 60, 63], hi=[57, 60, 63]),
    "G#o7": dict(oom=(44, 44), pah=[56, 59, 62, 65], hi=[59, 62, 65]),
}
F = I.m2f

# per-track level (LU at ref) for music.render()
TARGET = {"glock": -8, "vibes": -9, "pluck": -10, "pad": -12, "tuba": -9,
          "brush": -14, "triangle": -13, "cymbal": -10, "musicbox": -10}

# where each section of the music sits (used for the cue sheet and the level automation)
SECTIONS = [
    ("hook", 0.0, 6.83), ("setting", 6.83, 12.67), ("heat", 12.67, 17.0), ("dialogue", 17.0, 21.1),
    ("lesson", 21.1, 24.43), ("soak", 24.43, 27.73), ("boot", 27.73, 33.73), ("crack", 33.73, 40.1),
    ("dust", 40.1, 43.4), ("crystal", 43.4, 51.1), ("dough", 51.1, 61.1), ("rule", 61.1, 69.4),
    ("golden", 69.4, T.DUR),
]


def swingb(b):
    fl = np.floor(b)
    fr_ = b - fl
    return fl + (2 / 3 if fr_ in (0.5, 0.75) else (1 / 3 if fr_ == 0.25 else fr_))


def theme(t_bar1, bars=range(1, 9), transpose=0, pickup=False, swing=False, late=0.0):
    ev = []
    for (b, beat, d, m) in THEME + (PICKUP3 if pickup else []):
        if b == 0 and not pickup:
            continue
        if b != 0 and b not in bars:
            continue
        bb = swingb(beat) if swing else beat
        ev.append((t_bar1 + (b - 1) * 4 * Q + bb * Q + late, d * Q, m + transpose))
    return sorted(ev)


class Band:
    def __init__(self):
        self.tr = {}
        self.send = {}
        self.cues = []

    def track(self, name, send):
        if name not in self.tr:
            self.tr[name] = np.zeros((2, N))
            self.send[name] = send
        return self.tr[name]

    def add(self, name, x, t, p=0.0, g=1.0, send=0.15):
        buf = self.track(name, send)
        place(buf, pan(x, p) if np.ndim(x) == 1 else x, t, g)


R = rng(1831)


def _r():
    return rng(int(R.integers(1 << 30)))


def oompah(b, t_bar, chords, vel=0.6, every=True, pah_vel=0.4, bounce=False, pah=True):
    """tuba on the beats (root/fifth alternating) + after-beat horns on the &s; bounce = octave eighths"""
    for beat in range(4):
        c = CH[chords[beat]]
        t = t_bar + beat * Q
        if bounce:
            lo = c["oom"][0] if c["oom"][0] >= 36 else c["oom"][0] + 12
            b.add("tuba", I.brass(F(lo), 0.2, vel, _r(), "tuba", scoop=-30), t, -0.1)
            b.add("tuba", I.brass(F(lo + 12), 0.16, vel * 0.85, _r(), "tuba", scoop=-45), t + Q / 2, -0.1)
        elif every or beat in (0, 2):
            m = c["oom"][beat % 2] if every else c["oom"][0 if beat == 0 else 1]
            b.add("tuba", I.brass(F(m), 0.3, vel * (1.0 if beat in (0, 2) else 0.88), _r(), "tuba"), t, -0.1)
        if pah:
            if every:
                for k, m in enumerate(c["pah"]):
                    b.add("pah", I.brass(F(m), 0.15, pah_vel, _r(), "horn", scoop=-12), t + Q / 2 + 0.004 * k, 0.32 - 0.12 * k)
            elif beat in (1, 3):
                for k, m in enumerate(c["pah"]):
                    b.add("pah", I.brass(F(m), 0.17, pah_vel, _r(), "horn", scoop=-12), t + 0.004 * k, 0.32 - 0.12 * k)


SN = {
    "light": [1, 0, 0, 0, 2, 0, 0, 0, 1, 0, 0, 0, 2, 0, 1, 1],
    "march": [3, 0, 1, 1, 2, 0, 1, 0, 3, 0, 1, 1, 2, 0, 1, 0],
    "drive": [2, 1, 1, 1, 2, 1, 1, 1, 2, 1, 1, 1, 2, 1, 1, 1],
}


def snare_bar(b, t_bar, pat, vel, steps=range(16), cres=0.0):
    for s in steps:
        v = SN[pat][s]
        if not v:
            continue
        t = t_bar + s * Q / 4
        vv = vel * (1 + cres * s / 16) * {1: 0.5, 2: 0.9, 3: 0.95}[v] * R.uniform(0.93, 1.05)
        if v == 3:
            b.add("snare", I.snare(vv * 0.4, _r()), t - 0.026, 0.05)
        b.add("snare", I.snare(vv, _r()), t + R.normal(0, 0.002), 0.05)


def roll(b, t0, t1, v0, v1, accent=None, at=None):
    for t, v in I.snare_roll(t0, t1, v0, v1, _r()):
        b.add("snare", I.snare(v, _r(), dur=0.14, buzz=True), t, 0.05)
    if accent:
        at = t1 if at is None else at
        b.add("snare", I.snare(accent * 0.4, _r()), at - 0.026, 0.05)
        b.add("snare", I.snare(accent, _r()), at, 0.05)


def melody(b, name, notes, vel, transpose=0, fn="glock", p=0.0, gate=0.9):
    for (t, d, m) in notes:
        m = m + transpose
        if fn == "glock":
            x = I.glock(F(m), vel * R.uniform(0.92, 1.05), _r())
        elif fn == "fife":
            x = I.fife(F(m), d * gate, vel * R.uniform(0.94, 1.04), _r())
        elif fn == "vibes":
            x = I.vibes(F(m), vel * R.uniform(0.92, 1.05), _r(), dur=max(1.2, d + 0.8), damp=d + 0.35)
        elif fn == "musicbox":
            x = I.musicbox(F(m), vel * R.uniform(0.92, 1.05), _r())
        b.add(name, x, t, p)


def chorus(b, name, notes, voices, seed, joins=None, falters=None, spread=0.75, vel=1.0, solo_gain=1.0):
    """several soldiers whistling the same tune: own detune, timing, vibrato, breath and place in the column"""
    rr = rng(seed)
    for v in range(voices):
        rv = rng(seed * 101 + v)
        nv = [(t, d, m, vel * rv.uniform(0.85, 1.0)) for (t, d, m) in notes if joins is None or t >= joins[v] - 1e-6]
        if not nv:
            continue
        fal = (falters[v], -rv.uniform(1.2, 3.2)) if falters else None
        t0, y = I.whistle(nv, rv, detune=rv.uniform(-11, 11) if v else 0.0, jit=0.010, lag=rv.uniform(0, 0.022) if v else 0.0,
                          vib_rate=rv.uniform(5.0, 6.6), vib_depth=rv.uniform(10, 22), breath=rv.uniform(0.04, 0.07), falter=fal)
        g = (solo_gain if v == 0 else rv.uniform(0.45, 0.8))
        p = 0.0 if v == 0 else spread * rr.uniform(-1, 1)
        if v:  # the rest of the column is further away: a little duller
            y = lp(y, rv.uniform(5000, 9000), 1)
        b.add(name, y, t0, p, g)


def build():
    """Original light-comedy workday score for the curing short (C major, 120 bpm).
    Motif W ("the work week"): a bouncing 2-bar figure; the dry section drops to sparse ticks;
    the crystals section builds a rising arpeggio; golden hour returns W warm and full."""
    b = Band()
    for name, send in [("glock", 0.22), ("vibes", 0.26), ("pluck", 0.18), ("pad", 0.25), ("tuba", 0.10),
                       ("brush", 0.12), ("triangle", 0.25), ("cymbal", 0.16), ("musicbox", 0.26)]:
        b.track(name, send)

    def g(m, t, dur, vel, p=0.0):
        b.add("glock", I.glock(F(m), vel, _r(), dur), t, p)

    def mb(m, t, dur, vel, p=0.0):
        b.add("musicbox", I.musicbox(F(m), vel, _r(), dur), t, p)

    def vx(m, t, dur, vel, p=0.0):
        b.add("vibes", I.vibes(F(m), vel, _r(), dur), t, p)

    def pk(m, t, dur, vel, p=0.0, bright=0.5):
        b.add("pluck", I.pluck(F(m), vel, _r(), dur, bright), t, p)

    def tb(m, t, dur, vel, p=0.0):
        b.add("tuba", I.brass(F(m), dur, vel, _r(), "tuba"), t, p)

    def pad(ms, t, dur, vel, p=0.0):
        b.add("pad", I.pad([F(m) for m in ms], dur, vel, _r()), t, p)

    def brs(t, vel, p=0.0):
        b.add("brush", I.brush(vel, _r()), t, p)

    def tri(t, vel, p=0.0):
        b.add("triangle", I.triangle(vel, _r()), t, p)

    def cym(t, vel, dur=2.4, p=0.0):
        b.add("cymbal", I.cymbal(vel, _r(), dur), t, p)

    # workweek chords per 2 s bar: C Am F G
    CH = {
        "C": dict(bass=(48, 43), arp=[60, 64, 67, 72], hi=[72, 76, 79]),
        "Am": dict(bass=(45, 40), arp=[57, 60, 64, 69], hi=[69, 72, 76]),
        "F": dict(bass=(41, 36), arp=[57, 60, 65, 69], hi=[69, 72, 77]),
        "G": dict(bass=(43, 38), arp=[59, 62, 67, 71], hi=[71, 74, 79]),
        "Em": dict(bass=(40, 35), arp=[59, 64, 67, 71], hi=[71, 76, 79]),
        "Dm": dict(bass=(38, 33), arp=[57, 62, 65, 69], hi=[69, 74, 77]),
    }
    PROG = ["C", "Am", "F", "G"]

    def bar(i, name, vel=1.0, arp=True, bass=True, brushes=True, octave=0):
        c = CH[name]
        t0 = i * 2.0
        if bass:
            tb(c["bass"][0] - 12 + octave, t0, 0.42, 0.62 * vel, -0.12)
            tb(c["bass"][1] - 12 + octave, t0 + 1.0, 0.38, 0.5 * vel, -0.12)
        if arp:
            for k, nn in enumerate(c["arp"]):
                pk(nn + octave, t0 + k * 0.5, 0.42, (0.34 if k % 2 else 0.46) * vel, 0.22 - 0.1 * k)
        if brushes:
            for k in range(4):
                brs(t0 + k * 0.5, (0.5 if k % 2 else 0.72) * vel)

    # motif W (2 bars over C -> Am): bouncy glock figure, 2-bar call
    def W(t0, vel=1.0, p=0.0):
        seq = [(0.0, 0.45, 72), (0.5, 0.45, 76), (1.0, 0.45, 79), (1.5, 0.9, 76),
               (2.0, 0.45, 74), (2.5, 0.45, 72), (3.0, 0.9, 69), (3.5, 0.45, 72)]
        for dt, d, mm in seq:
            g(mm, t0 + dt, d + 0.6, vel, p)

    def Warped(t0, vel=1.0):
        """W answered over F -> G (the 'answer' half)"""
        seq = [(0.0, 0.45, 77), (0.5, 0.45, 72), (1.0, 0.45, 74), (1.5, 0.9, 77),
               (2.0, 0.45, 79), (2.5, 0.45, 74), (3.0, 1.3, 72)]
        for dt, d, mm in seq:
            g(mm, t0 + dt, d + 0.6, vel, -0.15)

    # ============ HOOK 0 - 6.83: bright W statement under the hook line
    bar(0, "C", 1.0); bar(1, "Am", 1.0)
    W(0.0, 0.62)
    bar(2, "F", 1.0); bar(3, "G", 0.95, brushes=True)
    Warped(4.0, 0.58)
    cym(0.0, 0.32, 1.8)
    b.cues.append((0.0, "hook: workweek motif W over C-Am-F-G (glock, pluck arp, tuba, brushes)"))

    # ============ SETTING 6.83 - 12.67: lighter, musicbox doubling
    bar(4, "C", 0.8); bar(5, "Am", 0.8); bar(6, "F", 0.75)
    W(8.0, 0.4, 0.25)
    for dt, mm in [(0.0, 84), (1.0, 81), (2.0, 77), (3.0, 79)]:
        mb(mm, 6.83 + dt, 1.4, 0.4, 0.35)
    b.cues.append((6.83, "setting: motif softens, musicbox sparkle over the fresh slab"))

    # ============ HEAT 12.67 - 17.0: shimmer up top, sun building
    bar(7, "G", 0.85); bar(8, "C", 0.9, brushes=True)
    W(12.83, 0.5, -0.2)
    for t0 in (12.9, 13.9, 14.9, 15.9):
        tri(t0, 0.42, 0.4)
    pad([60, 64, 67, 72], 12.67, 4.2, 0.34, -0.1)
    b.cues.append((12.67, "heat: pad swell + triangle shimmer as the sun cooks the slab"))

    # ============ DIALOGUE 17.0 - 21.1 + LESSON 21.1 - 24.43: sparse, leave the words room
    bar(9, "Am", 0.5, arp=True, brushes=False)
    bar(10, "F", 0.45, arp=False, brushes=False)
    pad([57, 60, 64], 17.0, 4.0, 0.3, 0.1)
    bar(10.5, "G", 0.4, arp=False, brushes=False)
    pad([59, 62, 67], 21.1, 3.3, 0.32, -0.1)
    b.cues.append((17.0, "dialogue: texture drops to pluck + pad under the two voices"))
    b.cues.append((21.1, "lesson: soft G pad under 'keep it wet'"))

    # ============ SOAK 24.43 - 27.73: warm Friday-evening swell
    pad([48, 55, 60, 64, 67], 24.43, 3.4, 0.42, 0.0)
    for dt, mm in [(0.0, 79), (0.8, 76), (1.6, 72), (2.4, 67)]:
        g(mm, 24.63 + dt, 1.6, 0.34, 0.1)
    tri(26.9, 0.3, -0.3)
    b.cues.append((24.43, "soak: warm C pad + descending glock as the sun goes down on the wet slab"))

    # ============ BOOT 27.73 - 33.73: near-silence, dread ticks
    for t0, mm in [(28.2, 45), (29.7, 43), (31.2, 40)]:
        vx(mm, t0, 2.2, 0.5, -0.15)
    pad([40, 47, 52], 27.73, 5.6, 0.26, 0.0)
    brs(28.61, 0.55, -0.3); brs(30.4, 0.5, 0.3); brs(31.8, 0.6, 0.0)
    b.cues.append((27.73, "boot: bare vibes + pad; brush scuffs track the dragging boot"))

    # ============ CRACK 33.73 - 40.1 + DUST 40.1 - 43.4: sparse musicbox, dust settling
    for t0, mm in [(33.9, 84), (35.1, 79), (36.4, 76), (37.7, 72), (38.9, 69)]:
        mb(mm, t0, 1.8, 0.42, 0.3)
    pad([45, 52, 57], 33.73, 6.4, 0.24, -0.1)
    for t0, mm in [(40.3, 72), (41.3, 69), (42.3, 67)]:
        g(mm, t0, 1.4, 0.3, -0.2)
    b.cues.append((33.73, "crack+dust: lonely musicbox over a minor pad while the slab fails"))

    # ============ CRYSTAL 43.4 - 51.1: rising vibes arpeggio = crystals knitting
    arp = [60, 64, 67, 72, 76, 79, 84]
    for k in range(14):
        t0 = 43.6 + k * 0.52
        vx(arp[k % 7], t0, 1.5, 0.3 + 0.03 * k, 0.3 * (1 if k % 2 else -1) * 0.5)
    pad([48, 55, 64, 67], 43.4, 7.2, 0.3, 0.0)
    tri(45.21, 0.4, 0.4)
    for k, mm in enumerate([72, 76, 79, 84]):
        g(mm, 49.0 + k * 0.4, 1.6, 0.34, 0.15)
    b.cues.append((43.4, "crystal: vibes arpeggio grows through 'the crystals knit themselves'"))

    # ============ DOUGH 51.1 - 61.1: playful pluck (the bread-dough joke)
    bar(25.5, "C", 0.7); bar(26.5, "Em", 0.68)
    bar(27.5, "F", 0.7); bar(28.5, "G", 0.66)
    seq = [(0.0, 72), (0.5, 74), (1.0, 76), (1.5, 74), (2.0, 72), (2.5, 71), (3.0, 72),
           (4.0, 67), (4.5, 69), (5.0, 71), (5.5, 72), (6.0, 76), (6.5, 74), (7.0, 72)]
    for dt, mm in seq:
        pk(mm, 51.4 + dt, 0.5, 0.5, 0.2)
    b.cues.append((51.1, "dough: bouncy pluck on the bread-dough comparison"))

    # ============ RULE 61.1 - 69.4: W returns, fuller (the seven-day rule)
    bar(30.5, "C", 0.95); bar(31.5, "Am", 0.95); bar(32.5, "F", 0.95); bar(33.5, "G", 0.95)
    W(61.4, 0.6)
    Warped(65.4, 0.58)
    tri(63.73, 0.35, 0.5)
    b.cues.append((61.1, "rule: workweek motif back at full strength under the seven-day rule"))

    # ============ GOLDEN 69.4 - 76.73: warm tutti callback, resolve under 'a hundred years'
    pad([48, 55, 60, 64, 67, 72], 69.4, 7.3, 0.5, 0.0)
    bar(34.7, "C", 1.0); bar(35.7, "Am", 1.0); bar(36.7, "F", 1.0)
    W(69.8, 0.62, 0.1)
    Warped(73.8, 0.6)
    cym(69.4, 0.34, 2.2)
    # final resolve: C major under "a hundred years"
    for mm in (48, 55, 60, 64, 67, 72, 76):
        b.add("pad", I.pad([F(mm)], 2.2, 0.4, _r()), 75.3, 0.0)
    g(84, 75.3, 2.2, 0.55, 0.2); g(79, 75.45, 2.1, 0.5, -0.15); g(72, 75.6, 2.0, 0.5, 0.0)
    tri(75.3, 0.5, 0.3)
    b.cues.append((69.4, "golden: warm tutti of the motif as the watering callback lands"))
    b.cues.append((75.3, "resolve on C major under 'a hundred years', pad tail to the end"))
    return b


def render(b, ref=-20.0):
    hall = make_ir(1.5, 7, pre=0.018, hf=1.4)
    yard = make_ir(0.9, 8, pre=0.008, hf=1.8, early=[(0.11, 0.5, -0.4), (0.19, 0.35, 0.5)])
    dry = np.zeros((2, N))
    wet_hall = np.zeros((2, N))
    wet_yard = np.zeros((2, N))
    levels = {}
    for k, x in b.tr.items():
        if not np.any(x):
            continue
        L = integrated(x)
        g = dbg(ref + TARGET.get(k, -6) - L)
        levels[k] = (round(L, 1), round(ref + TARGET.get(k, -6), 1))
        x = x * g
        b.tr[k] = x
        dry += x
        if k == "whistle":
            wet_yard += 0.16 * x
        else:
            wet_hall += b.send[k] * x
    out = dry + 0.7 * convolve_st(wet_hall.mean(0), hall) + 0.8 * convolve_st(wet_yard.mean(0), yard)
    out = hp(out, 30, 2)
    return out, levels
