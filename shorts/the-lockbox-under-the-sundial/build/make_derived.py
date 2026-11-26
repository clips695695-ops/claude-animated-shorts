#!/usr/bin/env python3
"""Derived keyframes: the beats that are built out of the art we have.

The plain is drawn procedurally (stylised 3D dune shapes, dawn light, fine sand
grain); the crowd, dial and iron come from the generated keyframes. Swapping in a
photographed keyframe later is a one-line change in shots.py.

  s10_blaze   <- s04_sky_ring    : the ring flares (bloom, streak, exposure push)
  s11_wake    <- plain + sheet   : the carrier, tiny, alone in open sand
  s15_empty   <- plain           : nothing but dunes where the oasis was
  s12_circle  <- s03_townspeople : crowd around the dial, town drowned in dust
  s13_109     <- s05_keyhole_108 : one fresh gouge beside the keyhole
  s14_dad     <- s03 + drawn hand: over-the-shoulder, the father stepping in

Run:  python3 build/make_derived.py
"""
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
ART = os.path.join(ROOT, "assets")
OUT = os.path.join(ROOT, "render", "derived")
os.makedirs(OUT, exist_ok=True)

W, H = 1080, 1920
rng = np.random.default_rng(11)
LUM = np.array([0.2126, 0.7152, 0.0722], dtype=np.float32)


def load(name):
    im = Image.open(os.path.join(ART, name)).convert("RGB")
    s = max(W / im.width, H / im.height)
    im = im.resize((int(im.width * s + .5), int(im.height * s + .5)), Image.LANCZOS)
    x = (im.width - W) // 2
    y = (im.height - H) // 2
    return im.crop((x, y, x + W, y + H))


def arr(im):
    return np.asarray(im, dtype=np.float32) / 255.0


def img(a):
    return Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8))


def blur(a, r):
    if not r:
        return a
    return np.asarray(img(a).filter(ImageFilter.GaussianBlur(r)), dtype=np.float32) / 255.0


def grade(a, gamma=1.0, gain=(1, 1, 1), sat=1.0, contrast=1.0, lift=0.0):
    a = a * np.array(gain, dtype=np.float32)
    a = np.clip(a, 0, 1) ** gamma
    a = (a - 0.5) * contrast + 0.5 + lift
    lum = (a @ LUM)[..., None]
    a = lum + (a - lum) * sat
    return np.clip(a, 0, 1)


def vignette(a, amount=0.28, power=2.2):
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    d = np.sqrt(((x - W / 2) / (W * 0.62)) ** 2 + ((y - H / 2) / (H * 0.62)) ** 2)
    v = np.clip(d, 0, 1) ** power
    return a * (1 - amount * v)[..., None]


def grain(a, amount=0.012):
    return a + (rng.standard_normal((H, W, 1)).astype(np.float32) * amount)


# ------------------------------------------------------------- dawn plain
def soft_noise(shape, scale, seed):
    r = np.random.default_rng(seed)
    small = r.standard_normal((max(2, int(shape[0] / scale)), max(2, int(shape[1] / scale))))
    small = np.asarray(Image.fromarray(((small - small.min()) / (np.ptp(small) + 1e-9) * 255)
                                       .astype(np.uint8)).resize((shape[1], shape[0]), Image.BICUBIC),
                       dtype=np.float32) / 255.0
    return small


