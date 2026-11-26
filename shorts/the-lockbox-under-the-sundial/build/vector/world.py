#!/usr/bin/env python3
"""The world: sky, sun, ring of light, dune heightfield, the ring-built oasis town,
palms, pools, the sundial and its lockbox. All built from geometry every frame.
"""
import math

from engine import (INK, PLUM, W, H, add, blob, clamp, ink_line, ink_path, lerp,
                    lerp3, mix, mul, norm, rgb_hex, scale_col, smooth, sub, dot)

SAND = "#d9a568"
SAND_LIT = "#f0c288"
SAND_SHADE = "#a97c58"
STONE = "#d9c6a4"
STONE_D = "#a9927a"
IRON = "#4a4240"
POOL = "#3f9d9a"
PALM = "#3f7a46"
PALM_D = "#2b5a36"


# ------------------------------------------------------------------------ sky
def sky(sc, light, t=0.0, stars=0.0, clouds=1.0, ring=None, ring_glow=0.0):
    """Sky gradient, sun disc, clouds, stars and the ring of light."""
    gid = sc.grad("linear", [(0, light.sky_top, 1), (1, light.sky_bot, 1)], x1=0, y1=0, x2=0, y2=1)
    sc.screen(f'<rect width="{W}" height="{H}" fill="url(#{gid})"/>', 1e6)
    if stars > 0.01:
        pts = []
        for i in range(90):
            a = (i * 37.7) % 360
            r = 0.06 + 0.42 * ((i * 13.3) % 1.0)
            x = W * 0.5 + math.cos(math.radians(a)) * r * W
            y = (i * 97.3) % (H * 0.62)
            rr = 0.9 + 1.4 * ((i * 7.1) % 1.0)
            tw = 0.55 + 0.45 * math.sin(t * 2.1 + i)
            pts.append(f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{rr:.1f}" fill="#e8eeff" '
                       f'opacity="{stars*0.85*tw:.2f}"/>')
        sc.screen("".join(pts), 9e5)

    # sun / moon disc with halo
    if light.sun_screen:
        sx, sy = light.sun_screen(sc.cam, t)
        r = light.sun_size
        gid2 = sc.grad("radial", [(0, light.sun_col, 0.95), (0.28, light.sun_col, 0.45),
                                  (1, light.sun_col, 0)], cx=0.5, cy=0.5, r=0.5)
        sc.screen(f'<circle cx="{sx:.0f}" cy="{sy:.0f}" r="{r*5.2:.0f}" fill="url(#{gid2})"/>', 9e5)
        sc.screen(f'<circle cx="{sx:.0f}" cy="{sy:.0f}" r="{r:.0f}" fill="{light.sun_col}" '
                  f'opacity="0.95"/>', 9e5)

    # soft cloud bands, always drifting
    if clouds > 0.02:
        for i in range(7):
            cx = (W * (0.08 + 0.16 * i) + t * (6 + i * 2.5)) % (W * 1.3) - W * 0.15
            cy = H * (0.05 + 0.075 * ((i * 5.7) % 1.0))
            rx = W * (0.16 + 0.10 * ((i * 3.1) % 1.0))
            ry = rx * 0.22
            op = clouds * (0.10 + 0.06 * ((i * 7.7) % 1.0))
            sc.screen(f'<ellipse cx="{cx:.0f}" cy="{cy:.0f}" rx="{rx:.0f}" ry="{ry:.0f}" '
                      f'fill="#fff4e2" opacity="{op:.2f}"/>', 9e5)

    if ring:
        ring_light(sc, ring, ring_glow, t)


def sky_ring(cam, elev=0.0, arc=0.0, tilt=0.0, spin=0.0):
    """The ring of light lives in the world, not on the lens.

    Fixed above the oasis, so a camera tilt really does find it in the sky.
    """
    return SKY_RING


# centre x,y,z, radius, tilt, spin — one ring, hung over the town for good
SKY_RING = (0.0, 560.0, -1300.0, 400.0, 15.0, 0.0)


