#!/usr/bin/env python3
"""Soundtrack for "The Lockbox Under the Sundial".

Everything is synthesised here (no samples): wind + blown sand, an original
D-Phrygian score (drone, oud-like plucks, pad, pulse, ticking tension), and
carved SFX (metal scratch, guard-swap clatter, keyhole ticks, light-ring
chime/whoosh, sand footsteps).  The voice is placed from the fitted VO clips
and everything else is ducked under it.

Outputs (48 kHz stereo):
  audio/stem_voice.wav  audio/stem_music.wav  audio/stem_sfx.wav
  audio/mix_premaster.wav  audio/mix.wav      audio/cues.md

Run:  python3 build/make_audio.py
"""
import json
import os
import wave

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SR = 48000
rng = np.random.default_rng(7)

T = json.load(open(os.path.join(ROOT, "data", "timeline.json")))
DUR = T["duration"]
N = int(round(DUR * SR))
BEATS = [c["start"] for c in T["clips"]]

WORDS = T["words"]


def at(phrase, occurrence=0):
    """Start time of a phrase in the narration."""
    p = [w.lower().strip(".,:?!'\"") for w in phrase.lower().split()]
    n = len(p)
    hits = []
    for i in range(len(WORDS) - n + 1):
        if [w["w"].lower().strip(".,:?!'\"") for w in WORDS[i:i + n]] == p:
            hits.append(WORDS[i]["s"])
    return hits[min(occurrence, len(hits) - 1)]


A = {
    "hook": 0.0,
    "pullback": at("The oasis is built"),
    "rule": BEATS[1],
    "skyring": at("high above the dunes"),
    "clues": BEATS[2],
    "carrier": at("a water carrier"),
    "scratches108": at("hundred and eight"),
    "tablet": at("And a settlers") if any(w["w"] == "settlers'" for w in WORDS) else 26.6,
    "bet": BEATS[3],
    "dare": at("friends dare him"),
    "sneak": at("two-thirty"),
    "twist": at("He twists it backward"),
    "nothing": at("Nothing"),
    "scratch": at("Just a faint"),
    "blaze": at("ring of light blazes"),
    "reset": BEATS[4],
    "empty": at("oasis is gone"),
    "circle": at("whole town stands"),
    "scratches109": at("hundred and nine"),
    "dad": at("his dad steps"),
    "lastline": at("Nobody turns it back"),
    "end": DUR,
}
with open(os.path.join(ROOT, "data", "anchors.json"), "w") as f:
    json.dump(A, f, indent=1)


# ----------------------------------------------------------------- primitives
def t_axis(dur):
    return np.arange(int(round(dur * SR))) / SR


def fitn(x, n=N):
    return x[:n] if len(x) >= n else np.pad(x, (0, n - len(x)))


def env_ar(n, a, r, shape=2.0):
    """attack/release envelope over n samples."""
    e = np.ones(n, dtype=np.float32)
    na, nr = int(a * SR), int(r * SR)
    na, nr = min(na, n), min(nr, n)
    if na > 0:
        e[:na] = np.linspace(0, 1, na) ** (1 / shape)
    if nr > 0:
        e[-nr:] *= np.linspace(1, 0, nr) ** shape
    return e


def smooth(x, ms):
    k = max(1, int(ms * SR / 1000))
    if k == 1:
        return x
    ker = np.hanning(k)
    ker /= ker.sum()
    return np.convolve(x, ker, mode="same")


def fft_filter(x, lo=None, hi=None, order=2, peak=None, q=1.0):
    """Zero-phase FFT filter: band edges + optional resonant peak."""
    n = len(x)
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(n, 1 / SR)
    m = np.ones_like(f)
    if hi:
        m *= 1.0 / np.sqrt(1.0 + (f / hi) ** (2 * order))
    if lo:
        m *= 1.0 / np.sqrt(1.0 + (lo / np.maximum(f, 1e-6)) ** (2 * order))
    if peak:
        m *= 1.0 + (q - 1.0) * np.exp(-0.5 * ((f - peak) / (peak / (6 * q))) ** 2)
    y = np.fft.irfft(X * m, n=n)
    return y.astype(np.float32)


