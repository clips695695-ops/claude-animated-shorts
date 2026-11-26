# Production prompt pack — "The Lockbox Under the Sundial"

A ~66 s vertical (9:16) short in the **stylised 3D environment + expressive 2D
cel-shaded characters** style. Everything here is paste-ready for a text-to-video or
image-to-video model (Veo 3.x, Sora, Kling 2.x, Runway Gen-4, Hailuo, Pika), and it is
also the exact plan the delivered MP4 was built from.

How to use:
1. Generate each **KEYFRAME** prompt as a 9:16 still (or use the stills in
   `../../assets/shots/`).
2. Feed that still to the video model with the matching **MOTION** prompt
   (image-to-video gives far better continuity than text-to-video).
3. Cut on the timecodes in `SCRIPT.md`; the beat sheet in this file gives the exact
   in/out points that match the narration.
4. Burn the subtitles from `subtitles.srt` (style spec at the bottom).
5. Mix the sound from `cues.md`.

---

## 0. Global style block — repeat verbatim in every prompt

> Vertical 9:16 cinematic frame, 1080x1920. Stylised 3D environment: chunky hand-painted
> geometry, painterly textures, warm saturated desert palette, bold near-black ink
> accents on silhouettes and creases, cel-shaded hard shadow shapes, high contrast,
> punchy mobile framing, shallow depth of field on close-ups, subtle filmic grade.
> Characters are expressive 2D cel-shaded cartoons composited into that world: bean-shaped
> heads, thin stick-like limbs with ink-dot hands, bold dark plum-black outlines of varying
> weight, flat cel shading with one hard shadow tone and one flat highlight. No text,
> no lettering, no captions, no watermark, no logos.

**Negative prompt** (all shots):
> photorealistic human faces, plastic 3D characters, soft airbrushed shading, thin grey
> lines, washed-out pastel palette, horror gore, modern objects, cars, electric lights,
> power lines, text, subtitles, watermarks, distorted hands, extra fingers, morphing
> faces, flicker, warping architecture.

**Character bible — the water carrier** (use the same wording every time):
> A young desert water carrier, mid-20s, slim, warm tan skin, short black hair under a
> cream head-wrap wound around the skull, sleeveless terracotta tunic, deep teal sash
> knotted at the waist, rolled linen trousers, leather sandals. Signature feature: large
> amber eyes with thick dark upper lids and small bright pupils. Drawn as a 2D cel-shaded
> cartoon with bold dark ink outlines.

**Supporting cast**: three teenage friends (one in a blue tunic, one in green, one in brown,
all with ink-dot eyes and broad cartoon acting); a faceless-robed desert crowd in cream,
ochre, blue and terracotta with head-wraps; two night guards with spears and a lantern.

**The world**: a ring-shaped oasis town of cream, ochre and terracotta mudbrick houses with
flat roofs, radiating lanes, date palms and turquoise irrigation pools, all centred on a
tall carved sandstone sundial; a sealed iron lockbox bolted to its base with a heavy round
padlock. Above everything, a faint pale-gold ring of light hangs in the sky.

---

## 1. Shot pack

Each entry: **beat / timecode → duration**, KEYFRAME (still prompt), MOTION (video prompt),
camera, and the sound cue that lands on it.

### S01 — Cold open on the lockbox · 0.00 → 6.10 · 6.1 s
**KEYFRAME**
> Extreme close-up, camera at knee height: the base of an ancient carved sandstone sundial
> standing on a cracked plinth at golden dawn. A heavy sealed iron lockbox is bolted to the
> plinth, dark and salt-rusted, with a thick padlock whose keyhole is ringed by a hundred
> tiny hairline scratches catching the light. Warm low sun rakes across the iron, long crisp
> shadow, floating dust motes, out-of-focus mudbrick walls behind. Empty — no people.

**MOTION**
> Locked-off macro that creeps forward 4 % over the shot, dust drifting through the light
> beam, a faint heat shimmer on the iron, one slow shadow shift as the sun moves. Nothing
> else moves. 30 fps, no cuts.

**Camera**: slow push, 1.02→1.16 crop, −2° roll. **Sound**: wind bed in, low drone.

