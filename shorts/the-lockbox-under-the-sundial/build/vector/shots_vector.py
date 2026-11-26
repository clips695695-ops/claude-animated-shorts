#!/usr/bin/env python3
"""The 18 shots. Each one is a small director's function: camera keys, light
state, and animated choreography, all evaluated per frame.
"""
import math

from engine import (INK, PLUM, W, H, clamp, ease_out, lerp, lerp3, mix, norm,
                    smooth, sub)
import rig
import world as Wd
from story import (DAD_PAL, FRIEND_A, FRIEND_B, GUARD, HERO_PAL, Shot, Subs,
                   _sky, _town, crowd, flash, hero, light_state, vignette)

STRIDE = 1.05          # metres per walk cycle


def cam_for(subj, dist=4.5, az=0.6, h=1.6, ty=1.15, fov=36, roll=0.0):
    """Camera placed on an orbit around a subject, aimed at its centre.

    The frame is 9:16, so the horizontal field is barely 20 degrees wide:
    every actor shot has to be aimed, not guessed.
    """
    x, z = subj
    return ((x + math.sin(az) * dist, h, z + math.cos(az) * dist), (x, ty, z), fov, roll)


# ------------------------------------------------------------------ utilities
def walker(t, keys, speed=1.0):
    """Position along waypoints [(t, (x,z))] plus a stride-locked phase."""
    if t <= keys[0][0]:
        return (keys[0][1][0], 0.0, keys[0][1][1]), 0.0, 1
    dist = 0.0
    for a, b in zip(keys, keys[1:]):
        pa, pb = a[1], b[1]
        seg = math.dist(pa, pb)
        if t <= b[0]:
            u = (t - a[0]) / max(1e-6, b[0] - a[0])
            pos = (lerp(pa[0], pb[0], u), lerp(pa[1], pb[1], u))
            dist += seg * u
            facing = 1 if pb[0] >= pa[0] else -1
            return (pos[0], 0.0, pos[1]), dist / (STRIDE * speed), facing
        dist += seg
    return (keys[-1][1][0], 0.0, keys[-1][1][1]), dist / (STRIDE * speed), 1


def face_map(quad):
    """Bilinear map from (u,v) in [0,1]^2 to a projected quad's screen coords."""
    (x0, y0), (x1, y1), (x2, y2), (x3, y3) = quad

    def f(u, v):
        return ((x0 * (1 - u) * (1 - v) + x1 * u * (1 - v) + x2 * u * v + x3 * (1 - u) * v),
                (y0 * (1 - u) * (1 - v) + y1 * u * (1 - v) + y2 * u * v + y3 * (1 - u) * v))
    return f


