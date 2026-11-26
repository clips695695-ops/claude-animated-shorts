// Our cast as lit flat sprites in the 3D world: Ray (foreman), Daz (hi-vis) and Tom on the building site.
// Same sprite machinery as the bridge short: one canvas per distinct drawing, yaw-only billboards shaded by
// cardShade(), contact blobs on the NOINK layer, effect cards unlit. Story reactions land 0-3 frames before
// their word (KEY times below, from out/voice/words.json).
import * as THREE from "three";
import {
  Pen, bodyFront, bodySide, RAY, DAZ, TOM, fxBurst, fxSpray, fxSteam, fxGlitter, fxFlakes, fxCrack, fxBoots,
  fxMist, fxPuff, fxShadow, fxContact, fxRing,
  Outfit, Expr, FrontOpts, SideOpts,
} from "./toon";
import { FPS, D0, SY, SHOTS, V3, smooth, clamp01, SX0, SX1, SZ0, SZ1, MIXER, ROLLS, TANK, REEL } from "./story";
import { NOINK } from "./ink";
import { cardShade, blobMaterial, CARD_K } from "./cardshade";

// ---------------- canvas pool ----------------
type Entry = { cv: HTMLCanvasElement; tex: THREE.CanvasTexture; w: number; h: number };
export type Req = { key: string; w: number; h: number; k: number; draw: (p: Pen) => void; tex?: THREE.CanvasTexture };
const makeEntry = (w: number, h: number): Entry => {
  const cv = document.createElement("canvas");
  cv.width = w; cv.height = h;
  const tex = new THREE.CanvasTexture(cv);
  tex.colorSpace = THREE.SRGBColorSpace; tex.anisotropy = 1;
  return { cv, tex, w, h };
};
export class Pool {
  private live = new Map<string, Entry>();
  private free: Entry[] = [];
  private reqs: Req[] = [];
  req(key: string, w: number, h: number, k: number, draw: (p: Pen) => void) {
    const r: Req = { key: `${w}x${h}|${key}`, w, h, k, draw };
    this.reqs.push(r);
    return r;
  }
  flush() {
    const want = new Map<string, Req[]>();
    for (const r of this.reqs) { const l = want.get(r.key); if (l) l.push(r); else want.set(r.key, [r]); }
    for (const [key, e] of this.live) if (!want.has(key)) { this.live.delete(key); this.free.push(e); }
    for (const [key, rs] of want) {
      let e = this.live.get(key);
      if (!e) {
        const r = rs[0], i = this.free.findIndex((x) => x.w === r.w && x.h === r.h);
        e = i >= 0 ? this.free.splice(i, 1)[0] : makeEntry(r.w, r.h);
        const g = e.cv.getContext("2d")!;
        g.setTransform(1, 0, 0, 1, 0, 0); g.clearRect(0, 0, e.w, e.h); g.setTransform(r.k, 0, 0, r.k, 0, 0);
        r.draw(new Pen(g));
        e.tex.needsUpdate = true;
        this.live.set(key, e);
      }
      for (const r of rs) r.tex = e.tex;
    }
    this.reqs = [];
  }
}

// ---------------- sprite meshes ----------------
const blank = (() => { const c = document.createElement("canvas"); c.width = c.height = 2; return new THREE.CanvasTexture(c); })();
export const SU = 0.00216; // metres per design unit: 1000 units = 2.16 m
const BODY = (() => { const g = new THREE.PlaneGeometry(600 * SU, 1000 * SU); g.translate(0, (975 - 500) * SU, 0); return g; })();
const CARD = new THREE.PlaneGeometry(1, 1);
const ROOTS = new Set<THREE.Object3D>();

