#!/usr/bin/env python3
"""Frame renderer for the fully animated cut.

  python3 build/render_vector.py --still 12.5          # one PNG
  python3 build/render_vector.py --sheet 20            # contact sheet
  python3 build/render_vector.py --render              # the whole film
"""
import argparse
import math
import os
import shutil
import subprocess
import sys
import tempfile
import time
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "vector"))

from engine import W, H  # noqa: E402
import shots_vector as SV  # noqa: E402
from story import Subs, flash, vignette  # noqa: E402

ROOT = os.path.dirname(HERE)
FFMPEG = "/home/user/tools/ffmpeg"
FPS = 30
DUR = 66.57


def shot_for(t):
    for s in SV.SHOTS:
        if s.t0 <= t < s.t1:
            return s
    return SV.SHOTS[-1]


def build_svg(t):
    shot = shot_for(t)
    sc, light, cam = shot.render(t)
    # screen-space grade: vignette, flash, subtitles
    vignette(sc, 0.40)
    for ft, k in SV.FLASHES:
        d = t - ft
        if 0 <= d < 0.45:
            flash(sc, k * (1 - d / 0.45) ** 2)
    sub = "" if t >= SV.TITLE_AT else SV.SUBS.svg(t)
    title = SV.SUBS.title_svg(t, SV.TITLE_AT) if t >= SV.TITLE_AT else ""
    sc.over(sub + title)
    return sc.svg("")


def _write_frame(args):
    idx, t, outdir = args
    svg = build_svg(t)
    path = os.path.join(outdir, f"f_{idx:05d}.svg")
    with open(path, "w") as f:
        f.write(svg)
    return path


def frame_times(start=0.0, end=DUR, fps=FPS):
    n = int(round((end - start) * fps))
    return [start + i / fps for i in range(n)]


def encode_frames(times, out_path, audio=None, crf=20, preset="fast", jobs=2, keep=False):
    tmp = tempfile.mkdtemp(prefix="lockbox_")
    try:
        args = [(i, t, tmp) for i, t in enumerate(times)]
        t0 = time.time()
        with Pool(jobs) as pool:
            for k, _ in enumerate(pool.imap_unordered(_write_frame, args, chunksize=8)):
                if k % 60 == 0:
                    print(f"  svg {k}/{len(times)}  {time.time()-t0:.1f}s", flush=True)
        print(f"  built {len(times)} svg in {time.time()-t0:.1f}s", flush=True)
        cmd = [FFMPEG, "-hide_banner", "-loglevel", "error", "-y",
               "-framerate", str(FPS), "-i", os.path.join(tmp, "f_%05d.svg")]
        if audio:
            cmd += ["-i", audio]
        cmd += ["-c:v", "libx264", "-preset", preset, "-crf", str(crf), "-pix_fmt", "yuv420p",
                "-profile:v", "high", "-level", "4.1", "-x264-params", "keyint=60:min-keyint=30",
                "-vf", "noise=alls=3:allf=t+u"]
        if audio:
            cmd += ["-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-shortest"]
        cmd += ["-movflags", "+faststart", out_path]
        print("  encoding...", flush=True)
        subprocess.run(cmd, check=True)
    finally:
        if not keep:
            shutil.rmtree(tmp, ignore_errors=True)


def still(t, out):
    svg = build_svg(t)
    open("/tmp/_still.svg", "w").write(svg)
    subprocess.run([FFMPEG, "-hide_banner", "-loglevel", "error", "-y", "-i", "/tmp/_still.svg",
                    "-frames:v", "1", out], check=True)
    return out


def sheet(times, out, cols=5):
    tmp = tempfile.mkdtemp(prefix="sheet_")
    paths = []
    for i, t in enumerate(times):
        p = os.path.join(tmp, f"s_{i:02d}.png")
        still(t, p)
        paths.append(p)
    rows = math.ceil(len(paths) / cols)
    cmd = [FFMPEG, "-hide_banner", "-loglevel", "error", "-y"]
    for p in paths:
        cmd += ["-i", p]
    filt = "".join(f"[{i}:v]scale=324:576[v{i}];" for i in range(len(paths)))
    layout = "|".join(f"{(i % cols) * 324}_{(i // cols) * 576}" for i in range(len(paths)))
    filt += "".join(f"[v{i}]" for i in range(len(paths)))
    filt += f"xstack=inputs={len(paths)}:layout={layout}:fill=black[out]"
    cmd += ["-filter_complex", filt, "-map", "[out]", "-frames:v", "1", out]
    subprocess.run(cmd, check=True)
    shutil.rmtree(tmp, ignore_errors=True)
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--still", type=float)
    ap.add_argument("--sheet", type=int, default=0)
    ap.add_argument("--render", action="store_true")
    ap.add_argument("--start", type=float, default=0.0)
    ap.add_argument("--end", type=float, default=DUR)
    ap.add_argument("--out", default=os.path.join(ROOT, "out", "the-lockbox-under-the-sundial.mp4"))
    ap.add_argument("--audio", default=os.path.join(ROOT, "audio", "mix.wav"))
    ap.add_argument("--crf", type=int, default=20)
    ap.add_argument("--jobs", type=int, default=2)
    a = ap.parse_args()

    if a.still is not None:
        print(still(a.still, "/tmp/still.png"))
    elif a.sheet:
        ts = [a.start + (a.end - a.start) * i / (a.sheet - 1) for i in range(a.sheet)]
        print(sheet(ts, os.path.join(ROOT, "render", "qa", "sheet.jpg")))
    elif a.render:
        times = frame_times(a.start, a.end)
        audio = a.audio if os.path.exists(a.audio) else None
        encode_frames(times, a.out, audio=audio, crf=a.crf, jobs=a.jobs)
        print("wrote", a.out)