def stft_bandpass(x, centers, width_oct=1.2, win=2048, hop=512):
    """Time-varying band-pass via STFT; centers is a function of progress 0..1."""
    pad = win
    xp = np.pad(np.asarray(x, dtype=np.float32), (pad, pad))
    w = np.hanning(win).astype(np.float32)
    out = np.zeros_like(xp)
    nrm = np.zeros_like(xp)
    total = max(1, (len(xp) - win) // hop)
    freqs = np.fft.rfftfreq(win, 1 / SR)
    for idx, i in enumerate(range(0, len(xp) - win, hop)):
        prog = idx / total
        fc = centers(prog)
        bw = fc * (2 ** (width_oct / 2) - 2 ** (-width_oct / 2)) + 40
        mask = np.exp(-0.5 * ((freqs - fc) / (bw / 2.35)) ** 2)
        seg = np.fft.irfft(np.fft.rfft(xp[i:i + win] * w) * mask, n=win).astype(np.float32)
        out[i:i + win] += seg * w
        nrm[i:i + win] += w ** 2
    out /= np.maximum(nrm, 1e-6)
    return out[pad:pad + len(x)]


def place(bus, sig, t, gain=1.0, pan=0.0):
    """Add a mono (or stereo) signal into a stereo bus at time t."""
    i = int(round(t * SR))
    if i >= N or i + len(sig) <= 0:
        return
    s = sig if sig.ndim == 2 else np.stack([sig, sig], 1)
    if i < 0:
        s = s[-i:]
        i = 0
    s = s[: len(bus) - i]
    th = (max(-1.0, min(1.0, pan)) + 1) * np.pi / 4
    g = np.array([np.cos(th), np.sin(th)], dtype=np.float32) * 1.4142
    bus[i:i + len(s)] += s * (g * gain)


def reverb(x, decay=1.1, predelay=0.02, mix=1.0, lp=5200):
    """Convolution reverb with a generated stereo IR."""
    n_ir = int(decay * 2.4 * SR)
    t = np.arange(n_ir) / SR
    ir = rng.standard_normal((n_ir, 2)).astype(np.float32) * np.exp(-t / decay)[:, None]
    ir = np.stack([fft_filter(ir[:, 0], hi=lp), fft_filter(ir[:, 1], hi=lp)], 1)
    ir[: int(predelay * SR)] = 0
    ir /= np.sqrt((ir ** 2).sum(0))
    n = len(x) + n_ir
    nfft = 1 << (n - 1).bit_length()
    out = np.zeros_like(x)
    for ch in range(2):
        X = np.fft.rfft(x[:, ch], nfft)
        H = np.fft.rfft(ir[:, ch], nfft)
        out[:, ch] = np.fft.irfft(X * H, nfft)[: len(x)].astype(np.float32)
    return x * (1 - mix) + out * mix


# --------------------------------------------------------------- instruments
def drone(freq, dur, amp=1.0, harm=7, spread=0.0):
    t = t_axis(dur)
    sig = np.zeros_like(t)
    for k in range(1, harm + 1):
        det = 1.0 + spread * (k % 3 - 1) * 0.0009
        sig += (1.0 / k ** 1.75) * np.sin(2 * np.pi * freq * k * det * t + k)
    lfo = 1.0 + 0.06 * np.sin(2 * np.pi * 0.07 * t + 0.4)
    sig *= lfo
    return (sig * amp * env_ar(len(t), 1.6, 1.4)).astype(np.float32)


def pad(freqs, dur, amp=1.0, attack=1.2, release=1.4, bright=6):
    t = t_axis(dur)
    sig = np.zeros_like(t)
    for f in freqs:
        for k in range(1, bright + 1):
            sig += (1.0 / k ** 1.5) * np.sin(2 * np.pi * f * k * t + rng.uniform(0, 6))
    sig += 0.25 * np.sin(2 * np.pi * freqs[0] * 0.5 * t)
    sig *= 1.0 + 0.12 * np.sin(2 * np.pi * 0.11 * t)
    return (sig / (bright * len(freqs)) * amp * env_ar(len(t), attack, release, 1.4)).astype(np.float32)


def pluck(freq, dur, amp=1.0, damp=0.494, bright=0.5):
    """Karplus-Strong: dry gut-string, oud-ish."""
    n = len(t_axis(dur))
    L = max(3, int(SR / freq))
    buf = rng.uniform(-1, 1, L).astype(np.float32)
    out = np.empty(n, dtype=np.float32)
    for i in range(n):
        out[i] = buf[i % L]
        nxt = damp * (buf[i % L] + buf[(i + 1) % L])
        buf[i % L] = nxt
    out = fft_filter(out, lo=freq * 0.8, hi=freq * (5 + 10 * bright), order=1)
    out *= np.exp(-t_axis(dur) / (dur * 0.55))
    return (out * amp * env_ar(n, 0.002, 0.02)).astype(np.float32)


def bell(freq, dur=1.6, amp=1.0, voices=(1.0, 2.01, 2.76, 5.4, 8.93)):
    t = t_axis(dur)
    sig = np.zeros_like(t)
    for i, m in enumerate(voices):
        d = 0.55 / (1 + i * 0.85)
        sig += (0.85 ** i) * np.sin(2 * np.pi * freq * m * t + i) * np.exp(-t / d)
    sig *= env_ar(len(t), 0.004, 0.3)
    return (sig * amp * 0.32).astype(np.float32)


def thump(freq=58, dur=0.5, amp=1.0, drop=0.45):
    t = t_axis(dur)
    f = freq * (1 + drop * np.exp(-t / 0.05))
    sig = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.12)
    sig += 0.2 * fft_filter(rng.standard_normal(len(t)).astype(np.float32), hi=120) * np.exp(-t / 0.03)
    return (sig * amp * env_ar(len(t), 0.002, 0.05)).astype(np.float32)