def tablet(sc, light, t, pos, ang, glow=0.0):
    """The first settlers' stone tablet, with a carved man on its face."""
    x, z = pos
    ca, sa = math.cos(ang), math.sin(ang)

    def P(lx, ly, lz):
        return (x + lx * ca - lz * sa, ly, z + lx * sa + lz * ca)

    w, h, d = 1.75, 2.15, 0.30
    fl, fr = P(-w / 2, 0, -d / 2), P(w / 2, 0, -d / 2)
    flt, frt = P(-w / 2, h, -d / 2), P(w / 2, h, -d / 2)
    bl, br = P(-w / 2, 0, d / 2), P(w / 2, 0, d / 2)
    blt, brt = P(-w / 2, h, d / 2), P(w / 2, h, d / 2)
    dep = sc.cam.dist((x, h / 2, z))
    stone = "#c9b295"
    sc.quad(bl, br, brt, blt, mix(stone, "#000000", 0.18), stroke=PLUM, sw=1.6)
    sc.quad(fl, fr, frt, flt, stone, stroke=PLUM, sw=2.0, bias=0.4)
    sc.quad(flt, frt, brt, blt, mix(stone, "#f2e6cc", 0.4), stroke=PLUM, sw=1.4, bias=0.3)
    sc.quad(fl, bl, blt, flt, mix(stone, "#8d7a63", 0.4), stroke=PLUM, sw=1.4, bias=0.2)
    # carved face detail
    q = [sc.cam.project(p) for p in (fl, fr, frt, flt)]
    if all(q):
        fm = face_map([(p[0], p[1]) for p in q])
        ink = "#6b5947"
        # carved border
        border = [fm(0.06, 0.03), fm(0.94, 0.03), fm(0.94, 0.97), fm(0.06, 0.97)]
        sc.add(dep - 0.5, rig.ink_path(border, "none", ink, 2.0, closed=True), 0)
        # carved settler: a robed figure in low relief, staff in hand
        hx, hy = fm(0.5, 0.74)
        hr = 0.062 * abs(fm(0.5, 0.0)[1] - fm(0.5, 1.0)[1])
        robe = [fm(0.41, 0.62), fm(0.59, 0.62), fm(0.67, 0.16), fm(0.33, 0.16)]
        sc.add(dep - 0.5, rig.ink_path(robe, "#a08b6e", ink, max(2.0, hr * 0.40)), 0)
        sc.add(dep - 0.5, rig.ink_line([fm(0.59, 0.60), fm(0.73, 0.74)], ink, max(2.0, hr * 0.34)), 0)
        sc.add(dep - 0.5, rig.ink_line([fm(0.73, 0.92), fm(0.73, 0.14)], ink, max(2.4, hr * 0.40)), 0)
        sc.add(dep - 0.5, f'<circle cx="{hx:.1f}" cy="{hy:.1f}" r="{hr:.1f}" fill="#b09a7c" '
                           f'stroke="{ink}" stroke-width="{max(2.0, hr*0.38):.1f}"/>', 0)
        for i in range(3):
            v = 0.135 - i * 0.032
            sc.add(dep - 0.5, rig.ink_line([fm(0.31 + 0.02 * (i % 2), v),
                                            fm(0.69 - 0.03 * (i % 3), v)], ink,
                                           max(1.3, hr * 0.16)), 0)
        # the eyes: same amber as the water carrier's, an eerie match
        for sx_ in (-0.42, 0.42):
            ex, ey = fm(0.5 + sx_ * 0.105, 0.745)
            sc.add(dep - 0.55, f'<ellipse cx="{ex:.1f}" cy="{ey:.1f}" rx="{hr*0.30:.1f}" '
                               f'ry="{hr*0.26:.1f}" fill="#f6ecd8" stroke="{ink}" '
                               f'stroke-width="{max(1.4, hr*0.16):.1f}"/>', 0)
            sc.add(dep - 0.6, f'<circle cx="{ex:.1f}" cy="{ey:.1f}" r="{hr*0.15:.1f}" fill="#b8742a"/>', 0)
            if glow > 0:
                sc.add(dep - 0.7, f'<circle cx="{ex:.1f}" cy="{ey:.1f}" r="{hr*0.55:.1f}" '
                                  f'fill="#ffd27a" opacity="{0.30*glow:.2f}"/>', 0)
        # chisel marks
        for i in range(9):
            u0 = 0.10 + 0.8 * ((i * 0.37) % 1.0)
            v0 = 0.08 + 0.84 * ((i * 0.61) % 1.0)
            a = fm(u0, v0)
            b = fm(u0 + 0.05, v0 + 0.012)
            sc.add(dep - 0.45, rig.ink_line([a, b], "#8d7a63", 2.0), 0)


def lamp(sc, t, pos, light_k=1.0):
    """A small oil lamp: warm pool of light for the night scenes."""
    x, y, z = pos
    p = sc.cam.project((x, y, z))
    if not p:
        return
    s = sc.cam.scale_at(p[2])
    g = sc.grad("radial", [(0, "#ffd489", 0.55 * light_k), (1, "#ffb457", 0)],
                cx=0.5, cy=0.5, r=0.5)
    sc.screen(f'<circle cx="{p[0]:.0f}" cy="{p[1]:.0f}" r="{2.6*s:.0f}" fill="url(#{g})"/>', p[2] - 2)
    sc.add(p[2] - 3, f'<circle cx="{p[0]:.0f}" cy="{p[1]:.0f}" r="{0.11*s:.1f}" fill="#ffe6a8" '
                     f'stroke="{PLUM}" stroke-width="1.5"/>', 0)
    sc.line3((x, 0, z), (x, y, z), PLUM, max(1.4, 0.03 * s))