def dawn_plain(seed=3, sky_top=(0.14, 0.28, 0.50), sky_mid=(0.58, 0.63, 0.78),
               horizon=(1.0, 0.84, 0.66), sand=(0.90, 0.66, 0.40),
               ridges=5, horizon_y=0.58, character=False):
    """Stylised desert at first light: gradient sky, low sun bloom, layered dunes
    shaded by their own slope so each crest has a lit face and a shadowed lee."""
    r = np.random.default_rng(seed)
    H_ = H
    yg = np.linspace(0, 1, H_, dtype=np.float32)[:, None]
    xg = np.linspace(0, 1, W, dtype=np.float32)[None, :]

    # three-stop sky
    top = np.array(sky_top, dtype=np.float32)
    mid = np.array(sky_mid, dtype=np.float32)
    hor = np.array(horizon, dtype=np.float32)
    t1 = np.clip(yg[..., None] / 0.55, 0, 1)
    t2 = np.clip((yg[..., None] - 0.55) / 0.45, 0, 1)
    sky = (top * (1 - t1) + mid * t1) * (1 - t2) + hor * t2
    a = np.broadcast_to(sky, (H_, W, 3)).copy()

    # low sun: small disc plus a wide bloom, just above the crest line
    sun_y, sun_x = horizon_y - 0.085, 0.56
    disc = np.exp(-(((xg - sun_x) ** 2) / 0.0016 + ((yg - sun_y) ** 2) / 0.0009))
    bloom = np.exp(-(((xg - sun_x) ** 2) / 0.045 + ((yg - sun_y) ** 2) / 0.020))
    a = a + disc[..., None] * np.array([1.0, 0.94, 0.80], dtype=np.float32) * 0.72
    a = a + bloom[..., None] * np.array([1.0, 0.68, 0.36], dtype=np.float32) * 0.34

    # thin, high cloud streaks (not speckle)
    cl = soft_noise((H_, W // 3), 26, seed + 2)
    cl = np.asarray(Image.fromarray((cl * 255).astype(np.uint8)).resize((W, H_), Image.BICUBIC),
                    dtype=np.float32) / 255.0
    cl = np.clip((cl - 0.62) / 0.38, 0, 1) ** 1.6
    cl *= np.clip((horizon_y - 0.06 - yg) / (horizon_y), 0, 1)
    a = a + cl[..., None] * np.array([1.0, 0.90, 0.80], dtype=np.float32) * 0.22

    ygrid = np.arange(H_, dtype=np.float32)[:, None]
    xs = np.linspace(0, 1, W, dtype=np.float32)
    for i in range(ridges):
        p = i / max(1, ridges - 1)
        crest = horizon_y - 0.02 + (p ** 1.5) * 0.46
        amp = 0.008 + 0.055 * p
        ph = r.uniform(0, 6.28, 3)
        ridge = (crest + amp * np.sin(xs * 1.7 + ph[0])
                 + amp * 0.55 * np.sin(xs * 4.3 + ph[1])
                 + amp * 0.22 * np.sin(xs * 9.7 + ph[2]))
        ry = (ridge * H_)[None, :]
        slope = np.gradient(ridge)[None, :]                      # lit face vs lee
        below = np.clip((ygrid - ry) / 2.5 + 1.0, 0, 1)[..., None]
        depth = np.clip((ygrid - ry) / (H_ * (0.7 - 0.10 * i) + 1e-6), 0, 1)[..., None]
        lit = np.array([1.0, 0.86, 0.62], dtype=np.float32)
        shd = np.array(sand, dtype=np.float32) * 0.55
        face = np.clip(0.55 - slope * 26.0, 0, 1)                 # 0 = lit, 1 = lee
        face = np.clip(0.35 + 0.65 * (1 - face), 0, 1)[..., None]
        base_tone = shd + (lit - shd) * (face * (1 - depth) ** 0.7)
        base_tone = base_tone * (0.80 + 0.30 * (1 - depth))
        # crest line: thin, brighter on the sun side only
        hi = np.exp(-((ygrid - ry) ** 2) / (26.0 + 90.0 * p))[..., None]
        base_tone = base_tone + hi * np.array([1.0, 0.92, 0.74], dtype=np.float32) * (0.42 - 0.08 * p)
        # distance haze on the far ridges
        base_tone = base_tone * (1 - 0.35 * (1 - p) ** 2) + \
            np.array(horizon, dtype=np.float32) * (0.35 * (1 - p) ** 2)
        a = a * (1 - below) + base_tone * below

    # near-field sand grain and wind ripples
    near = np.clip((yg[:, :, None] - horizon_y) / (1 - horizon_y), 0, 1)
    g = rng.standard_normal((H_, W, 1)).astype(np.float32) * 0.018 * near
    rip = np.sin(np.linspace(0, 240, W, dtype=np.float32)[None, :] + 0.0015 * ygrid)
    rip = rip * near[..., 0] * 0.010
    a = a + g + rip[..., None] * np.array([0.16, 0.09, 0.0], dtype=np.float32)
    return np.clip(a, 0, 1)


def cut_figure(path, bbox, height):
    a = arr(Image.open(path).convert("RGB").crop(bbox))
    h, w, _ = a.shape
    border = np.concatenate([a[0], a[-1], a[:, 0], a[:, -1]])
    bg = np.median(border, axis=0)
    d = np.sqrt(((a - bg) ** 2).sum(2))
    m = (d > 0.07).astype(np.float32)
    m = np.asarray(Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.MedianFilter(5))
                   .filter(ImageFilter.MaxFilter(3)), dtype=np.float32) / 255.0
    fh = height
    fw = int(w * fh / h)
    fig = arr(Image.fromarray((a * 255).astype(np.uint8)).resize((fw, fh), Image.LANCZOS))
    mask = np.asarray(Image.fromarray((m * 255).astype(np.uint8)).resize((fw, fh), Image.LANCZOS),
                      dtype=np.float32) / 255.0
    return fig, mask


def place_figure(base, fig, mask, cx, bottom_y, shadow=0.42):
    h, w = mask.shape
    px, py = int(cx - w / 2), int(bottom_y - h)
    px = max(0, min(W - w, px))
    sh = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(sh)
    d.ellipse([cx - w * 0.42, bottom_y - h * 0.035, cx + w * 0.42, bottom_y + h * 0.03], fill=170)
    sh = np.asarray(sh.filter(ImageFilter.GaussianBlur(6)), dtype=np.float32) / 255.0
    base = base * (1 - shadow * sh[..., None])
    reg = base[py:py + h, px:px + w]
    m = mask[:reg.shape[0], :reg.shape[1]][..., None]
    base[py:py + h, px:px + w] = reg * (1 - m) + fig[:reg.shape[0], :reg.shape[1]] * m
    return base


# --------------------------------------------------------------- s10: blaze
def s10_blaze():
    a = grade(arr(load("shots/s04_sky_ring.png")), gamma=0.92, gain=(1.05, 1.02, 0.96),
              sat=1.10, contrast=1.06)
    lum = a @ LUM
    ring = np.clip((lum - 0.42) / 0.5, 0, 1) ** 1.4
    glow = 0.55 * blur(ring, 9) + 0.45 * blur(ring, 30) + 0.35 * blur(ring, 90)
    a = a + glow[..., None] * np.array([1.0, 0.93, 0.78], dtype=np.float32) * 1.65
    streak = blur(ring, 45) ** 0.8
    a = a + streak[..., None] * np.array([1.0, 0.95, 0.85], dtype=np.float32) * 0.45
    a = a * (1.0 + 0.35 * ring[..., None]) + 0.05 * ring[..., None]
    y = np.linspace(0, 1, H, dtype=np.float32)[:, None, None]
    a = a * (1.0 - 0.10 * y * (1 - ring[..., None]))
    img(np.clip(vignette(np.clip(a, 0, 1.4), 0.22), 0, 1)).save(os.path.join(OUT, "s10_blaze.jpg"), quality=95)
    print("s10_blaze")


# ---------------------------------------------------------------- s11: wake
def s11_wake():
    base = dawn_plain(seed=5, horizon_y=0.60)
    fig, mask = cut_figure(os.path.join(ART, "characters/water_carrier_sheet.png"),
                           (120, 40, 340, 700), 138)
    fig = grade(fig, gain=(0.92, 0.90, 0.94), sat=0.92, contrast=1.02)
    base = place_figure(base, fig, mask, W * 0.36, int(H * 0.875), 0.40)
    a = grade(base, gamma=0.98, sat=1.02, contrast=1.04)
    a = vignette(grain(a, 0.010), 0.26)
    img(a).save(os.path.join(OUT, "s11_wake.jpg"), quality=95)
    print("s11_wake")


# --------------------------------------------------------------- s15: empty
def s15_empty():
    base = dawn_plain(seed=9, horizon_y=0.50, ridges=5)
    a = grade(base, gamma=0.97, sat=1.04, contrast=1.06)
    a = vignette(grain(a, 0.010), 0.30)
    img(a).save(os.path.join(OUT, "s15_empty.jpg"), quality=95)
    print("s15_empty")


# -------------------------------------------------------------- s12: circle
def s12_circle():
    a = grade(arr(load("shots/s03_townspeople.png")), gamma=0.97, gain=(1.03, 1.0, 0.96),
              sat=0.88, contrast=1.06)
    # drown the town in dust: strong where the buildings are, none at the crowd
    y = np.linspace(0, 1, H, dtype=np.float32)[:, None, None]
    wash = np.clip((0.66 - y) / 0.34, 0, 1) ** 1.25 * 0.90
    dust = np.array([0.90, 0.82, 0.70], dtype=np.float32)
    soft = blur(a, 7)
    a = a * (1 - 0.55 * wash) + soft * (0.55 * wash)            # local defocus behind
    a = a * (1 - wash) + dust * wash
    a = a + np.exp(-((y - 0.24) ** 2) / 0.02) * np.array([0.16, 0.13, 0.08], dtype=np.float32)
    y2 = np.linspace(0, 1, H, dtype=np.float32)[:, None, None]
    a = a * (1 - 0.35 * np.exp(-((y2 - 0.33) ** 2) / 0.004) * np.clip((0.45 - y2) / 0.45, 0, 1))
    lum = a @ LUM
    a = a + (np.clip(0.40 - lum, 0, 1) * 0.08)[..., None] * np.array([0.62, 0.76, 1.0], dtype=np.float32)
    img(vignette(grain(np.clip(a, 0, 1), 0.008), 0.26)).save(os.path.join(OUT, "s12_circle.jpg"), quality=95)
    print("s12_circle")


# -------------------------------------------------------------- s13: 109th
def s13_109():
    a = grade(arr(load("shots/s05_keyhole_108.png")), gamma=0.93, gain=(1.04, 1.0, 0.95),
              sat=0.90, contrast=1.02)
    im = img(a).convert("RGB")
    d = ImageDraw.Draw(im, "RGBA")
    cx, cy = 540, 1080
    # one fresh gouge: dark groove with a bright raised lip on its upper edge
    p0, p1 = (cx + 60, cy + 268), (cx + 196, cy + 300)
    d.line([p0, p1], fill=(10, 7, 5, 205), width=15)
    d.line([(p0[0], p0[1] - 7), (p1[0], p1[1] - 7)], fill=(255, 243, 214, 205), width=6)
    d.line([(p0[0] + 4, p0[1] + 7), (p1[0] - 4, p1[1] + 7)], fill=(255, 236, 200, 120), width=3)
    d.line([(p1[0] - 2, p1[1] - 6), (p1[0] + 26, p1[1] - 22)], fill=(255, 246, 222, 175), width=4)
    a = arr(im.filter(ImageFilter.GaussianBlur(0.6)))
    hot = np.clip(((a @ LUM) - 0.72) / 0.28, 0, 1)
    a = a + blur(hot, 18)[..., None] * np.array([1.0, 0.95, 0.85], dtype=np.float32) * 0.35
    img(vignette(grain(np.clip(a, 0, 1), 0.008), 0.30)).save(os.path.join(OUT, "s13_109.jpg"), quality=95)
    print("s13_109")


# ------------------------------------------------------------- s16: the rule
def s16_rule():
    """The lockbox again, at first light, for the last line: the rule and its box."""
    a = arr(load("shots/s01_hook_lockbox.png"))
    a = grade(a, gamma=1.04, gain=(1.02, 0.99, 0.96), sat=0.94, contrast=1.04, lift=-0.02)
    lum = a @ LUM
    hot = np.clip((lum - 0.72) / 0.28, 0, 1)
    a = a + blur(hot, 26)[..., None] * np.array([1.0, 0.86, 0.62], dtype=np.float32) * 0.22
    y = np.linspace(0, 1, H, dtype=np.float32)[:, None, None]
    a = a + np.exp(-((y - 0.12) ** 2) / 0.06) * np.array([0.10, 0.09, 0.07], dtype=np.float32)
    img(vignette(grain(np.clip(a, 0, 1), 0.009), 0.34)).save(os.path.join(OUT, "s16_rule.jpg"), quality=95)
    print("s16_rule")




# ------------------------------------------------------- s05: carrier portrait
def s05_portrait():
    """His face as a portrait insert: the sheet close-up, seamless on the sheet's
    own flat backdrop, burned down into darkness at the edges."""
    src = Image.open(os.path.join(ART, "characters/water_carrier_sheet.png")).convert("RGB")
    face = src.crop((334, 726, 768, 1296))
    a0 = arr(face)
    border = np.concatenate([a0[0], a0[-1], a0[:, 0], a0[:, -1]])
    bg = np.median(border, axis=0).astype(np.float32)
    fw = 1000
    fh = int(fw * face.height / face.width)
    face = face.resize((fw, fh), Image.LANCZOS)
    a = arr(face)
    a = grade(a, gamma=0.98, gain=(1.02, 0.99, 0.96), sat=1.04, contrast=1.05)
    b = np.ones((H, W, 3), dtype=np.float32) * bg
    # backdrop gets a warm key from the right before the face goes on
    y3, x3 = np.mgrid[0:H, 0:W].astype(np.float32)
    b = b + (np.clip((x3 / W) - 0.55, 0, 1) ** 2)[..., None] * np.array([0.20, 0.11, 0.03], dtype=np.float32)
    px, py = (W - fw) // 2, 345
    b[py:py + fh, px:px + fw] = a
    d2 = np.sqrt(((x3 - W * 0.5) / (W * 0.60)) ** 2 + ((y3 - H * 0.44) / (H * 0.58)) ** 2)
    b = b * (1 - 0.90 * np.clip(d2, 0, 1)[..., None] ** 1.35)
    img(np.clip(grain(b, 0.009), 0, 1)).save(os.path.join(OUT, "s05_portrait.jpg"), quality=95)
    print("s05_portrait")


if __name__ == "__main__":
    s10_blaze(); s11_wake(); s15_empty(); s12_circle(); s13_109(); s16_rule(); s05_portrait()