def woodblock(freq=1750, dur=0.12, amp=1.0):
    t = t_axis(dur)
    sig = np.sin(2 * np.pi * freq * t) * np.exp(-t / 0.012)
    sig += 0.5 * np.sin(2 * np.pi * freq * 1.63 * t) * np.exp(-t / 0.007)
    noise = fft_filter(rng.standard_normal(len(t)).astype(np.float32), lo=1500, hi=9000)
    sig += 0.35 * noise * np.exp(-t / 0.006)
    return (sig * amp * env_ar(len(t), 0.0005, 0.01)).astype(np.float32)


def metal_scratch(dur=0.26, amp=1.0, tense=1.0):
    """Short dragged-metal scrape: filtered noise grains + a ringing click."""
    t = t_axis(dur)
    n = rng.standard_normal(len(t)).astype(np.float32)
    body = stft_bandpass(n, lambda p: 1800 + 2600 * (0.3 + 0.7 * np.sin(np.pi * p)) * tense, 1.0)
    grit = 0.6 + 0.4 * np.sign(np.sin(2 * np.pi * 46 * t + 0.3))
    sig = body * grit * np.exp(-t / (dur * 0.45))
    click = np.sin(2 * np.pi * 3100 * t) * np.exp(-t / 0.004)
    sig += 0.5 * click + 0.2 * bell(2450, dur, 0.5)
    return (sig / (np.abs(sig).max() + 1e-6) * amp).astype(np.float32)


def whoosh(dur=0.9, amp=1.0, f0=300, f1=2600, reverse=False):
    t = t_axis(dur)
    n = rng.standard_normal(len(t)).astype(np.float32)
    sig = stft_bandpass(n, lambda p: f0 * (f1 / f0) ** ((1 - p) if reverse else p), 1.6)
    e = np.sin(np.pi * np.clip(t / dur, 0, 1)) ** 1.6 if reverse else \
        (np.clip(t / dur, 0, 1) ** 2.2) * np.exp(-np.clip(t / dur, 0, 1) * 1.2)
    sig = sig * e
    return (sig / (np.abs(sig).max() + 1e-6) * amp).astype(np.float32)


def sand_step(amp=1.0):
    dur = 0.16
    t = t_axis(dur)
    n = fft_filter(rng.standard_normal(len(t)).astype(np.float32), lo=900, hi=7000)
    sig = n * (np.exp(-t / 0.03) + 0.4 * np.exp(-t / 0.09))
    return (sig / (np.abs(sig).max() + 1e-6) * amp).astype(np.float32)