export class Actor {
  mesh: THREE.Mesh; mat: THREE.MeshLambertMaterial; dmat: THREE.MeshDepthMaterial; r: Req | null = null;
  constructor(parent: THREE.Object3D, geo: THREE.BufferGeometry = BODY) {
    this.mat = cardShade(new THREE.MeshLambertMaterial({ map: blank, alphaTest: 0.5, side: THREE.DoubleSide }));
    this.mat.alphaToCoverage = false;
    this.dmat = new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking, map: blank, alphaTest: 0.5, side: THREE.DoubleSide });
    this.mesh = new THREE.Mesh(geo, this.mat);
    this.mesh.customDepthMaterial = this.dmat;
    this.mesh.onBeforeRender = (r) => { const rt = r.getRenderTarget(); CARD_K.uPx.value = (rt ? rt.height : r.domElement.height) / 1920; };
    this.mesh.castShadow = false; this.mesh.receiveShadow = true; this.mesh.visible = false;
    this.mesh.rotation.order = "YXZ"; this.mesh.renderOrder = 1; this.mesh.layers.set(NOINK);
    parent.add(this.mesh);
    ROOTS.add(parent);
  }
  bind() { const t = this.r?.tex; if (t) { this.mat.map = t; this.dmat.map = t; } }
}
export class Fx {
  mesh: THREE.Mesh; mat: THREE.MeshBasicMaterial; soft: THREE.MeshBasicMaterial; blob: THREE.MeshBasicMaterial; r: Req | null = null;
  constructor(parent: THREE.Object3D) {
    this.mat = new THREE.MeshBasicMaterial({ map: blank, alphaTest: 0.5, side: THREE.DoubleSide });
    this.mat.alphaToCoverage = false;
    this.soft = new THREE.MeshBasicMaterial({ map: blank, transparent: true, depthWrite: false, side: THREE.DoubleSide });
    this.blob = blobMaterial(blank);
    this.mesh = new THREE.Mesh(CARD, this.mat);
    this.mesh.visible = false; this.mesh.layers.set(NOINK);
    parent.add(this.mesh);
  }
  use(soft: boolean) { this.mesh.material = soft ? this.soft : this.mat; }
  bind() {
    const t = this.r?.tex;
    if (!t) return;
    if (this.r!.key.includes("|blob|")) {
      if (t.generateMipmaps) { t.generateMipmaps = false; t.minFilter = THREE.LinearFilter; t.needsUpdate = true; }
      this.blob.map = t; this.mesh.material = this.blob; this.mesh.renderOrder = 0.5;
    }
    else { this.mat.map = t; this.soft.map = t; this.mesh.renderOrder = 0; }
  }
}

// ---------------- placements ----------------
export type Place = {
  key: string; draw: (p: Pen) => void; x: number; y: number; z: number;
  scale?: number; mirror?: boolean; yaw?: number; roll?: number; size?: [number, number, number];
};
export type FxPlace = { key: string; cw: number; ch: number; draw: (p: Pen) => void; x: number; y: number; z: number; w: number; h: number; flat?: boolean; rot?: number; soft?: boolean };
export type CamInfo = { pos: THREE.Vector3; right: THREE.Vector3; sun?: THREE.Vector3 };

const hh = (i: number, s = 0) => { const v = Math.sin(i * 127.1 + s * 311.7) * 43758.5453; return v - Math.floor(v); };
const q = (v: number, n = 120) => Math.round(v * n) / n;
const CAST: Outfit[] = [RAY, DAZ, TOM];
const vOf = (i: number) => i % 3;
const seedOf = (i: number) => ((i * 5 + 3) % 7) + 1;
/** drawing resolution by distance: [canvas w, h, scale from the 600 x 1000 design] */
const tier = (d: number): [number, number, number] =>
  d < 3.2 ? [600, 1000, 1.0] : d < 6.5 ? [450, 750, 0.8] : d < 16 ? [330, 550, 0.6] : [240, 400, 0.4];

