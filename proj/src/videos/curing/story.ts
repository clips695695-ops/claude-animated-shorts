// Timeline of "The Slab That Needed a Drink": shots timed to the voice words (out/voice/words.json),
// story state (slab wetness, crack level) and the camera grammar measured in the reference study:
// continuous slow push-ins; symmetric smootherstep glides 18-40 f; big reframes are cuts; impacts are
// 7-frame kicks that flip sign every frame; every hold creeps; no hand-held float.
export const FPS = 30;
export const TOTAL = 2302; // voice 76.44 s + 0.3 s tail
export const D0 = 6.0; // bank top (m)
export type V3 = [number, number, number];

// ---------------- the site ----------------
export const SY = D0 + 0.12; // slab top
export const SX0 = -2, SX1 = 14, SZ0 = -38, SZ1 = -58; // slab footprint (SZ0 = near / river side)
export const SLAB: V3 = [(SX0 + SX1) / 2, SY, (SZ0 + SZ1) / 2];
export const MIXER: V3 = [-8, D0, -42];
export const PILES: V3 = [-11, D0, -50];
export const TANK: V3 = [-8.5, D0, -37.2];
export const ROLLS: V3 = [16.2, D0, -41.5]; // burlap rolls
export const REEL: V3 = [15.6, D0, -50];
export const SIGN_AT: V3 = [17.4, D0, -44.6]; // dough sandwich board
export const HOUSE: V3 = [6, D0, -70]; // half-built shell centre
export const PARK: V3 = [70, D0, -75]; // the park (distant dressing)

export const clamp01 = (x: number) => Math.max(0, Math.min(1, x));
export const smooth = (x: number) => { const u = clamp01(x); return u * u * (3 - 2 * u); };
export const easeOut = (u: number) => 1 - (1 - clamp01(u)) ** 4;
const lin = (pts: [number, number][], x: number) => {
  if (x <= pts[0][0]) return pts[0][1];
  for (let i = 1; i < pts.length; i++) if (x <= pts[i][0]) {
    const [x0, y0] = pts[i - 1], [x1, y1] = pts[i];
    return y0 + ((y1 - y0) * (x - x0)) / (x1 - x0);
  }
  return pts[pts.length - 1][1];
};

// ---------------- story state (tau = story time in seconds) ----------------
// wetness: 1 = soaking wet slab (dark, glossy), 0 = bone dry (pale, dusty). crack: crack-network opacity.
export type SiteState = { wet: number; crack: number };
/** story beats (words.json): hook 0-6.6, setting 6.6-12, heat 12-16.6, dialogue 16.6-24, soak 24-27.2,
 *  boot 27.2-33.4, luckily 33.4-39.6, unluckily 39.6-42.6, you-see 42.6-50.6, dough 50.6-60.9,
 *  rule 60.9-69, twist 69-76.4 */
export const wetAt = (id: number): number =>
  [0, 1, 0.85, 0.55, 0.55, 0.55, 1, 0.15, 0.15, 0.15, 0.45, 0.45, 0.85, 1][id] ?? 0.5;
export const crackAt = (id: number): number =>
  [0, 0, 0, 0, 0, 0, 0, 1, 1, 1, 0.8, 0.8, 0.35, 0.15][id] ?? 0;

