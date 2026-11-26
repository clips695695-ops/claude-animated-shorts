# The Bridge That Fell for a Song - soundtrack cue sheet

All sound is original: synthesized in numpy/scipy by `sfx_gen.py` / `instruments.py`, placed by `sfx.py` / `music.py`, mixed by `mix.py`.
Voice = `voice/voice.wav`, gain only (no EQ, no compression, no pitch).

## Files
| file | content |
|---|---|
| `mix.wav` | final mix, 48 kHz, stereo, 24-bit, 3,240,000 samples = 67.500 s |
| `stem_voice.wav` / `stem_music.wav` / `stem_sfx.wav` | stems at mix gain (they sum to the mix before the master limiter) |

## Master loudness (own BS.1770-4 meter)
- Integrated **-15.0 LUFS**, true peak **-1.2 dBTP**, LRA 2.7 LU, max momentary -9.8 LUFS, max short-term -13.0 LUFS
- Stems: voice -14.7 LUFS, music -25.1 LUFS, sfx -41.8 LUFS (voice gain +1.53 dB, same gain on every stem)
- Master limiter (4x oversampled look-ahead, ceiling -1.2 dBTP): max gain reduction 2.46 dB, active (>0.1 dB) on 20.38 % of samples, >0.5 dB on 8.40 %

ffmpeg ebur128 cross-check:
```
ffmpeg check failed: [Errno 2] No such file or directory: 'ffmpeg'
```

## Voice on top: per-section loudness (LUFS, integrated per stem, at mix gain)
bed = music + sfx. margin = voice - bed (integrated over the section). speech median / p10 = median and 10th percentile of the 400 ms momentary margin (voice - bed) over windows centred on spoken words.

| section (shots) | time s | voice | music | sfx | bed | margin LU | speech median LU | speech p10 LU |
|---|---|---|---|---|---|---|---|---|
| hook (1) | 0.00-6.83 | -14.4 | -24.1 | -40.4 | -24.0 | 9.6 | 9.2 | 6.2 |
| setting (2) | 6.83-12.67 | -14.4 | -25.0 | -41.7 | -24.9 | 10.5 | 10.8 | 5.6 |
| heat (3) | 12.67-17.00 | -13.7 | -23.3 | -41.9 | -23.3 | 9.6 | 9.8 | 2.9 |
| dialogue (4-5) | 17.00-24.43 | -16.0 | -28.7 | -42.3 | -28.5 | 12.5 | 11.6 | 7.6 |
| soak (6) | 24.43-27.67 | -14.3 | -23.8 | -40.9 | -23.7 | 9.4 | 10.2 | 2.3 |
| boot (7) | 27.67-33.73 | -14.7 | -26.2 | -37.2 | -25.9 | 11.2 | 11.2 | 6.0 |
| crack (8) | 33.73-40.00 | -14.5 | -25.8 | -44.9 | -25.7 | 11.3 | 10.0 | 6.7 |
| dust (9) | 40.00-43.40 | -14.9 | -27.4 | -42.2 | -27.2 | 12.4 | 11.2 | 6.5 |
| crystal (10) | 43.40-51.07 | -14.8 | -25.4 | -43.9 | -25.3 | 10.5 | 11.4 | 1.8 |
| dough (11) | 51.07-61.07 | -14.4 | -25.4 | -45.2 | -25.4 | 11.0 | 12.4 | 6.3 |
| rule (12) | 61.07-69.40 | -14.6 | -24.0 | -43.2 | -24.0 | 9.3 | 8.9 | 1.7 |
| golden (13) | 69.40-76.73 | -14.9 | -24.2 | -40.7 | -24.1 | 9.2 | 9.7 | 3.9 |

## Music map (original workday score, C major, 120 bpm)
Music target per section, LU under the voice (after a -3 dB speech duck keyed from words.json): hook -9.5, setting -10.5, heat -9.5, dialogue -12.5, lesson -11.0, soak -9.5, boot -11.5, crack -11.5, dust -12.5, crystal -10.5, dough -11.0, rule -9.5, golden -9.0. Applied section gains (dB): hook -0.1, setting +0.7, heat +1.1, dialogue +3.7, lesson +2.3, soak +5.8, boot +5.0, crack +3.5, dust +8.3, crystal +0.5, dough +1.8, rule +0.5, golden -1.2.

Rides (music only, dB): 5.55-6.25 s -3.0, 20.15-20.85 s -2.5, 31.95-32.65 s -3.0, 74.95-75.85 s -2.5 - so quiet sentence-final words stay on top and the band blooms in the gaps after them. The hook's last two footfalls (3.5, 4.0) are also 3 dB lower in the SFX for '...walking across it.'