// ---------------- light ----------------
const SUN = new THREE.Vector3(0.5, 0.75, -0.4).normalize();
const tmp = new THREE.Vector3();
let LNAME: "day" | "golden" = "day";
const sunOf = (root: THREE.Object3D) => {
  let s: THREE.DirectionalLight | null = null;
  root.traverse((o) => { if (!s && o instanceof THREE.DirectionalLight && o.castShadow) s = o; });
  return s as THREE.DirectionalLight | null;
};
const findSun = (cam: CamInfo, out: THREE.Vector3) => {
  if (cam.sun) return out.copy(cam.sun).normalize();
  let best: THREE.DirectionalLight | null = null, err = Infinity;
  for (const r of ROOTS) {
    if (!r.parent) continue;
    const s = sunOf(r);
    if (!s) continue;
    const d = tmp.copy(s.target.position).sub(cam.pos), e = Math.abs(d.dot(cam.right)) / (d.length() || 1);
    if (e < err) { err = e; best = s; }
  }
  return best ? out.copy(best.position).sub(best.target.position).normalize() : out;
};
const light2D = (cam: CamInfo, mirror: boolean) => {
  const sx = SUN.dot(cam.right) * (mirror ? -1 : 1), sy = -SUN.y;
  return Math.round(Math.atan2(sy, sx) / (Math.PI / 4)) * (Math.PI / 4);
};
const viewOf = (cam: CamInfo, x: number, z: number, dx: number, dz: number) => {
  const tx = cam.pos.x - x, tz = cam.pos.z - z, tl = Math.hypot(tx, tz) || 1;
  const c = (tx * dx + tz * dz) / tl;
  return { side: c < 0.57, mirror: dx * cam.right.x + dz * cam.right.z < 0, fs: Math.round(Math.sqrt(Math.max(0, 1 - c * c)) * 20) / 20 };
};

// ---------------- life ----------------
const LEAD = 2 / FPS;
const LID = [0.5, 1, 1, 0.5];
const lidAt = (t: number, i: number, swaps: number[] = []) => {
  const f = Math.round(t * FPS);
  for (const ts of swaps) { const k = f - Math.round((ts - LEAD) * FPS) + 1; if (k >= 0 && k < 4) return LID[k]; }
  let s = Math.round(-60 * hh(i, 9));
  for (let n = 0; s <= f && n < 400; n++) {
    const k = f - s;
    if (k >= 0 && k < 4) return LID[k];
    s += Math.round(15 + 54 * hh(i * 31 + n, 13));
  }
  return 0;
};
const fkey = (o: object) => JSON.stringify(o, (_k, v) => (typeof v === "number" ? q(v, 8) : v));

type Who = { i: number; o: Outfit; okey: string };
const person = (cam: CamInfo, who: Who, x: number, y: number, z: number, view: { side: boolean; mirror: boolean }, fo: FrontOpts, so: SideOpts, scale = 1): Place => {
  const d = cam.pos.distanceTo(tmp.set(x, y + 1.2, z)) / scale;
  const [w, h, k] = tier(d);
  const mirror = view.side && view.mirror, light = light2D(cam, mirror), seed = seedOf(who.i);
  const f2: FrontOpts = { ...fo, light, seed }, s2: SideOpts = { ...so, light, seed };
  const key = view.side ? `S|${who.okey}|${fkey(s2)}` : `F|${who.okey}|${fkey(f2)}`;
  return {
    key, x, y, z, scale, mirror,
    draw: (p) => (view.side ? bodySide(p, who.o, s2) : bodyFront(p, who.o, f2)),
    size: [w, h, k],
  };
};

