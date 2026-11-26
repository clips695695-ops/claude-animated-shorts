# Every sound effect + ambience bed of the bridge short as a cue list timed to the picture (timeline.py), rendered
# into one stereo SFX stem. Levels follow the user's standard mix: each EVENT has a "naive" level (LU relative to the
# voice stem, measured as the event's max momentary loudness) and is placed SFX_DB = -6 dB under it; ambience BEDS
# (integrated loudness) are not reduced. Distance to the camera adds gain, a low-pass and more valley reverb.
import math
import numpy as np
from dsp import (SR, ns, tt, rng, dbg, lp, hp, bp, peq, shelf, pan, st, place, fades, widen, make_ir, convolve_st,
                 momentary_max, integrated, colored, smooth_noise, modal)
import sfx_gen as G
import timeline as T
from timeline import KEY, FLAKE_T

N = ns(T.DUR)
SFX_DB = -6.0


class Cue:
    def __init__(self, t, name, desc, gen, naive, kind="event", p=0.0, extra=0.0, lpf=None, send=0.12, group=None, cut=None):
        self.t, self.name, self.desc, self.gen, self.naive = t, name, desc, gen, naive
        self.kind, self.p, self.extra, self.lpf, self.send, self.cut = kind, p, extra, lpf, send, cut
        self.group = group or name
        self.applied = naive + (SFX_DB if kind == "event" else 0.0) + extra
        self.measured = None