def noise_bed(dur, lo, hi, rough=0.35):
    t = t_axis(dur)
    x = rng.standard_normal(len(t)).astype(np.float32)
    x = fft_filter(x, lo=lo, hi=hi, order=2)
    lfo = 1.0
    for f, d in ((0.061, 0.5), (0.113, 0.3), (0.023, 0.6), (0.0071, 0.8)):
        lfo = lfo + d * np.sin(2 * np.pi * f * t + rng.uniform(0, 6))
    lfo = np.clip(lfo / 2.2, 0, None) ** 1.5
    return (x * lfo).astype(np.float32)


def automate(times, vals, n=N):
    return np.interp(np.arange(n) / SR, times, vals).astype(np.float32)


# --------------------------------------------------------------------- buses
music = np.zeros((N, 2), dtype=np.float32)
sfx = np.zeros((N, 2), dtype=np.float32)
amb = np.zeros((N, 2), dtype=np.float32)
voice = np.zeros((N, 2), dtype=np.float32)

# ---- ambience: wind + blown sand -------------------------------------------
w1 = noise_bed(DUR, 90, 620)
w2 = noise_bed(DUR, 120, 900)
w1 /= np.abs(w1).max(); w2 /= np.abs(w2).max()
wind = np.stack([w1 * 0.85 + w2 * 0.35, w2 * 0.8 + w1 * 0.4], 1)
wind_gain = automate(
    [0, 4, 9.8, 12, 19.8, 24, 30.3, 36, 40.4, 41.4, 43.2, 46.0, 50, 58, 62, 66.6],
    [0.55, 0.6, 0.55, 0.62, 0.6, 0.66, 0.6, 0.72, 0.5, 0.9, 0.75, 0.95, 1.15, 1.05, 0.9, 1.0])
amb += fitn(wind) * wind_gain[:, None] * 0.42

sand = fft_filter(rng.standard_normal(N).astype(np.float32), lo=3200, hi=12000, order=2)
grains = (rng.random(N) < 0.00045).astype(np.float32)
grains = smooth(grains, 6) * 6.0
sand = sand * grains * automate([0, 20, 40, 46, 66.6], [0.5, 0.7, 0.9, 1.0, 0.8])
amb += np.stack([sand * 0.10, np.roll(sand, 900) * 0.075], 1)

# low desert rumble under the wide / empty shots
t_all = t_axis(DUR)
rumble = np.sin(2 * np.pi * 41 * t_all + 0.2) * (0.6 + 0.4 * np.sin(2 * np.pi * 0.05 * t_all))
amb += np.stack([rumble, rumble * 0.9], 1)[:N] * automate(
    [0, 9, 30, 46, 52, 66.6], [0.10, 0.05, 0.08, 0.16, 0.13, 0.09])[:, None]

# gust that greets the empty desert
g = whoosh(1.6, 0.16, 180, 700)
place(amb, g, A["reset"] - 0.1, 1.0, -0.2)
place(amb, whoosh(1.2, 0.10, 250, 900), A["end"] - 1.8, 1.0, 0.3)

# ---- score -----------------------------------------------------------------
D2, A2, D3, F3, A3, Bb3, C4, D4, Eb4, F4, G4, A4 = (
    73.42, 110.0, 146.83, 174.61, 220.0, 233.08, 261.63, 293.66, 311.13, 349.23, 392.0, 440.0)

# drone: D + A, a fourth apart, with a slow breath
for dur, start, amp in ((10.4, 0.0, 0.55), (10.0, 9.9, 0.5), (10.6, 19.7, 0.55),
                        (16.2, 30.1, 0.6), (21.0, 45.9, 0.45)):
    place(music, drone(D2, dur, amp), start, 1.0, 0.0)
    place(music, drone(A2, dur, amp * 0.6, spread=1.0), start, 1.0, 0.15)
    place(music, drone(D3, dur, amp * 0.22), start, 1.0, -0.2)

