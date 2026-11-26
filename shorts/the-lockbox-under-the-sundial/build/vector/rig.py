#!/usr/bin/env python3
"""Articulated 2D character rig, drawn as SVG billboards inside the 3D scene.

A figure is a skeleton (hip -> knee -> ankle, shoulder -> elbow -> wrist, spine,
neck, head) posed in local metres, then projected: the rig never uses a picture,
every limb is a capsule rebuilt from joint angles on every frame.

Clips are functions of (u, phase) returning joint angles in degrees, so walking,
creeping, laughing, pointing and breathing are all continuous functions of time.
"""
import math

from engine import (INK, PLUM, blob, capsule, chain, clamp, ink_line, ink_path, mix,
                    scale_col)

SKIN = "#c4885b"
SKIN_D = "#9a6242"
TUNIC = "#b8543a"
TUNIC_D = "#8a3a28"
SASH = "#2f7d78"
WRAP = "#efe4cd"
WRAP_D = "#cfc0a4"
TROUSER = "#c2a883"
SANDAL = "#6d4a30"
HAIR = "#1d1418"

H_HIP, H_KNEE, H_SHOULDER, H_HEAD = 0.80, 0.44, 1.28, 1.50
L_THIGH, L_SHIN, L_UPPER, L_FORE = 0.36, 0.36, 0.26, 0.24


def P(**kw):
    """A pose with sane defaults (degrees)."""
    base = dict(hip_l=0.0, hip_r=0.0, knee_l=0.0, knee_r=0.0, sh_l=0.0, sh_r=0.0,
                el_l=6.0, el_r=6.0, spine=0.0, head=0.0, head_x=0.0, bob=0.0,
                blink=0.0, brow=0.0, mouth=0.0, pupil=(0.0, 0.0), foot_l=0.0,
                foot_r=0.0, breathe=0.0, brow_raise=0.0, eye_open=1.0)
    base.update(kw)
    return base


def blend(a, b, w):
    w = clamp(w)
    out = {}
    for k, va in a.items():
        vb = b.get(k, va)
        if isinstance(va, tuple):
            out[k] = (va[0] + (vb[0] - va[0]) * w, va[1] + (vb[1] - va[1]) * w)
        else:
            out[k] = va + (vb - va) * w
    return out


# ------------------------------------------------------------------- the clips
def clip_walk(u, phase, speed=1.0, crouch=0.0, lean=3.0):
    p = phase * 2 * math.pi
    sw = 26.0 * speed
    knee = 30.0 * speed
    l = P(hip_l=sw * math.sin(p), hip_r=sw * math.sin(p + math.pi),
          knee_l=max(0.0, -30 * math.sin(p - 0.6)) * speed + 8,
          knee_r=max(0.0, -30 * math.sin(p + math.pi - 0.6)) * speed + 8,
          sh_l=-16 * math.sin(p) * speed, sh_r=-16 * math.sin(p + math.pi) * speed,
          el_l=14 + 8 * math.sin(p), el_r=14 + 8 * math.sin(p + math.pi),
          spine=lean + crouch * 12, head=-crouch * 8,
          bob=-abs(math.sin(p)) * 0.045 * speed - crouch * 0.16,
          blink=1.0 if (u * 1.7 + 0.45) % 3.1 < 0.085 else 0.0)
    if crouch:
        l["hip_l"] += 8 * crouch
        l["hip_r"] -= 4 * crouch
        l["knee_l"] += 26 * crouch
        l["knee_r"] += 22 * crouch
    return l


def clip_idle(u, phase, breathe=1.0, look=0.0):
    p = phase * 2 * math.pi
    return P(bob=0.008 * math.sin(p * 1.6),
             spine=1.6 + 0.6 * math.sin(p * 1.6), head=look * 6 + 1.5 * math.sin(p * 0.7),
             head_x=look * 0.02,
             sh_l=4 + 1.5 * math.sin(p * 1.6), sh_r=-3 + 1.5 * math.sin(p * 1.6 + 1),
             el_l=10, el_r=9,
             blink=1.0 if (u * 1.31 + 0.9) % 2.7 < 0.095 else 0.0,
             brow=-look * 3, pupil=(look * 0.5, -look * 0.3))