// ---------------- shots ----------------
export type Light = "day" | "golden";
export type Crowd = "hose" | "site" | "work" | "boot" | "burlap" | "water" | "none";
export type ShotDef = {
  id: number; a: number; b: number; light: Light; crowd: Crowd;
  tau: (t: number) => number; wet: number; crack: number; towns?: boolean; sunAz?: number; sunEl?: number;
};
export const SHOTS: ShotDef[] = [
  // hook (flash-forward to the watering): water hits the slab, Daz on the hose, wide with both
  { id: 1, a: 0, b: 205, light: "day", crowd: "hose", tau: (t) => 27.2 + t, wet: 1, crack: 0 },
  // setting: the fresh slab of the new house by the river
  { id: 2, a: 205, b: 380, light: "day", crowd: "site", tau: (t) => t, wet: 0.85, crack: 0, towns: true },
  // the sun cooks it, Daz grabs the hose
  { id: 3, a: 380, b: 510, light: "day", crowd: "hose", tau: (t) => t, wet: 0.55, crack: 0 },
  // dialogue: Daz with the hose
  { id: 4, a: 510, b: 622, light: "day", crowd: "hose", tau: (t) => t, wet: 0.55, crack: 0 },
  // dialogue: Ray
  { id: 5, a: 622, b: 733, light: "day", crowd: "hose", tau: (t) => t, wet: 0.55, crack: 0 },
  // Friday evening soak (golden)
  { id: 6, a: 733, b: 830, light: "golden", crowd: "hose", tau: (t) => t, wet: 1, crack: 0, sunAz: -35, sunEl: 10 },
  // Sunday: the boot drags, the top comes off
  { id: 7, a: 830, b: 1012, light: "day", crowd: "boot", tau: (t) => t, wet: 0.15, crack: 1, sunAz: 55 },
  // luckily: the crack network
  { id: 8, a: 1012, b: 1200, light: "day", crowd: "none", tau: (t) => t, wet: 0.15, crack: 1 },
  // unluckily: the dusty top everyone walks on
  { id: 9, a: 1200, b: 1302, light: "day", crowd: "none", tau: (t) => t, wet: 0.15, crack: 1 },
  // you see: crystals knitting (and stopping at the cracks)
  { id: 10, a: 1302, b: 1532, light: "day", crowd: "none", tau: (t) => t, wet: 0.45, crack: 0.8 },
  // the bread-dough board, then the slab's dry skin
  { id: 11, a: 1532, b: 1832, light: "day", crowd: "none", tau: (t) => t, wet: 0.45, crack: 0.8 },
  // the rule: wet burlap, mist
  { id: 12, a: 1832, b: 2082, light: "day", crowd: "burlap", tau: (t) => t, wet: 0.85, crack: 0.35 },
  // callback twist: golden watering wide, crane out
  { id: 13, a: 2082, b: TOTAL, light: "golden", crowd: "water", tau: (t) => t, wet: 1, crack: 0.15, sunAz: -25, sunEl: 8 },
];
/** crossfades (frames) at place/time changes; a white 4-frame flash after the hook */
export const XFADE: Record<number, number> = { 6: 8, 7: 8, 12: 8, 13: 8 };
export const FLASH_AT = 205;

export const shotAt = (f: number) => SHOTS.find((s) => f >= s.a && f < s.b) ?? SHOTS[SHOTS.length - 1];
/** layers to draw at frame f: base shot, plus the next shot fading in during a crossfade */
export const layersAt = (f: number): { id: number; alpha: number }[] => {
  for (const s of SHOTS) {
    const x = XFADE[s.id];
    if (x && f >= s.a - x / 2 && f < s.a + x / 2) return [{ id: s.id - 1, alpha: 1 }, { id: s.id, alpha: (f - (s.a - x / 2) + 1) / (x + 1) }];
  }
  return [{ id: shotAt(f).id, alpha: 1 }];
};