### S02 — The town in rings · 6.10 → 10.03 · 3.9 s
**KEYFRAME**
> High aerial three-quarter view of a desert oasis town built as perfect concentric rings:
> rings of mudbrick houses, radiating lanes, a ring of date palms and turquoise irrigation
> pools, all centred on a pale stone sundial in an open circular plaza. Vast orange-gold
> dunes to the frame edges, thin dust haze on the horizon.

**MOTION**
> Drone pull-back: start tight on the sundial plaza, rise and widen to the full ring town in
> one continuous move, ending on the whole settlement inside the dunes. Slight clockwise
> yaw, dust haze deepening with altitude.

**Camera**: 3.0× → 1.0× crop, ease-out, +2.6°→0° roll. **Sound**: whoosh, score opens.

### S03 — The rule, and the townspeople · 10.03 → 14.55 · 4.5 s
**KEYFRAME**
> Eye-level medium-wide across a circular sand-and-flagstone plaza. Townspeople in cream and
> terracotta robes and head-wraps walk past in the foreground; three of them turn to look up
> at the sky, a woman shades her eyes, a small child points upward. Behind them the tall
> carved sundial with its iron lockbox. Warm afternoon sun, crisp ink shadows, out-of-focus
> mudbrick arcades, dust in the air.

**MOTION**
> Slow lateral dolly to the right while the crowd walks across frame; heads swivel upward
> one after another; the child's pointing arm stays extended. Wind moves the robes.

**Camera**: gentle dolly + 1.06→1.15 push. **Sound**: footsteps, market air, pulse starts.

### S04 — The ring of light, dimming · 14.55 → 19.84 · 5.3 s
**KEYFRAME**
> Looking up from the town at dusk: a great pale ring of soft white-gold light hangs high in
> a deep blue-violet sky, tilted in perspective so it arcs across the upper frame like a
> halo thousands of kilometres wide, its glow hazy and fading, faint dust veiling the lower
> edge. Below, silhouetted palms, dome rooftops and the tip of the sundial catch the last
> light.

**MOTION**
> Slow tilt-up from rooftops to the ring, then a very gradual push. The ring's glow visibly
> thins and cools as the shot plays — the light is dying while we watch it.

**Camera**: tilt + 1.14×→1.01×. **Sound**: wind rises, pad enters, high shimmer fades.

### S05 — The water carrier · 19.84 → 23.37 · 3.5 s
**KEYFRAME**
> Portrait insert: the water carrier's face filling the frame, lit warm from the right and
> cool from the left, near-black studio-dark backdrop, extremely shallow focus, bold ink
> outlines, amber eyes catching a highlight, dirt and sweat on the temple.

**MOTION**
> Micro push-in; one blink; his eyes flick left, then right, then settle — he is working
> something out. No head turn.

**Camera**: 1.00×→1.12×. **Sound**: motif pluck, tick.

### S06 — 108 scratches around the keyhole · 23.37 → 26.64 · 3.3 s
**KEYFRAME**
> Extreme macro of the round iron padlock: a single dark keyhole at centre, ringed by tight
> concentric rings of a hundred and eight hairline scratch marks, each a fine gouge, some
> bright, some dark with rust. Cold rim light left, warm reflected light right, dust on the
> metal, out-of-focus plinth behind. Forensic magnifying-glass insert.

**MOTION**
> Slow macro push toward the keyhole, a rack of focus travelling from the outer scratches to
> the keyhole itself, dust motes drifting.

**Camera**: 1.02×→1.30×. **Sound**: fine metallic tick clusters (108 of them, sparse).

### S07 — The settlers' tablet · 26.64 → 30.26 · 3.6 s
**KEYFRAME**
> A weathered carved stone tablet in a shaded desert alcove, lit by a shaft of warm side
> light: a relief of the first settlers — robed figures with water jars, tools and a solar
> disc — chipped and worn. The central carved figure's face has large amber eyes with thick
> dark lids, painted and startlingly alive on the old stone, exactly like the water
> carrier's. Sand drifts at the base, tally marks along the border.

**MOTION**
> Push into the carved central face until the painted eyes fill the frame; the shaft of
> light slides across the relief as the sun moves.

**Camera**: 1.06×→1.46×. **Sound**: stone-room reverb, a single struck note.