# pad: enters with the rule, swells into the bet, gone in the reset
place(music, pad([D3, F3, A3], 10.4, 0.42), 9.9, 1.0, 0.1)
place(music, pad([D3, Eb4 * 0.5, A3], 10.6, 0.5), 19.7, 1.0, -0.1)
place(music, pad([D3, F3, Bb3], 16.2, 0.55, attack=3.0), 30.1, 1.0, 0.05)
place(music, pad([D3, A3 - 0.0, Eb4 / 2], 6.0, 0.30, attack=1.2, release=2.6), 41.0, 1.0, 0.0)
place(music, pad([D3, F3, C4], 4.0, 0.34, attack=2.4, release=1.6), 42.6, 1.0, 0.1)
place(music, pad([D3, F3, A3], 20.8, 0.34, attack=1.0, release=3.0), 45.95, 1.0, -0.05)
place(music, pad([D3, F3, Bb3, C4], 6.0, 0.46, attack=0.9, release=2.2), 60.5, 1.0, 0.05)

# oud plucks: the motif, D phrygian
MOTIF = [D4, F4, Eb4, D4, A3, Bb3, A3, F3]
BEAT_S = 60 / 92


def pluck_run(t0, notes, step, amp, dur=1.4, pans=None, swing=0.0):
    for i, f in enumerate(notes):
        p = pans[i % len(pans)] if pans else 0.0
        place(music, pluck(f, dur, amp, bright=0.4), t0 + i * step + (swing if i % 2 else 0), 1.0, p)


pluck_run(1.0, [D4, F4, Eb4, D4], BEAT_S, 0.20, pans=[-0.35, 0.3])
pluck_run(4.3, [A3, Bb3, A3, F3], BEAT_S, 0.17, pans=[-0.2, 0.4])
pluck_run(7.0, [D4, Eb4, F4], BEAT_S * 2, 0.15)
pluck_run(10.4, [D4, F4, Eb4, D4], BEAT_S, 0.18, pans=[-0.3, 0.35])
pluck_run(14.6, [F4, Eb4, D4, A3], BEAT_S * 1.5, 0.15)
pluck_run(20.2, [D4, Eb4, F4, A4], BEAT_S * 0.5, 0.13, pans=[-0.4, 0.25])
pluck_run(24.5, [A4, F4, Eb4, D4], BEAT_S * 0.5, 0.15, pans=[0.3, -0.3])
pluck_run(27.4, [D4, F4, A4, Bb3, A3], BEAT_S * 0.5, 0.13)
pluck_run(30.5, [D4, D4, Eb4, F4], BEAT_S, 0.16, pans=[-0.3, 0.3])
pluck_run(34.7, [A3, Bb3, A3, F3, Eb4], BEAT_S, 0.14)
pluck_run(43.4, [D4, A4, F4, D4, A4], BEAT_S * 0.5, 0.16, pans=[-0.3, 0.3], swing=0.02)
pluck_run(46.4, [D4, F4], BEAT_S * 2, 0.13, dur=2.6)
pluck_run(52.0, [A3, D4, Eb4], BEAT_S * 2, 0.12, dur=2.4)
pluck_run(58.8, [Eb4, D4, A3, D4], BEAT_S * 2, 0.12, dur=2.8)

# pulse: heartbeat-ish thump on the 92 bpm grid, tense section only
t = 10.0
while t < 40.3:
    g = 0.30 + 0.25 * min(1.0, (t - 10.0) / 20.0)
    place(music, thump(56, 0.55, g), t, 1.0, 0.0)
    if t > 30.2:
        place(music, thump(56, 0.35, g * 0.5), t + BEAT_S / 2, 1.0, 0.0)
    t += BEAT_S
t = 43.3
while t < 45.9:                                     # after the blaze: bright pulse
    place(music, thump(64, 0.5, 0.42), t, 1.0, 0.0)
    t += BEAT_S

# ticking tension once the two clues land
t = 24.4
k = 0
while t < 30.1:
    place(music, woodblock(2100 if k % 2 else 1750, 0.09, 0.16 + 0.05 * np.sin(k)), t, 1.0, 0.25)
    t += BEAT_S / 2
    k += 1

# high string swell into the twist, then the dead stop
swell = pad([D4 * 2, Eb4 * 2, A4], 4.2, 0.30, attack=3.4, release=0.15, bright=8)
place(music, swell, 36.2, 1.0, 0.0)