// ---------------- camera ----------------
// Grammar (motion.md): every move is a symmetric smootherstep glide of 18-40 f; a reframe bigger than about
// half a frame width or 40 % zoom is a hard cut on its key frame. Glides are centred on the old key frame.
// Holds push in 0.15-0.35 %/f, ~0.6 %/f for ~35 f on punch words. Rolls of 4-5 deg over >= 18 f.
export type Cam = { pos: V3; look: V3; fov: number; roll: number };
type Shot = Partial<Cam> & { pos: V3; look: V3 };
type Key = { f: number; dur?: number; cut?: boolean; s: (f: number) => Shot };
/** reference camera ease: symmetric smootherstep (attack = release, ~10 f each on a 23 f move) */
export const glide = (u: number) => { const x = clamp01(u); return x * x * x * (x * (6 * x - 15) + 10); };
const mix = (a: Cam, b: Cam, k: number): Cam => ({
  pos: a.pos.map((v, i) => v + (b.pos[i] - v) * k) as V3, look: a.look.map((v, i) => v + (b.look[i] - v) * k) as V3,
  fov: a.fov + (b.fov - a.fov) * k, roll: a.roll + (b.roll - a.roll) * k,
});
const full = (c: Shot): Cam => ({ fov: 40, roll: 0, ...c });
const run = (keys: Key[], f: number) => {
  let cur = full(keys[0].s(f));
  for (let i = 1; i < keys.length; i++) {
    const k = keys[i];
    if (f < k.f) break;
    cur = k.cut ? full(k.s(f)) : mix(cur, full(k.s(f)), glide((f - k.f) / (k.dur ?? 24)));
  }
  return cur;
};
const T = (f: number) => f / FPS;
/** push-in factor since f0: the subject grows ~rate per frame; `punch` raises it (with 8 f soft edges) for n frames */
const pushK = (f: number, f0: number, rate: number, punch = 0, n = 35) => {
  const x = Math.max(0, f - f0);
  let s = rate * x;
  if (punch > rate) for (let i = 0; i < Math.min(x, n); i++) s += (punch - rate) * Math.max(0, Math.min(1, (i + 0.5) / 8, (n - i - 0.5) / 8));
  return Math.exp(-s);
};
/** dolly push: camera slides toward the look point by factor k */
const dolly = (pos: V3, look: V3, k: number, rest: Partial<Cam> = {}): Shot =>
  ({ pos: [look[0] + (pos[0] - look[0]) * k, look[1] + (pos[1] - look[1]) * k, look[2] + (pos[2] - look[2]) * k], look, ...rest });
/** zoom push (camera stays put) */
const zoom = (pos: V3, look: V3, fov: number, k: number, rest: Partial<Cam> = {}): Shot =>
  ({ pos, look, fov: (360 / Math.PI) * Math.atan(Math.tan((fov * Math.PI) / 360) * k), ...rest });
const rolled = (s: (f: number) => Shot, roll: number) => (f: number): Shot => ({ ...s(f), roll });

