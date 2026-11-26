# The Lockbox Under the Sundial

A 66.6 s vertical short (1080 × 1920, 30 fps) in the "stylised 3D desert + expressive 2D
cel-shaded characters" style — hook, two clues, a rule broken at 2:30 a.m., and a town that
wakes up erased.

**Deliverable:** `out/the-lockbox-under-the-sundial.mp4` — 66.57 s, 1080 × 1920, 30 fps,
H.264 High CRF 20 (44 MB), AAC 192 kbps, −14.2 LUFS / −1.4 dBTP, subtitles burned in.
Poster/thumbnail: `out/poster.jpg`. Contact sheet of the finished cut: `render/qa/contact.jpg`.

The WAV stems are deliberately **not** committed (≈80 MB, all synthesised): run
`build/make_audio.py` then the one-line `loudnorm` in `cues.md` to get `audio/mix.wav` back.
The five derived keyframes are stored as JPEG q95 (`render/derived/`), which is visually
identical to the PNGs they were rendered from and keeps the repo light.

| file | what it is |
|---|---|
| `SCRIPT.md` | final narration, beat sheet, frame-accurate story anchors, craft notes |
| `PROMPTS.md` | paste-ready scene-by-scene pack for video generators (keyframe + motion + camera + negative prompt), voice direction, subtitle spec |
| `cues.md` | sound cue sheet, levels, loudness measurements |
| `subtitles.srt` | 58 subtitle cards, timed to the voice (frame-accurate) |
| `subtitles.txt` | plain list of the same cards with timecodes, for descriptions/QA |
| `data/timeline.json` | word / chunk / beat timings — the single source of truth for picture *and* sound |
| `data/anchors.json` | the story anchors every cut and SFX is keyed to |
| `build/align.py` | fits the VO clips to the target runtime and aligns words to speech |
| `build/make_derived.py` | builds the keyframes that are made *from* the art (flare, plain, haze, gouge, portrait) |
| `build/shots.py` | the shot plan: file, timecode, camera keys, grade, effects |
| `build/render.py` | the renderer: camera moves, grade, grain, subtitles, end card → ffmpeg |
| `build/make_audio.py` | the whole soundtrack, synthesised from scratch |
| `../../assets/shots/` | the ten generated keyframes (see "Art" below) |

## Rebuild

```bash
# 1. timings + subtitles      (reads audio/vo/beat*.mp3)
python3 build/align.py
# 2. soundtrack               (reads data/timeline.json)
python3 build/make_audio.py
ffmpeg -i audio/mix_premaster.wav -af loudnorm=I=-14:TP=-1.5:LRA=9 audio/mix.wav
# 3. derived keyframes
python3 build/make_derived.py
# 4. picture                  (~20 min at 1080p on 2 cores)
python3 build/render.py
```

`python3 build/render.py --still 44.0 21.5` renders single frames to `render/` for look
checks; `--start 30 --end 36` renders a slice.

## How it is put together

- **One clock.** `build/align.py` writes `data/timeline.json`; the picture, the subtitles
  and every sound event read the same file. Changing a word moves the cut, the card and the
  cue together — nothing can drift.
- **Timing from the voice.** The narration was recorded in five beat clips. The script then
  detects voiced runs, and a small dynamic-programming pass assigns the known word list to
  those runs by syllable weight, which gives word-level times without a speech recogniser.
  A +3 % tempo fit lands the read at 182 wpm and 66.57 s.
- **Camera.** Every shot is a crop through a 2160 × 3840 source: position, zoom and roll are
  keyframed and eased with a smootherstep, so nothing is ever a static hold; punch words add
  a decaying two-axis shake.
- **Look.** Per-shot grade (saturation, contrast, lift, warm/cool bias), radial vignette, a
  whisper of grain, white flashes on the flare and the reveal, and true bloom only on the
  ring of light.
- **Subtitles.** Burned in with Anton, 92 px, white with a 9 px black stroke and a soft
  shadow, 2–4 words a card, popped with a 4-frame scale so they land with the beat.

## Art

Ten keyframes were generated for this short (`assets/shots/`, `assets/characters/`), plus a
character sheet used as the reference for every shot the carrier appears in. Five beats are
built from that art rather than generated fresh (`build/make_derived.py`):

| derived | from | why |
|---|---|---|
| `s10_blaze` | the night sky ring | the flare is the same ring, blooming |
| `s11_wake` | drawn dawn plain + the character sheet figure | "alone in open sand" needs an empty plain |
| `s15_empty` | drawn dawn plain | "the oasis is gone" |
| `s12_circle` | the plaza crowd | same crowd, town drowned in morning dust |
| `s13_109` | the 108-scratch macro | one fresh gouge added, warm morning light |
| `s05_portrait` | the character sheet close-up | the "he notices" insert |
| `s16_rule` | the hook lockbox | the final line lands on the box itself |

Swap any of them for a photographed keyframe by pointing `build/shots.py` at the new file —
the camera, grade and cut stay as they are.

## Notes

- Narration is the user-selected synthetic voice (`voice-00`), 177 wpm as read.
- The film has no on-screen text except the subtitles and the 1.6 s end card; the title never
  eats the hook.
- Music, wind, sand and every SFX are synthesised in `numpy` — no sample libraries, so the
  short is clear of licensing questions.