def cues():
    C = []
    R = rng(1831)
    rr = lambda: rng(int(R.integers(1 << 30)))
    add = C.append

    # ------------------------------------------------ helpers (custom textures)
    def hiss(dur, r, f0=2200, f1=9000, level=1.0, wob=0.25, rate=3.0):
        """hose spray: band-limited noise with slow wobble"""
        n = ns(dur)
        x = bp(colored(n, r, 0.6), f0, f1, 2)
        env = 0.75 + wob * smooth_noise(n, r, 1.0 / rate)
        x = x * env * level
        return fades(st(x), 0.12, 0.2)

    def ticks(dur, r, rate=2.2, f0=3500, f1=11000, bright=1.0):
        """water droplets hitting the slab"""
        n = ns(dur)
        x = np.zeros((2, n))
        t = 0.0
        while t < dur:
            t += float(-np.log(max(1e-6, 1 - r.random())) / rate)
            if t >= dur:
                break
            k = ns(t)
            w = ns(0.02 + 0.03 * r.random())
            if k + w >= n:
                break
            f = f0 + (f1 - f0) * r.random()
            tt_ = np.arange(w) / SR
            blip = np.sin(2 * np.pi * f * tt_) * np.exp(-tt_ * (120 + 80 * r.random()))
            pan_ = float(r.uniform(-0.6, 0.6))
            x[0, k:k + w] += blip * (0.5 - 0.5 * pan_) * bright
            x[1, k:k + w] += blip * (0.5 + 0.5 * pan_) * bright
        return x

    def shimmer(dur, r, rate=1.2, bright=1.0):
        """crystals: tiny bright tinkles + airy shimmer"""
        x = ticks(dur, r, rate, 5200, 13000, bright * 0.55)
        n = ns(dur)
        air = st(bp(colored(n, r, 0.4), 6000, 12000, 2)) * (0.05 * bright)
        return x + air

    def steps(n_steps, r, dt, hard=1.0, spread=0.1):
        """gritty work-boot steps"""
        def g():
            out = np.zeros((2, ns(dt * (n_steps + 1) + 0.2)))
            for k in range(n_steps):
                x = G.boot(rng(int(r.integers(1 << 30))), hard)
                place(out, pan(x, -0.3 + 0.6 * (k % 2)), 0.02 + k * dt + float(r.uniform(-spread, spread)))
            return fades(out, 0.02, 0.05), 0.0
        return g

    def pat(r, f0=140, dur=0.16, vel=1.0):
        """soft dough pat / thump"""
        n = ns(dur)
        tt_ = np.arange(n) / SR
        f = f0 * np.exp(-tt_ * 4)
        x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt_ * 16) * vel
        x += bp(colored(n, r, 0.5), 300, 1400, 1) * np.exp(-tt_ * 26) * 0.5 * vel
        return st(x)

    # ------------------------------------------------ ambience beds (not reduced by the -6 dB event rule)
    def amb_day(dur, seed=1, river=0.18, work=1.0):
        def g():
            r = rng(seed)
            n = ns(dur)
            x = G.breeze(dur, r, 0.9, 0.16, 900)
            x += pan(G.bird_chirps(dur, r, 0.4, "sparrow") * 0.075, 0.5)
            x += pan(G.bird_chirps(dur, r, 0.28, "sparrow") * 0.05, -0.6)
            hum = bp(colored(n, r, 0.9), 90, 420, 1) * 0.028 * work * (0.7 + 0.3 * smooth_noise(n, r, 0.12))
            x += st(hum)
            if river > 0:
                x += st(bp(colored(n, rng(seed + 7), 0.8), 200, 1500, 1) * river * 0.35)
            return fades(x, 0.5, 0.6), 0.0
        return g

    def amb_golden(dur, seed=2):
        def g():
            r = rng(seed)
            x = G.breeze(dur, r, 0.8, 0.12, 700)
            x += pan(G.bird_chirps(dur, r, 0.22, "sparrow") * 0.05, 0.4)
            x += G.crickets(dur, rng(seed + 3)) * 0.028
            return fades(x, 0.5, 0.8), 0.0
        return g

    add(Cue(0.0, "amb_day", "construction-site day air: breeze, sparrows, a far mixer hum (shots 1-9)",
            _cut(amb_day(43.4, 1, 0.18, 1.0), 43.4, 0.5, 0.6), -30, "bed", send=0.0))
    add(Cue(43.4, "amb_work", "calm afternoon air while the crystals knit (shots 10-12)",
            _cut(amb_day(26.0, 44, 0.0, 0.15), 26.0, 0.5, 0.6), -31, "bed", send=0.0))
    add(Cue(69.4, "amb_golden", "golden-hour calm: soft breeze, sparrows, faint crickets (shot 13)",
            _env(lambda: (amb_golden(7.34, 43)()[0], 0.0), 7.34, 0.5, 0.55), -29, "bed", send=0.0))

    # ------------------------------------------------ HOOK 0-6.83 (flash-forward to the Friday watering)
    add(Cue(0.25, "spray_hook", "the hose fans water over the slab (hook)",
            lambda: (hiss(6.2, rng(11), 2200, 9000, 1.0, 0.3, 2.4), 0.0), -20, "event", p=0.25, send=0.1))
    add(Cue(0.35, "drop_hook", "droplets ticking on fresh concrete (hook)",
            lambda: (ticks(6.1, rng(12), 2.6), 0.0), -26, "event", p=0.3, send=0.12))
    add(Cue(2.1, "shovel1", "a shovel bites gravel at the edge of the slab",
            lambda: (G.stick_slip(0.24, 16, rng(13), 0.2), 0.0), -22, "event", p=-0.45, send=0.14))
    add(Cue(4.2, "step1", "a work boot steps onto the kerb",
            lambda: (G.boot(rng(14), 1.0), 0.0), -21, "event", p=0.4, send=0.12))

    # ------------------------------------------------ SETTING 6.83-12.67: the new slab, work nearby
    add(Cue(8.5, "hammer1", "Tom taps a formwork nail (setting)",
            lambda: (G.clink(rng(15), 1450, 0.14, 1.1), 0.0), -23, "event", p=0.5, send=0.16))
    add(Cue(9.3, "hammer2", "and another (setting)",
            lambda: (G.clink(rng(16), 1350, 0.12, 1.0), 0.0), -25, "event", p=0.5, send=0.16))
    add(Cue(10.2, "steps2", "work boots cross the slab",
            steps(3, rng(17), 0.52, 0.9), -24, "event", p=0.1, send=0.12))
    add(Cue(10.8, "mixer", "the mixer turns over on the kerb",
            lambda: (st(G.rattle(1.6, rng(18), 22.0, heavy=True)) * 0.8 + st(bp(colored(ns(1.6), rng(19), 0.9), 60, 300, 1)) * 0.9, 0.0),
            -22, "event", p=-0.5, send=0.1))

    # ------------------------------------------------ HEAT 12.67-17.0: sun, then the hose grab
    add(Cue(12.9, "heat_air", "the air shimmers over the slab (heat)",
            lambda: (st(bp(colored(ns(3.9), rng(20), 0.5), 3000, 8000, 1)) * (0.4 + 0.3 * smooth_noise(ns(3.9), rng(21), 0.25)), 0.0),
            -30, "event", p=0.0, send=0.2))
    add(Cue(KEY.grabs, "hose_grab", "Daz grabs the hose: coupling creak + clink",
            lambda: (G.stick_slip(0.42, 13, rng(22), 0.18) * 1.2, 0.0), -19, "event", p=0.2, send=0.12))
    add(Cue(KEY.grabs + 0.12, "hose_clink", "the brass coupling clinks",
            lambda: (G.clink(rng(23), 2100, 0.16, 1.25), 0.0), -21, "event", p=0.25, send=0.16))
    add(Cue(KEY.grabs + 0.5, "steps3", "he steps in with the hose",
            steps(2, rng(24), 0.48, 0.85), -25, "event", p=0.2, send=0.12))

    # ------------------------------------------------ DIALOGUE 17.0-21.1: "You're watering concrete!"
    add(Cue(KEY.watering - 0.15, "spray_dialogue", "Daz waters the slab (dialogue)",
            lambda: (hiss(3.6, rng(25), 2200, 9500, 1.0, 0.32, 2.8), 0.0), -21, "event", p=0.28, send=0.1))
    add(Cue(KEY.watering, "drop_dialogue", "droplets on the slab (dialogue)",
            lambda: (ticks(3.5, rng(26), 2.8), 0.0), -27, "event", p=0.32, send=0.12))
    add(Cue(KEY.no + 0.35, "drip_off", "the spray stops; a few last drips",
            lambda: (ticks(0.9, rng(27), 3.2, 2800, 9000, 0.8), 0.0), -28, "event", p=0.28, send=0.12))

    # ------------------------------------------------ SOAK 24.43-27.73: the Friday evening soak
    add(Cue(24.55, "spray_soak", "the hose soaks the slab before the weekend",
            lambda: (hiss(2.9, rng(28), 1900, 8200, 1.0, 0.3, 2.2), 0.0), -22, "event", p=-0.2, send=0.1))
    add(Cue(24.65, "drop_soak", "water ticking across the whole slab (soak)",
            lambda: (ticks(2.85, rng(29), 3.2), 0.0), -27, "event", p=-0.15, send=0.12))
    add(Cue(KEY.soak, "splash_soak", "a splash as the last corner floods",
            lambda: (G.splash_big(rng(30)) * 0.7, 0.0), -21, "event", p=-0.3, send=0.14))

    # ------------------------------------------------ BOOT 27.73-33.73: Sunday, the drag, the top lets go
    add(Cue(KEY.sunday + 0.25, "step_sunday", "a boot lands on the dry slab",
            lambda: (G.boot(rng(31), 1.3), 0.0), -18, "event", p=0.15, send=0.1))
    add(Cue(KEY.drags, "boot_drag", "the boot drags: the dry top grinds (28.6-31.8 s)",
            lambda: (st(G.stick_slip(3.15, 26, rng(32), 0.22, accel_noise=0.35)) * 1.25 +
                     st(bp(colored(ns(3.15), rng(33), 0.8), 700, 5200, 1)) * 0.8, 0.0), -17, "event", p=0.1, send=0.12))
    add(Cue(KEY.boot, "dust_puff", "dust rolls off the drag",
            lambda: (G.whoosh(1.1, rng(34), 0.22, 300, 1400, 0.5, 0.6, 0.3), 0.0), -26, "event", p=-0.2, send=0.2))
    add(Cue(FLAKE_T, "flake_burst", "the top half-inch lets go (before 'comes off')",
            lambda: (G.timber_tear(rng(35), 0.55) * 1.1, 0.0), -15, "event", p=0.0, send=0.16))
    add(Cue(FLAKE_T + 0.06, "flake_crack", "the skin cracks across the slab",
            lambda: (G.wood_crack(rng(36)) * 1.15, 0.0), -16, "event", p=0.1, send=0.18))
    add(Cue(FLAKE_T + 0.18, "flake_debris", "flakes and grit skitter away",
            lambda: (G.rattle(0.9, rng(37), 42.0) * 0.9, 0.0), -22, "event", p=-0.25, send=0.14))
    add(Cue(KEY.cornflakes, "cornflakes", "the flakes rattle like cornflakes",
            lambda: (G.rattle(0.75, rng(38), 60.0) * 0.7, 0.0), -25, "event", p=0.3, send=0.12))

    # ------------------------------------------------ CRACK 33.73-43.4: the network, the dusty top
    for k, (t0, vv) in enumerate([(34.6, 0.8), (35.9, 1.0), (37.3, 0.7), (38.8, 0.9)]):
        add(Cue(t0, f"creak{k}", "a crack creeps across the slab",
                lambda vv=vv: (G.stick_slip(0.7, 9, rng(40 + k), 0.1) * vv, 0.0), -26, "event",
                p=-0.3 + 0.2 * k, send=0.18))
    add(Cue(KEY.walks + 0.1, "steps_dust", "someone walks across the dusty top",
            steps(4, rng(50), 0.55, 0.8), -23, "event", p=0.15, send=0.12))
    add(Cue(KEY.drinks, "bottle", "a drink breaks (the dust in the sandwich)",
            lambda: (G.clink(rng(51), 2600, 0.2, 1.3) * 0.9, 0.0), -26, "event", p=-0.35, send=0.14))

    # ------------------------------------------------ CRYSTAL 43.4-51.1: the crystals knit
    add(Cue(43.6, "shimmer_bed", "fine shimmer as the crystals grow",
            lambda: (shimmer(7.2, rng(52), 0.9, 1.0), 0.0), -31, "event", p=0.0, send=0.24))
    for k, t0 in enumerate([KEY.crystals - 0.1, KEY.crystals + 0.35, KEY.crystals + 0.9, 47.2, 48.4, 49.4]):
        add(Cue(t0, f"tinkle{k}", "a crystal tinkle (crystals knitting)",
                lambda k=k: (G.clink(rng(60 + k), 3300 + 300 * (k % 3), 0.11, 1.5), 0.0), -28, "event",
                p=0.4 - 0.16 * (k % 5), send=0.22))
    add(Cue(KEY.halfway, "halfway", "the knitting stops halfway at the old cracks",
            lambda: (G.whoosh(0.7, rng(70), 0.16, 500, 2200, 0.4, 0.5, 0.35), 0.0), -27, "event", p=0.0, send=0.2))

    # ------------------------------------------------ DOUGH 51.1-61.1: the bread-dough board
    add(Cue(KEY.halfway + 0.12, "board_tap", "the sandwich board settles on the kerb",
            lambda: (G.clink(rng(71), 380, 0.22, 0.8), 0.0), -22, "event", p=-0.45, send=0.12))
    add(Cue(52.6, "pat1", "a dough pat (the bread-dough joke)",
            lambda: (pat(rng(72), 150, 0.18, 1.0), 0.0), -24, "event", p=0.3, send=0.1))
    add(Cue(KEY.skin, "pat2", "the dough's dry skin: another pat",
            lambda: (pat(rng(73), 132, 0.2, 1.1), 0.0), -23, "event", p=0.3, send=0.1))
    add(Cue(KEY.skin + 0.5, "cloth", "the skin peels like cloth",
            lambda: (G.whoosh(0.55, rng(74), 0.14, 400, 1800, 0.35, 0.4, 0.3), 0.0), -27, "event", p=-0.3, send=0.16))

    # ------------------------------------------------ RULE 61.1-69.4: wet burlap and mist
    add(Cue(KEY.hungry - 0.1, "burlap_drag", "wet burlap drags over the slab",
            lambda: (st(G.stick_slip(1.2, 7, rng(75), 0.16)) * 0.9 + st(bp(colored(ns(1.2), rng(76), 0.7), 300, 2600, 1)) * 0.7, 0.0),
            -23, "event", p=0.2, send=0.12))
    add(Cue(KEY.hungry + 0.7, "steps_rule", "boots on gravel around the slab",
            steps(3, rng(77), 0.5, 0.75), -26, "event", p=-0.25, send=0.12))
    add(Cue(KEY.mist, "mist", "the mist starts: fine water in the air",
            lambda: (hiss(4.6, rng(78), 3200, 12000, 0.8, 0.35, 1.6), 0.0), -25, "event", p=0.0, send=0.22))
    add(Cue(KEY.mist + 0.3, "mist_drops", "mist settling on the burlap",
            lambda: (ticks(4.2, rng(79), 1.4, 2600, 9000, 0.6), 0.0), -30, "event", p=0.1, send=0.16))

    # ------------------------------------------------ GOLDEN 69.4-76.73: the watering callback
    add(Cue(KEY.wave - 0.25, "wave_whoosh", "the story waves back to the watering",
            lambda: (G.whoosh(0.9, rng(80), 0.2, 350, 1900, 0.5, 0.5, 0.3), 0.0), -25, "event", p=0.0, send=0.2))
    add(Cue(KEY.wave, "spray_golden", "the hose fans water in the golden light",
            lambda: (hiss(6.6, rng(81), 2100, 9000, 1.0, 0.3, 2.2), 0.0), -21, "event", p=-0.25, send=0.12))
    add(Cue(KEY.wave + 0.15, "drop_golden", "droplets ticking on the wet slab (golden)",
            lambda: (ticks(6.5, rng(82), 2.4), 0.0), -27, "event", p=-0.2, send=0.12))
    add(Cue(KEY.hundred, "splash_last", "one last splash under 'a hundred years'",
            lambda: (G.splash_big(rng(83)) * 0.6, 0.0), -24, "event", p=0.2, send=0.14))
    return C