# ------------------------------------------------------------------------ shots
def s_hook(sc, t, t0, t1):
    _sky(sc, light_state("dawn"), t, ring_glow=0.55, elev=18, clouds=0.5)
    Wd.dunes(sc, sc.light, t=t)
    Wd.ground(sc, sc.light, radius=140, cells=22)
    Wd.town(sc, sc.light, t=t)
    Wd.palms(sc, sc.light, t=t)
    Wd.sundial(sc, sc.light, t=t)
    # a lone early walker crossing behind the dial
    pos, ph, f = walker(t, [(0.0, (-7.5, 3.0)), (6.2, (6.5, -1.0))], speed=0.55)
    hero(sc, t, pos, facing=f, clip="walk", phase=ph, palette=dict(tunic="#7d6f58", wrap="#e2d6bd"))


def s_aerial(sc, t, t0, t1):
    _sky(sc, light_state("dawn"), t, ring_glow=0.6, elev=16, clouds=0.6)
    Wd.dunes(sc, sc.light, t=t)
    Wd.ground(sc, sc.light, radius=170, cells=26)
    Wd.ring_roads(sc, sc.light)
    Wd.town(sc, sc.light, t=t, detail=0.0)
    Wd.pools(sc, sc.light, t=t)
    Wd.palms(sc, sc.light, t=t)
    Wd.sundial(sc, sc.light, t=t, scale=1.25)
    for k in range(9):
        a = 2 * math.pi * k / 9 + t * 0.09
        hero(sc, t, (math.cos(a) * 20.0, 0, math.sin(a) * 20.0), facing=1, clip="walk",
             phase=t * 0.9 + k * 0.3)


def s_town(sc, t, t0, t1):
    _sky(sc, sc.light, t, ring_glow=0.7, elev=20, clouds=0.5)
    _town(sc, sc.light, t)
    Wd.sundial(sc, sc.light, t=t)
    # townspeople passing, half of them glancing up at the sky
    for k in range(6):
        a = 2 * math.pi * k / 6 + 0.4
        r = 6.2 + 1.4 * ((k * 0.37) % 1.0)
        ang = a + t * 0.16
        p = (math.cos(ang) * r, 0, math.sin(ang) * r)
        look = 0.6 if k % 2 == 0 else -0.3
        hero(sc, t, p, facing=1 if math.sin(ang) > 0 else -1, clip="walk",
             phase=t * 1.05 + k * 0.4, palette=dict(tunic=("#a8703f", "#7d6f58", "#9a5f5a")[k % 3],
                                                    wrap="#e8dcc4"))
    hero(sc, t, (2.2, 0, 5.6), facing=-1, clip="walk", phase=t * 1.1 + 0.5, jars=True)


def s_skyring(sc, t, t0, t1):
    dim = smooth((t - t0) / (t1 - t0))
    _sky(sc, sc.light, t, ring_glow=1.0 - 0.55 * dim, elev=17, arc=74, tilt=20, clouds=0.3)
    Wd.dunes(sc, sc.light, t=t)
    Wd.ground(sc, sc.light, radius=140, cells=18)
    Wd.town(sc, sc.light, t=t, detail=0.4)
    Wd.palms(sc, sc.light, t=t)
    Wd.sundial(sc, sc.light, t=t)
    # a few townspeople looking straight up
    for k in range(5):
        a = 2 * math.pi * k / 5 + 0.9
        p = (math.cos(a) * 6.4, 0, math.sin(a) * 6.4)
        hero(sc, t, p, facing=-1 if math.cos(a) > 0 else 1, clip="awe", phase=t * 0.6 + k,
             palette=dict(tunic=("#a8703f", "#7d6f58", "#9a5f5a")[k % 3], wrap="#e8dcc4"))


def s_carrier(sc, t, t0, t1):
    _sky(sc, sc.light, t, ring_glow=0.75, elev=22, clouds=0.5)
    _town(sc, sc.light, t)
    Wd.sundial(sc, sc.light, t=t)
    pos, ph, f = walker(t, [(t0, (-3.4, 5.4)), (21.1, (-0.95, 2.35)), (21.9, (-0.80, 2.15))], speed=0.85)
    if t > 21.9:
        hero(sc, t, (-0.80, 0, 2.15), facing=1, clip="idle", jars=True,
             pose_override=dict(head=12, brow=1, pupil=(0.2, 0.8), spine=5))
    else:
        hero(sc, t, pos, facing=f, clip="walk", phase=ph, jars=True)
    # two friends waiting by the dial, behind him
    hero(sc, t, (-3.3, 0, 0.4), facing=1, clip="idle", palette=FRIEND_A)
    hero(sc, t, (-2.7, 0, 1.3), facing=1, clip="idle", palette=FRIEND_B)