const CONTACT: Record<"day" | "golden", [number, number, number]> = { day: [0.2, 0.21, 0.33], golden: [0.24, 0.2, 0.33] };
const TAIL: [number, number, number] = [0.42, 0.44, 0.62];
const toSrgb = (v: number) => { const c = clamp01(v); return c <= 0.0031308 ? 12.92 * c : 1.055 * c ** (1 / 2.4) - 0.055; };
const hexOf = (c: [number, number, number], k: number) => "#" + c.map((v) => Math.round(255 * toSrgb(1 - (1 - v) * k)).toString(16).padStart(2, "0")).join("");
const blob = (out: Stage, x: number, y: number, z: number, sc = 1, k = 1) => {
  const hl = Math.hypot(SUN.x, SUN.z) || 1, ox = -SUN.x / hl, oz = -SUN.z / hl, rot = Math.atan2(-ox, -oz);
  if (LNAME === "day") {
    const el = Math.asin(Math.min(0.99, Math.max(0.1, SUN.y)));
    const len = Math.min(2.4, Math.max(0.5, 1.6 / Math.tan(el))) * sc, h = len + 0.55 * sc, c = 0.3 * h;
    const tc = hexOf(TAIL, k);
    out.fx.push({ key: `blob|shadow|${tc}`, cw: 128, ch: 256, draw: (p) => fxShadow(p, tc), x: x + ox * c, y: y + 0.018, z: z + oz * c,
      w: 0.72 * sc, h, flat: true, rot });
  }
  const cc = hexOf(CONTACT[LNAME], k);
  out.fx.push({ key: `blob|contact|${cc}`, cw: 128, ch: 128, draw: (p) => fxContact(p, cc), x: x + ox * 0.03 * sc, y: y + 0.022, z: z + oz * 0.03 * sc,
    w: 0.52 * sc, h: 0.4 * sc, flat: true, rot });
};

// ---------------- stage ----------------
export type Stage = { places: Place[]; fx: FxPlace[] };

/** key word times (s) from out/voice/words.json */
const KEY = {
  grabs: 15.84, watering: 17.57, no: 20.65, keepwet: 23.27, soak: 25.93, sunday: 27.63,
  drags: 28.61, comes: 32.46, cornflakes: 33.38, halfway: 50.56, skin: 54.59,
  hungry: 60.92, wave: 69.04, years: 75.76,
};
export const FLAKE_T = KEY.comes - 0.1; // visual reaction lands just before "comes off"

const who = (i: number, idx: number): Who => ({ i, o: CAST[idx], okey: ["ray", "daz", "tom"][idx] });

/** the hose nozzle tip in world space when Daz stands at (x,z) facing the slab, sweeping the spray */
const sprayAt = (x: number, z: number, sweep: number): V3 => [x - 1.05 + 0.35 * sweep, SY + 0.95, z - 0.75];