def _cut(gen, dur, fin, fout):
    def g():
        x, a = gen()
        return fades(x, fin, fout), a
    return g


def _env(gen, dur, fin, fout):
    return _cut(gen, dur, fin, fout)


def _golden(dur, r):
    n = ns(dur)
    x = G.breeze(dur, r, 0.7, 0.1, 650)
    x += st(lp(bp(colored(n, r, 0.8), 150, 1400, 1), 1200) * 0.35)
    x += pan(G.bird_chirps(dur, r, 0.35, "blackbird") * 0.06, -0.5)
    x += pan(G.bird_chirps(dur, r, 0.25, "blackbird") * 0.04, 0.6)
    x += widen(G.crickets(dur, r, 3) * 0.008, r, 9, 1.0)
    return x


def _flash(r):
    dur = 0.75
    y = G.whoosh(dur, r, 0.33, 500, 4200, 0.9, 0.09, 0.4)
    t = tt(dur)
    boom = np.where(t > 0.33, np.exp(-(t - 0.33) / 0.12) * np.sin(2 * np.pi * 62 * (t - 0.33)), 0) * 0.8
    return widen(y + boom, r, 12, 0.9), 0.33


def _murmur(dur, r, voices, early=False):
    n = ns(dur)
    out = np.zeros((2, n))
    for v in range(voices):
        kind = r.uniform()
        base, scale = ((r.uniform(95, 140), r.uniform(0.95, 1.05)) if kind < 0.45 else
                       (r.uniform(175, 235), r.uniform(1.12, 1.2)) if kind < 0.85 else (r.uniform(260, 330), r.uniform(1.25, 1.35)))
        y = G.babble(dur, r, base, scale, r.uniform(3.6, 4.8), r.uniform(0.55, 0.8), fmax=3400)
        y = lp(y, r.uniform(2200, 3600), 1) * r.uniform(0.3, 1.0)
        out += pan(y, r.uniform(-0.85, 0.85))
    if early:
        for k in range(4):
            h = G.hurrah(r, r.uniform(110, 230), r.uniform(1.0, 1.18))
            place(out, pan(lp(h, 3000, 1) * 0.5, r.uniform(-0.8, 0.8)), r.uniform(0.2, 1.6))
    return fades(out, 0.25, 0.8)