def s_keyhole108(sc, t, t0, t1):
    _sky(sc, sc.light, t, ring_glow=0.65, elev=20, clouds=0.4)
    Wd.dunes(sc, sc.light, t=t)
    Wd.ground(sc, sc.light, radius=120, cells=16)
    Wd.town(sc, sc.light, t=t, detail=0.7)
    Wd.palms(sc, sc.light, t=t)
    n = int(clamp((t - t0) / (t1 - t0 - 0.4)) * 108)
    Wd.sundial(sc, sc.light, t=t, glow=smooth((t - t1 + 1.2) / 1.2) * 0.8)
    # recount the scratches properly around the padlock
    _scratches(sc, sc.light, n, glow=0.6)
    if t < t0 + 0.4:
        hero(sc, t, (-1.35, 0, -3.35), facing=1, clip="idle",
             pose_override=dict(spine=26, head=18, brow=2, pupil=(0.2, 0.7), bob=-0.07))


def _scratches(sc, light, n, glow=0.0):
    cx, cy, cz = Wd.keyhole_world()
    dep = sc.cam.dist((cx, cy, cz))
    st = sc.cam.scale_at(dep)
    for i in range(n):
        a = (i * 2.399963)
        rr = 0.20 * (1.05 + 0.72 * ((i * 0.618) % 1.0))
        ln = 0.045 + 0.03 * ((i * 0.37) % 1.0)
        p1 = (cx + math.cos(a) * rr, cy + math.sin(a) * rr, cz)
        p2 = (cx + math.cos(a) * (rr + ln), cy + math.sin(a) * (rr + ln), cz)
        col = "#ffe9bd" if i == n - 1 and n >= 109 else "#d9c9a4"
        sc.line3(p1, p2, col, max(1.0, 0.010 * st), opacity=0.75, bias=1.0)


def s_tablet(sc, t, t0, t1):
    _sky(sc, sc.light, t, ring_glow=0.7, elev=20, clouds=0.45)
    _town(sc, sc.light, t)
    Wd.sundial(sc, sc.light, t=t)
    tablet(sc, sc.light, t, (-5.9, 1.2), ang=-0.5,
           glow=smooth((t - (t0 + 2.2)) / 1.2))
    hero(sc, t, (-4.5, 0, 2.0), facing=-1, clip="idle",
         pose_override=dict(head=6, spine=8, brow=3, pupil=(-0.3, 0.2), mouth=0.15))


def s_dare(sc, t, t0, t1):
    _sky(sc, sc.light, t, ring_glow=0.7, elev=20, clouds=0.5)
    _town(sc, sc.light, t)
    Wd.sundial(sc, sc.light, t=t)
    # the two friends close in, laughing and pointing
    laugh = t > t0 + 1.2
    hero(sc, t, (-3.5, 0, 2.9), facing=1, clip="laugh" if laugh else "idle", palette=FRIEND_A)
    hero(sc, t, (-2.9, 0, 1.6), facing=1, clip="laugh" if laugh else "idle", palette=FRIEND_B)
    # our carrier, arms crossed, then squaring up
    square = smooth((t - (t0 + 2.6)) / 0.9)
    if square < 0.5:
        hero(sc, t, (-1.4, 0, 2.3), facing=-1, clip="crossed",
             pose_override=dict(brow=-5, mouth=0.25))
    else:
        hero(sc, t, (-1.4, 0, 2.3), facing=-1, clip="stance",
             pose_override=dict(brow=-4, mouth=0.1, spine=2))