def clip_creep(u, phase):
    base = clip_walk(u, phase, speed=0.55, crouch=1.0, lean=16)
    base["sh_l"] = 26
    base["sh_r"] = 20
    base["el_l"] = 55
    base["el_r"] = 62
    base["head"] = -4
    base["pupil"] = (0.85, 0.1)
    base["brow"] = -3
    return base


def clip_point(u, phase):
    p = phase * 2 * math.pi
    return P(hip_l=4, hip_r=-6, knee_l=6, knee_r=10, sh_l=74, el_l=4, sh_r=-12, el_r=20,
             spine=6 + 1.2 * math.sin(p * 2), head=4, brow=-2, mouth=0.25,
             bob=0.006 * math.sin(p * 2), pupil=(0.6, 0),
             blink=1.0 if (u * 1.9 + 1.2) % 2.3 < 0.08 else 0.0)


def clip_laugh(u, phase):
    p = phase * 2 * math.pi
    return P(head=-16 + 5 * math.sin(p * 3), spine=-6 + 2 * math.sin(p * 3),
             sh_l=-26, el_l=48, sh_r=-22, el_r=44, mouth=0.85,
             bob=0.012 * math.sin(p * 3), brow=-4, blink=0.35,
             hip_l=-4, hip_r=4, knee_l=8, knee_r=8)


def clip_crossed(u, phase):
    p = phase * 2 * math.pi
    return P(sh_l=16, el_l=96, sh_r=12, el_r=100, spine=2, head=2,
             brow=-5, mouth=0.35, bob=0.007 * math.sin(p * 1.4),
             blink=1.0 if (u * 1.13 + 1.7) % 2.9 < 0.095 else 0.0)


def clip_reach(u, phase, reach=1.0):
    return P(sh_l=88 * reach, el_l=10, sh_r=72 * reach, el_r=18, spine=8 * reach,
             head=8, brow=2, mouth=0.15, hip_l=6, hip_r=-8, knee_l=10, knee_r=14)


def clip_strain(u, phase):
    p = phase * 2 * math.pi
    return P(sh_l=80, el_l=26, sh_r=64, el_r=30, spine=-6, head=-6, brow=-6,
             mouth=0.5, hip_l=12, hip_r=-10, knee_l=18, knee_r=16,
             bob=-0.03 + 0.006 * math.sin(p * 8))


def clip_situp(u, phase):
    """Sitting on the sand, one hand braced behind him, blinking awake."""
    p = phase * 2 * math.pi
    return P(spine=-8 + 3 * math.sin(p), head=10, sh_l=-62, el_l=26, sh_r=-58, el_r=22,
             hip_l=84, hip_r=90, knee_l=78, knee_r=72, bob=-0.66, brow=3, mouth=0.12,
             blink=0.5, pupil=(-0.2, 0.3))


def clip_awe(u, phase):
    p = phase * 2 * math.pi
    return P(head=-12, spine=-4, sh_l=-8, el_l=16, sh_r=-6, el_r=14, mouth=0.4,
             brow_raise=6, bob=0.006 * math.sin(p), blink=0.0,
             pupil=(0.0, -0.7))


def clip_stance(u, phase):
    """Feet planted, shoulders squared: the moment before he decides."""
    p = phase * 2 * math.pi
    return P(hip_l=10, hip_r=-10, knee_l=8, knee_r=8, sh_l=6, el_l=26, sh_r=-4, el_r=22,
             spine=1.5 + 0.4 * math.sin(p), head=-1, brow=-4, mouth=0.12,
             bob=0.006 * math.sin(p * 1.4),
             blink=1.0 if (u * 1.4 + 0.3) % 2.6 < 0.09 else 0.0)


CLIPS = dict(stance=clip_stance, walk=clip_walk, idle=clip_idle, creep=clip_creep, point=clip_point,
             laugh=clip_laugh, crossed=clip_crossed, reach=clip_reach,
             strain=clip_strain, situp=clip_situp, awe=clip_awe)


