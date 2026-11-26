#!/usr/bin/env python3
"""Word/sentence alignment for the narration without a speech recogniser.

The VO is recorded one clip per story beat. Inside each clip we
  1. tempo-fit the clip so the whole read lands on the target runtime,
  2. find voiced runs (10 ms RMS, relative threshold, gap merge),
  3. distribute the known word list across the voiced time by syllable weight
     (pauses therefore fall between words, not inside them),
  4. emit word timings, sentence timings, subtitle chunks (.srt), and the
     beat timeline used by the picture.

Run:  python3 build/align.py
"""
import json
import os
import subprocess
import wave

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SR = 48000
TEMPO = 1.03          # 177 wpm -> 182 wpm, whole read ~65 s (§ brief: brisk, 175-185)
LEAD_IN = 0.30        # silence before the first word
BEAT_GAP = 0.22       # silence between beats
TAIL = 1.9            # end card after the last word
FFMPEG = "/home/user/tools/ffmpeg"

# --- script (single source of truth for voice + subtitles + shot anchors) -----
BEATS = [
    ("There's a lockbox under a sundial in the middle of town, "
     "and nobody's allowed to turn it backward. "
     "The oasis is built in rings around that stone dial, box sealed at its base."),
    ("One rule keeps everyone alive: never turn the dial backward. "
     "And high above the dunes, that faint ring of light in the sky "
     "gets a little dimmer every year."),
    ("But a water carrier notices two weird things. "
     "Around the keyhole: a hundred and eight tiny scratches. "
     "And a settlers' tablet showing a man with his exact eyes."),
    ("So when his friends dare him to prove he isn't scared, he can't say no. "
     "At two-thirty in the morning, during a guard swap, he sneaks to the dial. "
     "He twists it backward once. Nothing. Just a faint scratch. "
     "Then the ring of light blazes brighter than ever."),
    ("Next morning he wakes up in open sand. The oasis is gone. The buildings are gone. "
     "The whole town stands in a circle around the dial, staring at it "
     "like they've never seen it before. Around the keyhole: a hundred and nine scratches. "
     "Then his dad steps out of the crowd. 'Nobody turns it back. We'll build our town right.'"),
]


def syllables(word: str) -> int:
    """Rough syllable count, good enough for rate-proportional timing."""
    w = "".join(c for c in word.lower() if c.isalpha() or c == "'")
    if not w:
        return 1
    w = w.replace("'", "")
    groups = 0
    prev_vowel = False
    for ch in w:
        is_v = ch in "aeiouy"
        if is_v and not prev_vowel:
            groups += 1
        prev_vowel = is_v
    if w.endswith("e") and not w.endswith(("le", "ee", "ye")) and groups > 1:
        groups -= 1
    return max(1, groups)


def read_wav(path):
    with wave.open(path) as w:
        assert w.getframerate() == SR, w.getframerate()
        a = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16)
    return a.astype(np.float32) / 32768.0


def voiced_runs(a, hop=0.01, thr_below_peak=32.0, min_gap=0.09, min_run=0.05):
    """Return [(start_s, end_s)] of voiced spans."""
    n = int(len(a) / SR / hop)
    frames = a[: n * int(hop * SR)].reshape(n, int(hop * SR))
    db = 20 * np.log10(np.sqrt((frames ** 2).mean(1)) + 1e-9)
    thr = max(np.percentile(db, 95) - thr_below_peak, -60.0)
    mask = db > thr
    runs, start = [], None
    for i, v in enumerate(mask):
        if v and start is None:
            start = i
        elif not v and start is not None:
            runs.append([start * hop, i * hop])
            start = None
    if start is not None:
        runs.append([start * hop, n * hop])
    # merge short gaps
    merged = []
    for r in runs:
        if merged and r[0] - merged[-1][1] < min_gap:
            merged[-1][1] = r[1]
        else:
            merged.append(r)
    merged = [r for r in merged if r[1] - r[0] >= min_run]
    # trim leading/trailing silence inside runs to the first/last loud frame
    return merged


def fit_clip(src, dst):
    subprocess.run([FFMPEG, "-hide_banner", "-loglevel", "error", "-y", "-i", src,
                    "-filter:a", f"atempo={TEMPO}", "-ar", str(SR), "-ac", "1", dst],
                   check=True)


