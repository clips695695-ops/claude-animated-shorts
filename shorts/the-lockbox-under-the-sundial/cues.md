# Sound — cue sheet and mix notes

Everything is original and synthesised in `build/make_audio.py` (no samples, no library
music). 48 kHz stereo, 3,195,360 samples = 66.57 s, exactly the picture length.

## Files

| file | what |
|---|---|
| `audio/stem_voice.wav` | narration, placed from `audio/vo/beat{1..5}_fit.wav` |
| `audio/stem_music.wav` | drone, pad, oud plucks, pulse, ticking (post-duck) |
| `audio/stem_sfx.wav` | metal, ticks, whooshes, footsteps, chime, riser |
| `audio/stem_amb.wav` | wind, blown sand, desert rumble |
| `audio/mix_premaster.wav` | sum before loudness normalisation (peak −1.0 dBFS) |
| `audio/mix.wav` | final: **−14 LUFS integrated, true peak −1.5 dBTP** (YouTube/Shorts target) — regenerate, not committed |

Measured (ffmpeg `loudnorm`, dynamic): input −14.3 LUFS / −1.0 dBTP → output −14.2 LUFS /
−1.5 dBTP. No clipped samples. Voice sits 6–7 dB RMS above the bed everywhere; the widest
gap in the film (the empty desert) is the quietest bed point.

## Score — original, D Phrygian, 92 bpm (one beat = 0.652 s)

| time | section | what plays |
|---|---|---|
| 0.0–6.1 | hook | D2+A2+D3 drone, sparse oud motif (D4 F4 Eb4 D4), wind only |
| 6.1 | pull-back | whoosh, motif settles, drone breathes |
| 10.0–19.8 | the rule | pad (D3 F3 A3) enters, soft heartbeat pulse on the 92 bpm grid |
| 14.55 | sky ring | high shimmer thins out; pad brightens slightly, then decays |
| 19.8–30.3 | the clues | pad moves to D3/Eb/A3; woodblock 8ths from 24.4; plucks double-time on "a hundred and eight" |
| 30.3–38.7 | the bet | pad to D3/F3/Bb3, more pulse, plucks in the dare and the sneak |
| 36.2–40.4 | into the twist | high string swell (D4/Eb4/A4) over 3.4 s, ticking stops |
| **40.52** | **"Nothing."** | **score drops to a whisper for 0.7 s — wind only** |
| 42.2–43.45 | riser | filtered noise sweep 500 Hz → 6 kHz, pulling into the flare |
| **43.45** | **the ring blazes** | chime cluster (D6, A6, F7) + whoosh + bright pad, pulse returns at 43.3 |
| 46.0 | reset | pad thins to hollow D3/Eb/A3, pulse gone, single plucks with long reverb |
| 58.83 | 109th scratch | low Eb against D — the "wrong" note, 3.2 s |
| 60.5 | the father | warm pad (D3 F3 Bb3 C4) opens under the last two lines |
| 62.2 | last line | low D+A hit, everything rings out under the title card |
| 66.57 | end | tail cut with the picture |

## SFX events

| time | cue | level |
|---|---|---|
| continuous | wind bed (two decorrelated noise streams, 4 LFOs) | −17.5 dBFS peak |
| continuous | sand rustle (high-passed noise, grain gated) | −28 dBFS |
| 34.7–37.5 | sneaking footsteps in sand (6 steps, pan follows him) | −30 dBFS |
| 35.8–37.5 | guard-swap metal clatter (3 short scrapes) + spear butt | −32 dBFS |
| 38.73+0.45 | **metal scratch + click** as he twists it backward | −20 dBFS |
| 41.43 | second, fainter scratch on "Just a faint scratch" | −26 dBFS |
| 40.62 | single low woodblock on "Nothing." | −30 dBFS |
| 24.4–26.0 | keyhole tick cluster (~14/s, quiet) | −33 dBFS |
| 58.7–60.1 | keyhole tick cluster, one fewer, slower | −34 dBFS |
| 43.03 | riser into the flare | −26 dBFS |
| **43.40** | **clean bright chime + whoosh (the flare)** | −9 dBFS peak (loudest SFX) |
| 46.2–47.5 | sand footsteps as he wakes | −30 dBFS |
| cuts | light whooshes on 10 shot changes | −36 dBFS |

## Mix rules applied

- Voice: gain only (no EQ, compression or pitch). −2.0 dBFS peak.
- Music −13.5 dBFS peak / ≈ −25.5 dBFS RMS; SFX −9.0 dBFS peak; ambience −17.5 dBFS peak.
- Sidechain duck: −5.5 dB on music and SFX whenever the voice is speaking (25 ms smoothing),
  ambience −35 % — the wind never fully leaves, so the world stays continuous.
- Reverb: plate-ish convolution on music (34 % wet), short on SFX (22 %), barely on wind (10 %).
- Master: soft-knee limiter at −3 dBFS, then EBU R128 to −14 LUFS / −1.5 dBTP.

## Re-running

```bash
python3 build/align.py        # word/sentence timings -> data/*.json, subtitles.srt
python3 build/make_audio.py   # stems + mix_premaster (uses data/timeline.json)
ffmpeg -i audio/mix_premaster.wav -af loudnorm=I=-14:TP=-1.5:LRA=9 audio/mix.wav
```
Change a word in `build/align.py` and every downstream time updates — picture and sound
both read `data/timeline.json`, so they cannot drift apart.