/** hose crew: Daz on the hose (aim at the slab), Ray talking / watching, Tom in the background */
const hoseCrew = (id: number, t: number, cam: CamInfo, out: Stage) => {
  const sweep = Math.sin(t * 0.9);
  // placements vary a little per shot so the two dialogue CUs frame differently
  const spots: { daz: number[]; ray: number[]; tom: number[]; dazYaw: number } = {
    1: { daz: [4.2, SY, -44.2], ray: [8.6, SY, -42.4], tom: [-1.2, SY, -47.6], dazYaw: -2.3 },
    3: { daz: [5.6, SY, -43.6], ray: [9.3, SY, -41.2], tom: [-1.6, SY, -48.2], dazYaw: -2.2 },
    4: { daz: [4.3, SY, -45.2], ray: [8.4, SY, -41.9], tom: [0.4, SY, -49.5], dazYaw: -2.35 },
    5: { daz: [3.3, SY, -44.6], ray: [5.9, SY, -42.4], tom: [0.4, SY, -49.5], dazYaw: -2.3 },
    6: { daz: [3.8, SY, -45.0], ray: [7.9, SY, -42.8], tom: [0.2, SY, -50.2], dazYaw: -2.3 },
  }[id] ?? { daz: [4.2, SY, -44.2], ray: [8.6, SY, -42.4], tom: [-1.2, SY, -47.6], dazYaw: -2.3 };
  const [dx, dy, dz] = spots.daz;
  const k = q(0.35 + 0.3 * sweep, 30);
  const dazExpr: Expr = id === 4 ? "nervous" : id === 5 ? "neutral" : "smile_closed";
  const rayExpr: Expr = id === 5 ? "stern" : id === 4 ? "stern" : "smile";
  const tomExpr: Expr = "neutral";
  // Daz: front 3/4 toward the slab, hose in hand
  const dv = viewOf(cam, dx, dz, 0, -1);
  out.places.push(person(cam, who(1, 1), dx, dy, dz, dv, {
    mode: "stand", expr: dazExpr, prop: ["hose", k], blink: lidAt(t, 1, [KEY.watering, KEY.no]), look: id === 5 ? -1 : 0,
  }, {}));
  blob(out, dx, dy, dz);
  // Ray: stands facing Daz
  const [rx, ry, rz] = spots.ray;
  const rv = viewOf(cam, rx, rz, 0, -1);
  const gest = id === 5 ? Math.max(0, Math.sin(t * 2.4)) : 0;
  out.places.push(person(cam, who(99, 0), rx, ry, rz, rv, {
    mode: "stand", expr: rayExpr, wave: id === 5 ? q(gest, 3) : undefined, blink: lidAt(t, 99, [KEY.no, KEY.keepwet]),
    look: id === 5 ? -1 : 0,
  }, {}));
  blob(out, rx, ry, rz, 1.04);
  // Tom leans on a shovel-ish stance in the background
  const [tx2, ty2, tz2] = spots.tom;
  out.places.push(person(cam, who(5, 2), tx2, ty2, tz2, { side: false, mirror: false }, {
    mode: "stand", expr: tomExpr, blink: lidAt(t, 5),
  }, {}, 1));
  blob(out, tx2, ty2, tz2);
  // the spray: fan of droplets from the nozzle to the slab + rings where it lands
  const nx = dx - 1.05 + 0.35 * sweep, nz = dz - 0.75;
  // water only flows while the story says so: the hook (flash-forward), after he grabs the hose, the Friday soak
  const watering = id === 1 || (t >= 17.3 && t < 21.15) || (t >= 24.5 && t < 27.35);
  if (!watering) return;
  for (let n = 0; n < 2; n++) {
    const u = q((t * 1.1 + n * 0.5) % 1, 4);
    out.fx.push({ key: `spray${u}`, cw: 800, ch: 700, draw: (p) => fxSpray(p, u), x: nx - 0.5, y: SY + 0.9, z: nz - 0.35,
      w: 1.8, h: 1.58, rot: -0.15 + 0.1 * sweep });
  }
  for (let n = 0; n < 2; n++) {
    const u = q(((t * 0.8 + n * 0.42) % 1), 30);
    out.fx.push({ key: `ring${u}`, cw: 600, ch: 600, draw: (p) => fxRing(p, u), x: nx - 1.7 - 0.4 * sweep + n * 0.6, y: SY + 0.02, z: nz - 1.5 - n * 0.6,
      w: 1.3 + 1.0 * u, h: 1.3 + 1.0 * u, flat: true });
  }
};

/** the site crew standing around the fresh slab (shot 2): one points at the work */
const siteCrew = (t: number, cam: CamInfo, out: Stage) => {
  const list: { p: V3; idx: number; expr: Expr; wave?: number; i: number }[] = [
    { p: [10.8, SY, -41.5], idx: 0, expr: "smile", i: 99 },
    { p: [4.9, SY, -43.8], idx: 1, expr: "grin", wave: q(Math.sin(t * 1.7) * 0.6 + 0.4, 24), i: 1 },
    { p: [2.0, SY, -47.5], idx: 2, expr: "smile_closed", i: 5 },
  ];
  for (const { p: [x, y, z], idx, expr, wave, i } of list) {
    const v = viewOf(cam, x, z, 0, -1);
    out.places.push(person(cam, who(i, idx), x, y, z, v, { mode: "stand", expr, wave, blink: lidAt(t, i) }, {}));
    blob(out, x, y, z, idx === 0 ? 1.04 : 1);
  }
};

