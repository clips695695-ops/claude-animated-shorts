#!/usr/bin/env python3
"""Tiny vector engine: perspective camera, flat-shaded polygons, ink strokes,
screen-space billboards, and SVG emission.

Everything the film contains is built from these primitives every frame —
there are no pictures anywhere in the pipeline.
"""
import math

W, H = 1080, 1920
INK = "#1b1220"
PLUM = "#241726"

# ------------------------------------------------------------------ vec maths
def add(a, b):
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])


def sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def mul(a, k):
    return (a[0] * k, a[1] * k, a[2] * k)


def dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def norm(a):
    d = math.sqrt(dot(a, a)) or 1e-9
    return (a[0] / d, a[1] / d, a[2] / d)


def lerp(a, b, t):
    return a + (b - a) * t


def lerp3(a, b, t):
    return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t)


def smooth(t):
    t = min(1.0, max(0.0, t))
    return t * t * t * (t * (t * 6 - 15) + 10)


def ease_out(t):
    t = min(1.0, max(0.0, t))
    return 1 - (1 - t) ** 3


def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


# ---------------------------------------------------------------------- colour
def hex_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def rgb_hex(c):
    return "#%02x%02x%02x" % tuple(int(clamp(v, 0, 255)) for v in c)


def mix(c1, c2, t):
    t = clamp(t)
    a, b = hex_rgb(c1), hex_rgb(c2)
    return rgb_hex((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t))


def scale_col(c, k):
    a = hex_rgb(c)
    return rgb_hex((a[0] * k, a[1] * k, a[2] * k))


def tint_light(base, shade, factor):
    """Two-tone cel shading between a shadow tone and a lit tone."""
    return mix(shade, base, clamp(factor))


# ---------------------------------------------------------------------- camera
class Cam:
    """Perspective camera in meters. fov is the vertical field of view."""

    def __init__(self, pos, tgt, fov=42.0, roll=0.0):
        self.pos = pos
        self.fwd = norm(sub(tgt, pos))
        up = (0.0, 1.0, 0.0)
        right = norm(cross(up, self.fwd))
        self.up = norm(cross(self.fwd, right))
        self.right = right
        self.f = (H / 2) / math.tan(math.radians(fov) / 2)
        self.roll = math.radians(roll)
        self.cr = math.cos(self.roll)
        self.sr = math.sin(self.roll)
        self.tgt = tgt

    def cam_space(self, p):
        d = sub(p, self.pos)
        return (dot(d, self.right), dot(d, self.up), dot(d, self.fwd))

    def proj_cam(self, c):
        """Project a point already in camera space."""
        x, y, z = c
        sx = self.f * x / z
        sy = -self.f * y / z
        rx = sx * self.cr - sy * self.sr
        ry = sx * self.sr + sy * self.cr
        return (W / 2 + rx, H / 2 + ry, z)

    def clip_near(self, pts):
        """Sutherland-Hodgman against the near plane, in camera space."""
        near = 0.22
        out = []
        n = len(pts)
        for i in range(n):
            a = pts[i]
            b = pts[(i + 1) % n]
            ain, bin_ = a[2] >= near, b[2] >= near
            if ain:
                out.append(a)
            if ain != bin_:
                t = (near - a[2]) / (b[2] - a[2])
                out.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, near))
        return out

    def project(self, p):
        """-> (sx, sy, depth) in pixels, or None when behind the near plane."""
        x, y, z = self.cam_space(p)
        if z < 0.25:
            return None
        sx = self.f * x / z
        sy = -self.f * y / z
        rx = sx * self.cr - sy * self.sr
        ry = sx * self.sr + sy * self.cr
        return (W / 2 + rx, H / 2 + ry, z)

    def scale_at(self, depth):
        """Pixels per meter at a given depth."""
        return self.f / max(0.25, depth)

    def dist(self, p):
        return math.dist(p, self.pos)


# ----------------------------------------------------------------------- light
class Light:
    """Directional sun + sky ambient, with a per-shot palette."""

    def __init__(self, sun_dir, sun_col, lit, shade, sky_top, sky_bot, fog, amb=0.42,
                 sun_size=0.0, sun_screen=None, gain=1.0, tint="#ffffff", tint_amt=0.0):
        self.sun = norm(sun_dir)
        self.sun_col = sun_col
        self.lit = lit            # lit face tone for architecture
        self.shade = shade        # shadow face tone
        self.sky_top = sky_top
        self.sky_bot = sky_bot
        self.fog = fog
        self.amb = amb
        self.sun_size = sun_size
        self.sun_screen = sun_screen
        self.gain = gain
        self.tint = tint
        self.tint_amt = tint_amt

    def face(self, n, base, depth, fog_m=900.0):
        """Shade a surface: three-tone cel plus a gentle aerial perspective."""
        nn = norm(n)
        d = dot(nn, self.sun)
        if abs(nn[1]) > 0.72:      # floors, dunes, roofs: winding must not matter
            d = abs(d)
        if d > 0.12:
            k = 0.88 + 0.12 * min(1.0, d)
        elif d > -0.22:
            k = 0.62
        else:
            k = 0.26
        # shadows pick up a warm bounce from the sand instead of going cold grey
        shade = mix(self.shade, "#8a5f4a", 0.30)
        col = mix(shade, base, k)
        f = clamp((depth - 70.0) / fog_m) ** 1.6
        col = mix(col, mix(self.fog, self.tint, 0.5), f * 0.62)
        if self.tint_amt > 0:
            col = mix(col, self.tint, self.tint_amt)
        if self.gain != 1.0:
            col = scale_col(col, self.gain)
        return col


