#!/usr/bin/env python3
"""Shot list and choreography for "The Lockbox Under the Sundial".

Everything here is a function of time: cameras are interpolated, the sun swings
across the sky, the ring of light dims and blazes, and every character is posed
from joint angles on every single frame.
"""
import json
import math
import os

from engine import (H, INK, PLUM, W, Cam, Light, Scene, clamp, ease_out, lerp,
                    lerp3, mix, norm, smooth, sub)
import rig
import world as Wd

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DATA = os.path.join(ROOT, "data")

# ---------------------------------------------------------------- light states
def light_state(name, t=0.0, dim=0.0):
    """Palettes: dawn, day, noon, dusk, night, blaze, hush."""
    s = dict(
        dawn=dict(sun=(0.72, 0.30, 0.62), sun_col="#ffd39a", lit="#f7c98d", shade="#6b4d5e",
                  top="#2f5c8c", bot="#fbcb92", fog="#f2c89b", amb=0.45),
        day=dict(sun=(0.30, 0.86, 0.42), sun_col="#fff3d0", lit="#f4d7a6", shade="#6a6070",
                 top="#2b6fc0", bot="#bfe0ef", fog="#dfe9ea", amb=0.55),
        noon=dict(sun=(0.05, 0.98, 0.18), sun_col="#fff8e0", lit="#f8e2b8", shade="#6f687e",
                  top="#1f68c8", bot="#cfe6f2", fog="#e6eef0", amb=0.6),
        dusk=dict(sun=(-0.62, 0.26, -0.48), sun_col="#ff9d63", lit="#e8a878", shade="#6a4a6e",
                  top="#2a3f74", bot="#f0a172", fog="#e4a077", amb=0.4),
        night=dict(sun=(-0.35, 0.72, 0.30), sun_col="#a8c0f0", lit="#8b98c4", shade="#2a3358",
                   top="#0a1330", bot="#33456f", fog="#2f3b5c", amb=0.34),
        blaze=dict(sun=(0.55, 0.62, 0.45), sun_col="#fff6cf", lit="#ffe3b0", shade="#7f6b84",
                   top="#2a5c9e", bot="#ffe0a8", fog="#ffdda6", amb=0.62),
    )[name]
    extra = dict(gain=1.0, tint="#ffffff", tint_amt=0.0)
    if name == "night":
        extra = dict(gain=0.70, tint="#3f4f7e", tint_amt=0.20)
    elif name == "dusk":
        extra = dict(gain=0.88, tint="#5a3a52", tint_amt=0.14)
    elif name == "blaze":
        extra = dict(gain=1.10, tint="#fff2cc", tint_amt=0.10)
    l = Light(s["sun"], s["sun_col"], s["lit"], s["shade"], s["top"], s["bot"], s["fog"],
              s["amb"], **extra)
    l.state = name
    l.dim = dim
    return l


# --------------------------------------------------------------------- cameras
def cam_at(keys, t):
    """keys: [(t, (x,y,z), (tx,ty,tz), fov, roll)] -> interpolated camera."""
    if t <= keys[0][0]:
        k = keys[0]
        return Cam(k[1], k[2], k[3], k[4])
    for a, b in zip(keys, keys[1:]):
        if a[0] <= t <= b[0]:
            u = smooth((t - a[0]) / max(1e-6, b[0] - a[0]))
            pos = lerp3(a[1], b[1], u)
            tgt = lerp3(a[2], b[2], u)
            fov = lerp(a[3], b[3], u)
            roll = lerp(a[4], b[4], u)
            return Cam(pos, tgt, fov, roll)
    k = keys[-1]
    return Cam(k[1], k[2], k[3], k[4])


def shake(t, amp=1.0, freq=1.0):
    return (math.sin(t * 37.7 * freq) * amp, math.sin(t * 29.3 * freq + 1.7) * amp)


# ---------------------------------------------------------------- the character
HERO_PAL = dict(tunic="#b8543a", sash="#2f7d78", wrap="#f0e6d0")
DAD_PAL = dict(tunic="#8a6350", sash="#3c6f6a", wrap="#ddd0b6", skin="#b07a52", skin_d="#8a5c3c")
FRIEND_A = dict(tunic="#6f7f4a", wrap="#e9dcc4")
FRIEND_B = dict(tunic="#8a5a7a", wrap="#efe0c8")
GUARD = dict(tunic="#4a4a5e", sash="#8a6a3a", wrap="#cfc2a6")


def hero(sc, t, pos, facing=1, clip="idle", phase=None, u=None, palette=None,
         bias=0.0, height=1.78, jars=False, pose_override=None, shadow=True):
    u = t if u is None else u
    ph = (pos[0] * 0.21 + pos[2] * 0.13) if phase is None else phase
    fn = rig.CLIPS[clip]
    pose = fn(u, ph) if clip in ("walk", "creep") else fn(u, ph)
    if pose_override:
        pose = dict(pose)
        pose.update(pose_override)
    rig.draw_figure(sc, pos, height, pose, facing=facing, palette=palette or HERO_PAL,
                    bias=bias, jars=jars, shadow=shadow)