### S08 — The dare · 30.26 → 34.72 · 4.5 s
**KEYFRAME**
> Tight four-figure group in a narrow lantern-lit lane at dusk: three bigger teenage friends
> lean in — one jabs a finger at the carrier's chest, one laughs with his head tipped back,
> one smirks with folded arms — while the water carrier stands cornered against a mudbrick
> wall, chin up, embarrassed but defiant. Lantern glow from the left, violet-blue dusk
> shadows, the stone sundial small in the background.

**MOTION**
> Hand-held energy: the pointer's finger jabs twice, the laugher rocks back, the carrier
> holds eye contact and swallows. Lantern flame flickers; shadows breathe.

**Camera**: 1.00×→1.16×, −1.6°→+1.2° roll. **Sound**: derisive laughter off-mic, score pulse.

### S09 — 2:30 a.m., during the guard swap · 34.72 → 38.73 · 4.0 s
**KEYFRAME**
> Deep-night lane in the oasis town: the water carrier creeps in profile along a mudbrick
> wall, shoulders hunched, one hand on the wall, eyes wide and fixed ahead. In the middle
> distance at a gateway two night guards swap posts, one handing a spear to the other, both
> silhouetted against lantern light, looking the other way. A big pale moon above the
> rooftops, stars, sand on the paving.

**MOTION**
> Slow lateral dolly with him as he edges along the wall; the guards' silhouettes move
> slightly, the spear passes between hands, lantern sways. He never looks at camera.

**Camera**: lateral dolly, 1.14×→1.06×. **Sound**: sneaking footsteps in sand, distant
spear-and-metal clatter, low pulse.

### S10 — He turns it backward · 38.73 → 43.45 · 4.7 s (two holds, one move)
**KEYFRAME**
> Extreme close-up insert at the sundial's face: cartoony hands in the foreground, one
> gripping the bronze gnomon and twisting it backward, knuckles white, ink motion-swoosh
> around the wrist. The stone rim is freshly scraped bright where the metal drags; grit and
> dust flick into the air; behind, out-of-focus carved stone and the dark iron lockbox.

**MOTION**
> The gnomon turns a full 40° backward against resistance, then jams; a thin curl of
> metal-bright scratch appears on the stone; grit sprinkles out; the hands hold still and
> the frame creeps in. Beat of stillness at the end.

**Camera**: fast push 1.02×→1.44×, then a creep hold. **Sound**: faint metal scratch,
a single click, then near-silence under *"Nothing."*

### S11 — The ring blazes · 43.45 → 46.03 · 2.6 s
**KEYFRAME**
> The ring of light now BLAZES: brilliant white-gold, almost blinding, its inner edge molten
> and flaring, bright rays and bloom spikes radiating into a deep indigo sky. Thin clouds
> catch fire along the ring. Below, the silhouetted town — palms, domed rooftops, the tip of
> the sundial — is lit hard from above, every surface rimmed with cold light, long shadows
> thrown outward.

**MOTION**
> The flare blooms outward over eight frames, dust glittering; camera pulls back and down
> as the light floods the rooftops. Awe, not explosion: no debris, no shockwave.

**Camera**: 1.32×→1.02× pull, +1.6°→−0.8° roll, white flash on frame 1. **Sound**: clean
bright chime + whoosh (the only loud moment in the film), riser into it.

### S12 — Wakes in open sand · 46.03 → 48.84 · 2.8 s
**KEYFRAME**
> Wide dawn shot, camera low: the water carrier pushes himself up onto one elbow in the
> middle of an empty plain of rippled sand, blinking, sand in his hair and clothes, one
> sandal half-buried. No houses, no palms, no pools, no walls — only dunes to a pale pink
> and gold horizon under a huge quiet morning sky.

**MOTION**
> He lifts his head, looks around, and sits up slowly; wind lifts a thin ribbon of sand off
> a dune crest; nothing else in the world moves.

**Camera**: 1.00×→1.26×. **Sound**: open wind, one sand footstep, hollow score.

### S13 — Everything is gone · 48.84 → 51.87 · 3.0 s
**KEYFRAME**
> Empty dunes only: layered ridgelines of sand, warm morning light on the crests, blue
> shadows in the lee, fine grain and wind ripple texture, a huge empty sky. No people,
> no buildings, no tracks.