# ------------------------------------------------------------------- geometry
def _rot(x, y, deg):
    r = math.radians(deg)
    return (x * math.cos(r) - y * math.sin(r), x * math.sin(r) + y * math.cos(r))


def skeleton(pose):
    """Local-space joints, metres, origin between the feet."""
    hip = (0.0, H_HIP + pose["bob"])
    sp = pose["spine"]
    # torso leans about the hip
    def t(x, y):
        return (hip[0] + _rot(x, y - H_HIP, sp)[0], hip[1] + _rot(x, y - H_HIP, sp)[1])

    neck = t(0.0, H_SHOULDER + 0.06)
    sh_l = t(-0.055, H_SHOULDER)
    sh_r = t(0.055, H_SHOULDER)
    head_c = t(0.0, H_HEAD + 0.02)
    head_c = (head_c[0] + pose["head_x"], head_c[1])

    def limb(root, ang, l1, ang2, l2):
        a = math.radians(ang)
        mid = (root[0] + math.sin(a) * l1, root[1] - math.cos(a) * l1)
        b = math.radians(ang2)
        end = (mid[0] + math.sin(b) * l2, mid[1] - math.cos(b) * l2)
        return mid, end

    knee_l, ank_l = limb(hip, pose["hip_l"], L_THIGH, pose["hip_l"] - pose["knee_l"], L_SHIN)
    knee_r, ank_r = limb(hip, pose["hip_r"], L_THIGH, pose["hip_r"] - pose["knee_r"], L_SHIN)
    knee_l = (knee_l[0] - 0.085, knee_l[1]); ank_l = (ank_l[0] - 0.085, ank_l[1])
    knee_r = (knee_r[0] + 0.085, knee_r[1]); ank_r = (ank_r[0] + 0.085, ank_r[1])
    elb_l, wr_l = limb(sh_l, pose["sh_l"], L_UPPER, pose["sh_l"] + pose["el_l"], L_FORE)
    elb_r, wr_r = limb(sh_r, pose["sh_r"], L_UPPER, pose["sh_r"] + pose["el_r"], L_FORE)
    return dict(hip=hip, neck=neck, sh_l=sh_l, sh_r=sh_r, head=head_c,
                knee_l=knee_l, ank_l=ank_l, knee_r=knee_r, ank_r=ank_r,
                elb_l=elb_l, wr_l=wr_l, elb_r=elb_r, wr_r=wr_r)