// ---- framings (f -> camera); each pushes in from the frame its key starts ----
// shot 1 (hook): water hits the slab -> Daz on the hose (MS) -> wide 3/4 of the crew + slab
const S1a = (f: number) => dolly([4.9, SY + 0.95, -40.4], [3.05, SY + 0.5, -45.2], pushK(f, 0, 0.0028), { fov: 42 }); // water hits the slab: spray + landing rings in frame, Daz at the right edge
const S1b = (f: number) => dolly([8.2, SY + 1.45, -40.0], [3.4, SY + 1.32, -44.6], pushK(f, 58, 0.0022), { fov: 40, roll: -0.03 });
const S1c = (f: number) => dolly([14.5, SY + 2.35, -35.6], [-0.5, SY + 1.15, -50], pushK(f, 138, 0.0018), { fov: 45, roll: 0.035 });
// shot 2 (setting): aerial over the river -> drop toward the slab -> low along the fresh slab
const S2a = (f: number) => zoom([26, 20, -6], [0, 8, -52], 44, pushK(f, 201, 0.0018));
const S2b = (f: number) => dolly([17, 12.5, -22], [1, 7.2, -52], pushK(f, 268, 0.0016), { fov: 42 });
const S2c = (f: number) => dolly([10.5, SY + 1.05, -36.6], [3.5, SY + 0.25, -50.5], pushK(f, 330, 0.0022), { fov: 40, roll: -0.035 });
// shot 3 (heat): shimmer over the slab -> Daz wipes his brow and grabs the hose (punch)
const S3a = (f: number) => dolly([-7.5, SY + 1.75, -35.2], [5.5, SY + 0.5, -47.5], pushK(f, 376, 0.0018), { fov: 44, roll: 0.03 });
const S3b = (f: number) => dolly([-1.2, SY + 1.5, -38.2], [5.8, SY + 1.15, -43.8], pushK(f, 452, 0.0018, 0.006, 35), { fov: 38 });
// shot 4 (Daz CU): hose in hand, Ray soft behind
const S4a = (f: number) => dolly([8.8, SY + 1.5, -41.6], [4.3, SY + 1.32, -45.2], pushK(f, 506, 0.0022), { fov: 34, roll: -0.04 });
// shot 5 (Ray CU): the finger
const S5a = (f: number) => dolly([1.1, SY + 1.55, -46.4], [5.9, SY + 1.3, -42.4], pushK(f, 618, 0.0022), { fov: 34, roll: 0.04 });
// shot 6 (golden soak): backlit spray wide -> closer on the two of them
const S6a = (f: number) => dolly([14.2, SY + 1.15, -43.2], [-1.5, SY + 0.75, -46], pushK(f, 725, 0.0018), { fov: 44 });
const S6b = (f: number) => dolly([9.2, SY + 0.95, -39.6], [1.2, SY + 0.7, -45.2], pushK(f, 786, 0.002), { fov: 38, roll: -0.03 });
// shot 7 (Sunday boot): boot-level CU of the drag -> the top lets go (cut + kick)
const S7a = (f: number) => dolly([5.8, SY + 0.62, -42.9], [3.1, SY + 0.3, -45.4], pushK(f, 824, 0.0022), { fov: 36 });
const S7b = (f: number) => dolly([5.1, SY + 1.0, -41.8], [3.0, SY + 0.35, -45.2], pushK(f, 986, 0.002), { fov: 38, roll: -0.045 });
// shot 8 (luckily): slow pan across the crack network
const S8a = (f: number) => dolly([11.5, SY + 2.6, -37.9], [2.5, SY + 0.2, -49.5], pushK(f, 1006, 0.0016), { fov: 42, roll: 0.03 });
const S8b = (f: number) => dolly([2.2, SY + 2.3, -38.9], [-0.6, SY + 0.2, -51.5], pushK(f, 1122, 0.0018), { fov: 42 });
// shot 9 (unluckily): push in on the dusty boot prints (punch)
const S9a = (f: number) => dolly([7.8, SY + 1.75, -40.9], [4.5, SY + 0.22, -45.6], pushK(f, 1196, 0.0016, 0.006, 35), { fov: 36, roll: -0.035 });
// shot 10 (crystals): macro on the knitting crystals -> glide to the crack where they stop
const S10a = (f: number) => dolly([6.7, SY + 0.85, -43.1], [5.1, SY + 0.18, -45.1], pushK(f, 1296, 0.0025), { fov: 30 });
const S10b = (f: number) => dolly([4.4, SY + 0.8, -44.1], [3.3, SY + 0.18, -45.9], pushK(f, 1420, 0.002), { fov: 30, roll: 0.03 });
// shot 11 (dough board): glide over to the sandwich board, push on the drawing -> cut back to the slab's skin
const S11a = (f: number) => dolly([12.8, SY + 1.55, -39.2], [17.1, SY + 0.95, -43.6], pushK(f, 1526, 0.0018), { fov: 40 });
const S11b = (f: number) => dolly([15.6, SY + 1.35, -41.4], [17.3, SY + 0.95, -43.9], pushK(f, 1662, 0.0022), { fov: 36, roll: -0.03 });
const S11c = (f: number) => dolly([8.3, SY + 1.25, -40.2], [3.4, SY + 0.2, -46.1], pushK(f, 1746, 0.0022), { fov: 38, roll: 0.035 });
// shot 12 (rule): high 3/4 of the burlap crew -> closer on the mist
const S12a = (f: number) => dolly([-5.5, SY + 4.4, -33.8], [5.5, SY + 0.6, -50], pushK(f, 1826, 0.0016), { fov: 44 });
const S12b = (f: number) => dolly([0.8, SY + 2.2, -37.6], [7, SY + 0.7, -48], pushK(f, 1958, 0.0018), { fov: 40, roll: -0.03 });
// shot 13 (twist): golden wide from the river side -> crane out over the site toward the water
const S13a = (f: number) => dolly([15.5, SY + 2.9, -31.5], [0, SY + 1.1, -52], pushK(f, 2074, 0.0016), { fov: 46, roll: 0.03 });
const S13b = (f: number) => dolly([12.5, SY + 2.2, -34.5], [-1, SY + 1.0, -53], pushK(f, 2170, 0.002, 0.005, 30), { fov: 42 });
/** crane out: a curved path (quadratic Bezier) up over the site toward the river */
const CRANE: V3[] = [[6, 15, -26], [24, 13, -6], [-2, 7.5, -54]];
const S13c = (f: number): Shot => {
  const a = S13b(2232), s = glide((f - 2232) / 70), r = 1 - s, [C, B, L] = CRANE;
  return {
    pos: [0, 1, 2].map((i) => r * r * a.pos[i] + 2 * s * r * C[i] + s * s * B[i]) as V3,
    look: [0, 1, 2].map((i) => a.look[i] + (L[i] - a.look[i]) * s) as V3,
    fov: (a.fov ?? 42) + (48 - (a.fov ?? 42)) * s, roll: 0,
  };
};