def _cheer(dur, r):
    n = ns(dur)
    t = np.arange(n) / SR
    out = np.zeros((2, n))
    for v in range(26):
        kid = v % 6 == 5
        base = r.uniform(270, 340) if kid else (r.uniform(105, 160) if v % 2 else r.uniform(180, 250))
        scale = 1.3 if kid else (1.0 if v % 2 else 1.15)
        for rep in range(1 + int(r.uniform() < 0.4)):
            h = G.hurrah(r, base * r.uniform(0.97, 1.05), scale, kid)
            tm = r.uniform(0.25, 1.1) + rep * r.uniform(0.75, 1.0)
            place(out, pan(lp(h, 4000, 1) * r.uniform(0.35, 1.0), r.uniform(-0.9, 0.9)), tm)
    env = np.interp(t, [0, 0.4, 1.0, 1.9, 3.4], [0.0, 0.5, 1.0, 0.75, 0.0])
    out += G.applause(dur, r, 40, env) * 0.9
    return fades(out, 0.05, 0.5)


def _bounces(r):
    y = np.zeros(ns(0.6))
    for k, (tm, a) in enumerate([(0.0, 1.0), (0.11, 0.45), (0.19, 0.25), (0.24, 0.12)]):
        c = G.clink(r, r.uniform(2600, 3400), 0.12) * a
        y[ns(tm): ns(tm) + len(c)] += c[: len(y) - ns(tm)]
    return y