# --------------------------------------------------------------------- drawing
def draw_figure(sc, pos, scale_h, pose, facing=1, palette=None, bias=0.0, shadow=True,
                jars=False, ink_w=1.0):
    """Draw one character standing at world `pos`, `scale_h` metres tall."""
    pal = dict(skin=SKIN, skin_d=SKIN_D, tunic=TUNIC, tunic_d=TUNIC_D, sash=SASH,
               wrap=WRAP, wrap_d=WRAP_D, trouser=TROUSER, sandal=SANDAL)
    if palette:
        pal.update(palette)
    if sc.light.gain != 1.0 or sc.light.tint_amt > 0:
        pal = {k: mix(scale_col(v, sc.light.gain), sc.light.tint, sc.light.tint_amt)
               for k, v in pal.items()}
    g = sc.cam.project(pos)
    if not g:
        return
    gx, gy, depth = g
    s = sc.cam.scale_at(depth) * scale_h / 1.76      # px per metre
    if s < 1.2:
        return
    sk = skeleton(pose)
    light = sc.light
    shade_mix = 0.0 if light.sun[0] * facing > -0.2 else 0.55

    def S(p):
        return (gx + p[0] * s * facing, gy - p[1] * s)

    # contact shadow on the ground
    if shadow:
        sc.shadow(gx + 0.06 * s * (1 if light.sun[0] > 0 else -1), gy + 0.01 * s,
                  0.40 * s, 0.11 * s, depth, 0.30)

    # ink never blows up at close range: cap the outline in device pixels
    sw = min(7.5, max(2.0, 0.045 * s)) * ink_w
    lw = 0.062 * s            # base limb half-thickness

    parts = []
    hip = S(sk["hip"]); neck = S(sk["neck"]); head = S(sk["head"])
    shl = S(sk["sh_l"]); shr = S(sk["sh_r"])
    kl = S(sk["knee_l"]); al = S(sk["ank_l"])
    kr = S(sk["knee_r"]); ar = S(sk["ank_r"])
    el = S(sk["elb_l"]); wl = S(sk["wr_l"])
    er = S(sk["elb_r"]); wr = S(sk["wr_r"])

    far_skin = mix(pal["skin_d"], "#000000", 0.08)
    far_tunic = mix(pal["tunic"], "#000000", 0.22)

    # --- far arm & far leg (behind the body)
    far_t = mix(pal["trouser"], "#241a2a", 0.30)
    parts.append(chain([hip, kr, ar], [lw * 1.02, lw * 0.85, lw * 0.62], far_t, PLUM, sw * 0.85))
    parts.append(_foot(ar, s, lw, mix(pal["sandal"], "#000000", 0.2), sw, facing))
    parts.append(chain([shr, er, wr], [lw * 0.58, lw * 0.50, lw * 0.42], far_tunic, PLUM, sw * 0.8))
    parts.append(blob(wr[0], wr[1], lw * 0.60, far_skin, PLUM, sw * 0.8))

    # --- torso
    half_sh = 0.205 * s
    half_waist = 0.135 * s
    hem_y = hip[1] + 0.135 * s
    torso = [(shl[0] - 0.02 * s, shl[1] + 0.01 * s),
             (shr[0] + 0.02 * s, shr[1] + 0.01 * s),
             (hip[0] + half_waist, hem_y - 0.06 * s),
             (hip[0] + half_waist + 0.02 * s, hem_y),
             (hip[0] - half_waist - 0.02 * s, hem_y),
             (hip[0] - half_waist, hem_y - 0.06 * s)]
    parts.append(ink_path(torso, pal["tunic"], PLUM, sw))
    # collar
    parts.append(f'<path d="M{shl[0]+0.03*s:.1f},{shl[1]+0.02*s:.1f} L{hip[0]:.1f},{shl[1]+0.115*s:.1f} '
                 f'L{shr[0]-0.03*s:.1f},{shr[1]+0.02*s:.1f}" fill="{mix(pal["skin_d"], "#000000", 0.18)}" '
                 f'stroke="{PLUM}" stroke-width="{sw*0.7:.2f}" stroke-linejoin="round"/>')
    # sash across the waist
    sash = [(hip[0] - half_waist - 0.012 * s, hip[1] - 0.055 * s),
            (hip[0] + half_waist + 0.012 * s, hip[1] - 0.075 * s),
            (hip[0] + half_waist + 0.012 * s, hip[1] + 0.02 * s),
            (hip[0] - half_waist - 0.012 * s, hip[1] + 0.04 * s)]
    parts.append(ink_path(sash, pal["sash"], PLUM, sw * 0.7))
    # neck
    parts.append(capsule((neck[0], neck[1] - 0.02 * s), (head[0], head[1] + 0.06 * s),
                         lw * 0.58, lw * 0.52, pal["skin_d"], PLUM, sw * 0.7))

    # --- head
    parts.append(_head(head, s, pose, pal, sw, facing, jars))

    # --- near leg & near arm
    parts.append(chain([hip, kl, al], [lw * 1.10, lw * 0.90, lw * 0.64], pal["trouser"], PLUM, sw * 0.9))
    parts.append(_foot(al, s, lw, pal["sandal"], sw, facing))
    parts.append(chain([shl, el, wl], [lw * 0.62, lw * 0.52, lw * 0.44], pal["tunic"], PLUM, sw * 0.85))
    parts.append(chain([el, wl], [lw * 0.50, lw * 0.44], pal["skin"], PLUM, sw * 0.85))
    parts.append(blob(wl[0], wl[1], lw * 0.64, pal["skin"], PLUM, sw * 0.85))

    if jars:
        parts.append(_jars(S(hip), s, sw, facing, pal))

    sc.add(depth, "".join(parts), bias)


