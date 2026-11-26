#!/usr/bin/env python3
"""Poster / thumbnail: the flare keyframe with the title lock-up."""
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "render", "derived", "s10_blaze.jpg")
OUT = os.path.join(ROOT, "out", "poster.jpg")
FONT = "/home/user/fonts/Anton-Regular.ttf"
W, H = 1080, 1920

im = Image.open(SRC).convert("RGB").resize((W, H), Image.LANCZOS)
a = np.asarray(im, dtype=np.float32) / 255.0
y = np.linspace(0, 1, H, dtype=np.float32)[:, None, None]
a = a * (1 - 0.55 * np.clip((y - 0.55) / 0.45, 0, 1) ** 1.2)          # foot into shadow
a = a * (1 - 0.25 * np.clip((0.35 - y) / 0.35, 0, 1) ** 1.5)
im = Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8))

d = ImageDraw.Draw(im)
f1 = ImageFont.truetype(FONT, 112)
f2 = ImageFont.truetype(FONT, 44)
lines = ["THE LOCKBOX", "UNDER THE", "SUNDIAL"]
yy = 1215
for ln in lines:
    x = (W - f1.getlength(ln)) / 2
    d.text((x + 3, yy + 5), ln, font=f1, fill=(0, 0, 0, 170), stroke_width=9, stroke_fill=(0, 0, 0, 170))
    d.text((x, yy), ln, font=f1, fill=(255, 250, 240), stroke_width=8, stroke_fill=(10, 8, 12))
    yy += 124
sub = "108 SCRATCHES.  ONE RULE."
x = (W - f2.getlength(sub)) / 2
d.text((x, yy + 26), sub, font=f2, fill=(247, 216, 160), stroke_width=5, stroke_fill=(10, 8, 12))
im.save(OUT, quality=92)
print("wrote", OUT)