/** Sunday: a big boot card dragging across the slab + the flakes + Ray standing behind */
const bootBeat = (id: number, t: number, cam: CamInfo, out: Stage) => {
  // Ray stands at the slab edge in the background (small, out of focus)
  const rx = 6.8, rz = -42.2;
  out.places.push(person(cam, who(99, 0), rx, SY, rz, viewOf(cam, rx, rz, 0, -1), {
    mode: "stand", expr: t > FLAKE_T ? "shock" : "stern", blink: lidAt(t, 99, [FLAKE_T]), look: -1,
  }, {}));
  blob(out, rx, SY, rz, 1.04);
  // the boot card: slides left->right across the near slab between 28.3 and 31.8 s
  const u = clamp01((t - KEY.drags + 0.3) / 3.2);
  const bx = 4.6 - 2.6 * u, bz = -44.0 - 1.4 * u;
  const bootW = 3.3;
  out.fx.push({ key: "boot", cw: 700, ch: 420, draw: (p) => fxBoots(p, q(u, 5)), x: bx, y: SY + 0.62, z: bz,
    w: bootW, h: bootW * (420 / 700), rot: -0.12 });
  // dust puffs along the drag
  if (u > 0.05 && u < 0.98) for (let n = 0; n < 3; n++) {
    const uu = q((t * 1.4 + n * 0.31) % 1, 4);
    out.fx.push({ key: `puff${uu}`, cw: 300, ch: 300, draw: (p) => fxPuff(p, uu), x: bx - 1.2 - n * 0.5, y: SY + 0.35, z: bz - 0.4 + n * 0.3,
      w: 1.1 + 0.8 * uu, h: 0.9 + 0.6 * uu, rot: n * 1.2, soft: true });
  }
  // the top lets go just before "comes off"
  const gu = clamp01((t - FLAKE_T) / 1.1);
  if (gu > 0 && gu < 1) for (let n = 0; n < 2; n++)
    out.fx.push({ key: `flakes${q(gu, 5)}_${n}`, cw: 700, ch: 700, draw: (p) => fxFlakes(p, q(gu, 5)), x: bx - 1.9, y: SY + 0.5, z: bz - 0.8,
      w: 3.4 + n * 1.1, h: 3.4 + n * 1.1, rot: n * 0.8 });
};

/** cracks + dust prints on the slab surface (shots 7-11) */
const slabDamage = (crack: number, t: number, out: Stage) => {
  if (crack <= 0.02) return;
  const CR: [number, number, number][] = [[4.6, -45.2, 2.2], [8.6, -48.6, 2.6], [1.8, -50.8, 2.4], [10.6, -43.6, 1.7]];
  for (const [x, z, s] of CR) {
    out.fx.push({ key: `crack${q(crack, 10)}_${s}`, cw: 900, ch: 900, draw: (p) => fxCrack(p, crack), x, y: SY + 0.012, z,
      w: s * 3.4, h: s * 3.4, flat: true, rot: (x * 7.3 + z * 3.1) % 6.28 });
  }
  // dusty boot prints walking off the slab (visible from shot 8 on)
  if (crack > 0.5) for (let i = 0; i < 6; i++) {
    const x = 5.2 + i * 0.85, z = -43.2 - i * 1.15;
    out.fx.push({ key: "print", cw: 128, ch: 128, draw: (p) => fxContact(p, "#8a7c66"), x: x + (i % 2) * 0.42, y: SY + 0.016, z,
      w: 0.55, h: 0.85, flat: true, rot: 0.35 });
  }
};

/** heat shimmer over the slab (shot 3) */
const heatHaze = (t: number, out: Stage) => {
  for (let n = 0; n < 3; n++) {
    const u = q((t * 0.25 + n * 0.33) % 1, 4);
    out.fx.push({ key: `steam${u}`, cw: 600, ch: 400, draw: (p) => fxSteam(p, u), x: 3.5 + n * 3.6, y: SY + 1.7, z: -44.5 - n * 1.8,
      w: 5.2, h: 3.5, rot: 0.02 * n, soft: true });
  }
};