# the moment the ring blazes: chime, shimmer, then a soft bell tail
place(sfx, bell(D4 / 2 * 4, 2.4, 0.85), A["blaze"] - 0.05, 1.0, 0.0)
place(sfx, bell(A4 * 2, 2.0, 0.5, voices=(1.0, 2.0, 3.0, 4.9)), A["blaze"] + 0.12, 1.0, 0.25)
place(sfx, bell(D4 / 2 * 6, 3.0, 0.30), A["blaze"] + 0.26, 1.0, -0.3)
place(sfx, whoosh(1.1, 0.55, 400, 5200), A["blaze"] - 0.42, 1.0, 0.0)
place(music, pad([D4 / 2 * 3, A4, D4 * 2], 2.6, 0.5, attack=0.06, release=1.8, bright=8), A["blaze"] - 0.02, 1.0, 0.0)

# dead stop before "Nothing.": the score drops to a whisper, wind takes over,
# then a riser pulls the ring up into the flash.
a, b = int((A["nothing"] - 0.30) * SR), int((A["scratch"] + 0.55) * SR)
fade = np.ones(b - a, dtype=np.float32)
fade[: int(0.22 * SR)] = np.linspace(1, 0.08, int(0.22 * SR))
fade[-int(0.45 * SR):] = np.linspace(0.08, 1, int(0.45 * SR))
music[a:b] *= fade[:, None]
amb[a:b] *= (1.0 - 0.45 * np.concatenate([np.linspace(0, 1, int(0.2 * SR)),
                                          np.ones(max(0, b - a - int(0.2 * SR)))]))[:, None][: b - a]
riser = whoosh(1.25, 0.22, 500, 6000)
place(sfx, riser, A["blaze"] - 1.25, 1.0, 0.0)

# low "wrong" note when the 109th scratch is found
place(music, pad([Eb4 / 2, D3 * 1.0], 3.2, 0.42, attack=0.05, release=2.4, bright=5), A["scratches109"] - 0.1, 1.0, 0.0)

# final resolve: low D + A hit under the last line, long tail
place(music, thump(46, 1.6, 0.5, drop=0.3), A["lastline"] - 0.05, 1.0, 0.0)
place(sfx, bell(D4, 4.5, 0.35), A["end"] - 2.0, 1.0, 0.0)

# ---- SFX -------------------------------------------------------------------
# metal scratch + click as he turns it back
place(sfx, metal_scratch(0.30, 0.34, 1.0), A["twist"] + 0.45, 1.0, -0.15)
place(sfx, metal_scratch(0.16, 0.16, 0.6), A["twist"] + 0.62, 1.0, -0.1)
place(sfx, metal_scratch(0.22, 0.26, 0.8), A["scratch"] + 0.05, 1.0, 0.1)
place(sfx, woodblock(900, 0.10, 0.10), A["nothing"] + 0.10, 1.0, 0.0)

# 108 / 109 tiny keyhole ticks
def ticks(t0, t1, rate, amp, pan0=-0.2, pan1=0.2):
    t = t0
    while t < t1:
        place(sfx, woodblock(rng.uniform(3200, 5200), 0.05, amp * rng.uniform(0.4, 1.0)),
              t, 1.0, rng.uniform(pan0, pan1))
        t += rng.exponential(1 / rate)


ticks(A["scratches108"] - 0.15, A["scratches108"] + 1.5, 14, 0.07)
ticks(A["scratches109"] - 0.1, A["scratches109"] + 1.3, 11, 0.06)

# guard swap: distant clatter and a spear butt on stone
for k, dt in enumerate((0.0, 0.16, 0.55)):
    place(sfx, metal_scratch(0.10, 0.10 - 0.02 * k, 0.7), A["sneak"] + 1.1 + dt, 1.0, 0.45)
place(sfx, thump(90, 0.25, 0.10), A["sneak"] + 1.75, 1.0, 0.5)

# footsteps: sneaking, then bare sand at the wake
for k in range(6):
    place(sfx, sand_step(0.10), A["sneak"] - 0.6 + k * 0.52, 1.0, 0.25 - 0.1 * k)
for k, dt in enumerate((0.0, 0.55, 1.15)):
    place(sfx, sand_step(0.13), A["reset"] + 0.35 + dt, 1.0, -0.1 + 0.1 * k)