const CAMS: Record<number, Key[]> = {
  1: [
    { f: 0, s: S1a },
    { f: 58, dur: 30, s: S1b }, // centred on 73 ("spends a week")
    { f: 138, dur: 28, s: S1c }, // centred on 152 ("never dries")
  ],
  2: [
    { f: 201, s: S2a },
    { f: 268, dur: 22, s: S2b },
    { f: 330, dur: 24, s: S2c }, // centred on 342 ("driveway slab")
  ],
  3: [
    { f: 376, s: S3a },
    { f: 452, dur: 26, s: S3b }, // centred on 465 ("grabs the hose")
  ],
  4: [{ f: 506, s: S4a }], // cut on "You're watering concrete"
  5: [
    { f: 618, s: S5a }, // cut on Ray
    { f: 618, dur: 22, s: rolled(S5a, -0.04) }, // roll back through level on "Drying ruins concrete"
  ],
  6: [
    { f: 725, s: S6a },
    { f: 786, dur: 22, s: S6b },
  ],
  7: [
    { f: 824, s: S7a },
    { f: 986, cut: true, s: S7b }, // cut on the flakes (+ kick at 32.4 s)
    { f: 986, dur: 20, s: rolled(S7b, 0.03) },
  ],
  8: [
    { f: 1006, s: S8a },
    { f: 1122, dur: 26, s: S8b }, // centred on 1135 ("top half-inch")
  ],
  9: [{ f: 1196, s: S9a }], // cut on "Unluckily"
  10: [
    { f: 1296, s: S10a }, // cut on "You see"
    { f: 1420, dur: 24, s: S10b }, // centred on 1432 ("stop halfway")
  ],
  11: [
    { f: 1526, s: S11a }, // cut on "bread dough"
    { f: 1662, dur: 22, s: S11b },
    { f: 1746, cut: true, s: S11c }, // cut back to the slab on "The slab grew a skin"
  ],
  12: [
    { f: 1826, s: S12a }, // cut on "keep it wet"
    { f: 1958, dur: 26, s: S12b }, // centred on 1971 ("fourteen in a heat wave")
  ],
  13: [
    { f: 2074, s: S13a }, // cut on "Ray's crew"
    { f: 2170, dur: 24, s: S13b }, // centred on 2182 ("one week")
    { f: 2232, cut: true, s: S13c }, // crane out for "the next hundred years"
  ],
};

// impact kicks: the image offset flips sign every frame (~3 px at 720p per unit), decays to 0 in 7 f
const KICKS: [number, number][] = [
  [28.42, 0.4],  // the boot starts dragging
  [32.4, 1.2],   // "comes off" — the top lets go
  [50.35, 0.5],  // "stop halfway" — the crystals die at the crack
];
export const kickAt = (t: number) => {
  let a = 0;
  for (const [t0, g] of KICKS) {
    const n = Math.floor((t - t0) * FPS + 1e-6);
    if (n >= 0 && n < 7) a += g * (n % 2 ? -1 : 1) * (1 - n / 7) ** 1.5;
  }
  return a;
};
export const camAt = (id: number, f: number): Cam => {
  const c = run(CAMS[id], f), a = kickAt(T(f));
  if (!a) return c;
  const d: V3 = [c.look[0] - c.pos[0], c.look[1] - c.pos[1], c.look[2] - c.pos[2]];
  const L = Math.hypot(...d), h = Math.hypot(d[0], d[2]) || 1;
  const m = (3 / 640) * Math.tan((c.fov * Math.PI) / 360) * L * a;
  return { ...c, look: [c.look[0] - (d[2] / h) * m, c.look[1] + 0.6 * m, c.look[2] + (d[0] / h) * m], roll: c.roll + a * 0.004 };
};
/** frame at which the current key's move has finished */
export const keyEnd = (id: number, f: number) => {
  let e = 0;
  for (const k of CAMS[id]) if (f >= k.f) e = k.f + (k.cut ? 0 : k.dur ?? 24);
  return Math.max(f, e);
};

