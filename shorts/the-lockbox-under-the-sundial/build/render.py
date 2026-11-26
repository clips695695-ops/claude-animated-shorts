#!/usr/bin/env python3
"""Frame renderer: camera moves, grade, grain, burned-in subtitles, end title.

Frames are drawn in Python and piped straight into ffmpeg (libx264), so the
picture is frame-exact against the narration timings in data/timeline.json.

Run:  python3 build/render.py [--preview 0.5]
      python3 build/render.py --still 44.0            (one frame to render/still_44.png)
"""
import argparse
import collections
import json
import math
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from shots import DER, FLASHES, ROOT, SHOTS, TITLE  # noqa: E402

W, H = 1080, 1920
FPS = 30
UW, UH = 2160, 3840                     # sources are upscaled to this for headroom
LUM = np.array([0.2126, 0.7152, 0.0722], dtype=np.float32)
FFMPEG = "/home/user/tools/ffmpeg"
FONT = "/home/user/fonts/Anton-Regular.ttf"

T = json.load(open(os.path.join(ROOT, "data", "timeline.json")))
A = json.load(open(os.path.join(ROOT, "data", "anchors.json")))
DUR = T["duration"]
NFRAMES = int(round(DUR * FPS))
CHUNKS = T["chunks"]

OUT_DIR = os.path.join(ROOT, "out")
os.makedirs(OUT_DIR, exist_ok=True)

# shake on the punch words: (time, strength)
KICKS = [(4.30, 0.35), (A["scratches108"] + 1.0, 0.55), (A["twist"] + 1.3, 0.85),
         (A["nothing"], 0.95), (A["blaze"], 1.25), (A["scratches109"] + 0.9, 0.7),
         (A["lastline"] + 2.1, 0.45)]

# --------------------------------------------------------------------- helpers
_cache = collections.OrderedDict()


def source(path):
    if path in _cache:
        _cache.move_to_end(path)
        return _cache[path]
    im = Image.open(path).convert("RGB")
    if im.size != (UW, UH):
        im = im.resize((UW, UH), Image.LANCZOS)
        im = im.filter(ImageFilter.UnsharpMask(radius=2.4, percent=42, threshold=2))
    _cache[path] = im
    while len(_cache) > 4:
        _cache.popitem(last=False)
    return im


def smooth(t):
    t = min(1.0, max(0.0, t))
    return t * t * t * (t * (t * 6 - 15) + 10)


def ease_out(t):
    t = min(1.0, max(0.0, t))
    return 1 - (1 - t) ** 3


def camera(shot, t):
    _, _, s0, s1, keys, _, flags = shot
    u = (t - s0) / max(1e-6, s1 - s0)
    e = ease_out(u) if flags.get("ease") == "out" else smooth(u)
    ks = sorted(keys, key=lambda k: k[0])
    if e <= ks[0][0]:
        k = ks[0]
        return k[1], k[2], k[3], k[4]
    if e >= ks[-1][0]:
        k = ks[-1]
        return k[1], k[2], k[3], k[4]
    for a, b in zip(ks, ks[1:]):
        if a[0] <= e <= b[0]:
            f = smooth((e - a[0]) / (b[0] - a[0]))
            return tuple(a[i] + (b[i] - a[i]) * f for i in (1, 2, 3, 4))
    k = ks[-1]
    return k[1], k[2], k[3], k[4]


def shake(t):
    dx = dy = 0.0
    for tk, amp in KICKS:
        dt = t - tk
        if 0 <= dt < 0.45:
            d = math.exp(-dt / 0.085)
            dx += amp * 26 * d * math.sin(2 * math.pi * 21 * dt) * (1 if int(dt * FPS) % 2 else -1)
            dy += amp * 16 * d * math.cos(2 * math.pi * 17 * dt)
    return dx, dy


VIG = None


def vignette():
    global VIG
    if VIG is None:
        y, x = np.mgrid[0:H, 0:W].astype(np.float32)
        d = np.sqrt(((x - W / 2) / (W * 0.66)) ** 2 + ((y - H / 2) / (H * 0.66)) ** 2)
        VIG = (1 - 0.30 * np.clip(d, 0, 1) ** 2.0)[..., None].astype(np.float32)
    return VIG


def still_for(t):
    for shot in SHOTS:
        if shot[2] <= t < shot[3]:
            return shot
    return SHOTS[-1]