def _foot(ank, s, lw, col, sw, facing):
    out = [ink_path([(ank[0] - 0.050 * s, ank[1] + 0.020 * s),
                     (ank[0] + 0.135 * s * facing, ank[1] + 0.020 * s),
                     (ank[0] + 0.140 * s * facing, ank[1] - 0.030 * s),
                     (ank[0] - 0.050 * s, ank[1] - 0.030 * s)], col, PLUM, sw * 0.7)]
    # toe strap
    out.append(f'<path d="M{ank[0]+0.030*s*facing:.1f},{ank[1]+0.018*s:.1f} '
               f'l{0.050*s*facing:.1f},{-0.036*s:.1f}" stroke="{PLUM}" '
               f'stroke-width="{sw*0.6:.2f}" stroke-linecap="round"/>')
    return "".join(out)


def _jars(hip, s, sw, facing, pal):
    """Shoulder yoke with two clay jars — the water carrier's trade."""
    y = hip[1] - 1.30 * s
    out = []
    x0 = hip[0] - 1.05 * s * facing
    x1 = hip[0] + 1.05 * s * facing
    out.append(f'<path d="M{x0:.1f},{y:.1f} L{x1:.1f},{y:.1f}" stroke="{PLUM}" '
               f'stroke-width="{max(2,0.07*s):.1f}" stroke-linecap="round"/>')
    for x in (x0, x1):
        jw, jh = 0.30 * s, 0.40 * s
        out.append(f'<path d="M{x:.1f},{y:.1f} l0,{0.16*s:.1f}" stroke="{PLUM}" stroke-width="{max(1.5,0.035*s):.1f}"/>')
        out.append(ink_path([(x - jw * 0.5, y + 0.16 * s), (x + jw * 0.5, y + 0.16 * s),
                             (x + jw * 0.42, y + jh), (x - jw * 0.42, y + jh)],
                            "#b8703f", PLUM, sw * 0.8))
    return "".join(out)