/** crystals knitting on the slab (shot 10): they stop at the crack after "halfway" */
const crystals = (t: number, out: Stage) => {
  const died = t > KEY.halfway - 0.1;
  const GL: [number, number][] = [[5.9, -44.4], [4.2, -45.9], [6.8, -46.2], [3.4, -44.9], [5.0, -47.1], [7.6, -45.0], [2.6, -46.8]];
  for (const [x, z] of GL) {
    // the crack runs roughly through (3.3, -45.9): crystals past it die after the beat
    const dead = died && x < 4.4 && z < -45.3;
    if (dead) continue;
    const u = q((t * 0.5 + x * 0.13 + z * 0.07) % 1, 4);
    out.fx.push({ key: `glit${u}_${dead ? 1 : 0}`, cw: 700, ch: 500, draw: (p) => fxGlitter(p, u), x, y: SY + 0.35, z,
      w: 1.9, h: 1.35, rot: 0.2 * Math.sin(t + x), soft: true });
  }
  // the dying wavefront at the crack
  if (died) out.fx.push({ key: "glitdead", cw: 700, ch: 500, draw: (p) => fxGlitter(p, 0.15), x: 3.7, y: SY + 0.3, z: -45.7, w: 1.4, h: 1.0, rot: -0.3, soft: true });
};

/** the burlap crew (shot 12): two workers lay a wet strip, one waters, mist drifts */
const burlapCrew = (t: number, cam: CamInfo, out: Stage) => {
  // strip already on the slab: flat dark cards
  for (const [x, z, w2, r] of [[5.2, -46.2, 6.2, 0.06], [9.8, -48.8, 5.4, -0.1], [2.2, -50.4, 4.8, 0.12]] as const)
    out.fx.push({ key: `burlap${w2}`, cw: 256, ch: 128, draw: (p) => { p.poly([[8, 30], [248, 22], [250, 106], [6, 112]], "#6e6350", 7); p.stroke([[20, 70], [240, 62]], 4, "#574c3c"); },
      x, y: SY + 0.02, z, w: w2, h: w2 / 2, flat: true, rot: r });
  const pts: { p: V3; idx: number; expr: Expr; i: number; kneel: boolean }[] = [
    { p: [2.4, SY, -45.4], idx: 1, expr: "grin", i: 1, kneel: true },
    { p: [8.1, SY, -48.2], idx: 2, expr: "smile_closed", i: 5, kneel: true },
    { p: [11.6, SY, -44.6], idx: 0, expr: "smile", i: 99, kneel: false },
  ];
  for (const { p: [x, y, z], idx, expr, i, kneel } of pts) {
    const v = viewOf(cam, x, z, 0, -1);
    out.places.push(person(cam, who(i, idx), x, y, z, v, {
      mode: kneel ? "sit" : "stand", expr, prop: kneel ? null : ["hose", q(0.6 + 0.25 * Math.sin(t * 1.2), 24)], blink: lidAt(t, i),
    }, {}));
    blob(out, x, y, z, 1, kneel ? 0.8 : 1);
  }
  // mist cards drifting over the strip + a small spray at the hose
  for (let n = 0; n < 4; n++) {
    const u = q((t * 0.55 + n * 0.24) % 1, 4);
    out.fx.push({ key: `mist${u}`, cw: 700, ch: 500, draw: (p) => fxMist(p, u), x: 3.2 + n * 2.6, y: SY + 0.9, z: -45.8 - n * 1.3,
      w: 4.2, h: 3.0, rot: 0.15 * n, soft: true });
  }
  const su = q((t * 1.1) % 1, 4);
  out.fx.push({ key: `spray${su}`, cw: 800, ch: 700, draw: (p) => fxSpray(p, su), x: 10.4, y: SY + 0.8, z: -45.6, w: 2.2, h: 1.9, rot: -0.2 });
};

