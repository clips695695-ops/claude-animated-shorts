# The Lockbox Under the Sundial

A 66.6 s vertical short (1080 × 1920, 30 fps) in the "stylised 3D desert + expressive 2D
cel-shaded characters" style — hook, two clues, a rule broken at 2:30 a.m., and a town that
wakes up erased.

**Deliverable:** `out/the-lockbox-under-the-sundial.mp4` — 66.57 s, 1080 × 1920, 30 fps,
H.264 High CRF 20, AAC 192 kbps 48 kHz, −14.2 LUFS / LRA 1.9, subtitles burned in.
Poster/thumbnail: `out/poster.jpg`. Frame grid from the finished cut: `render/qa/contact.jpg`.

**Everything in the picture is drawn from scratch, frame by frame.** There is not a single
photograph, generated still, or camera pan over a still in it: no `generate_image` output, no
Ken Burns move. Each of the 1,997 frames is built as vector geometry — a perspective camera in
metres, flat-shaded polygons with a three-tone cel ramp, near-plane clipping, an articulated
2D character rig, and a sky that shifts continuously — then rasterised and encoded.

| file | what it is |
|---|---|
| `SCRIPT.md` | final narration, beat sheet, frame-accurate story anchors, craft notes |
| `PROMPTS.md` | paste-ready scene pack (kept for anyone regenerating the look in a video model) |
| `cues.md` | sound cue sheet, levels, loudness measurements |
| `subtitles.srt` | 74 subtitle cards, timed to the voice (frame-accurate) |
| `data/timeline.json` | word / chunk / beat timings — the single source of truth for picture *and* sound |
| `data/anchors.json` | the story anchors every cut and SFX is keyed to |
| `build/align.py` | fits the VO clips to the target runtime and aligns words to speech |
| `build/make_audio.py` | the whole soundtrack, synthesised from scratch |
| `build/render_vector.py` | the renderer: frames → SVG → ffmpeg, plus `--still` / `--sheet` look checks |
| `build/vector/engine.py` | camera, near-plane clipping, cel shading, painter's sort, SVG emit |
| `build/vector/rig.py` | the character rig: skeleton, walk/creep/point/laugh/strain clips, faces |
| `build/vector/world.py` | sky, sun, ring of light, dunes, ring-built town, palms, dial, lockbox |
| `build/vector/story.py` | palettes, subtitle burn-in, vignette, crowds, framing helpers |
| `build/vector/shots_vector.py` | the 18 shots: camera keys, light state, choreography |
| `render/qa/contact.jpg` | 36 upscaled frames from the delivered master |

## Rebuild

```bash
# 1. timings + subtitles      (reads audio/vo/beat*.mp3)
python3 build/align.py
# 2. soundtrack               (reads data/timeline.json)
python3 build/make_audio.py
ffmpeg -i audio/mix_premaster.wav -af loudnorm=I=-14:TP=-1.5:LRA=9 audio/mix.wav
# 3. picture — 1,997 frames, ~7 min on 2 cores
python3 build/render_vector.py --render
```

Look checks: `python3 build/render_vector.py --still 43.9` renders one frame to `/tmp/still.png`;
`--sheet 18 --start 1.5 --end 65` tiles the whole film into `render/qa/sheet.jpg`.
`--start / --end` render a slice. The renderer needs `ffmpeg` built with librsvg (the
`imageio-ffmpeg` wheel is) and the Anton font installed for the subtitle burn-in.

## How it is put together

- **One clock.** `build/align.py` writes `data/timeline.json`; the picture, the subtitles and
  every sound event read the same file. Changing a word moves the cut, the card and the cue
  together — nothing can drift. The narration was recorded in five beat clips; the script
  detects voiced runs and a small dynamic-programming pass assigns the known words to them by
  syllable weight, giving word-level times without a speech recogniser. A +3 % tempo fit lands
  the read at 182 wpm over 66.57 s.
- **A real camera.** `Cam` is a perspective camera in metres (position, target, vertical fov,
  roll). Every shot is a keyframed move through that camera, eased with a smootherstep, so
  geometry is re-projected — not cropped — on every frame. Because the frame is 9:16 the
  horizontal field is only ~20° wide, so actor shots are aimed with `cam_for()`, which orbits a
  subject and points at its centre.
- **Cel shading in code.** Normals are dotted with the sun; the result picks one of three tones
  (lit / mid / shadow) and is then pulled toward the horizon colour by distance. Up-facing
  surfaces use `|n·l|` so winding order can never flip a floor into shadow. Shadows take a warm
  bounce from the sand instead of going grey, and each light state also carries a gain and a
  tint, which is how night actually goes dark.
- **The world is procedural.** The town is four rings of houses at 20 / 29.5 / 39.5 / 50 m with
  ring roads and radial spokes between them; dunes are a shaded heightfield ring; palm fronds
  are leaf shapes that sway with time; the dial is a stone wheel with a turning gnomon, rim
  blocks and engraved hour ticks, and the sealed iron box sits on the sand at its foot.
- **Characters are rigs, not pictures.** A figure is a skeleton — hip → knee → ankle,
  shoulder → elbow → wrist, spine, neck, head — posed in degrees and drawn as tapered limb
  silhouettes with a capped ink outline. Walk, creep, point, laugh, strain, sit-up and idle are
  pure functions of time, so feet plant, knees bend and arms counter-swing every frame. Faces
  blink on their own cycles, eyes track and mouths shape.
- **The ring of light** is a circle hung in the world at (0, 560, −1300) with a 400 m radius, so
  tilting up actually finds it in the sky. It dims through the second beat and blazes on the
  twist, with layered strokes, a bloom and light rays.
- **Grade.** Per-frame vignette, flash frames on the flare / wake / 109-scratch reveal, and a
  light temporal grain in the encoder (`noise=alls=3:allf=t+u`).
- **Subtitles.** Burned in as SVG text with Anton: white, 11 px black stroke, centred at
  y 1462, ≤3 words a card, popped with a decaying scale on each beat.

## Notes

- Narration is the user-selected synthetic voice (`voice-00`), 182 wpm after the tempo fit.
- Music, wind, sand and every SFX are synthesised in `numpy` — no sample libraries, so the
  short is clear of licensing questions.
- This cut replaces an earlier still-based assembly. That version's keyframe generator,
  camera-crop renderer and generated stills have been removed: shipping them alongside a
  project whose whole point is drawn animation would only invite confusion. `git show 78cb08c`
  still has them if anyone wants the historical method.