def s_sneak(sc, t, t0, t1):
    _sky(sc, sc.light, t, ring_glow=0.34, elev=24, clouds=0.18, stars=0.9)
    Wd.dunes(sc, sc.light, t=t)
    Wd.ground(sc, sc.light, radius=120, cells=18)
    Wd.town(sc, sc.light, t=t, detail=0.6)
    Wd.palms(sc, sc.light, t=t)
    Wd.sundial(sc, sc.light, t=t)
    for k, ang in enumerate((0.5, 0.9, 2.4, 4.1)):
        lamp(sc, t, (math.cos(ang) * 9.4, 1.7, math.sin(ang) * 9.4), 1.0)
    # the guard pair walking their round, away from the dial
    if t < t0 + 2.6:
        for k in range(2):
            p, ph, f = walker(t, [(t0, (-1.4 - k * 0.5, -2.4)), (t0 + 2.6, (7.4 + k * 0.6, -1.4))], speed=0.9)
            hero(sc, t, p, facing=f, clip="walk", phase=ph + k * 0.5, palette=GUARD)
    # and our carrier creeping to the dial
    p2, ph2, f2 = walker(t, [(t0 + 0.4, (6.4, 6.6)), (t0 + 2.6, (3.4, 3.8)), (t1, (2.05, 1.95))], speed=0.75)
    if t > t0 + 0.5:
        hero(sc, t, p2, facing=-1 if p2[0] > 1.2 else 1, clip="creep", phase=ph2)


def s_twist(sc, t, t0, t1):
    _sky(sc, sc.light, t, ring_glow=0.30, elev=26, clouds=0.12, stars=0.9)
    Wd.dunes(sc, sc.light, t=t)
    Wd.ground(sc, sc.light, radius=100, cells=16)
    Wd.town(sc, sc.light, t=t, detail=0.4)
    Wd.palms(sc, sc.light, t=t)
    turn = -150.0 * smooth((t - (t0 + 0.25)) / (t1 - t0 - 0.25))
    Wd.sundial(sc, sc.light, t=t, dial_turn=turn)
    for ang in (0.5, 2.4):
        lamp(sc, t, (math.cos(ang) * 9.4, 1.7, math.sin(ang) * 9.4), 0.7)
    hero(sc, t, (2.42, 0, 0.62), facing=-1, clip="strain", bias=1.2,
         pose_override=dict(spine=-3, head=-5, mouth=0.45, brow=-6,
                            sh_l=66, el_l=14, sh_r=58, el_r=20))


def s_nothing(sc, t, t0, t1):
    _sky(sc, sc.light, t, ring_glow=0.30, elev=26, clouds=0.12, stars=0.85)
    Wd.dunes(sc, sc.light, t=t)
    Wd.ground(sc, sc.light, radius=100, cells=16)
    Wd.town(sc, sc.light, t=t, detail=0.4)
    Wd.town(sc, sc.light, t=t, detail=0.4)
    Wd.sundial(sc, sc.light, t=t, dial_turn=-150.0)
    hero(sc, t, (2.42, 0, 0.62), facing=-1, clip="idle", bias=1.2,
         pose_override=dict(head=-4, brow=4, mouth=0.2, spine=-2, pupil=(0.4, -0.2),
                            sh_l=-6, sh_r=-4))
    # he glances around, checking that nobody saw
    if t > t0 + 1.6:
        u = (t - t0 - 1.6) / 1.2
        sc.add(0.0, "", 0)
    Wd.dust(sc, t, n=26)


def s_blaze(sc, t, t0, t1):
    k = clamp((t - t0) / 0.42)
    _sky(sc, sc.light, t, ring_glow=1.15 + 2.3 * ease_out(k), elev=24, arc=50, clouds=0.25,
         rays=1.4 * ease_out(k))
    Wd.dunes(sc, sc.light, t=t)
    Wd.ground(sc, sc.light, radius=140, cells=18)
    Wd.town(sc, sc.light, t=t, detail=0.3)
    Wd.palms(sc, sc.light, t=t)
    Wd.sundial(sc, sc.light, t=t, dial_turn=-150.0, glow=0.9 * ease_out(k))


def s_wake(sc, t, t0, t1):
    _sky(sc, sc.light, t, ring_glow=0.55, elev=20, clouds=0.35)
    Wd.dunes(sc, sc.light, t=t, r0=8.0, rings=11)
    Wd.ground(sc, sc.light, radius=160, cells=20)
    up = smooth((t - t0 - 0.9) / 1.9)
    if up < 0.02:
        hero(sc, t, (0, 0, 0), facing=1, clip="situp",
             pose_override=dict(blink=0.9, mouth=0.1))
    else:
        p = rig.blend(rig.clip_situp(t, 0.0), rig.clip_idle(t, 0.3), up)
        p["bob"] = lerp(-0.42, 0.0, up)
        p["head"] = lerp(14, 0, up)
        p["blink"] = clamp(1.0 - up * 2.0) * 0.9
        rig.draw_figure(sc, (0, 0, 0), 1.78, p, facing=1, palette=HERO_PAL)
    Wd.dust(sc, t, n=34)