/** the final watering (shot 13): Daz with a can, Ray with the hose, Tom strolls past */
const waterCrew = (t: number, cam: CamInfo, out: Stage) => {
  const dz = -45.6, dx = 5.2;
  out.places.push(person(cam, who(1, 1), dx, SY, dz, viewOf(cam, dx, dz, 0, -1), {
    mode: "stand", expr: "smile_closed", prop: ["hose", q(0.5 + 0.3 * Math.sin(t * 1.1), 24)], blink: lidAt(t, 1),
  }, {}));
  blob(out, dx, SY, dz);
  const rx = 9.8, rz = -42.8;
  out.places.push(person(cam, who(99, 0), rx, SY, rz, viewOf(cam, rx, rz, 0, -1), {
    mode: "stand", expr: "smile", prop: "can", blink: lidAt(t, 99), look: -1,
  }, {}));
  blob(out, rx, SY, rz, 1.04);
  // Tom strolls along the kerb
  const sp = 0.6, z2 = -38.6, x2 = -0.5 + sp * (t - KEY.wave + 2);
  const phase = q(((t - KEY.wave) * sp / 1.4) % 1, 120);
  out.places.push(person(cam, who(5, 2), x2, D0, z2, viewOf(cam, x2, z2, 0, -1), {
    mode: "stroll", phase, expr: "smile", blink: lidAt(t, 5),
  }, { mode: "march", phase, expr: "smile", stomp: 0.55, stride: 0.875 }));
  blob(out, x2, D0, z2);
  // spray + rings
  const nx = dx - 1.05, nz = dz - 0.75;
  const su = q((t * 1.05) % 1, 4);
  out.fx.push({ key: `spray${su}`, cw: 800, ch: 700, draw: (p) => fxSpray(p, su), x: nx, y: SY + 0.75, z: nz, w: 2.6, h: 2.27, rot: -0.15 });
  for (let n = 0; n < 2; n++) {
    const u = q(((t * 0.7 + n * 0.44) % 1), 30);
    out.fx.push({ key: `ring${u}`, cw: 600, ch: 600, draw: (p) => fxRing(p, u), x: nx - 1.8 - n * 0.8, y: SY + 0.02, z: nz - 1.4 - n * 0.9, w: 1.8 + 1.2 * u, h: 1.8 + 1.2 * u, flat: true });
  }
  // can pour: small splash card near Ray
  const cu2 = q((t * 0.8 + 0.2) % 1, 4);
  out.fx.push({ key: `ring${cu2}`, cw: 600, ch: 600, draw: (p) => fxRing(p, cu2), x: rx - 1.1, y: SY + 0.02, z: rz - 1.2, w: 1.5 + u2(cu2), h: 1.5 + u2(cu2), flat: true });
};
const u2 = (x: number) => 1.1 * x;

/** everything with a face in shot `id` at time t */
export const stage = (id: number, t: number, cam: CamInfo): Stage => {
  const out: Stage = { places: [], fx: [] };
  const s = SHOTS[id - 1];
  const tt = s.tau ? s.tau(t) : t; // story time (shot 1 is a flash-forward to tau 27.2+)
  LNAME = s.light;
  findSun(cam, SUN);
  if (s.crowd === "hose") hoseCrew(id, tt, cam, out);
  if (s.crowd === "site") siteCrew(tt, cam, out);
  if (s.crowd === "boot") bootBeat(id, tt, cam, out);
  if (s.crowd === "burlap") burlapCrew(tt, cam, out);
  if (s.crowd === "water") waterCrew(tt, cam, out);
  slabDamage(s.crack, tt, out);
  if (id === 3) heatHaze(tt, out);
  if (id === 10) crystals(tt, out);
  return out;
};

export const burstFx = (t: number, at: V3, out: Stage) => {
  if (t >= FLAKE_T && t < FLAKE_T + 0.45) {
    const u = (t - FLAKE_T) / 0.45;
    out.fx.push({ key: `bigburst${q(u, 5)}`, cw: 500, ch: 500, draw: (p) => fxBurst(p, q(u, 5)), x: at[0], y: at[1] + 0.12, z: at[2] - 0.15, w: 1.6, h: 1.6 });
  }
};
export { FPS };