def _head(c, s, pose, pal, sw, facing, jars):
    hx, hy = c
    hw = 0.125 * s
    hh = 0.150 * s
    parts = []
    tilt = pose["head"] * 0.30
    # bean head, chin narrowed
    d = (f"M{hx-hw:.2f},{hy+0.015*s:.2f} "
         f"C{hx-hw*1.02:.2f},{hy-hh*0.85:.2f} {hx-hw*0.70:.2f},{hy-hh*1.15:.2f} {hx:.2f},{hy-hh*1.15:.2f} "
         f"C{hx+hw*0.70:.2f},{hy-hh*1.15:.2f} {hx+hw*1.02:.2f},{hy-hh*0.85:.2f} {hx+hw:.2f},{hy+0.015*s:.2f} "
         f"C{hx+hw*0.95:.2f},{hy+hh*0.80:.2f} {hx+hw*0.45:.2f},{hy+hh*1.02:.2f} {hx:.2f},{hy+hh*1.02:.2f} "
         f"C{hx-hw*0.45:.2f},{hy+hh*1.02:.2f} {hx-hw*0.95:.2f},{hy+hh*0.80:.2f} {hx-hw:.2f},{hy+0.015*s:.2f} Z")
    parts.append(f'<path d="{d}" fill="{pal["skin"]}" stroke="{PLUM}" stroke-width="{sw:.2f}" '
                 f'stroke-linejoin="round" transform="rotate({tilt:.2f} {hx:.2f} {hy:.2f})"/>')
    # ear
    parts.append(blob(hx - hw * 1.00 * facing, hy + 0.012 * s, 0.024 * s, pal["skin"], PLUM, sw * 0.5,
                      sx=0.6, sy=1.05))
    # head-wrap: a cap over the crown plus one band across the forehead
    cap_y = hy - hh * 0.52
    parts.append(f'<path d="M{hx-hw*1.06:.2f},{cap_y:.2f} C{hx-hw*0.95:.2f},{hy-hh*1.35:.2f} '
                 f'{hx+hw*0.95:.2f},{hy-hh*1.35:.2f} {hx+hw*1.06:.2f},{cap_y:.2f} '
                 f'C{hx+hw*0.5:.2f},{cap_y-0.03*s:.2f} {hx-hw*0.5:.2f},{cap_y-0.03*s:.2f} '
                 f'{hx-hw*1.06:.2f},{cap_y:.2f} Z" fill="{pal["wrap"]}" stroke="{PLUM}" '
                 f'stroke-width="{sw*0.9:.2f}" stroke-linejoin="round"/>')
    parts.append(f'<path d="M{hx-hw*1.04:.2f},{cap_y+0.045*s:.2f} C{hx-hw*0.5:.2f},{cap_y+0.010*s:.2f} '
                 f'{hx+hw*0.5:.2f},{cap_y+0.010*s:.2f} {hx+hw*1.04:.2f},{cap_y+0.045*s:.2f}" '
                 f'fill="none" stroke="{PLUM}" stroke-width="{sw*0.7:.2f}" stroke-linecap="round"/>')
    # knot + cloth tail at the back of the head
    parts.append(blob(hx + hw * 0.92 * facing, cap_y + 0.015 * s, 0.036 * s, pal["wrap"], PLUM, sw * 0.55))
    parts.append(ink_path([(hx + hw * 0.86 * facing, cap_y + 0.030 * s),
                           (hx + hw * 1.30 * facing, cap_y + 0.090 * s),
                           (hx + hw * 1.16 * facing, cap_y + 0.010 * s)],
                          pal["wrap_d"], PLUM, sw * 0.5))

    # --- face: eyes sit below the wrap band
    ey = hy + 0.012 * s
    ex = 0.052 * s
    open_ = 1.0 - clamp(pose["blink"]) * 0.92
    for sign in (-1, 1):
        cx = hx + sign * ex * 0.92
        px, py = pose["pupil"]
        eh = 0.028 * s * open_ * clamp(pose.get("eye_open", 1.0), 0.15, 1.3)
        parts.append(f'<ellipse cx="{cx:.2f}" cy="{ey:.2f}" rx="{0.030*s:.2f}" ry="{eh:.2f}" '
                     f'fill="#f8f1e4" stroke="{PLUM}" stroke-width="{sw*0.42:.2f}"/>')
        if open_ > 0.25:
            r = min(0.016 * s, eh * 0.80)
            parts.append(f'<circle cx="{cx+px*0.011*s:.2f}" cy="{ey+py*0.009*s:.2f}" r="{r:.2f}" fill="#b8742a"/>')
            parts.append(f'<circle cx="{cx+px*0.011*s:.2f}" cy="{ey+py*0.009*s:.2f}" '
                         f'r="{max(1.0, r*0.45):.2f}" fill="{INK}"/>')
        # brow
        by = ey - 0.048 * s - pose["brow"] * 0.0022 * s - pose.get("brow_raise", 0.0) * 0.004 * s
        parts.append(f'<path d="M{cx-0.032*s:.2f},{by+0.005*s:.2f} Q{cx:.2f},{by-0.011*s:.2f} '
                     f'{cx+0.032*s:.2f},{by+0.003*s:.2f}" fill="none" stroke="{PLUM}" '
                     f'stroke-width="{sw*0.7:.2f}" stroke-linecap="round"/>')
    # nose: a short angular line
    parts.append(f'<path d="M{hx+0.030*s*facing:.2f},{ey+0.010*s:.2f} '
                 f'l{-0.004*s*facing:.2f},{0.040*s:.2f} l{0.018*s*facing:.2f},{-0.006*s:.2f}" '
                 f'fill="none" stroke="{PLUM}" stroke-width="{sw*0.45:.2f}" '
                 f'stroke-linecap="round" stroke-linejoin="round" opacity="0.85"/>')
    # mouth
    m = clamp(pose["mouth"])
    my = ey + 0.072 * s
    if m < 0.06:
        parts.append(f'<path d="M{hx-0.024*s:.2f},{my:.2f} Q{hx:.2f},{my+0.009*s:.2f} '
                     f'{hx+0.024*s:.2f},{my-0.002*s:.2f}" fill="none" stroke="{PLUM}" '
                     f'stroke-width="{sw*0.5:.2f}" stroke-linecap="round"/>')
    else:
        parts.append(f'<path d="M{hx-0.028*s:.2f},{my-0.004*s:.2f} Q{hx:.2f},{my+0.028*s*m:.2f} '
                     f'{hx+0.028*s:.2f},{my-0.004*s:.2f} Q{hx:.2f},{my-0.009*s:.2f} '
                     f'{hx-0.028*s:.2f},{my-0.004*s:.2f} Z" fill="#5a2230" stroke="{PLUM}" '
                     f'stroke-width="{sw*0.45:.2f}" stroke-linejoin="round"/>')
    return "".join(parts)