def crop_frame(shot, t):
    path, grade_p, flags = shot[1], shot[5], shot[6]
    z, cx, cy, roll = camera(shot, t)
    im = source(path)
    w = UW / z
    h = UH / z
    x0 = cx * UW - w / 2
    y0 = cy * UH - h / 2
    x0 = min(max(0.0, x0), UW - w)
    y0 = min(max(0.0, y0), UH - h)
    dx, dy = shake(t)
    th = math.radians(roll)
    sx, sy = w / W, h / H
    ca, sa = math.cos(th), math.sin(th)
    a = sx * ca
    b = -sx * sa
    d = sy * sa
    e = sy * ca
    c = x0 + w / 2 + dx - a * (W / 2) - b * (H / 2)
    f = y0 + h / 2 + dy - d * (W / 2) - e * (H / 2)
    return im.transform((W, H), Image.AFFINE, (a, b, c, d, e, f), resample=Image.BICUBIC)


def apply_grade(im, shot, t):
    a = np.asarray(im, dtype=np.float32) * (1.0 / 255.0)
    g = shot[5]
    warm = g.get("warm", 0.0)
    a = (a - 0.5) * g.get("contrast", 1.0) + 0.5 + g.get("lift", 0.0)
    lum = (a @ LUM)[..., None]
    a = lum + (a - lum) * g.get("sat", 1.0)
    if warm:
        a = a * np.array([1 + warm, 1 + warm * 0.45, 1 - warm * 0.7], dtype=np.float32)
    if shot[6].get("dim"):
        u = (t - shot[2]) / max(1e-6, shot[3] - shot[2])
        k = 1.0 - 0.10 * smooth(u)
        lum2 = (a @ LUM)[..., None]
        a = lum2 + (a - lum2) * (k ** 0.6)          # the ring fades as we watch it
        a = a * (k ** 0.35)
    if shot[6].get("bloom"):
        u = (t - shot[2]) / max(1e-6, shot[3] - shot[2])
        inten = 1.15 - 0.55 * smooth(u)
        small = np.asarray(Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8))
                           .resize((W // 4, H // 4), Image.BILINEAR), dtype=np.float32) / 255.0
        hot = np.clip((small @ LUM) - 0.62, 0, 1)[..., None]
        glow = Image.fromarray((np.clip(hot, 0, 1).repeat(3, 2) * 255).astype(np.uint8)) \
            .filter(ImageFilter.GaussianBlur(14)).resize((W, H), Image.BILINEAR)
        a = a + np.asarray(glow, dtype=np.float32) / 255.0 * inten * 0.75
    a = np.clip(a, 0, 1) * vignette()
    a += (np.random.default_rng(int(t * 1000) & 0xFFFF).standard_normal((H, W, 1),
          dtype=np.float32) * 0.0045)
    return np.clip(a, 0, 1)


# ------------------------------------------------------------------ subtitles
_subs = {}


def subtitle_layer(text, key):
    if key in _subs:
        return _subs[key]
    words = text.upper().split()
    fs = 92
    for size in (92, 86, 80, 74):
        f = ImageFont.truetype(FONT, size)
        if f.getlength(text.upper()) <= 960:
            fs = size
            break
    font = ImageFont.truetype(FONT, fs)
    lines, cur = [], ""
    for w_ in words:
        trial = (cur + " " + w_).strip()
        if font.getlength(trial) <= 940 or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = w_
    if cur:
        lines.append(cur)
    # balance a two-line card so the second line is never a stray word
    if len(lines) == 2 and len(lines[1].split()) == 1 and len(lines[0].split()) > 1:
        w1 = lines[0].split()
        lines = [" ".join(w1[:-1]), w1[-1] + " " + lines[1]]
    lh = int(fs * 1.10)
    pad = 40
    lw = max(int(font.getlength(l)) for l in lines)
    lw = max(lw, 200)
    lay = Image.new("RGBA", (lw + pad * 2, lh * len(lines) + pad * 2), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    for i, line in enumerate(lines):
        x = (lay.width - font.getlength(line)) / 2
        y = pad + i * lh
        d.text((x + 3, y + 5), line, font=font, fill=(0, 0, 0, 165),
               stroke_width=10, stroke_fill=(0, 0, 0, 165))
        d.text((x, y), line, font=font, fill=(255, 255, 255, 255),
               stroke_width=9, stroke_fill=(8, 6, 10, 255))
    _subs[key] = lay
    return lay


def draw_subtitles(im, t):
    for ch in CHUNKS:
        if ch["s"] - 0.02 <= t <= ch["e"]:
            lay = subtitle_layer(ch["text"], ch["text"])
            k = (t - ch["s"]) / 0.12
            scale = 1.0 + 0.10 * max(0.0, 1.0 - min(1.0, k))
            alpha = int(255 * min(1.0, 0.35 + 0.65 * min(1.0, k)))
            if abs(scale - 1.0) > 0.005:
                lay = lay.resize((int(lay.width * scale), int(lay.height * scale)), Image.BILINEAR)
            if alpha < 255:
                lay = lay.copy()
                al = lay.getchannel("A").point(lambda v: int(v * alpha / 255))
                lay.putalpha(al)
            x = (W - lay.width) // 2
            y = 1462 - lay.height
            im.paste(lay, (x, y), lay)
            break


def draw_flash(im, t):
    for tf, kind, strength, frames in FLASHES:
        dt = t - tf
        if 0 <= dt < frames / FPS:
            k = math.exp(-dt / (frames / FPS * 0.32))
            alpha = int(255 * strength * k)
            if alpha > 0:
                lay = Image.new("RGBA", (W, H), (255, 250, 240, alpha))
                im.paste(lay, (0, 0), lay)


def draw_title(im, t):
    text, t0, t1 = TITLE
    if t < t0:
        return
    k = min(1.0, (t - t0) / 0.45)
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    d.rectangle([0, 0, W, H], fill=(6, 5, 8, int(150 * k)))
    f1 = ImageFont.truetype(FONT, 104)
    f2 = ImageFont.truetype(FONT, 46)
    lines = ["THE LOCKBOX", "UNDER THE", "SUNDIAL"]
    y = 700
    for ln in lines:
        x = (W - f1.getlength(ln)) / 2
        d.text((x + 3, y + 5), ln, font=f1, fill=(0, 0, 0, int(180 * k)),
               stroke_width=9, stroke_fill=(0, 0, 0, int(180 * k)))
        d.text((x, y), ln, font=f1, fill=(255, 248, 236, int(255 * k)),
               stroke_width=8, stroke_fill=(10, 8, 12, int(255 * k)))
        y += 116
    sub = "A DESERT SHORT"
    x = (W - f2.getlength(sub)) / 2
    d.text((x, y + 34), sub, font=f2, fill=(240, 205, 150, int(230 * k)),
           stroke_width=5, stroke_fill=(10, 8, 12, int(200 * k)))
    im.paste(lay, (0, 0), lay)


def render(t):
    shot = still_for(t)
    im = crop_frame(shot, t)
    a = apply_grade(im, shot, t)
    out = Image.fromarray((a * 255 + 0.5).astype(np.uint8))
    draw_flash(out, t)
    draw_subtitles(out, t)
    draw_title(out, t)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--still", nargs="*", type=float)
    ap.add_argument("--out", default=os.path.join(OUT_DIR, "the-lockbox-under-the-sundial.mp4"))
    ap.add_argument("--start", type=float, default=0.0)
    ap.add_argument("--end", type=float, default=None)
    ap.add_argument("--crf", default="20")
    ap.add_argument("--audio", default=os.path.join(ROOT, "audio", "mix.wav"))
    args = ap.parse_args()

    if args.still:
        for t in args.still:
            im = render(t)
            p = os.path.join(ROOT, "render", f"still_{t:05.2f}.png")
            im.save(p)
            print(p)
        return

    end = args.end if args.end is not None else DUR
    f0 = int(round(args.start * FPS))
    f1 = int(round(min(end, DUR) * FPS))
    cmd = [FFMPEG, "-hide_banner", "-loglevel", "error", "-y",
           "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
           "-i", args.audio,
           "-map", "0:v:0", "-map", "1:a:0",
           "-c:v", "libx264", "-preset", "fast", "-crf", str(args.crf),
           "-pix_fmt", "yuv420p", "-profile:v", "high", "-level", "4.1",
           "-x264-params", "keyint=60:min-keyint=30",
           "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
           "-shortest", "-movflags", "+faststart", args.out]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    try:
        for i in range(f0, f1):
            t = i / FPS
            frame = render(t)
            proc.stdin.write(frame.tobytes())
            if i % 150 == 0:
                print(f"  frame {i}/{f1}  t={t:5.2f}s", flush=True)
    finally:
        if proc.stdin:
            proc.stdin.close()
        proc.wait()
    print("wrote", args.out, os.path.getsize(args.out) // 1024, "kB")


if __name__ == "__main__":
    main()