def _scuffle(r):
    y = np.zeros((2, ns(0.6)))
    for k in range(18):
        s = G.stroll_step(r, r.uniform(0.6, 1.2)) * r.uniform(0.3, 1.0)
        place(y, pan(s, r.uniform(-0.6, 0.6)), r.uniform(0, 0.3))
    return y


def _whoas(r):
    out = np.zeros((2, ns(0.75)))
    for v in range(9):
        w = G.whoa(r, dur=r.uniform(0.35, 0.5))
        place(out, pan(w * r.uniform(0.4, 1.0), r.uniform(-0.8, 0.8)), r.uniform(0.0, 0.18))
    return out


def _splashes(r):
    out = np.zeros((2, ns(2.8)))
    for k, (p, g, dt) in enumerate([(0.0, 1.0, 0.0), (-0.55, 0.75, 0.025), (0.5, 0.7, 0.04), (-0.3, 0.55, 0.06), (0.35, 0.5, 0.075), (0.75, 0.35, 0.09)]):
        s = G.splash_big(r)
        if k:
            s = lp(s, 9000, 1)
        place(out, pan(s * g, p), dt)
    return out


def _oofs(r):
    out = np.zeros((2, ns(0.9)))
    kinds = ["oof", "oof", "ugh", "oh", "oof", "ow", "ugh", "oof", "oh", "oof", "ugh", "ow"]
    for v, k in enumerate(kinds):
        o = G.oof(r, k)
        tm = abs(r.normal(0.06, 0.08)) + (0.0 if v < 5 else 0.1)
        place(out, pan(o * r.uniform(0.45, 1.0), r.uniform(-0.85, 0.85)), min(tm, 0.45))
    return out