# ---------------------------------------------------------------- robed crowd
def draw_robe(sc, pos, scale_h, u, phase, facing=1, palette=None, bias=0.0,
             cloth="#e8dcc6", trim="#b8703f", look=0.0, arm=0.0):
    """A robed townsperson: robe with a swaying hem, head-wrap, simple face."""
    g = sc.cam.project(pos)
    if not g:
        return
    gx, gy, depth = g
    s = sc.cam.scale_at(depth) * scale_h / 1.76
    if s < 1.0:
        return
    sw = max(2.0, 0.055 * s)
    if sc.light.gain != 1.0 or sc.light.tint_amt > 0:
        cloth = mix(scale_col(cloth, sc.light.gain), sc.light.tint, sc.light.tint_amt)
        trim = mix(scale_col(trim, sc.light.gain), sc.light.tint, sc.light.tint_amt)
    sway = math.sin(phase * 2 * math.pi + pos[0] * 0.7) * 0.03
    sc.shadow(gx, gy + 0.01 * s, 0.34 * s, 0.09 * s, depth, 0.28)
    hem = gy
    top = gy - 1.44 * s
    body = [ (gx - 0.16 * s, top), (gx + 0.16 * s, top),
             (gx + (0.30 + sway) * s, hem), (gx - (0.30 - sway) * s, hem) ]
    out = [ink_path(body, cloth, PLUM, sw)]
    # trim band
    out.append(ink_path([(gx - 0.175 * s, top + 0.10 * s), (gx + 0.175 * s, top + 0.10 * s),
                         (gx + 0.17 * s, top + 0.17 * s), (gx - 0.17 * s, top + 0.17 * s)],
                        trim, PLUM, sw * 0.6))
    # arm
    ax = gx + 0.15 * s * facing
    out.append(capsule((ax, top + 0.18 * s), (ax + (0.10 + arm) * s * facing, top + 0.62 * s),
                       0.045 * s, 0.038 * s, cloth, PLUM, sw * 0.8))
    # head + wrap
    hy = top - 0.16 * s
    out.append(f'<ellipse cx="{gx:.2f}" cy="{hy:.2f}" rx="{0.125*s:.2f}" ry="{0.145*s:.2f}" '
               f'fill="{SKIN}" stroke="{PLUM}" stroke-width="{sw:.2f}"/>')
    out.append(f'<path d="M{gx-0.125*s:.2f},{hy-0.02*s:.2f} Q{gx:.2f},{hy-0.16*s:.2f} '
               f'{gx+0.125*s:.2f},{hy-0.02*s:.2f} Q{gx:.2f},{hy-0.05*s:.2f} '
               f'{gx-0.125*s:.2f},{hy-0.02*s:.2f} Z" fill="{WRAP}" stroke="{PLUM}" '
               f'stroke-width="{sw*0.8:.2f}"/>')
    out.append(f'<path d="M{gx-0.05*s:.2f},{hy+0.03*s:.2f} l{0.10*s:.2f},0" stroke="{PLUM}" '
               f'stroke-width="{sw*0.6:.2f}" stroke-linecap="round" opacity="0.8"/>')
    if look:
        out.append(f'<circle cx="{gx + 0.03*s:.2f}" cy="{hy-0.02*s:.2f}" r="{0.012*s:.2f}" fill="{PLUM}"/>')
    sc.add(depth, "".join(out), bias)