# cut whooshes (light)
for t_cut, amp, pan in ((A["pullback"] - 0.05, 0.16, 0.0), (A["skyring"] - 0.06, 0.13, 0.2),
                        (A["carrier"] - 0.05, 0.12, -0.2), (A["scratches108"] - 0.05, 0.14, 0.0),
                        (A["tablet"] - 0.05, 0.12, 0.1), (A["dare"] - 0.05, 0.13, -0.2),
                        (A["sneak"] - 0.05, 0.15, 0.0), (A["twist"] - 0.04, 0.14, 0.0),
                        (A["circle"] - 0.05, 0.12, 0.0), (A["dad"] - 0.05, 0.11, 0.1)):
    place(sfx, whoosh(0.55, amp, 500, 2400), t_cut, 1.0, pan)

# ---- voice -----------------------------------------------------------------
def read_wav(path):
    with wave.open(path) as w:
        a = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16)
    return a.astype(np.float32) / 32768.0


for c in T["clips"]:
    a = read_wav(c["file"])
    off = int(c["src_offset"] * SR)
    a = a[off:off + int((c["end"] - c["start"] + 0.05) * SR)]
    a = a * np.hanning(min(len(a), int(0.01 * SR))).mean()          # de-click
    a = fft_filter(a, lo=70, hi=15000, order=1)
    a = a - np.convolve(a, np.ones(480) / 480, mode="same")         # gentle rumble trim
    a /= np.abs(a).max()
    place(voice, a * 0.92, c["start"], 1.0, 0.0)

# ---- ducking ---------------------------------------------------------------
venv = np.abs(voice).max(1)
venv = smooth(venv, 25)
venv /= venv.max()
duck = 10 ** (-5.5 * np.clip(venv * 2.2, 0, 1) / 20)
music *= duck[:, None]
sfx *= duck[:, None] * 0.85 + 0.15 * duck[:, None] ** 0
amb *= (1 - 0.35 * np.clip(venv * 2.0, 0, 1))[:, None]

# ---- stem mix --------------------------------------------------------------
music = reverb(music, decay=1.05, mix=0.34)
sfx = reverb(sfx, decay=0.75, mix=0.22)
amb = reverb(amb, decay=0.9, mix=0.10)


def norm(x, peak_db):
    m = np.abs(x).max()
    return x * (10 ** (peak_db / 20) / (m + 1e-9)) if m > 0 else x


voice = norm(voice, -2.0)
music = norm(music, -13.5)
sfx = norm(sfx, -9.0)
amb = norm(amb, -17.5)

mix = voice * 1.0 + music * 1.0 + sfx * 1.0 + amb * 1.0
# soft knee limiter so nothing cracks on the wide shots
ceiling = 10 ** (-3.0 / 20)
over = np.abs(mix) > ceiling
mix = np.where(over, np.sign(mix) * (ceiling + (np.abs(mix) - ceiling) * 0.25), mix)
mix *= 10 ** (-1.0 / 20) / max(1e-9, np.abs(mix).max())


def write_wav(path, x):
    x = np.clip(x, -1, 1)
    data = (x * 32767).astype(np.int16)
    with wave.open(path, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(data.tobytes())


ad = os.path.join(ROOT, "audio")
os.makedirs(ad, exist_ok=True)
write_wav(os.path.join(ad, "stem_voice.wav"), voice)
write_wav(os.path.join(ad, "stem_music.wav"), music)
write_wav(os.path.join(ad, "stem_sfx.wav"), sfx)
write_wav(os.path.join(ad, "stem_amb.wav"), amb)
write_wav(os.path.join(ad, "mix_premaster.wav"), mix)

print(f"duration {DUR:.2f}s  samples {N}")
for name, s in (("voice", voice), ("music", music), ("sfx", sfx), ("amb", amb), ("mix", mix)):
    rms = 20 * np.log10(np.sqrt((s ** 2).mean()) + 1e-9)
    print(f"  {name:6s} peak {20*np.log10(np.abs(s).max()+1e-9):6.1f} dBFS  rms {rms:6.1f} dBFS")
print("anchors", json.dumps({k: round(v, 2) for k, v in A.items()}, indent=0))