**MOTION**
> Slow lateral drift across the empty plain; heat shimmer on the far crests; a single gust
> pulls a ribbon of sand into the air and drops it.

**Camera**: 1.08×→1.12× lateral drift. **Sound**: wind widens, low rumble, no music pulse.

### S14 — The whole town in a circle · 51.87 → 58.83 · 7.0 s
**KEYFRAME**
> Wide, slightly raised view: the entire population of the oasis town — dozens of people in
> cream, ochre and terracotta robes and head-wraps, men, women and children — stands in a
> wide stunned circle on bare sand, all facing inward toward the single carved sundial with
> its iron lockbox. No buildings anywhere, only dunes to the horizon. Long low morning
> light, crisp shadows radiating outward, dust in the air, every face turned up in confusion,
> a few pointing. *(The delivered cut uses the crowd from the town plaza drowned in morning
> dust to imply the same beat.)*

**MOTION**
> Slow push toward the sundial through the ring of people; one woman lowers her hand from
> her brow, a child's pointing arm stays up, heads turn as they whisper.

**Camera**: 1.02×→1.18×. **Sound**: crowd murmur (wordless), wind, sparse plucks.

### S15 — The 109th scratch · 58.83 → 60.58 · 1.75 s
**KEYFRAME**
> The same macro padlock, now in warm morning light: one single fresh, bright, freshly cut
> scratch beside the keyhole, its edge still silver with a tiny burr of metal, standing out
> from the older weathered marks.

**MOTION**
> Macro push into the new gouge; the light catches the burr and glints for two frames.

**Camera**: 1.02×→1.26×, small shake on the word "nine". **Sound**: one last tick.

### S16 — The father, and the rule · 60.58 → 66.57 · 6.0 s
**KEYFRAME**
> The sundial base in low morning light, the iron lockbox filling the frame edge to edge,
> warm haze across the top, the plaza behind dissolving into light. If you show the father:
> an older version of the same character family — mid-fifties, greying temples, deep smile
> lines, the same cream head-wrap and terracotta tunic with a teal sash — stepping forward
> out of a blurred ring of onlookers, one open hand raised level, chin up, calm and certain.

**MOTION**
> The crowd parts a little; the father's raised hand settles; then everything holds and the
> frame only creeps in. The last 1.6 s carries the title card over a darkened frame.

**Camera**: 1.00×→1.16×. **Sound**: warm pad resolves, one low hit on the final word.

---

## 2. Voice-over direction (for TTS or a human read)

> Male, young-to-mid 30s, natural and brisk, around 180 words per minute, dry and
> conversational rather than "movie trailer". A quiet certainty that something is wrong;
> never shouted, never breathy. Slight downward inflection at the end of statements.
> Numbers are stated plainly and once: "a hundred and eight", "two-thirty", "a hundred and nine".
> "Nothing." is a half-beat flat, almost amused. The father's last line is calm, warm and
> final — the voice of a man who has already seen this happen once before.

Per-line target durations (keep within ±5 %): 9.5 s · 9.6 s · 10.2 s · 15.6 s · 18.6 s.

## 3. Subtitle spec

- Bold condensed sans (Anton / Archivo Black / Bebas Neue), ALL CAPS, white `#FFFFFF`,
  9 px black stroke + 5 px soft black drop shadow at 65 % opacity.
- 92 px cap height at 1080 wide; max two lines; centred; **2–4 words per card**.
- Baseline block bottom at y ≈ 1462 px (76 % of frame height) — clear of the YouTube
  Shorts UI and of faces in close-ups.
- Pop in with a 1.10→1.00 scale over 4 frames and a 120 ms fade; hard cut out.
- Never split a sentence across a card; never end a card on a function word
  (a / an / the / and / of / to / his / in).
- Exact timings: `subtitles.srt` (58 cards, frame-accurate to the narration).

## 4. Assembly

- 1080 × 1920, 30 fps, H.264 High, CRF 18, AAC 192 kbps 48 kHz, faststart.
- Sound: music ≈ −20 LU under the voice, SFX −6 dB from the voice, master −14 LUFS,
  true peak ≤ −1.5 dBTP. See `cues.md`.
- No film grain beyond a whisper; no lens flares except the ring's own bloom.