# --------------------------------------------------------------------- painter
class Scene:
    """Collects drawing items, sorts them back-to-front, emits SVG."""

    def __init__(self, light, cam):
        self.items = []
        self.light = light
        self.cam = cam
        self.defs = []
        self.overlays = []
        self.grad_n = 0

    # --- raw svg helpers ---------------------------------------------------
    def grad(self, kind, stops, **kw):
        self.grad_n += 1
        gid = f"g{self.grad_n}"
        if kind == "linear":
            attrs = f'x1="{kw.get("x1",0)}" y1="{kw.get("y1",0)}" x2="{kw.get("x2",0)}" y2="{kw.get("y2",1)}"'
        else:
            attrs = f'cx="{kw.get("cx",0.5)}" cy="{kw.get("cy",0.5)}" r="{kw.get("r",0.5)}"'
        s = "".join(
            f'<stop offset="{o}" stop-color="{c}" stop-opacity="{op}"/>' for o, c, op in stops)
        self.defs.append(f'<{kind}Gradient id="{gid}" {attrs}>{s}</{kind}Gradient>')
        return gid

    def add(self, depth, svg, bias=0.0):
        # bias > 0 means "draw in front of things at the same depth"
        self.items.append((depth - bias, len(self.items), svg))

    def poly(self, pts, fill, depth, stroke=None, sw=0.0, opacity=1.0, bias=0.0, join="round"):
        """3D polygon: clip to the near plane, project, emit, cull off-screen."""
        cam_pts = [self.cam.cam_space(p) for p in pts]
        if all(c[2] < 0.22 for c in cam_pts):
            return
        if any(c[2] < 0.22 for c in cam_pts):
            cam_pts = self.cam.clip_near(cam_pts)
            if len(cam_pts) < 3:
                return
        sp = [(q[0], q[1]) for q in (self.cam.proj_cam(c) for c in cam_pts)]
        if len(sp) < 3:
            return
        xs = [p[0] for p in sp]; ys = [p[1] for p in sp]
        if max(xs) < -40 or min(xs) > W + 40 or max(ys) < -40 or min(ys) > H + 40:
            return
        d = "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in sp) + " Z"
        st = f' stroke="{stroke}" stroke-width="{sw:.2f}" stroke-linejoin="{join}"' if stroke else ""
        op = f' opacity="{opacity:.3f}"' if opacity < 1 else ""
        self.add(depth, f'<path d="{d}" fill="{fill}"{st}{op}/>', bias)

    def quad(self, a, b, c, d, base, depth=None, stroke=None, sw=0.0, bias=0.0, opacity=1.0):
        n = cross(sub(b, a), sub(d, a))
        dep = depth if depth is not None else (self.cam.dist(a) + self.cam.dist(c)) / 2
        col = self.light.face(n, base, dep)
        self.poly([a, b, c, d], col, dep, stroke, sw, opacity, bias)

    def line3(self, a, b, col, sw, depth=None, opacity=1.0, bias=0.0, cap="round"):
        ca, cb = self.cam.cam_space(a), self.cam.cam_space(b)
        near = 0.22
        if ca[2] < near and cb[2] < near:
            return
        if ca[2] < near:
            t = (near - ca[2]) / (cb[2] - ca[2])
            ca = (ca[0] + (cb[0] - ca[0]) * t, ca[1] + (cb[1] - ca[1]) * t, near)
        elif cb[2] < near:
            t = (near - cb[2]) / (ca[2] - cb[2])
            cb = (cb[0] + (ca[0] - cb[0]) * t, cb[1] + (ca[1] - cb[1]) * t, near)
        pa, pb = self.cam.proj_cam(ca), self.cam.proj_cam(cb)
        dep = depth if depth is not None else (pa[2] + pb[2]) / 2
        op = f' opacity="{opacity:.3f}"' if opacity < 1 else ""
        self.add(dep, f'<line x1="{pa[0]:.1f}" y1="{pa[1]:.1f}" x2="{pb[0]:.1f}" '
                      f'y2="{pb[1]:.1f}" stroke="{col}" stroke-width="{sw:.2f}" '
                      f'stroke-linecap="{cap}"{op}/>', bias)

    # --- screen-space helpers ---------------------------------------------
    def screen(self, svg, depth=1e5, bias=0.0):
        self.add(depth, svg, bias)

    def over(self, svg):
        """Drawn last, after everything: text, grade, flashes."""
        if svg:
            self.overlays.append(svg)

    def shadow(self, cx, cy, rx, ry, depth, opacity=0.34):
        self.add(depth, f'<ellipse cx="{cx:.1f}" cy="{cy:.1f}" rx="{rx:.1f}" ry="{ry:.1f}" '
                        f'fill="#2a1c24" opacity="{opacity:.2f}"/>', -4.0)

    def svg(self, bg):
        self.items.sort(key=lambda it: (-it[0], it[1]))
        head = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" '
                f'viewBox="0 0 {W} {H}">')
        defs = "<defs>" + "".join(self.defs) + "</defs>" if self.defs else ""
        return (head + defs + bg + "".join(it[2] for it in self.items)
                + "".join(self.overlays) + "</svg>")