def s_empty(sc, t, t0, t1):
    _sky(sc, sc.light, t, ring_glow=0.55, elev=18, clouds=0.4)
    Wd.dunes(sc, sc.light, t=t, r0=6.0, rings=12)
    Wd.ground(sc, sc.light, radius=190, cells=20)
    hero(sc, t, (0, 0, 0), facing=1, clip="idle",
         pose_override=dict(spine=-3, head=-4, brow=3, mouth=0.25, pupil=(0.2, 0.6)))
    Wd.dust(sc, t, n=40, spread=40)


def s_circle(sc, t, t0, t1):
    _sky(sc, sc.light, t, ring_glow=0.6, elev=20, clouds=0.4)
    Wd.dunes(sc, sc.light, t=t)
    Wd.ground(sc, sc.light, radius=150, cells=20)
    Wd.town(sc, sc.light, t=t, detail=0.5)
    Wd.palms(sc, sc.light, t=t)
    Wd.sundial(sc, sc.light, t=t, dial_turn=-150.0)
    crowd(sc, t, n=30, r0=8.8, r1=12.5, seed=2.0, arms=0.0)
    hero(sc, t, (-1.15, 0, 4.35), facing=1, clip="idle",
         pose_override=dict(spine=-2, head=6, brow=4, mouth=0.2, pupil=(0.1, 0.5)))
    Wd.dust(sc, t, n=24)


def s_scratches109(sc, t, t0, t1):
    _sky(sc, sc.light, t, ring_glow=0.6, elev=20, clouds=0.4)
    Wd.dunes(sc, sc.light, t=t)
    Wd.ground(sc, sc.light, radius=120, cells=16)
    Wd.town(sc, sc.light, t=t, detail=0.6)
    Wd.palms(sc, sc.light, t=t)
    n = 108 + int(clamp((t - t0) / 0.55) * 2)
    Wd.sundial(sc, sc.light, t=t, dial_turn=-150.0)
    _scratches(sc, sc.light, n, glow=1.0)


def s_dad(sc, t, t0, t1):
    _sky(sc, sc.light, t, ring_glow=0.65, elev=20, clouds=0.4)
    Wd.dunes(sc, sc.light, t=t)
    Wd.ground(sc, sc.light, radius=130, cells=18)
    Wd.town(sc, sc.light, t=t, detail=0.5)
    Wd.palms(sc, sc.light, t=t)
    Wd.sundial(sc, sc.light, t=t, dial_turn=-150.0)
    crowd(sc, t, n=26, r0=7.2, r1=11.0, seed=4.0)
    # dad steps out of the crowd
    p, ph, f = walker(t, [(t0, (-4.4, 7.4)), (t0 + 1.5, (-2.5, 6.1)), (t1, (-2.35, 6.0))], speed=0.7)
    if t < t0 + 1.5:
        hero(sc, t, p, facing=1, clip="walk", phase=ph, palette=DAD_PAL,
             pose_override=dict(spine=9, head=3))
    else:
        hero(sc, t, (-2.35, 0, 6.0), facing=1, clip="idle", palette=DAD_PAL,
             pose_override=dict(spine=7, head=4, brow=-3, mouth=0.15, sh_l=8, el_l=34,
                                sh_r=6, el_r=30))
    hero(sc, t, (-0.95, 0, 4.6), facing=-1, clip="idle",
         pose_override=dict(brow=4, mouth=0.1, head=2, pupil=(0.5, 0)))


def s_title(sc, t, t0, t1):
    _sky(sc, sc.light, t, ring_glow=1.0, elev=18, clouds=0.3)
    Wd.dunes(sc, sc.light, t=t)
    Wd.ground(sc, sc.light, radius=170, cells=22)
    Wd.town(sc, sc.light, t=t, detail=0.2)
    Wd.palms(sc, sc.light, t=t)
    Wd.sundial(sc, sc.light, t=t, glow=0.5, dial_turn=-150.0)
    crowd(sc, t, n=22, r0=7.0, r1=11.0, seed=6.0)
    hero(sc, t, (-2.35, 0, 6.0), facing=1, clip="idle", palette=DAD_PAL,
         pose_override=dict(spine=7, head=4, brow=-3, mouth=0.12))
    hero(sc, t, (-0.95, 0, 4.6), facing=-1, clip="idle",
         pose_override=dict(brow=2, mouth=0.05))