def align_clip(path, text):
    """Place the known word list on the detected voiced runs with a DP that keeps
    each word block's syllable weight proportional to its run's duration."""
    words = text.split()
    a = read_wav(path)
    dur = len(a) / SR
    runs = voiced_runs(a)
    t0, t1 = runs[0][0], runs[-1][1]
    total_voiced = sum(e - s for s, e in runs)
    weights = [syllables(w) for w in words]
    W = sum(weights)
    rate = total_voiced / W                      # seconds of speech per syllable
    N, M = len(words), len(runs)
    pre = [0]
    for w in weights:
        pre.append(pre[-1] + w)

    BIG = 1e18
    INF = float("inf")
    cost = [[BIG] * (N + 1) for _ in range(M + 1)]
    back = [[None] * (N + 1) for _ in range(M + 1)]
    cost[0][0] = 0.0
    for r in range(1, M + 1):
        D = runs[r - 1][1] - runs[r - 1][0]
        target = D / rate
        for j in range(N + 1):
            best, arg = cost[r - 1][j] + (0.35 if j < N else 0.0), j   # empty run
            for k in range(j):                                       # words[k:j] -> run r
                if cost[r - 1][k] >= BIG:
                    continue
                mism = (pre[j] - pre[k] - target) ** 2
                c = cost[r - 1][k] + mism
                if c < best:
                    best, arg = c, k
            cost[r][j] = best
            back[r][j] = arg
    # backtrack from all words placed after the last run
    j = N
    blocks = []
    for r in range(M, 0, -1):
        k = back[r][j]
        blocks.append((k, j, r - 1))
        j = k
    blocks.reverse()

    out = []
    for k, j, r in blocks:
        if j <= k:
            continue
        rs, re = runs[r]
        wsum = sum(weights[k:j]) or 1
        t = rs
        for idx in range(k, j):
            share = weights[idx] / wsum * (re - rs)
            out.append({"w": words[idx], "s": round(t, 3), "e": round(t + share, 3)})
            t += share
    if len(out) < N:                                            # safety net
        for idx in range(len(out), N):
            out.append({"w": words[idx], "s": round(t1, 3), "e": round(t1, 3)})
    return {"dur": round(dur, 3), "speech": [round(t0, 3), round(t1, 3)], "words": out}


def main():
    wav_dir = os.path.join(ROOT, "audio", "vo")
    data_dir = os.path.join(ROOT, "data")
    os.makedirs(data_dir, exist_ok=True)
    os.makedirs(wav_dir, exist_ok=True)

    clips, t = [], LEAD_IN
    for i, text in enumerate(BEATS, start=1):
        raw = os.path.join(wav_dir, f"beat{i}.mp3")
        fitted = os.path.join(wav_dir, f"beat{i}_fit.wav")
        fit_clip(raw, fitted)
        info = align_clip(fitted, text)
        # trim the clip to speech and place it on the master timeline
        clip_len = info["speech"][1] - info["speech"][0]
        for wd in info["words"]:
            wd["s"] = round(t + wd["s"] - info["speech"][0], 3)
            wd["e"] = round(t + wd["e"] - info["speech"][0], 3)
        clips.append({"beat": i, "file": fitted, "src_offset": info["speech"][0],
                      "start": round(t, 3), "end": round(t + clip_len, 3),
                      "text": text, "words": info["words"]})
        t += clip_len + BEAT_GAP

    total = round(clips[-1]["end"] + TAIL, 3)
    words = [w for c in clips for w in c["words"]]

    # ---- subtitle chunks: 2-4 words, never across a sentence boundary -------
    FUNC = {"a", "an", "the", "and", "of", "to", "his", "her", "in", "on", "at", "with",
            "by", "for", "that", "this", "is", "was", "it", "he", "she", "their", "our"}
    chunks = []
    for c in clips:
        ws = c["words"]
        sents, cur = [], []
        for w in ws:
            cur.append(w)
            if w["w"][-1] in ".?!:":
                sents.append(cur)
                cur = []
        if cur:
            sents.append(cur)
        for sent in sents:
            groups, i = [], 0
            while i < len(sent):
                k = min(3, len(sent) - i)
                while (k < len(sent) - i and k < 3
                       and sent[i + k - 1]["w"].lower().strip(".,:?!'\"") in FUNC):
                    k += 1
                groups.append(sent[i:i + k])
                i += k
            if (len(groups) > 1 and len(groups[-1]) == 1
                    and len(groups[-2]) < 3):                 # avoid a lonely last word
                groups[-2] = groups[-2] + groups[-1]
                groups.pop()
            for grp in groups:
                chunks.append({"text": " ".join(w["w"] for w in grp),
                               "s": max(0.0, grp[0]["s"] - 0.06),
                               "e": grp[-1]["e"] + 0.16})
    last_end = 0.0
    for a, b in zip(chunks, chunks[1:]):
        a["e"] = min(a["e"], b["s"] - 0.04)
        a["s"] = max(a["s"], last_end + 0.02)
        a["e"] = max(a["e"], a["s"] + 0.30)
        last_end = a["e"]
    chunks[-1]["s"] = max(chunks[-1]["s"], last_end + 0.02)

    def ts(x):
        h = int(x // 3600); m = int(x % 3600 // 60); s = x % 60
        return f"{h:02d}:{m:02d}:{s:06.3f}".replace(".", ",")

    srt = []
    for i, ch in enumerate(chunks, 1):
        srt.append(f"{i}\n{ts(ch['s'])} --> {ts(ch['e'])}\n{ch['text']}\n")
    with open(os.path.join(ROOT, "subtitles.srt"), "w") as f:
        f.write("\n".join(srt))

    out = {"tempo": TEMPO, "duration": total, "clips": clips,
           "words": words, "chunks": chunks}
    with open(os.path.join(data_dir, "timeline.json"), "w") as f:
        json.dump(out, f, indent=1)

    print(f"total {total:.2f}s  words {len(words)}  chunks {len(chunks)}")
    for c in clips:
        print(f"  beat{c['beat']}: {c['start']:.2f}-{c['end']:.2f}  ({c['end']-c['start']:.2f}s)")


if __name__ == "__main__":
    main()