# ---------------------------------------------------------------- 2D half of it
def ink_path(pts, fill, stroke=PLUM, sw=6.0, closed=True, opacity=1.0):
    d = "M" + " L".join(f"{x:.2f},{y:.2f}" for x, y in pts) + (" Z" if closed else "")
    op = f' opacity="{opacity:.3f}"' if opacity < 1 else ""
    return (f'<path d="{d}" fill="{fill}" stroke="{stroke}" stroke-width="{sw:.2f}" '
            f'stroke-linejoin="round" stroke-linecap="round"{op}/>')


def ink_line(pts, color=PLUM, sw=6.0, opacity=1.0, cap="round"):
    d = "M" + " L".join(f"{x:.2f},{y:.2f}" for x, y in pts)
    op = f' opacity="{opacity:.3f}"' if opacity < 1 else ""
    return (f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{sw:.2f}" '
            f'stroke-linecap="{cap}" stroke-linejoin="round"{op}/>')


def capsule(p0, p1, w0, w1, fill, stroke=PLUM, sw=5.0):
    """A tapered limb: ink outline under a flat fill, round ends."""
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    L = math.hypot(dx, dy) or 1e-6
    nx, ny = -dy / L, dx / L
    body = [(p0[0] + nx * w0, p0[1] + ny * w0), (p1[0] + nx * w1, p1[1] + ny * w1),
            (p1[0] - nx * w1, p1[1] - ny * w1), (p0[0] - nx * w0, p0[1] - ny * w0)]
    out = [f'<path d="M{p0[0]:.2f},{p0[1]:.2f} L{p1[0]:.2f},{p1[1]:.2f}" stroke="{stroke}" '
           f'stroke-width="{2*max(w0,w1)+sw:.2f}" stroke-linecap="round"/>']
    out.append(ink_path(body, fill, stroke=stroke, sw=sw * 0.7))
    out.append(f'<path d="M{p0[0]:.2f},{p0[1]:.2f} L{p1[0]:.2f},{p1[1]:.2f}" stroke="{fill}" '
               f'stroke-width="{2*min(w0,w1):.2f}" stroke-linecap="round"/>')
    return "".join(out)


def blob(cx, cy, r, fill, stroke=PLUM, sw=5.0, sx=1.0, sy=1.0, rot=0.0):
    tr = f' transform="rotate({rot:.2f} {cx:.2f} {cy:.2f})"' if rot else ""
    return (f'<ellipse cx="{cx:.2f}" cy="{cy:.2f}" rx="{r*sx:.2f}" ry="{r*sy:.2f}" '
            f'fill="{fill}" stroke="{stroke}" stroke-width="{sw:.2f}"{tr}/>')


def chain(points, widths, fill, stroke=PLUM, sw=5.0):
    """A bent limb as one continuous silhouette (no visible joint seams)."""
    n = len(points)
    segn = []
    for i in range(n - 1):
        dx = points[i + 1][0] - points[i][0]
        dy = points[i + 1][1] - points[i][1]
        L = math.hypot(dx, dy) or 1e-6
        segn.append((-dy / L, dx / L))
    left, right = [], []
    for i in range(n):
        if i == 0:
            nx, ny = segn[0]
        elif i == n - 1:
            nx, ny = segn[-1]
        else:
            nx, ny = segn[i - 1][0] + segn[i][0], segn[i - 1][1] + segn[i][1]
            L = math.hypot(nx, ny) or 1e-6
            nx, ny = nx / L, ny / L
        left.append((points[i][0] + nx * widths[i], points[i][1] + ny * widths[i]))
        right.append((points[i][0] - nx * widths[i], points[i][1] - ny * widths[i]))
    poly = left + right[::-1]
    d = "M" + " L".join(f"{x:.2f},{y:.2f}" for x, y in poly) + " Z"
    # round the far end only; roots hide under the torso
    p, w = points[-1], widths[-1]
    d += f" M{p[0]+w:.2f},{p[1]:.2f} A{w:.2f},{w:.2f} 0 1 0 {p[0]-w:.2f},{p[1]:.2f} Z"
    return (f'<path d="{d}" fill="{fill}" stroke="{stroke}" stroke-width="{sw:.2f}" '
            f'stroke-linejoin="round" stroke-linecap="round"/>')