# ------------------------------------------------------------------------ table
def build_shots():
    S = []
    S.append(Shot("hook", 0.00, 6.10, [
        (0.00, (1.85, 1.00, -6.90), (0.00, 0.70, -3.70), 38, 2.0),
        (2.60, (2.90, 1.80, -7.60), (0.00, 1.05, -3.10), 40, 1.0),
        (4.30, (5.20, 3.60, -9.60), (0.00, 1.55, -1.20), 44, 0.0),
        (6.10, (13.0, 9.60, 23.0), (0.00, 2.40, 0.80), 46, -1.0),
    ], "dawn", s_hook))

    S.append(Shot("aerial", 6.10, 10.03, [
        (6.10, (10.0, 96.0, 118.0), (0.0, 0.0, 6.0), 40, -2.0),
        (10.03, (58.0, 78.0, 96.0), (0.0, 0.0, 2.0), 38, 2.0),
    ], "dawn", s_aerial))

    S.append(Shot("town", 10.03, 14.55, [
        (10.03, (5.20, 1.95, 10.6), (0.0, 1.55, 0.0), 42, 1.5),
        (14.55, (2.60, 1.80, 7.60), (0.0, 1.70, 0.0), 44, -1.0),
    ], "day", s_town))

    S.append(Shot("skyring", 14.55, 19.84, [
        (14.55, (3.30, 1.70, 8.40), (-0.6, 2.20, 0.0), 44, 0.0),
        (17.20, (3.00, 1.80, 8.00), (-0.7, 6.00, -6.0), 44, -1.0),
        (19.84, (2.80, 1.90, 7.60), (-0.8, 10.5, -12.0), 44, 1.5),
    ], "day", s_skyring))

    S.append(Shot("carrier", 19.84, 23.37, [
        (19.84,) + cam_for((-2.4, 4.4), dist=5.6, az=0.75, h=1.75, ty=1.05, fov=40, roll=-1.0),
        (21.90,) + cam_for((-1.1, 2.6), dist=4.8, az=0.55, h=1.65, ty=1.10, fov=38, roll=0.5),
        (23.37,) + cam_for((-0.85, 2.20), dist=4.3, az=0.45, h=1.60, ty=1.15, fov=36, roll=1.0),
    ], "day", s_carrier))

    S.append(Shot("keyhole108", 23.37, 26.64, [
        (23.37, (0.62, 0.92, -6.15), (0.0, 0.62, -3.55), 34, 0.0),
        (26.64, (0.34, 0.86, -5.35), (0.0, 0.60, -3.62), 31, 1.0),
    ], "day", s_keyhole108))

    S.append(Shot("tablet", 26.64, 30.26, [
        (26.64,) + cam_for((-5.90, 1.30), dist=8.4, az=0.80, h=1.80, ty=1.15, fov=42, roll=-1.0),
        (28.40,) + cam_for((-5.90, 1.30), dist=6.4, az=0.66, h=1.72, ty=1.35, fov=34, roll=0.0),
        (30.26,) + cam_for((-5.90, 1.30), dist=4.6, az=0.56, h=1.68, ty=1.72, fov=30, roll=1.0),
    ], "day", s_tablet))

    S.append(Shot("dare", 30.26, 34.72, [
        (30.26,) + cam_for((-2.55, 2.25), dist=6.6, az=0.40, h=1.90, ty=1.00, fov=42, roll=-1.5),
        (32.60,) + cam_for((-2.55, 2.25), dist=5.9, az=0.32, h=1.85, ty=1.05, fov=40, roll=0.5),
        (34.72,) + cam_for((-2.45, 2.30), dist=5.2, az=0.24, h=1.80, ty=1.10, fov=38, roll=1.5),
    ], "day", s_dare))

    S.append(Shot("sneak", 34.72, 38.73, [
        (34.72,) + cam_for((6.20, 6.40), dist=6.0, az=0.90, h=1.65, ty=1.00, fov=42, roll=-2.0),
        (36.70,) + cam_for((4.20, 4.30), dist=5.6, az=0.85, h=1.50, ty=1.05, fov=38, roll=0.0),
        (38.73,) + cam_for((2.30, 2.20), dist=5.2, az=0.80, h=1.40, ty=1.05, fov=36, roll=1.0),
    ], "night", s_sneak))

    S.append(Shot("twist", 38.73, 40.52, [
        (38.73,) + cam_for((2.42, 0.62), dist=4.9, az=1.42, h=1.85, ty=1.22, fov=38, roll=-1.0),
        (40.52,) + cam_for((2.42, 0.62), dist=4.2, az=1.36, h=1.92, ty=1.26, fov=34, roll=1.5),
    ], "night", s_twist))

    S.append(Shot("nothing", 40.52, 43.45, [
        (40.52,) + cam_for((2.42, 0.62), dist=4.6, az=1.40, h=1.80, ty=1.25, fov=36, roll=1.0),
        (43.45,) + cam_for((2.42, 0.62), dist=5.6, az=1.34, h=1.70, ty=1.18, fov=40, roll=-1.5),
    ], "night", s_nothing))

    S.append(Shot("blaze", 43.45, 46.03, [
        (43.45, (1.60, 1.50, 4.80), (0.20, 6.0, -4.0), 44, -2.0),
        (46.03, (1.30, 1.55, 4.40), (0.10, 12.0, -7.0), 42, 2.0),
    ], "blaze", s_blaze))

    S.append(Shot("wake", 46.03, 48.84, [
        (46.03,) + cam_for((0.0, 0.0), dist=3.6, az=0.55, h=0.85, ty=0.75, fov=40, roll=1.0),
        (48.84,) + cam_for((0.0, 0.0), dist=4.2, az=0.75, h=1.05, ty=0.95, fov=42, roll=-1.0),
    ], "day", s_wake))

    S.append(Shot("empty", 48.84, 51.87, [
        (48.84,) + cam_for((0.0, 0.0), dist=5.2, az=0.75, h=1.45, ty=0.90, fov=44, roll=0.0),
        (51.87,) + cam_for((0.0, 0.0), dist=10.5, az=1.0, h=4.6, ty=0.70, fov=42, roll=1.5),
    ], "day", s_empty))

    S.append(Shot("circle", 51.87, 58.83, [
        (51.87,) + cam_for((-1.15, 4.35), dist=4.2, az=0.45, h=1.55, ty=1.15, fov=34, roll=-0.5),
        (54.40,) + cam_for((-0.9, 3.9), dist=9.6, az=0.55, h=4.4, ty=0.95, fov=44, roll=0.5),
        (58.83,) + cam_for((0.0, 1.2), dist=21.0, az=0.75, h=12.0, ty=0.60, fov=46, roll=1.5),
    ], "day", s_circle))

    S.append(Shot("scratches109", 58.83, 60.58, [
        (58.83, (0.48, 0.88, -5.95), (0.0, 0.60, -3.55), 32, 0.0),
        (60.58, (0.30, 0.84, -5.45), (0.0, 0.60, -3.62), 29, -1.0),
    ], "day", s_scratches109))

    S.append(Shot("dad", 60.58, 62.22, [
        (60.58,) + cam_for((-1.70, 5.35), dist=5.6, az=0.10, h=1.70, ty=1.10, fov=38, roll=-1.0),
        (62.22,) + cam_for((-1.65, 5.25), dist=4.5, az=0.05, h=1.75, ty=1.25, fov=33, roll=1.0),
    ], "day", s_dad))

    S.append(Shot("title", 62.22, 66.57, [
        (62.22,) + cam_for((-1.70, 5.30), dist=5.2, az=0.06, h=1.80, ty=1.25, fov=34, roll=0.5),
        (66.57,) + cam_for((-0.80, 3.60), dist=15.0, az=0.55, h=7.0, ty=1.10, fov=42, roll=-1.5),
    ], "dusk", s_title))
    return S


SHOTS = build_shots()
FLASHES = [(43.45, 0.55), (46.03, 0.35), (58.83, 0.22)]
SUBS = Subs()
TITLE_AT = 64.95