// ---------------- lens: depth of field + foreground framing ----------------
export type Dof = { f: number; dur?: number; cInf: number; focus?: (f: number) => V3 };
const slabPt = (x: number, z: number): (() => V3) => () => [x, SY + 0.1, z];
const eyes = (x: number, z: number): (() => V3) => () => [x, SY + 1.32, z];
export const DOF: Dof[] = [
  { f: 0, cInf: 15, focus: slabPt(2.9, -43.4) },     // hook: the splash sharp
  { f: 58, dur: 30, cInf: 14, focus: eyes(3.4, -44.6) }, // Daz MS
  { f: 138, dur: 28, cInf: 8 },                       // hook wide
  { f: 205, cInf: 0 },                                // aerial + setting (sharp)
  { f: 376, cInf: 0 },                                // heat wide
  { f: 452, dur: 26, cInf: 12, focus: eyes(5.8, -43.8) }, // Daz grabs the hose
  { f: 506, cInf: 14, focus: eyes(4.3, -45.2) },      // Daz CU
  { f: 618, cInf: 14, focus: eyes(5.9, -42.4) },      // Ray CU
  { f: 725, cInf: 5 },                                // golden soak (spray in the light)
  { f: 824, cInf: 15, focus: slabPt(3.1, -45.4) },    // boot drag CU
  { f: 986, cInf: 12, focus: slabPt(3.0, -45.2) },    // flakes
  { f: 1012, cInf: 10, focus: slabPt(2.5, -49.5) },   // crack pan
  { f: 1196, cInf: 13, focus: slabPt(4.5, -45.6) },   // dusty prints
  { f: 1302, cInf: 16, focus: slabPt(5.1, -45.1) },   // crystals macro
  { f: 1420, cInf: 16, focus: slabPt(3.3, -45.9) },   // the crack where they stop
  { f: 1532, cInf: 10 },                              // dough board (mild)
  { f: 1746, cInf: 12, focus: slabPt(3.4, -46.1) },   // the slab's skin
  { f: 1832, cInf: 0 },                               // burlap wide
  { f: 1958, dur: 26, cInf: 7 },                      // mist closer
  { f: 2082, cInf: 0 },                               // golden wide + crane
];
export const dofAt = (f: number) => {
  let i = 0; while (i + 1 < DOF.length && f >= DOF[i + 1].f) i++;
  const d = DOF[i], p = DOF[Math.max(0, i - 1)];
  const k = d.dur ? Math.min(1, (f - d.f) / d.dur) : 1;
  return { cInf: p.cInf + (d.cInf - p.cInf) * k, focus: d.focus };
};
export const focusAt = (id: number, f: number): V3 => {
  const d = dofAt(f);
  return d.focus ? d.focus(f) : camAt(id, f).look;
};

/** near framing objects: visible while a <= f < b; kit = a GLB / veg name accepted by build.ts prop() */
export type Fg = { a: number; b: number; kit: string; pos: V3; s?: number; yaw?: number };
export const FOREGROUND: Fg[] = [
  // dialogue shots (S4/S5, focus 4-6 m): a recognisable bush low in the corner
  { a: 506, b: 733, kit: "plant_bushDetailed", pos: [9.9, D0, -39.9], s: 1.15, yaw: 0.5 },
  // dust prints (S9, focus ~5 m): a cement bag stack is a kit prop we cannot load; use a hedge block instead
  { a: 1196, b: 1302, kit: "hedge", pos: [8.9, D0, -39.6], s: 0.85, yaw: 1.2 },
  // burlap close (S12b): bush at the bottom edge
  { a: 1958, b: 2082, kit: "plant_bush", pos: [-0.9, D0, -36.4], s: 1.1, yaw: 2.2 },
];