def _groans(r, parts):
    out = np.zeros((2, ns(0.9)))
    for tm, kd, g in parts:
        o = G.oof(r, kd, base=r.uniform(90, 125), scale=r.uniform(0.95, 1.05))
        place(out, pan(o * g, r.uniform(-0.6, 0.6)), tm)
    return out


def _debris(r):
    out = np.zeros((2, ns(1.2)))
    for k in range(7):
        knock = modal(0.3, [(r.uniform(180, 320), 1.0, 0.04), (r.uniform(450, 900), 0.6, 0.02), (r.uniform(1200, 2400), 0.3, 0.01)], r)
        sp = G.bubbles(0.3, r, 120, 400, 2200, (0.005, 0.02), np.exp(-tt(0.3) / 0.08)) * 0.5
        place(out, pan((knock + sp) * r.uniform(0.3, 1.0), r.uniform(-0.8, 0.8)), r.uniform(0, 0.8))
    return out


# ================================================================ render
def render(v_ref, on_event=None):
    """v_ref = integrated loudness of the voice stem (stereo). Returns (stereo stem, cue list with measured levels).
    on_event(cue, x, t0) is called with every placed (dry) event, for analysis."""
    C = cues()
    out = np.zeros((2, N))
    send = np.zeros(N)
    for c in C:
        x, anchor = c.gen()
        x = np.asarray(x, float)
        x = pan(x, c.p) if x.ndim == 1 else x
        if c.cut is not None:
            k = ns(c.cut - (c.t - anchor))
            if 0 < k < x.shape[1]:
                x = fades(x[:, :k], 0.0, 0.02)
        tgt = v_ref + c.applied
        cur = momentary_max(x) if c.kind == "event" else integrated(x)
        if np.isfinite(cur):
            x = x * dbg(tgt - cur)
        if c.lpf:
            x = lp(x, c.lpf, 1)
        c.measured = momentary_max(x) - v_ref if c.kind == "event" else integrated(x) - v_ref
        t0 = c.t - anchor
        place(out, x, t0)
        if on_event:
            on_event(c, x, t0)
        if c.send > 0:
            G._place_mono(send, c.send * x.mean(0), t0)
    valley = make_ir(1.1, 77, pre=0.01, hf=1.6, early=[(0.09, 0.45, -0.5), (0.14, 0.3, 0.6), (0.23, 0.2, -0.2)])
    out += 0.55 * convolve_st(send, valley)
    out = hp(out, 25, 2)
    end = ns(T.DUR - 0.12)
    out[:, end:] *= np.linspace(1, 0, N - end)[None, :] ** 2
    return out, C
