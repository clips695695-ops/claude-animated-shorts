# Curing Short — delivery notes

## Deliverables
| what | where |
|---|---|
| Story + research (script, facts, citations) | `SCRIPT.md` (repo root) |
| Remotion project | `proj/src/videos/curing/` (composition `CuringShort`, 2302 frames @ 30 fps = 76.73 s) |
| Narration | `proj/out/voice/voice.wav` + `words.json` (48 kHz, pause-synced) |
| Score + SFX mix | `proj/audio/mix.wav` (+ stems + `cues.md` cue sheet) |
| Final video | `proj/out/curing_final.mp4` (1080x1920 vertical, h264 + AAC) |

## Deviations from the standing rules (flagged)
1. **`--scale 1.3333` (2K, 1440x2560) not used.** This machine has 2 CPU cores and renders the
   WebGL scene through software GL (SwiftShader). Measured cost at full quality: ~35 s/frame;
   a 2K render would need ~24 h and is not feasible in this environment. The picture was
   rendered at 540x960 (`--scale 0.5`, msaa 0, dpr 1, ink outline pass on, lens/DOF pass off,
   bloom+grade+grain+vignette on, shadow 512) in resumable 288-frame chunks
   (`proj/render_chunks.sh`) and upscaled to **1080x1920** with lanczos + light unsharp in the
   mux, keeping the required vertical 9:16 output at Full HD.
2. **FFmpeg**: the system has no `ffmpeg`; the mux uses the npm-shipped
   `proj/node_modules/@ffmpeg-installer/linux-x64/ffmpeg`.
3. **Kenney glTF props were lost** (workspace reset removed `proj/public`); the town/site props
   are procedural stand-ins built in `build.ts` (`kitProxy`), styled to match the ink-outlined look.

## Mix convention (user standard mix)
- voice unchanged (gain only, +1.53 dB master applied to all stems), SFX events placed at
  naive −6 dB relative to the voice stem, music balanced per section ~9.5–12.5 LU under the voice
  ("+3 dB music" convention as interpreted by the repo template).
- Master: −15.0 LUFS integrated, true peak −1.2 dBTP, LRA 2.7 (own BS.1770 meter + ffmpeg ebur128
  cross-check in `proj/audio/cues.md`).

## FINAL DELIVERABLE
- **proj/out/curing_final.mp4** — 76.76 s (voice 76.44 s + tail), 1080×1920 (9:16) h264 crf 21 + AAC 48 kHz stereo, 212 MB. Rendered: 2,302 frames in 8 chunks (remotion 4.0.547, react 18.3.1, swangle, ink outlines + bloom/grade/grain/vignette/chroma), concat -c copy, lanczos+unsharp upscale from 540×960, muxed with proj/out/mix.wav (-15.0 LUFS / -1.2 dBTP; music +3 dB / SFX −6 dB / voice unchanged per standing rule).
- Scripts: proj/audio/{timeline,music,sfx,mix}.py + mux.sh (reproducible). Audio cues: proj/out/cues.md.