| time s | frame | music |
|---|---|---|
| 0.00 | 0 | hook: workweek motif W over C-Am-F-G (glock, pluck arp, tuba, brushes) |
| 6.83 | 205 | setting: motif softens, musicbox sparkle over the fresh slab |
| 12.67 | 380 | heat: pad swell + triangle shimmer as the sun cooks the slab |
| 17.00 | 510 | dialogue: texture drops to pluck + pad under the two voices |
| 21.10 | 633 | lesson: soft G pad under 'keep it wet' |
| 24.43 | 733 | soak: warm C pad + descending glock as the sun goes down on the wet slab |
| 27.73 | 832 | boot: bare vibes + pad; brush scuffs track the dragging boot |
| 33.73 | 1012 | crack+dust: lonely musicbox over a minor pad while the slab fails |
| 43.40 | 1302 | crystal: vibes arpeggio grows through 'the crystals knit themselves' |
| 51.10 | 1533 | dough: bouncy pluck on the bread-dough comparison |
| 61.10 | 1833 | rule: workweek motif back at full strength under the seven-day rule |
| 69.40 | 2082 | golden: warm tutti of the motif as the watering callback lands |
| 75.30 | 2259 | resolve on C major under 'a hundred years', pad tail to the end |

## SFX events
Level convention: every EVENT has a naive level (LU vs the voice stem, as the event's max momentary loudness); applied = naive - 6 dB (standard mix rule) + distance/intensity offsets. BEDS are integrated loudness, not reduced. 'mix LUFS' = the event's max momentary loudness in the final mix (voice stem = -14.7 LUFS integrated). Column sounds also get the camera-distance low-pass and more valley reverb.

| # | time s | frame | cue | what | naive LU | applied LU | mix LUFS | pan |
|---|---|---|---|---|---|---|---|---|
| 1 | 0.000 | 0.0 | amb_day (bed, integrated) | construction-site day air: breeze, sparrows, a far mixer hum (shots 1-9) | -30 | -30.0 | -44.7 | +0.00 |
| 2 | 0.250 | 7.5 | spray_hook | the hose fans water over the slab (hook) | -20 | -26.0 | -40.7 | +0.25 |
| 3 | 0.350 | 10.5 | drop_hook | droplets ticking on fresh concrete (hook) | -26 | -32.0 | -46.7 | +0.30 |
| 4 | 2.100 | 63.0 | shovel1 | a shovel bites gravel at the edge of the slab | -22 | -28.0 | -42.7 | -0.45 |
| 5 | 4.200 | 126.0 | step1 | a work boot steps onto the kerb | -21 | -27.0 | -41.7 | +0.40 |
| 6 | 8.500 | 255.0 | hammer1 | Tom taps a formwork nail (setting) | -23 | -29.0 | -43.7 | +0.50 |
| 7 | 9.300 | 279.0 | hammer2 | and another (setting) | -25 | -31.0 | -45.7 | +0.50 |
| 8 | 10.200 | 306.0 | steps2 | work boots cross the slab | -24 | -30.0 | -44.7 | +0.10 |
| 9 | 10.800 | 324.0 | mixer | the mixer turns over on the kerb | -22 | -28.0 | -42.7 | -0.50 |
| 10 | 12.900 | 387.0 | heat_air | the air shimmers over the slab (heat) | -30 | -36.0 | -50.7 | +0.00 |
| 11 | 15.840 | 475.2 | hose_grab | Daz grabs the hose: coupling creak + clink | -19 | -25.0 | -39.7 | +0.20 |
| 12 | 15.960 | 478.8 | hose_clink | the brass coupling clinks | -21 | -27.0 | -41.7 | +0.25 |
| 13 | 16.340 | 490.2 | steps3 | he steps in with the hose | -25 | -31.0 | -45.7 | +0.20 |
| 14 | 17.420 | 522.6 | spray_dialogue | Daz waters the slab (dialogue) | -21 | -27.0 | -41.7 | +0.28 |
| 15 | 17.570 | 527.1 | drop_dialogue | droplets on the slab (dialogue) | -27 | -33.0 | -47.7 | +0.32 |
| 16 | 21.000 | 630.0 | drip_off | the spray stops; a few last drips | -28 | -34.0 | -48.7 | +0.28 |
| 17 | 24.550 | 736.5 | spray_soak | the hose soaks the slab before the weekend | -22 | -28.0 | -42.7 | -0.20 |
| 18 | 24.650 | 739.5 | drop_soak | water ticking across the whole slab (soak) | -27 | -33.0 | -47.7 | -0.15 |
| 19 | 25.930 | 777.9 | splash_soak | a splash as the last corner floods | -21 | -27.0 | -41.7 | -0.30 |
| 20 | 27.880 | 836.4 | step_sunday | a boot lands on the dry slab | -18 | -24.0 | -38.7 | +0.15 |
| 21 | 28.610 | 858.3 | boot_drag | the boot drags: the dry top grinds (28.6-31.8 s) | -17 | -23.0 | -37.7 | +0.10 |
| 22 | 29.510 | 885.3 | dust_puff | dust rolls off the drag | -26 | -32.0 | -46.7 | -0.20 |
| 23 | 32.360 | 970.8 | flake_burst | the top half-inch lets go (before 'comes off') | -15 | -21.0 | -35.7 | +0.00 |
| 24 | 32.420 | 972.6 | flake_crack | the skin cracks across the slab | -16 | -22.0 | -36.7 | +0.10 |
| 25 | 32.540 | 976.2 | flake_debris | flakes and grit skitter away | -22 | -28.0 | -42.7 | -0.25 |
| 26 | 33.380 | 1001.4 | cornflakes | the flakes rattle like cornflakes | -25 | -31.0 | -45.7 | +0.30 |
| 27 | 34.600 | 1038.0 | creak0 | a crack creeps across the slab | -26 | -32.0 | -46.7 | -0.30 |
| 28 | 35.900 | 1077.0 | creak1 | a crack creeps across the slab | -26 | -32.0 | -46.7 | -0.10 |
| 29 | 37.300 | 1119.0 | creak2 | a crack creeps across the slab | -26 | -32.0 | -46.7 | +0.10 |
| 30 | 38.800 | 1164.0 | creak3 | a crack creeps across the slab | -26 | -32.0 | -46.7 | +0.30 |
| 31 | 39.730 | 1191.9 | steps_dust | someone walks across the dusty top | -23 | -29.0 | -43.7 | +0.15 |
| 32 | 42.560 | 1276.8 | bottle | a drink breaks (the dust in the sandwich) | -26 | -32.0 | -46.7 | -0.35 |
| 33 | 43.400 | 1302.0 | amb_work (bed, integrated) | calm afternoon air while the crystals knit (shots 10-12) | -31 | -31.0 | -45.7 | +0.00 |
| 34 | 43.600 | 1308.0 | shimmer_bed | fine shimmer as the crystals grow | -31 | -37.0 | -51.7 | +0.00 |
| 35 | 45.110 | 1353.3 | tinkle0 | a crystal tinkle (crystals knitting) | -28 | -34.0 | -48.7 | +0.40 |
| 36 | 45.560 | 1366.8 | tinkle1 | a crystal tinkle (crystals knitting) | -28 | -34.0 | -48.7 | +0.24 |
| 37 | 46.110 | 1383.3 | tinkle2 | a crystal tinkle (crystals knitting) | -28 | -34.0 | -48.7 | +0.08 |
| 38 | 47.200 | 1416.0 | tinkle3 | a crystal tinkle (crystals knitting) | -28 | -34.0 | -48.7 | -0.08 |
| 39 | 48.400 | 1452.0 | tinkle4 | a crystal tinkle (crystals knitting) | -28 | -34.0 | -48.7 | -0.24 |
| 40 | 49.400 | 1482.0 | tinkle5 | a crystal tinkle (crystals knitting) | -28 | -34.0 | -48.7 | +0.40 |
| 41 | 50.560 | 1516.8 | halfway | the knitting stops halfway at the old cracks | -27 | -33.0 | -47.7 | +0.00 |
| 42 | 50.680 | 1520.4 | board_tap | the sandwich board settles on the kerb | -22 | -28.0 | -42.7 | -0.45 |
| 43 | 52.600 | 1578.0 | pat1 | a dough pat (the bread-dough joke) | -24 | -30.0 | -44.7 | +0.30 |
| 44 | 54.590 | 1637.7 | pat2 | the dough's dry skin: another pat | -23 | -29.0 | -43.7 | +0.30 |
| 45 | 55.090 | 1652.7 | cloth | the skin peels like cloth | -27 | -33.0 | -47.7 | -0.30 |
| 46 | 60.820 | 1824.6 | burlap_drag | wet burlap drags over the slab | -23 | -29.0 | -43.7 | +0.20 |
| 47 | 61.620 | 1848.6 | steps_rule | boots on gravel around the slab | -26 | -32.0 | -46.7 | -0.25 |
| 48 | 63.730 | 1911.9 | mist | the mist starts: fine water in the air | -25 | -31.0 | -45.7 | +0.00 |
| 49 | 64.030 | 1920.9 | mist_drops | mist settling on the burlap | -30 | -36.0 | -50.7 | +0.10 |
| 50 | 68.790 | 2063.7 | wave_whoosh | the story waves back to the watering | -25 | -31.0 | -45.7 | +0.00 |
| 51 | 69.040 | 2071.2 | spray_golden | the hose fans water in the golden light | -21 | -27.0 | -41.7 | -0.25 |
| 52 | 69.190 | 2075.7 | drop_golden | droplets ticking on the wet slab (golden) | -27 | -33.0 | -47.7 | -0.20 |
| 53 | 69.400 | 2082.0 | amb_golden (bed, integrated) | golden-hour calm: soft breeze, sparrows, faint crickets (shot 13) | -29 | -29.0 | -43.7 | +0.00 |
| 54 | 75.220 | 2256.6 | splash_last | one last splash under 'a hundred years' | -24 | -30.0 | -44.7 | +0.20 |