def ring_light(sc, ring, glow=1.0, t=0.0):
    """The great ring of light: a circle in 3D, drawn as projected strokes."""
    cx, cy, cz, R, tilt, spin = ring
    runs = []
    cur = []
    for i in range(97):
        a = 2 * math.pi * i / 96
        x = cx + math.cos(a) * R
        z = cz + math.sin(a) * R * math.cos(math.radians(tilt))
        y = cy + math.sin(a) * R * math.sin(math.radians(tilt))
        p = sc.cam.project((x, y, z))
        if p:
            cur.append((p[0], p[1]))
        elif cur:
            runs.append(cur); cur = []
    if cur:
        runs.append(cur)
    d = " ".join("M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in run) for run in runs if len(run) > 1)
    flick = 0.92 + 0.08 * math.sin(t * 1.7)
    g = glow * flick
    sc.screen(f'<path d="{d}" fill="none" stroke="#fff6dd" stroke-width="{34*g+8:.1f}" '
              f'opacity="{0.10*g:.3f}"/>', 8.5e5)
    sc.screen(f'<path d="{d}" fill="none" stroke="#fff3cf" stroke-width="{18*g+4:.1f}" '
              f'opacity="{0.20*g:.3f}"/>', 8.5e5)
    sc.screen(f'<path d="{d}" fill="none" stroke="#fffaf0" stroke-width="{9*g+2:.1f}" '
              f'opacity="{0.55*g:.3f}"/>', 8.5e5)
    sc.screen(f'<path d="{d}" fill="none" stroke="#ffffff" stroke-width="{3.4*g:.1f}" '
              f'opacity="{min(1.0,0.85*g):.3f}"/>', 8.5e5)


# ----------------------------------------------------------------------- ground
def ground(sc, light, radius=300.0, cells=18, plaza=15.0, seed=1.0):
    """Flat sand, drawn as a grid so its tone varies with distance and light."""
    step = 2 * radius / cells
    for i in range(cells):
        for j in range(cells):
            x0 = -radius + i * step
            z0 = -radius + j * step
            x1, z1 = x0 + step, z0 + step
            cx, cz = (x0 + x1) / 2, (z0 + z1) / 2
            r = math.hypot(cx, cz)
            if r > radius * 0.99:
                continue
            n = (math.sin(cx * 0.11 + seed) * math.cos(cz * 0.09 - seed) * 0.5 +
                 math.sin((cx + cz) * 0.037) * 0.5)
            base = SAND if r < plaza else SAND_LIT
            base = mix(base, SAND_SHADE, 0.18 + 0.16 * n)
            if r < plaza:
                base = mix(base, "#e6c79b", 0.35)
            sc.quad((x0, 0, z0), (x0, 0, z1), (x1, 0, z1), (x1, 0, z0), base,
                    stroke=None, bias=-900.0)
    # wind ripples across the open sand
    for k in range(16):
        yy = 0.0
        rr = 4.0 + k * 3.1
        pts = []
        ok = True
        for i in range(26):
            a = 2 * math.pi * i / 26
            p = sc.cam.project((math.cos(a) * (rr + 1.2 * math.sin(a * 3 + k)), 0.015,
                                math.sin(a) * (rr * 0.8)))
            if not p:
                ok = False; break
            pts.append((p[0], p[1]))
        if ok:
            d = "M" + " L".join(f"{x:.0f},{y:.0f}" for x, y in pts)
            sc.add(600.0, f'<path d="{d}" fill="none" stroke="#b98a5c" stroke-width="2" '
                          f'opacity="0.22"/>', -50)
    # plaza paving rings
    for k in range(1, 5):
        rr = plaza * k / 4.4
        pts = []
        ok = True
        for i in range(48):
            a = 2 * math.pi * i / 48
            p = sc.cam.project((math.cos(a) * rr, 0.02, math.sin(a) * rr))
            if not p:
                ok = False
                break
            pts.append((p[0], p[1]))
        if ok:
            d = "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in pts) + " Z"
            sc.screen(f'<path d="{d}" fill="none" stroke="{STONE_D}" stroke-width="2.2" '
                      f'opacity="0.45"/>', 900.0)


# ------------------------------------------------------------------------ dunes
def dune_h(x, z):
    r = math.hypot(x, z)
    return (1.7 * math.sin(x * 0.055 + z * 0.02) + 1.15 * math.sin(z * 0.041 - x * 0.017)
            + 0.65 * math.sin((x + z) * 0.021) + max(0.0, (r - 55) * 0.055))


def dunes(sc, light, r0=52.0, r1=300.0, rings=9, seg=40, t=0.0):
    """A ring of shaded sand around the town: quads over a heightfield."""
    for i in range(rings):
        ra = r0 * (r1 / r0) ** (i / rings)
        rb = r0 * (r1 / r0) ** ((i + 1) / rings)
        for j in range(seg):
            a0 = 2 * math.pi * j / seg
            a1 = 2 * math.pi * (j + 1) / seg
            def pt(r, a):
                x, z = math.cos(a) * r, math.sin(a) * r
                return (x, dune_h(x, z), z)
            p00, p10 = pt(ra, a0), pt(rb, a0)
            p11, p01 = pt(rb, a1), pt(ra, a1)
            cxp = (p00[0] + p11[0]) / 2
            czp = (p00[2] + p11[2]) / 2
            n = (math.sin(cxp * 0.06) * 0.5 + 0.5)
            base = mix(SAND_LIT, "#e8b97e", n)
            sc.quad(p00, p10, p11, p01, base, bias=-600.0)
            # crest ink on lit ridge lines
            if n > 0.72 and i > 2:
                sc.line3(p00, p11, "#8d6440", 1.8, opacity=0.35, bias=-0.9)


# ---------------------------------------------------------------------- houses
def house(sc, x, z, ang, w, d, h, col, light, roof=True, detail=1.0, t=0.0):
    ca, sa = math.cos(ang), math.sin(ang)
    def P(lx, ly, lz):
        return (x + lx * ca - lz * sa, ly, z + lx * sa + lz * ca)
    # corners: front face at lz = -d/2 faces the centre
    fl, fr = P(-w / 2, 0, -d / 2), P(w / 2, 0, -d / 2)
    bl, br = P(-w / 2, 0, d / 2), P(w / 2, 0, d / 2)
    fl_t, fr_t = P(-w / 2, h, -d / 2), P(w / 2, h, -d / 2)
    bl_t, br_t = P(-w / 2, h, d / 2), P(w / 2, h, d / 2)
    dep = sc.cam.dist((x, h / 2, z))
    if dep > 320:
        return
    c = sc.cam.project((x, h / 2, z))
    if not c or c[0] < -160 or c[0] > W + 160:
        return
    dark = col
    # walls (front, right, left, back) — painter's order handles the rest
    sw_ink = max(0.9, 0.020 * sc.cam.scale_at(dep))
    ink = "#3b2c3c"
    sc.quad(fl, fr, fr_t, fl_t, col, stroke=ink, sw=sw_ink)
    sc.quad(fr, br, br_t, fr_t, dark, stroke=ink, sw=sw_ink)
    sc.quad(bl, fl, fl_t, bl_t, mix(dark, col, 0.35), stroke=ink, sw=sw_ink)
    if roof:
        sc.quad(fl_t, fr_t, br_t, bl_t, mix(col, "#f7e3bd", 0.62), stroke=ink, sw=sw_ink)
        # parapet lip
        for a, b in ((fl_t, fr_t), (fr_t, br_t), (br_t, bl_t), (bl_t, fl_t)):
            sc.line3(a, b, PLUM, max(1.0, 0.035 * sc.cam.scale_at(dep)), opacity=0.55)
    # heavier ink on the silhouette: roofline and the sunlit corner
    s_ = sc.cam.scale_at(dep)
    sc.line3(fl_t, fr_t, PLUM, max(1.4, 0.030 * s_), opacity=1.0, bias=0.3)
    sc.line3(fr_t, br_t, PLUM, max(1.2, 0.024 * s_), opacity=0.9, bias=0.3)
    sc.line3(fr, fr_t, PLUM, max(1.2, 0.022 * s_), opacity=0.85, bias=0.3)
    # doorway + window, only when close enough to read
    if detail > 0.2 and dep < 90:
        s = sc.cam.scale_at(dep)
        dw, dh = 0.9, 1.9
        door = [P(-dw / 2, 0, -d / 2 - 0.03), P(dw / 2, 0, -d / 2 - 0.03),
                P(dw / 2, dh, -d / 2 - 0.03), P(-dw / 2, dh, -d / 2 - 0.03)]
        sc.poly(door, mix("#4a2f22", light.shade, 0.35), dep, stroke=PLUM,
                sw=max(1.0, 0.02 * s), bias=-0.2)
        if w > 4.5:
            wy, ww = h * 0.58, 0.80
            win = [P(w * 0.20, wy, -d / 2 - 0.03), P(w * 0.20 + ww, wy, -d / 2 - 0.03),
                   P(w * 0.20 + ww, wy + ww * 0.9, -d / 2 - 0.03), P(w * 0.20, wy + ww * 0.9, -d / 2 - 0.03)]
            sc.poly(win, "#4a3327", dep, stroke="#8a6a4a",
                    sw=max(1.0, 0.02 * s), bias=-0.2)
            # shutter bars
            for k in range(3):
                ux = w * 0.20 + ww * (0.25 + 0.25 * k)
                sc.line3(P(ux, wy + 0.05, -d / 2 - 0.05), P(ux, wy + ww * 0.9 - 0.02, -d / 2 - 0.05),
                         "#8a6a4a", max(1.0, 0.018 * s), bias=-0.1)


def town(sc, light, t=0.0, rings=((18.0, 15, 5.6), (27.0, 21, 6.6), (37.0, 27, 7.4),
                                (48.0, 33, 8.0)), skip_ring=None, seed=3, plaza=15.0,
         detail=1.0, houses_only=False):
    rnd = seed * 12.9898
    cols = ["#eac48d", "#dd9f6c", "#f0dcb4", "#cf8557", "#e8b17d", "#d9b98d"]
    for ri, (r, count, hbase) in enumerate(rings):
        if skip_ring is not None and ri in skip_ring:
            continue
        for k in range(count):
            a = 2 * math.pi * k / count + ri * 0.21
            jitter = (math.sin(k * 12.9 + rnd) * 0.5 + 0.5)
            rr = r + (jitter - 0.5) * 1.6
            x, z = math.cos(a) * rr, math.sin(a) * rr
            w = 5.4 + 3.2 * ((math.sin(k * 7.3 + ri) * 0.5 + 0.5))
            d = 4.8 + 2.6 * ((math.cos(k * 4.1 + ri) * 0.5 + 0.5))
            h = hbase + 1.8 * ((math.sin(k * 3.7 + ri * 2) * 0.5 + 0.5))
            col = cols[int(abs(math.sin(k * 5.1 + ri * 3)) * len(cols)) % len(cols)]
            house(sc, x, z, a + math.pi / 2, w, d, h, col, light, detail=detail, t=t)
            style = math.sin(k * 2.7 + ri * 4.3)
            if style > 0.55 and ri == 0:
                _dome(sc, x, z, h, w * 1.5, light)
            elif style < -0.5 and ri == 0 and dep_ok(sc, x, z):
                _awning(sc, x, z, a + math.pi / 2, w, d, h, light)


def ring_roads(sc, light, radii=(20.0, 29.5, 39.5, 50.0), w=2.6, seg=56):
    """Pale trodden roads that trace the rings of the town."""
    for R in radii:
        for i in range(seg):
            a0 = 2 * math.pi * i / seg
            a1 = 2 * math.pi * (i + 1) / seg
            r0, r1 = R - w / 2, R + w / 2
            p = [(math.cos(a0) * r0, 0.012, math.sin(a0) * r0),
                 (math.cos(a0) * r1, 0.012, math.sin(a0) * r1),
                 (math.cos(a1) * r1, 0.012, math.sin(a1) * r1),
                 (math.cos(a1) * r0, 0.012, math.sin(a1) * r0)]
            base = mix("#d8ab74", "#f0d3a8", 0.5 + 0.2 * math.sin(i * 0.7 + R))
            sc.poly(p, base, sc.cam.dist(p[0]), bias=-820.0)
    # radial spokes between the rings
    for k in range(12):
        a = 2 * math.pi * k / 12 + 0.26
        for i in range(4):
            r0 = 20.0 + i * 10.0
            r1 = r0 + 10.0
            for j in range(4):
                rr0 = r0 + (r1 - r0) * j / 4
                rr1 = r0 + (r1 - r0) * (j + 1) / 4
                ww = 0.9
                p = [(math.cos(a) * rr0 - math.sin(a) * ww, 0.012, math.sin(a) * rr0 + math.cos(a) * ww),
                     (math.cos(a) * rr0 + math.sin(a) * ww, 0.012, math.sin(a) * rr0 - math.cos(a) * ww),
                     (math.cos(a) * rr1 + math.sin(a) * ww, 0.012, math.sin(a) * rr1 - math.cos(a) * ww),
                     (math.cos(a) * rr1 - math.sin(a) * ww, 0.012, math.sin(a) * rr1 + math.cos(a) * ww)]
                sc.poly(p, "#dcb17c", sc.cam.dist(p[0]), bias=-821.0)


def dep_ok(sc, x, z, lim=70.0):
    return sc.cam.dist((x, 1.0, z)) < lim


def _dome(sc, x, z, h, w, light):
    """A small onion dome on the roof line."""
    dep = sc.cam.dist((x, h, z))
    if dep > 260:
        return
    r = min(1.5, w * 0.26)
    seg = 10
    col = "#d8b98d"
    for i in range(seg):
        a0 = math.pi * i / seg
        a1 = math.pi * (i + 1) / seg
        def ring(a, rr, hh):
            pts = []
            for j in range(8):
                b = 2 * math.pi * j / 8
                pts.append((x + math.cos(b) * rr * math.sin(a), h + hh, z + math.sin(b) * rr * math.sin(a)))
            return pts
        p0 = ring(a0, r, 0.0)
        p1 = ring(a1, r, r * 0.85 * (1 - math.cos(a1)) / (1 - math.cos(a1) + 1e-6))
    # simple lathed dome in 3 bands
    bands = [(0.0, 0.55, 1.0), (0.55, 0.85, 1.5), (0.85, 1.0, 1.85)]
    for k, (t0, t1, hh) in enumerate(bands):
        r0 = r * (1 - t0 * 0.55)
        r1 = r * (1 - t1 * 0.55)
        y0, y1 = h + hh * r * 0.5 * t0, h + hh * r * 0.5 * t1
        for i in range(10):
            a0 = 2 * math.pi * i / 10
            a1 = 2 * math.pi * (i + 1) / 10
            sc.quad((x + math.cos(a0) * r0, y0, z + math.sin(a0) * r0),
                    (x + math.cos(a1) * r0, y0, z + math.sin(a1) * r0),
                    (x + math.cos(a1) * r1, y1, z + math.sin(a1) * r1),
                    (x + math.cos(a0) * r1, y1, z + math.sin(a0) * r1),
                    col, stroke=PLUM, sw=max(0.6, 0.010 * sc.cam.scale_at(dep)))
    # finial
    p = sc.cam.project((x, h + r * 0.95, z))
    if p:
        s = sc.cam.scale_at(dep)
        sc.add(dep, f'<circle cx="{p[0]:.1f}" cy="{p[1]:.1f}" r="{max(1.2,0.05*s):.1f}" '
                    f'fill="#e8c98f" stroke="{PLUM}" stroke-width="{max(0.8,0.012*s):.1f}"/>', 0.4)


def _awning(sc, x, z, ang, w, d, h, light):
    """Striped cloth awning over a shopfront."""
    dep = sc.cam.dist((x, h, z))
    if dep > 70:
        return
    ca, sa = math.cos(ang), math.sin(ang)
    def P(lx, ly, lz):
        return (x + lx * ca - lz * sa, ly, z + lx * sa + lz * ca)
    n = 5
    y_top, y_low, reach = h * 0.58, h * 0.47, 1.25
    for i in range(n):
        u0, u1 = -w / 2 + w * i / n, -w / 2 + w * (i + 1) / n
        col = "#c9563f" if i % 2 == 0 else "#f2e3c6"
        sc.poly([P(u0, y_top, -d / 2 - 0.04), P(u1, y_top, -d / 2 - 0.04),
                 P(u1, y_low, -d / 2 - reach), P(u0, y_low, -d / 2 - reach)],
                col, dep, stroke=PLUM, sw=max(0.8, 0.014 * sc.cam.scale_at(dep)), bias=0.5)
    # poles so it does not float
    for u in (-w / 2 + 0.2, w / 2 - 0.2):
        sc.line3(P(u, 0, -d / 2 - reach), P(u, y_low, -d / 2 - reach), "#7a5a3e",
                 max(1.6, 0.03 * sc.cam.scale_at(dep)), bias=0.6)


def palms(sc, light, count=13, r=19.0, t=0.0, height=5.4):
    for k in range(count):
        a = 2 * math.pi * k / count + 0.33
        x, z = math.cos(a) * r, math.sin(a) * r
        palm(sc, x, z, height + 1.6 * ((k * 3.7) % 1.0), t + k * 0.7, light)


def palm(sc, x, z, h, t, light):
    """Date palm: curved tapered trunk plus drooping fronds drawn as leaf shapes."""
    dep = sc.cam.dist((x, h * 0.5, z))
    if dep > 72 or dep < 3.2:
        return
    s = sc.cam.scale_at(dep)
    lean = 1.15
    crown = (x + lean, h, z)
    ink = max(0.9, 0.016 * s)
    # trunk: quads along a leaning curve
    segs = 5
    for i in range(segs):
        y0, y1 = h * i / segs, h * (i + 1) / segs
        o0, o1 = lean * (i / segs) ** 1.7, lean * ((i + 1) / segs) ** 1.7
        w0, w1 = 0.30 - 0.026 * i, 0.30 - 0.026 * (i + 1)
        col = "#a67a52" if i % 2 == 0 else "#8f6844"
        a = (x + o0 - w0, y0, z)
        b = (x + o0 + w0, y0, z)
        c = (x + o1 + w1, y1, z)
        d = (x + o1 - w1, y1, z)
        sc.poly([a, b, c, d], mix(col, "#f0c489", clamp(dot(norm((0, 0, -1)), light.sun)) * 0.25),
                dep, stroke=PLUM, sw=ink, bias=0.02)
    # trunk rings
    for i in range(1, segs):
        y = h * i / segs
        o = lean * (i / segs) ** 1.7
        sc.line3((x + o - 0.24, y, z), (x + o + 0.24, y, z), "#6d4e33", ink * 0.8, opacity=0.7)
    p0 = sc.cam.project(crown)
    if not p0:
        return
    cx, cy = p0[0], p0[1]
    # coconut cluster
    sc.add(dep, blob(cx, cy + 0.1 * s, 0.16 * s, "#6b4a2c", PLUM, max(1.2, 0.02 * s)), 0.05)
    # fronds
    for k in range(7):
        a = 2 * math.pi * k / 7 + 0.35
        sway = math.sin(t * 1.15 + k * 1.7) * 0.28
        L = (2.5 + 0.9 * ((k * 0.37) % 1.0)) * (h / 6.5 + 0.55)
        up = math.sin(a) * 0.42 + 0.10
        tipw = sc.cam.project((crown[0] + math.cos(a) * L, crown[1] + up * L * 0.75 + sway, crown[2] + math.sin(a) * L))
        if not tipw:
            continue
        tx, ty = tipw[0], tipw[1]
        mx, my = (cx + tx) / 2, (cy + ty) / 2 - 0.30 * s
        dx, dy = tx - cx, ty - cy
        ln = math.hypot(dx, dy) or 1.0
        nx, ny = -dy / ln, dx / ln
        w = 0.22 * s
        d = (f"M{cx:.1f},{cy:.1f} Q{mx + nx * w:.1f},{my + ny * w:.1f} {tx:.1f},{ty:.1f} "
             f"Q{mx - nx * w * 0.7:.1f},{my - ny * w * 0.7 + 0.10 * s:.1f} {cx:.1f},{cy:.1f} Z")
        col = PALM if k % 2 else PALM_D
        col = mix(col, "#9dc46a", 0.18 * (1 + math.sin(t + k)) * 0.5)
        sc.add(dep, f'<path d="{d}" fill="{col}" stroke="{PLUM}" stroke-width="{ink*1.3:.2f}" '
                    f'stroke-linejoin="round"/>', 0.06)


def pools(sc, light, t=0.0):
    for k in range(6):
        a = 2 * math.pi * k / 6 + 0.8
        x, z = math.cos(a) * 21.0, math.sin(a) * 21.0
        dep = sc.cam.dist((x, 0, z))
        if dep > 200:
            continue
        pts = []
        ok = True
        for i in range(12):
            b = 2 * math.pi * i / 12
            p = sc.cam.project((x + math.cos(b) * 2.6, 0.03, z + math.sin(b) * 2.0))
            if not p:
                ok = False; break
            pts.append((p[0], p[1]))
        if ok:
            d = "M" + " L".join(f"{q[0]:.1f},{q[1]:.1f}" for q in pts) + " Z"
            sc.add(dep, f'<path d="{d}" fill="{POOL}" stroke="{PLUM}" stroke-width="2" '
                        f'opacity="0.92"/>', 0.05)
            sc.add(dep, f'<path d="{d}" fill="none" stroke="#bfeae4" stroke-width="1.6" '
                        f'opacity="{0.35+0.2*math.sin(t*2+k):.2f}"/>', 0.06)


# --------------------------------------------------------------------- sundial
def sundial(sc, light, t=0.0, dial_turn=0.0, glow=0.0, scale=1.0):
    """A great stone dial wheel on a low plinth: the thing nobody may turn back.

    Chest height, so a person can actually grip the rim and haul it round.
    """
    s = scale
    dep = sc.cam.dist((0, 1.2 * s, 0))
    st = sc.cam.scale_at(dep)
    ink = max(0.9, 0.016 * st)
    # two shallow steps
    _disc(sc, 2.62 * s, 0.0, 0.20 * s, "#e3cda8", light, seg=30)
    _disc(sc, 2.20 * s, 0.20 * s, 0.40 * s, "#dcc49e", light, seg=28)
    # squat base drum
    for i in range(20):
        a0 = 2 * math.pi * i / 20
        a1 = 2 * math.pi * (i + 1) / 20
        r0, r1 = 1.55 * s, 1.42 * s
        sc.quad((math.cos(a0) * r0, 0.40 * s, math.sin(a0) * r0),
                (math.cos(a1) * r0, 0.40 * s, math.sin(a1) * r0),
                (math.cos(a1) * r1, 1.10 * s, math.sin(a1) * r1),
                (math.cos(a0) * r1, 1.10 * s, math.sin(a0) * r1),
                "#d6bd96", stroke=None)
    # carved band on the drum
    for i in range(20):
        a0 = 2 * math.pi * i / 20 + 0.06
        a1 = 2 * math.pi * (i + 1) / 20 - 0.06
        r = 1.51 * s
        sc.line3((math.cos(a0) * r, 0.70 * s, math.sin(a0) * r),
                 (math.cos(a1) * r, 0.70 * s, math.sin(a1) * r), "#a68f68",
                 max(1.0, 0.02 * st), opacity=0.75)
    # the wheel: thick stone disc, rim inked, spokes carved on the top face
    _disc(sc, 1.98 * s, 1.10 * s, 1.52 * s, "#e9d5ae", light, seg=34)
    for k in range(8):
        a = math.radians(k * 45 + 12 + dial_turn)
        sc.line3((math.cos(a) * 0.55 * s, 1.522 * s, math.sin(a) * 0.55 * s),
                 (math.cos(a) * 1.86 * s, 1.522 * s, math.sin(a) * 1.86 * s), "#b39a72",
                 max(1.2, 0.022 * st), opacity=0.8, bias=0.4)
    # engraved hour ticks around the rim
    for k in range(12):
        a = math.radians(k * 30 + dial_turn)
        sc.line3((math.cos(a) * 1.72 * s, 1.523 * s, math.sin(a) * 1.72 * s),
                 (math.cos(a) * 1.92 * s, 1.523 * s, math.sin(a) * 1.92 * s), "#8d7654",
                 max(1.2, 0.024 * st), bias=0.41)
    # dark blocks around the rim edge: they swing visibly as the wheel turns
    for k in range(10):
        a0 = math.radians(k * 36 + dial_turn + 4)
        a1 = math.radians(k * 36 + dial_turn + 18)
        sc.quad((math.cos(a0) * 1.99 * s, 1.14 * s, math.sin(a0) * 1.99 * s),
                (math.cos(a1) * 1.99 * s, 1.14 * s, math.sin(a1) * 1.99 * s),
                (math.cos(a1) * 1.99 * s, 1.49 * s, math.sin(a1) * 1.99 * s),
                (math.cos(a0) * 1.99 * s, 1.49 * s, math.sin(a0) * 1.99 * s),
                "#b08f66", stroke=None, bias=0.08)
    # gnomon fin, standing on the wheel and turning with it
    ang = math.radians(dial_turn)

    def rot2(x, y):
        return (x * math.cos(ang) - y * math.sin(ang), x * math.sin(ang) + y * math.cos(ang))

    tri = [(-0.52, -0.30), (0.52, -0.30), (0.10, 0.86)]
    fin = [(rot2(px, pz)[0], rot2(px, pz)[1], hy) for (px, pz), hy in
           zip(tri, (0.0, 0.0, 0.86))]
    thick = 0.14
    front = [(px * s, (1.52 + hy) * s, (pz - thick / 2) * s) for px, pz, hy in fin]
    backp = [(px * s, (1.52 + hy) * s, (pz + thick / 2) * s) for px, pz, hy in fin]
    side = [front[0], front[2], backp[2], backp[0]]
    sc.poly(side, "#6b6055", dep, stroke=PLUM, sw=max(1.0, 0.02 * st), bias=0.35)
    sc.poly(front, "#a89a86", dep, stroke=PLUM, sw=max(1.2, 0.024 * st), bias=0.36)
    sc.line3(front[0], front[2], "#efe3c8", max(1.2, 0.018 * st), opacity=0.85, bias=0.37)
    # the sealed box in front of the steps
    lockbox(sc, light, 0.0, 0.0, -3.55, 0.0, scale=s, glow=glow)


def _disc(sc, r, y0, y1, col, light, seg=20, stroke=PLUM):
    dep = sc.cam.dist((0, y0, 0))
    st = sc.cam.scale_at(dep)
    for i in range(seg):
        a0 = 2 * math.pi * i / seg
        a1 = 2 * math.pi * (i + 1) / seg
        sc.quad((math.cos(a0) * r, y0, math.sin(a0) * r), (math.cos(a1) * r, y0, math.sin(a1) * r),
                (math.cos(a1) * r, y1, math.sin(a1) * r), (math.cos(a0) * r, y1, math.sin(a0) * r),
                col, stroke=None)
    top = [(math.cos(2 * math.pi * i / seg) * r, y1, math.sin(2 * math.pi * i / seg) * r)
           for i in range(seg)]
    sc.poly(top, mix(col, "#fff1d4", 0.30), dep, stroke=stroke, sw=max(0.7, 0.012 * st), bias=0.2)


LOCKBOX = (0.0, 0.0, -3.55)
LOCK_W, LOCK_H, LOCK_D = 1.30, 0.95, 0.72


def keyhole_world():
    x, y, z = LOCKBOX
    return (x, y + LOCK_H * 0.46, z - LOCK_D / 2 - 0.02)


def lockbox(sc, light, x, y, z, ang, scale=1.0, glow=0.0, keyhole=True, scratches=0):
    """Sealed iron box with a padlock; the keyhole gets 108 (or 109) scratches."""
    s = scale
    dep = sc.cam.dist((x, y + 0.4, z))
    st = sc.cam.scale_at(dep)
    w, h, d = LOCK_W * s, LOCK_H * s, LOCK_D * s
    col = mix(IRON, "#7e7060", 0.35)
    fl = (x - w / 2, y, z - d / 2); fr = (x + w / 2, y, z - d / 2)
    br = (x + w / 2, y, z + d / 2); bl = (x - w / 2, y, z + d / 2)
    flt = (fl[0], y + h, fl[2]); frt = (fr[0], y + h, fr[2])
    brt = (br[0], y + h, br[2]); blt = (bl[0], y + h, bl[2])
    sc.quad(fl, fr, frt, flt, col, stroke=PLUM, sw=max(1.0, 0.018 * st))
    sc.quad(fr, br, brt, frt, mix(col, "#2c2723", 0.45), stroke=PLUM, sw=max(0.8, 0.014 * st))
    sc.quad(flt, frt, brt, blt, mix(col, "#8a7c6a", 0.4), stroke=PLUM, sw=max(0.8, 0.014 * st))
    # banding
    for k in (0.28, 0.72):
        bx = x - w / 2 + w * k
        sc.line3((bx, y, z - d / 2 - 0.01), (bx, y + h, z - d / 2 - 0.01), "#2a2521",
                 max(1.2, 0.05 * st), bias=0.1)
    if keyhole:
        cx, cy = x, y + h * 0.46
        cz = z - d / 2 - 0.02
        r = 0.20 * s
        # scratch ring
        n = scratches
        for i in range(min(n, 108)):
            a = 2 * math.pi * (i * 2.399963) % (2 * math.pi)
            rr = r * (1.06 + 0.5 * ((i * 0.618) % 1.0))
            ln = 0.055 * s
            p1 = (cx + math.cos(a) * rr, cy + math.sin(a) * rr, cz)
            p2 = (cx + math.cos(a) * (rr + ln), cy + math.sin(a) * (rr + ln), cz)
            sc.line3(p1, p2, "#d8c9a8", max(0.7, 0.012 * st), opacity=0.5, bias=0.2)
        # padlock body + shackle + keyhole
        pad = [(cx - r, cy - r * 0.9, cz), (cx + r, cy - r * 0.9, cz),
               (cx + r, cy + r * 1.1, cz), (cx - r, cy + r * 1.1, cz)]
        sc.poly(pad, mix("#6e6353", light.shade, 0.15), dep, stroke=PLUM,
                sw=max(1.0, 0.02 * st), bias=0.25)
        sc.line3((cx - r * 0.55, cy + r * 1.1, cz), (cx - r * 0.55, cy + r * 1.9, cz),
                 "#3b342e", max(1.6, 0.06 * st), bias=0.25)
        sc.line3((cx + r * 0.55, cy + r * 1.1, cz), (cx + r * 0.55, cy + r * 1.9, cz),
                 "#3b342e", max(1.6, 0.06 * st), bias=0.25)
        sc.line3((cx - r * 0.55, cy + r * 1.9, cz), (cx + r * 0.55, cy + r * 1.9, cz),
                 "#3b342e", max(1.6, 0.06 * st), bias=0.26)
        sc.line3((cx, cy - r * 0.2, cz - 0.01), (cx, cy + r * 0.6, cz - 0.01),
                 "#15100f", max(1.4, 0.05 * st), bias=0.3)
        if glow > 0:
            p = sc.cam.project((cx, cy, cz))
            if p:
                g = sc.grad("radial", [(0, "#ffe9b0", 0.9 * glow), (1, "#ffe9b0", 0)], cx=0.5, cy=0.5, r=0.5)
                sc.screen(f'<circle cx="{p[0]:.0f}" cy="{p[1]:.0f}" r="{8*st:.0f}" '
                          f'fill="url(#{g})"/>', dep - 1)


# ---------------------------------------------------------------------- extras
def dust(sc, t, n=40, seed=5.0, light=None, spread=26.0, height=4.0):
    for i in range(n):
        ph = (i * 0.317) % 1.0
        x = math.sin(i * 2.1 + t * 0.35) * spread * ((i * 0.37) % 1.0 + 0.15)
        z = math.cos(i * 1.7 + t * 0.22) * spread * ((i * 0.61) % 1.0 + 0.2)
        y = 0.4 + height * ((i * 0.29 + t * 0.05) % 1.0)
        p = sc.cam.project((x, y, z))
        if not p:
            continue
        s = sc.cam.scale_at(p[2])
        r = clamp(0.02 * s, 0.7, 4.0)
        op = 0.25 + 0.25 * math.sin(t * 1.5 + i)
        sc.screen(f'<circle cx="{p[0]:.0f}" cy="{p[1]:.0f}" r="{r:.1f}" fill="#ffe6bc" '
                  f'opacity="{op:.2f}"/>', p[2] - 0.5)


def light_rays(sc, t, cx, cy, colour="#fff2c8", n=9, strength=0.5):
    for i in range(n):
        a = math.radians(i * 360 / n + t * 6)
        w = 0.05 + 0.03 * ((i * 3.3) % 1.0)
        r0, r1 = 90, 900 + 200 * math.sin(t + i)
        x0, y0 = cx + math.cos(a) * r0, cy + math.sin(a) * r0
        x1, y1 = cx + math.cos(a) * r1, cy + math.sin(a) * r1
        op = strength * (0.10 + 0.08 * math.sin(t * 2 + i))
        sc.screen(f'<path d="M{x0:.0f},{y0:.0f} L{x1:.0f},{y1:.0f}" stroke="{colour}" '
                  f'stroke-width="{W*w*0.5:.0f}" opacity="{op:.3f}" '
                  f'stroke-linecap="round"/>', 8.4e5)