def crowd(sc, t, n=26, r0=7.5, r1=12.0, facing_in=True, palette_list=None, seed=1.0,
          wave=0.0, arms=0.0):
    pals = palette_list or [dict(tunic=c, wrap="#e8dcc4") for c in
                            ("#a8703f", "#7d6a4a", "#9a5f5a", "#6f7f6a", "#8a7a5a", "#b08a5a")]
    for i in range(n):
        a = 2 * math.pi * i / n + seed * 0.37
        rr = r0 + (r1 - r0) * ((math.sin(i * 3.7 + seed) * 0.5 + 0.5))
        x, z = math.cos(a) * rr, math.sin(a) * rr
        p = (x, 0.0, z)
        facing = -1 if (x < 0) else 1
        bob = 0.5 + 0.5 * math.sin(t * 0.9 + i * 1.7)
        look = 0.4 * math.sin(t * 0.6 + i)
        if arms > 0.5:
            clip, ph = "awe", (t * 0.5 + i * 0.1)
        else:
            clip, ph = "idle", (t * 0.5 + i * 0.31)
        pose = rig.CLIPS[clip](t, ph)
        pose["bob"] += 0.012 * bob
        rig.draw_robe(sc, p, 1.70 + 0.10 * ((i * 0.37) % 1.0), t, ph,
                      facing=facing, cloth=pals[i % len(pals)]["tunic"],
                      trim=pals[i % len(pals)]["wrap"], look=look, arm=0.02 * bob)


# ------------------------------------------------------------------- shot heads
class Shot:
    def __init__(self, sid, t0, t1, camkeys, lightname, draw, **kw):
        self.id = sid
        self.t0 = t0
        self.t1 = t1
        self.camkeys = camkeys
        self.lightname = lightname
        self.draw = draw
        self.kw = kw

    def render(self, t, sub_svg=""):
        cam = cam_at(self.camkeys, t)
        light = light_state(self.lightname, t, self.kw.get("dim", 0.0))
        sc = Scene(light, cam)
        self.draw(sc, t, self.t0, self.t1)
        return sc, light, cam


def _sky(sc, light, t, ring_glow=1.0, elev=22, arc=44, tilt=24, stars=0.0, clouds=0.6,
         rays=0.0, ring_R=1.0):
    Wd.sky(sc, light, t=t, stars=stars, clouds=clouds,
           ring=Wd.SKY_RING, ring_glow=ring_glow)
    if rays > 0:
        p = sc.cam.project((sc.cam.pos[0] + sc.cam.fwd[0] * 60,
                            sc.cam.pos[1] + sc.cam.fwd[1] * 60 + 22,
                            sc.cam.pos[2] + sc.cam.fwd[2] * 60))
        if p:
            Wd.light_rays(sc, t, p[0], p[1], strength=rays)


def _town(sc, light, t, detail=1.0, skip=None, plaza=True):
    Wd.dunes(sc, light, t=t)
    Wd.ground(sc, light, radius=140, cells=22)
    Wd.town(sc, light, t=t, detail=detail, skip_ring=skip)
    Wd.pools(sc, light, t=t)
    Wd.palms(sc, light, t=t)


# ------------------------------------------------------------------- SUBTITLES
class Subs:
    def __init__(self):
        with open(os.path.join(DATA, "timeline.json")) as f:
            tl = json.load(f)
        self.cards = [(c["s"], c["e"], c["text"]) for c in tl["chunks"]]
        self.title = "THE LOCKBOX UNDER THE SUNDIAL"

    def svg(self, t, scale=1.0):
        for i, (s, e, txt) in enumerate(self.cards):
            if s - 0.02 <= t <= e + 0.16:
                age = t - s
                pop = 1.0 + 0.16 * math.exp(-age * 14) * math.cos(age * 20)
                a = clamp((e + 0.16 - t) / 0.12)
                fs = 74 * scale * pop
                y = 1462
                return (f'<g opacity="{a:.3f}">'
                        f'<text x="{W/2:.0f}" y="{y}" font-family="Anton" font-size="{fs:.1f}" '
                        f'text-anchor="middle" fill="#ffffff" stroke="#08060a" stroke-width="11" '
                        f'stroke-linejoin="round" paint-order="stroke" letter-spacing="1.5">'
                        f'{txt.upper()}</text></g>')
        return ""

    def title_svg(self, t, t_in):
        """End title: stacked, with a glow bar."""
        u = clamp((t - t_in) / 0.45)
        if u <= 0:
            return ""
        sc_ = 0.86 + 0.14 * ease_out(u)
        a = clamp((t - t_in) / 0.35)
        return (f'<g opacity="{a:.2f}" transform="translate({W/2},{760}) scale({sc_:.3f}) '
                f'translate({-W/2},{-760})">'
                f'<text x="{W/2:.0f}" y="700" font-family="Anton" font-size="112" text-anchor="middle" '
                f'fill="#ffd98a" stroke="#0a0708" stroke-width="14" stroke-linejoin="round" '
                f'paint-order="stroke" letter-spacing="2">THE LOCKBOX</text>'
                f'<text x="{W/2:.0f}" y="812" font-family="Anton" font-size="112" text-anchor="middle" '
                f'fill="#ffd98a" stroke="#0a0708" stroke-width="14" stroke-linejoin="round" '
                f'paint-order="stroke" letter-spacing="2">UNDER THE</text>'
                f'<text x="{W/2:.0f}" y="924" font-family="Anton" font-size="112" text-anchor="middle" '
                f'fill="#fff6e2" stroke="#0a0708" stroke-width="14" stroke-linejoin="round" '
                f'paint-order="stroke" letter-spacing="2">SUNDIAL</text></g>')


def vignette(sc, strength=0.42):
    gid = sc.grad("radial", [(0.42, "#000000", 0), (1, "#0a0610", strength)], cx=0.5, cy=0.46, r=0.80)
    sc.over(f'<rect width="{W}" height="{H}" fill="url(#{gid})"/>')


def flash(sc, k):
    if k > 0.002:
        sc.over(f'<rect width="{W}" height="{H}" fill="#fff8e6" opacity="{min(1.0,k):.3f}"/>')
