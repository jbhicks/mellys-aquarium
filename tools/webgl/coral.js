// The reef's living architecture: real 3D boulder geometry, the authored
// coral kit (staghorn, table, brain, fan, finger, mushroom, pillar), the
// bommies scattered on the sand, the speck colonies, and the material
// utilities the photogrammetry scans need.
//
// Procedural corals are built from recognisable silhouettes instead of
// another pile of dark pillows; each bommie merges into a single
// vertex-coloured mesh so a whole cluster is one draw call. The palette is
// muted reef (cream, ochre, olive, dusty violet) so the corals sit in the
// water instead of glowing like plastic.
//
// buildCorals(scene) places the authored bommies and specks and returns the
// lists the motion and reef-loading code share: coralHeads (grazing stations
// and collision for the fish) and swayers (the sea fans the current rocks).
import * as THREE from 'three';
import { mergeVertices, mergeGeometries } from './vendor/BufferGeometryUtils.js';
import { patchCausticField } from './water.js';

export function mulberry32(a) {
  return function () {
    a |= 0; a = (a + 0x6D2B79F5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}
// Every kit builder is handed an authored SEED, and that seed has to govern BOTH random
// streams a piece draws on: `rnd()` picks branch counts, species and angles, while crand()
// SHAPES them (branch lengths, bends, growth factors, radii). While crand() called
// Math.random directly, the seeded stream alone did not make a bommie reproducible - the
// reef was silently re-rolled on every page load. Measured consequence: two loads of a
// byte-identical reef disagreed by 2 fusing pairs and by 1 interpenetration, so no gap
// verdict could ever be repeated, and the baked sprite library could not match the studio
// that claims to have produced it. crand now draws from a seeded stream re-seeded per
// piece; the xor offset keeps it out of phase with that piece's rnd() sequence.
let _shape = mulberry32(0x5eed1);
export function seedShape(seed) { _shape = mulberry32((seed ^ 0x9e3779b9) >>> 0); }
export const crand = (a, b) => a + _shape() * (b - a);

// seeds BOTH streams of a piece from its authored seed - use instead of mulberry32()
// inside a kit builder, or the piece is only half deterministic
export function kitSeed(seed) { seedShape(seed); return mulberry32(seed); }

// pale growing tips plus polyp-scale mottling. Painted in cluster space (the
// whole bommie shares one height range) so the colour runs continuously
// across branch junctions instead of showing a seam at every joint.
export function paintCoral(g, base, tip, yLo, yHi) {
  const pos = g.attributes.position;
  let ymin = Infinity, ymax = -Infinity;
  for (let i = 0; i < pos.count; i++) {
    const y = pos.getY(i);
    if (y < ymin) ymin = y;
    if (y > ymax) ymax = y;
  }
  if (yLo == null) { yLo = ymin; yHi = ymax; }
  const span = Math.max(yHi - yLo, 1e-4);
  const a = new THREE.Color(base);
  const b = new THREE.Color(tip == null ? base : tip);
  const c = new THREE.Color();
  const col = new Float32Array(pos.count * 3);
  for (let i = 0; i < pos.count; i++) {
    const x = pos.getX(i), y = pos.getY(i), z = pos.getZ(i);
    const t = THREE.MathUtils.smoothstep((y - yLo) / span, 0.45, 1.0);
    c.copy(a).lerp(b, t);
    const m = 0.93 + 0.07 * Math.sin(x * 8.1 + y * 5.3 + z * 9.7);
    col[i * 3] = c.r * m;
    col[i * 3 + 1] = c.g * m;
    col[i * 3 + 2] = c.b * m;
  }
  g.setAttribute('color', new THREE.BufferAttribute(col, 3));
  return g;
}

// displaced icosahedra with height-based coralline colour (brown turf on
// top, pink-mauve on the faces, dark in shade) plus two procedural corals:
// boulder domes and branching staghorn. All lit by the same sun, so
// fish swimming behind them occlude for real instead of clipping pasted
// billboards.
export function boulderGeometry(seed) {
  let g = new THREE.IcosahedronGeometry(1, 3);
  g = mergeVertices(g);
  const pos = g.attributes.position;
  const v = new THREE.Vector3();
  const colors = [];
  for (let i = 0; i < pos.count; i++) {
    v.fromBufferAttribute(pos, i);
    // a weathered rock: broad lumps plus a finer break-up
    const dome = 1 + 0.26 * Math.sin(v.x * 4.0 + seed) * Math.sin(v.z * 4.5 + seed)
                   + 0.12 * Math.sin(v.x * 9.3 - seed * 1.7) * Math.sin(v.y * 8.1 + seed)
                   + 0.06 * Math.sin(v.z * 15.0 + seed * 2.1);
    v.multiplyScalar(dome);
    pos.setXYZ(i, v.x * 1.3, v.y * 0.75, v.z * 1.3);
    const patch = 0.5 + 0.5 * Math.sin(v.x * 6.0 + seed + v.z * 3.0);
    // PSYCHE pass: rock reads violet-teal instead of warm brown (was 0.60/0.44/0.46)
    colors.push(0.42 - patch * 0.12, 0.40 - patch * 0.10, 0.62 - patch * 0.14);
  }
  g.setAttribute('color', new THREE.Float32BufferAttribute(colors, 3));
  g.computeVertexNormals();
  return g;
}

// ---- coral kit -------------------------------------------------------------
const _upY = new THREE.Vector3(0, 1, 0);
function coralBranch(parts, a, b, r0, r1, base, tip) {
  const dir = new THREE.Vector3().subVectors(b, a);
  const len = dir.length();
  if (len < 1e-4) return;
  // 7 sides and six rings, then knobbled: a smooth cylinder reads as a
  // plastic tube, a bumpy one reads as a coral branch
  const g = new THREE.CylinderGeometry(r1, r0, len, 7, 6, false);
  const p = g.attributes.position;
  const ph = (a.x + a.z) * 3.1 + len;
  for (let i = 0; i < p.count; i++) {
    const x = p.getX(i), y = p.getY(i), z = p.getZ(i);
    const k = 1 + 0.17 * Math.sin(y * 13.0 + ph) + 0.08 * Math.sin(y * 27.0 + ph * 2.3)
                  + 0.05 * Math.sin(x * 21.0 + z * 17.0 + ph);
    p.setXYZ(i, x * k, y, z * k);
  }
  g.computeVertexNormals();
  paintCoral(g, base, tip);
  const q = new THREE.Quaternion().setFromUnitVectors(_upY, dir.normalize());
  const m = new THREE.Matrix4().makeRotationFromQuaternion(q);
  m.setPosition(a.clone().add(b).multiplyScalar(0.5));
  g.applyMatrix4(m);
  parts.push(g);
}

function coralStaghorn(seed, scale) {
  const parts = [];
  const rnd = kitSeed(seed);
  const grow = (a, dir, len, r, depth) => {
    const b = a.clone().addScaledVector(dir, len);
    coralBranch(parts, a, b, r, r * 0.42, 0x7a2bd9, 0xb79eff);
    if (depth <= 0) return;
    const n = 2 + ((rnd() * 2) | 0);
    for (let i = 0; i < n; i++) {
      const d = dir.clone();
      d.x += crand(-0.8, 0.8);
      d.z += crand(-0.8, 0.8);
      // the branch curls upward as it grows, the way a thicket reaches for
      // the light instead of running straight
      d.y = d.y * 0.85 + 0.42;
      d.normalize();
      grow(b, d, len * crand(0.58, 0.80), r * 0.62, depth - 1);
    }
  };
  const stems = 6 + ((rnd() * 4) | 0);
  for (let i = 0; i < stems; i++) {
    const a = (i / stems) * Math.PI * 2 + rnd() * 0.7;
    const dir = new THREE.Vector3(Math.cos(a) * crand(0.25, 0.6), 1, Math.sin(a) * crand(0.25, 0.6)).normalize();
    grow(new THREE.Vector3(Math.cos(a) * 0.16 * scale, 0, Math.sin(a) * 0.16 * scale),
      dir, crand(0.5, 0.78) * scale, 0.085 * scale, 2);
  }
  return parts;
}

function coralTable(seed, scale) {
  const parts = [];
  const rnd = kitSeed(seed);
  const stalk = new THREE.CylinderGeometry(0.14 * scale, 0.21 * scale, 0.85 * scale, 7);
  paintCoral(stalk, 0x0f8f7a, 0x2ff0c0);
  stalk.translate(0, 0.425 * scale, 0);
  parts.push(stalk);
  const g = new THREE.CylinderGeometry(1, 0.7, 0.15, 30, 2);
  const p = g.attributes.position;
  const A = crand(0.38, 0.52) * scale;
  for (let i = 0; i < p.count; i++) {
    const x = p.getX(i), y = p.getY(i), z = p.getZ(i);
    const r = Math.hypot(x, z);
    const ang = Math.atan2(z, x);
    const wob = 1 + 0.12 * Math.sin(ang * 5 + seed) + 0.05 * Math.sin(ang * 11 + seed * 2.3);
    // radial ridges and a slight dish make the plate read as coral, not a disc
    const ridge = 0.025 * scale * Math.sin(ang * 14 + seed) * r;
    p.setXYZ(i, x * wob * A, y * scale + ridge - 0.06 * scale * (r * r), z * wob * A);
  }
  g.computeVertexNormals();
  paintCoral(g, 0x1f7ad9, 0x6fd0ff);
  g.translate(0, 0.85 * scale, 0);
  parts.push(g);
  return parts;
}

function coralBrain(seed, scale) {
  const g = new THREE.SphereGeometry(1, 40, 22, 0, Math.PI * 2, 0, Math.PI / 2);
  const p = g.attributes.position;
  const rnd = kitSeed(seed);
  const phase = rnd() * Math.PI * 2;
  for (let i = 0; i < p.count; i++) {
    const x = p.getX(i), y = p.getY(i), z = p.getZ(i);
    const ang = Math.atan2(z, x);
    // concentric meander, the ridge pattern that makes a brain coral a brain
    const groove = 1 + 0.035 * Math.sin(ang * 15 + y * 10 + phase)
                     + 0.018 * Math.sin(ang * 31 - y * 17 + phase * 2);
    p.setXYZ(i, x * groove, y * 0.78, z * groove);
  }
  g.computeVertexNormals();
  paintCoral(g, 0x0f9d3a, 0x8affc0);
  g.scale(0.55 * scale, 0.55 * scale, 0.55 * scale);
  return [g];
}

function coralFan(seed, scale) {
  // PLANAR netted sea fan after Gorgonia (REEF-03 hero law, 2026-11-20). The
  // old builder was the story's named "bare branch-tree fan"; the adopted photo
  // refs give the real animal: a near-vertical sheet spread from a basal
  // holdfast, a fine reticulated network of branchlets, dark purple axial tubes
  // low on the sheet, olive-grey polyp-carpet membrane (photo-measured), and a
  // scalloped opaque margin. Net drawn AS branchlets (opaque cylinders), never
  // as a translucent plane - the no-plane-edge law stays intact.
  const parts = [];
  const rnd = kitSeed(seed);
  const AXIS = 0x4b3243;   // dark purple axis (photo purple-family p10..p50)
  const MEMB = 0x767d68;   // olive-grey membrane (photo mean 142,147,129 -> 97,113,105)
  const lobes = 3 + ((rnd() * 3) | 0);
  const ph = rnd() * 6.283;
  const H = 0.92 * scale * crand(0.9, 1.12);
  const Wm = H * crand(1.05, 1.3);
  const TH = Math.PI * crand(0.52, 0.6);        // half-opening of the frond
  const lean = crand(-0.16, 0.16);              // sheet lean from vertical
  const yaw = rnd() * Math.PI * 2;
  const COLS = 13, ROWS = 11;                 // fine fenestrae, animal membrane
  const P = [];                               // node net, null = hole
  for (let r = 0; r <= ROWS; r++) {
    const row = [];
    const t = r / ROWS;
    for (let c = 0; c <= COLS; c++) {
      const th = (c / COLS - 0.5) * 2 * TH;
      const scallop = 1 + 0.10 * Math.sin(lobes * (th * 2.4 + ph)) + 0.04 * Math.sin(th * 9 + ph);
      const rr = (0.22 + 0.78 * t) * scallop;
      if (t > 0.15 && t < 0.9 && r < ROWS && rnd() < 0.10) { row.push(null); continue; } // net hole
      const sx = Math.sin(th) * rr * Wm * 0.5;
      const sy = (0.10 + 0.92 * Math.cos(th * 0.92)) * rr * H;
      const sz = -(sx / (Wm * 0.5)) * (sx / (Wm * 0.5)) * H * 0.22 + crand(-0.015, 0.015) * scale;
      row.push(new THREE.Vector3(sx, sy, sz));
    }
    P.push(row);
  }
  const stick = (a, b, r) => {
    const dir = new THREE.Vector3().subVectors(b, a);
    const len = dir.length();
    if (len < 1e-4) return;
    const g = new THREE.CylinderGeometry(r * 0.85, r, len, 5, 2, false);
    const p = g.attributes.position;
    const ph2 = (a.x + a.z) * 5.1 + len;
    for (let i = 0; i < p.count; i++) {           // knurled, not plastic
      const x = p.getX(i), y = p.getY(i), z = p.getZ(i);
      const k = 1 + 0.18 * Math.sin(y * 40.0 + ph2);
      p.setXYZ(i, x * k, y, z * k);
    }
    g.computeVertexNormals();
    // tint is provisional - the bommie re-paints every kit piece with
    // CORAL_PAL[type] in cluster space; this only feeds that same pigment law
    paintCoral(g, AXIS, MEMB, 0, H);
    const q = new THREE.Quaternion().setFromUnitVectors(_upY, dir.normalize());
    const m4 = new THREE.Matrix4().makeRotationFromQuaternion(q);
    m4.setPosition(a.clone().add(b).multiplyScalar(0.5));
    g.applyMatrix4(m4);
    parts.push(g);
  };
  for (let r = 0; r <= ROWS; r++) {
    for (let c = 0; c <= COLS; c++) {
      const a = P[r][c];
      if (!a) continue;
      if (c < COLS && P[r][c + 1]) stick(a, P[r][c + 1], (r > ROWS - 2 ? 0.014 : 0.007) * scale);
      if (r < ROWS && P[r + 1][c]) stick(a, P[r + 1][c], (r < 2 ? 0.018 : 0.007) * scale);
    }
  }
  const hold = new THREE.Vector3(crand(-0.12, 0.12) * scale, 0, crand(-0.12, 0.12) * scale);
  const mq = new THREE.Quaternion().setFromEuler(new THREE.Euler(lean, yaw, 0, 'YXZ'));
  for (const g of parts) {
    g.applyMatrix4(new THREE.Matrix4().makeRotationFromQuaternion(mq)
      .setPosition(0, 0.06 * scale, 0));
    g.translate(hold.x, hold.y, hold.z);
  }
  coralBranch(parts, hold.clone().setY(0), hold.clone().setY(0.14 * scale),
              0.05 * scale, 0.035 * scale, AXIS, MEMB);  // fused basal stalk
  return parts;
}

function coralFinger(seed, scale) {
  const parts = [];
  const rnd = kitSeed(seed);
  const n = 6 + ((rnd() * 5) | 0);
  for (let i = 0; i < n; i++) {
    const a = rnd() * Math.PI * 2;
    const r = Math.sqrt(rnd()) * 0.34 * scale;
    const h = crand(0.32, 0.82) * scale;
    const rad = crand(0.075, 0.115) * scale;
    const g = new THREE.CylinderGeometry(rad, rad * 1.55, h, 6, 4);
    const p = g.attributes.position;
    const bendX = crand(-0.28, 0.28) * h;
    const bendZ = crand(-0.28, 0.28) * h;
    for (let k = 0; k < p.count; k++) {
      const x = p.getX(k), y = p.getY(k), z = p.getZ(k);
      const lump = 1 + 0.10 * Math.sin(y * 14 + seed + i * 2.1);
      // the fingers lean, so the cluster looks grown rather than extruded
      const t = (y + h / 2) / Math.max(h, 1e-4);
      p.setXYZ(k, x * lump + bendX * t * t, y, z * lump + bendZ * t * t);
    }
    g.computeVertexNormals();
    paintCoral(g, 0x8a2bd9, 0xd06fff);
    g.translate(Math.cos(a) * r, h / 2, Math.sin(a) * r);
    parts.push(g);
    const cap = new THREE.SphereGeometry(rad, 7, 5);
    cap.translate(Math.cos(a) * r + bendX, h, Math.sin(a) * r + bendZ);
    paintCoral(cap, 0xa63be8, 0xe89fff);
    parts.push(cap);
  }
  return parts;
}

function coralMushroom(seed, scale) {
  const parts = [];
  const rnd = kitSeed(seed);
  const n = 4 + ((rnd() * 4) | 0);
  for (let i = 0; i < n; i++) {
    const a = rnd() * Math.PI * 2;
    const r = Math.sqrt(rnd()) * 0.30 * scale;
    const rad = crand(0.16, 0.30) * scale;
    const g = new THREE.CylinderGeometry(rad, rad * 0.68, 0.10 * scale, 14, 1);
    const p = g.attributes.position;
    for (let k = 0; k < p.count; k++) {
      const x = p.getX(k), y = p.getY(k), z = p.getZ(k);
      const ang = Math.atan2(z, x);
      const fold = 1 + 0.10 * Math.sin(ang * 6 + seed);
      p.setXYZ(k, x * fold, y + 0.025 * scale * Math.sin(ang * 6 + seed), z * fold);
    }
    g.computeVertexNormals();
    paintCoral(g, 0xd92b8c, 0xff6fb0);
    g.translate(Math.cos(a) * r, 0.07 * scale, Math.sin(a) * r);
    parts.push(g);
  }
  return parts;
}

function coralPillar(seed, scale) {
  const parts = [];
  const rnd = kitSeed(seed);
  const n = 3 + ((rnd() * 3) | 0);
  for (let i = 0; i < n; i++) {
    const a = rnd() * Math.PI * 2;
    const r = Math.sqrt(rnd()) * 0.26 * scale;
    const h = crand(0.55, 1.15) * scale;
    const rad = crand(0.10, 0.15) * scale;
    const g = new THREE.CylinderGeometry(rad * 0.85, rad * 1.35, h, 7, 5);
    const p = g.attributes.position;
    const bendX = crand(-0.16, 0.16) * h;
    const bendZ = crand(-0.16, 0.16) * h;
    for (let k = 0; k < p.count; k++) {
      const x = p.getX(k), y = p.getY(k), z = p.getZ(k);
      const lump = 1 + 0.13 * Math.sin(y * 8.5 + seed + i * 1.7) + 0.07 * Math.cos(y * 3.1 + seed);
      const t = (y + h / 2) / Math.max(h, 1e-4);
      p.setXYZ(k, x * lump + bendX * t * t, y, z * lump + bendZ * t * t);
    }
    g.computeVertexNormals();
    paintCoral(g, 0x0f9d8f, 0x4fffe0);
    g.translate(Math.cos(a) * r, h / 2, Math.sin(a) * r);
    parts.push(g);
    // rounded growing tip: a flat cylinder top reads as a cut bamboo stump
    const cap = new THREE.SphereGeometry(rad * 0.85, 7, 5);
    cap.translate(Math.cos(a) * r + bendX, h, Math.sin(a) * r + bendZ);
    paintCoral(cap, 0x1fb8a8, 0x8ffff0);
    parts.push(cap);
  }
  return parts;
}

const CORAL_KIT = [coralStaghorn, coralTable, coralBrain, coralFan, coralFinger, coralMushroom, coralPillar];
// PSYCHE pass (docs/AUTONOMOUS-2026-11-18.md): one neon family per coral type —
// violet, teal, indigo, magenta, cyan, purple, green. Base low, growing tip up top.
const CORAL_PAL = [
  [0x6a2bd9, 0x9a7bff],  // staghorn: violet thicket, bright violet tips
  [0x0f9d8f, 0x2ff0c0],  // table: teal base, mint tip
  [0x3a1d8c, 0x6f4fd0],  // brain: deep indigo -> violet
  [0x6a5560, 0x9aa288],  // sea fan: plum-grey axis -> olive-grey membrane
                          // (Gorgonia photo law, REEF-03 2026-11-20: measured
                          // p10 (75,50,67)/mean (137,106,131), lightened for
                          // the tank's dimmer light; same hue family, higher L)
  [0x1f7ad9, 0x6fd0ff],  // finger: blue -> cyan
  [0x7a2bd9, 0xd06fff],  // mushroom: purple
  [0x0f9d3a, 0x6fffa0],  // pillar: green -> mint
];

// the raw scan ships with a large captured seabed ring; drop the faces below
// the sand so the coral head is a head, not an island on a bright shelf. The
// cut also tears the shelf into loose flakes, which read as black shards
// sticking out of the silhouette, so the surviving triangles are grouped into
// connected components and only the substantial ones are kept.
export function cropBelowSand(root, frac) {
  root.updateMatrixWorld(true);
  const box = new THREE.Box3().setFromObject(root);
  const cut = box.min.y + (box.max.y - box.min.y) * frac;
  const v = new THREE.Vector3();
  root.traverse((o) => {
    if (!o.isMesh) return;
    const g = o.geometry;
    const pos = g.attributes.position;
    const idx = g.index;
    const mw = o.matrixWorld;
    const tri = (idx ? idx.count : pos.count) / 3;
    // world height per vertex, computed once
    const wy = new Float32Array(pos.count);
    for (let i = 0; i < pos.count; i++) {
      v.fromBufferAttribute(pos, i).applyMatrix4(mw);
      wy[i] = v.y;
    }
    const vi = (t, j) => (idx ? idx.getX(t * 3 + j) : t * 3 + j);
    const keepTri = new Uint8Array(tri);
    for (let t = 0; t < tri; t++) {
      let above = 0;
      for (let j = 0; j < 3; j++) if (wy[vi(t, j)] > cut) above++;
      keepTri[t] = above >= 2 ? 1 : 0;
    }
    // group the survivors by shared vertices
    const parent = new Int32Array(tri);
    for (let i = 0; i < tri; i++) parent[i] = i;
    const find = (a) => {
      while (parent[a] !== a) { parent[a] = parent[parent[a]]; a = parent[a]; }
      return a;
    };
    const union = (a, b) => {
      const ra = find(a), rb = find(b);
      if (ra !== rb) parent[rb] = ra;
    };
    const vertTri = new Map();
    for (let t = 0; t < tri; t++) {
      if (!keepTri[t]) continue;
      for (let j = 0; j < 3; j++) {
        const k = vi(t, j);
        if (!vertTri.has(k)) vertTri.set(k, []);
        vertTri.get(k).push(t);
      }
    }
    for (const list of vertTri.values()) {
      for (let i = 1; i < list.length; i++) union(list[0], list[i]);
    }
    const compSize = new Map();
    for (let t = 0; t < tri; t++) {
      if (!keepTri[t]) continue;
      const r = find(t);
      compSize.set(r, (compSize.get(r) || 0) + 1);
    }
    let biggest = 0;
    for (const s of compSize.values()) if (s > biggest) biggest = s;
    const keep = [];
    for (let t = 0; t < tri; t++) {
      if (!keepTri[t]) continue;
      const r = find(t);
      // keep the head and any substantial part of it; drop the flakes
      if ((compSize.get(r) || 0) < biggest * 0.25) continue;
      for (let j = 0; j < 3; j++) keep.push(vi(t, j));
    }
    const IndexArray = pos.count > 65535 ? Uint32Array : Uint16Array;
    g.setIndex(new THREE.BufferAttribute(new IndexArray(keep), 1));
    g.computeBoundingBox();
    g.computeBoundingSphere();
  });
  return cut;
}

// A photogrammetry capture carries its own baked shadow and the turquoise of
// the water it was shot in. Every scanned surface gets the same treatment.
// REEF-03 scan de-light law (2026-11-19). Photogrammetric albedo carries the
// capture's broad shading baked in; the old "de-light" was a pow LIFT, which
// only brightened the baked shadow and set it as pigment. Real de-light:
// divide out the LOW-FREQUENCY luma of the map — a mip-4 sample is the
// capture's broad shading without the grain — renormalised toward the
// texture's own mean so dark captures are not bleached, and raised to
// `scanDelit` so 0 restores the previous law EXACTLY (witness toggle, same
// law shape as REEF-04's uField). Albedo-as-height is banned by the clause:
// bumpMap stays assigned for the A/B probe but the shipped scale is 0 — relief
// comes from the scan geometry.
export const scanDelit = { value: 1.0 };

function mapMeanLuma(map) {
  const img = map && map.image;
  if (!img) return 0.42;
  try {
    const oc = new OffscreenCanvas(16, 16), cx = oc.getContext('2d', { willReadFrequently: true });
    cx.drawImage(img, 0, 0, 16, 16);
    const d = cx.getImageData(0, 0, 16, 16).data;
    let s = 0;
    for (let i = 0; i < d.length; i += 4) s += 0.2126 * d[i] + 0.7152 * d[i + 1] + 0.0722 * d[i + 2];
    return Math.max(0.05, s / (d.length / 4) / 255);
  } catch (e) { return 0.42; }
}

export function tuneScanMaterial(m) {
  // capture-residue COLOR_0 (fan_med measured all-zero 2026-11-20) would veto
  // the real texture via GLTFLoader's auto vertexColors — scans' pigment
  // authority is their baseColor texture, never a capture attribute
  m.vertexColors = false;
  if (m.map) {
    m.map.colorSpace = THREE.SRGBColorSpace;
    m.bumpMap = m.map;
    m.bumpScale = 0; // clause: pigment is not height; probe may raise it
  }
  m.color.setRGB(1.18, 1.14, 1.28);
  m.roughness = 0.95;
  m.metalness = 0.0;
  const mean = m.userData.__delitMean || (m.userData.__delitMean = mapMeanLuma(m.map).toFixed(3));
  m.onBeforeCompile = (sh) => {
    sh.uniforms.scanDelit = scanDelit;
    if (m.map) sh.fragmentShader = sh.fragmentShader.replace(
      '#include <common>', '#include <common>\nuniform float scanDelit;');
    sh.fragmentShader = sh.fragmentShader.replace(
      '#include <map_fragment>',
      `#include <map_fragment>
      ${m.map ? `float _lowL = dot(textureLod(map, vMapUv, 4.0).rgb, vec3(0.299, 0.587, 0.114));
      diffuseColor.rgb *= pow(clamp(${mean} / max(_lowL, 0.05), 0.45, 2.2), scanDelit);` : ''}
      // de-light the baked capture a little so the sun does the work
      diffuseColor.rgb = pow(diffuseColor.rgb, vec3(0.80)) * 0.94;
      // PSYCHE pass: the capture's water turquoise is kept and PUSHED, not
      // pulled out as before (mix was 0.60 = grey). Saturate the chroma and
      // bias violet so every scanned coral matches the neon kit.
      float slum = dot(diffuseColor.rgb, vec3(0.299, 0.587, 0.114));
      diffuseColor.rgb = clamp(mix(vec3(slum), diffuseColor.rgb, 1.45), 0.0, 1.0) * vec3(1.02, 0.98, 1.14);`);
  };
  m.needsUpdate = true;
}

// REEF-05 hero-distance scan replacement (batch 1): retire procedural
// coralFinger (type 4, 6-sided cylinders + sphere caps) at hero distance
// (z >= HERO_SCAN_Z_MIN, d <= ~46 u from the default TV camera) and hand each
// slot to reef.js for the Smithsonian CC0 Hawaiian finger coral scan
// (Porites_compressa_divaricans_SI_CC0_150k.glb). Distant bommies and tiny
// rubble specks keep the lightweight procedural kit; PRNG draws stay identical.
export const HERO_SCAN_Z_MIN = 6.0;
export const heroCoralSlots = [];

export function buildCorals(scene, sharedUniforms) {
  heroCoralSlots.length = 0;
  window.__reef05HeroSlots = heroCoralSlots;
  const swayers = [];
  const coralMat = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.92, metalness: 0.0 });
  // fine polyp-scale mottling and speckle, so the low-poly surfaces do not read
  // as smooth painted clay when the camera gets close
  coralMat.onBeforeCompile = (sh) => {
    sh.vertexShader = sh.vertexShader
      .replace('#include <common>', '#include <common>\nvarying vec3 vCW;')
      .replace('#include <begin_vertex>', '#include <begin_vertex>\nvCW = (modelMatrix * vec4(transformed, 1.0)).xyz;');
    sh.fragmentShader = sh.fragmentShader
      .replace('#include <common>', `#include <common>
        varying vec3 vCW;
        float chash(vec3 p) {
          p = fract(p * 0.3183099 + 0.1);
          p *= 17.0;
          return fract(p.x * p.y * p.z * (p.x + p.y + p.z));
        }
        float cnoise(vec3 x) {
          vec3 i = floor(x); vec3 f = fract(x);
          f = f * f * (3.0 - 2.0 * f);
          return mix(
            mix(mix(chash(i), chash(i + vec3(1,0,0)), f.x),
                mix(chash(i + vec3(0,1,0)), chash(i + vec3(1,1,0)), f.x), f.y),
            mix(mix(chash(i + vec3(0,0,1)), chash(i + vec3(1,0,1)), f.x),
                mix(chash(i + vec3(0,1,1)), chash(i + vec3(1,1,1)), f.x), f.y), f.z);
        }`)
      .replace('#include <color_fragment>', `#include <color_fragment>
        float cm = cnoise(vCW * 3.1) * 0.55 + cnoise(vCW * 11.0) * 0.45;
        diffuseColor.rgb *= 0.80 + 0.34 * cm;
        float speck = step(0.88, cnoise(vCW * 34.0));
        diffuseColor.rgb *= 1.0 - 0.15 * speck;`)
      // PSYCHE pass: each kit coral glows its own painted hue — the vertex
      // colour folded back into emissive. Kept low so shadows stay shadows.
      .replace('#include <emissivemap_fragment>', `#include <emissivemap_fragment>
        totalEmissiveRadiance += diffuseColor.rgb * 0.16;`)
      .replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>
        // polyp-scale relief, done in the shader: the branches are low-poly on
        // purpose, and this is far cheaper than the geometry it replaces
        {
          float e = 0.09;
          vec3 q = vCW * 6.0;
          float n0 = cnoise(q);
          vec3 g = vec3(cnoise(q + vec3(e, 0.0, 0.0)) - n0,
                        cnoise(q + vec3(0.0, e, 0.0)) - n0,
                        cnoise(q + vec3(0.0, 0.0, e)) - n0) / e;
          g -= normal * dot(g, normal);
          normal = normalize(normal - g * 0.35);
        }`);
  };
  coralMat.customProgramCacheKey = () => 'coral-kit';
  // REEF-04: kit corals receive the same caustic light field as the sand
  patchCausticField(coralMat, sharedUniforms);

  function coralBommie(x, z, seed, size, heads, y = -8.02) {
    const rnd = kitSeed(seed);
    const parts = [];
    // the rubble the colony grows on: a few overlapping boulders rather than
    // one smooth dome, so the base reads as broken reef rock
    const rockCount = 3 + ((rnd() * 3) | 0);
    for (let i = 0; i < rockCount; i++) {
      const r = boulderGeometry(seed + 7 + i * 3);
      const rp = r.attributes.position;
      const rs = size * crand(0.42, 0.72);
      const ox = crand(-0.5, 0.5) * size;
      const oz = crand(-0.5, 0.5) * size;
      for (let k = 0; k < rp.count; k++) {
        rp.setXYZ(k, rp.getX(k) * 0.62 * rs * 1.3, Math.max(rp.getY(k), 0) * 0.70 * rs, rp.getZ(k) * 0.58 * rs * 1.3);
      }
      r.computeVertexNormals();
      r.translate(ox, -0.05 * size, oz);
      paintCoral(r, 0x5a4b8c, 0x8f7fd0);
      parts.push(r);
    }

    // every bommie gets a tall structural coral first, then fillers, so no
    // cluster can collapse into a flat plate on the sand. Staghorn is weighted
    // heavily: branching thickets are the silhouette that reads as reef.
    const TALL = [0, 0, 0, 3, 4, 6];      // staghorn x3, fan, finger, pillar
    const ALL = [0, 1, 2, 3, 4, 5, 6];
    const hero = TALL[(rnd() * TALL.length) | 0];
    const rest = ALL.filter((t) => t !== hero);
    for (let i = rest.length - 1; i > 0; i--) {
      const j = (rnd() * (i + 1)) | 0;
      const t = rest[i]; rest[i] = rest[j]; rest[j] = t;
    }
    const picks = [hero].concat(rest.slice(0, 2 + ((rnd() * 3) | 0)));
    // a second thicket makes the bommie a colony, not one specimen on a rock
    if (rnd() < 0.45) picks.push(0);
    let fanParts = null;
    const typed = [];
    const pendingHeroScans = [];
    for (let k = 0; k < picks.length; k++) {
      const type = picks[k];
      const s = size * (k === 0 ? crand(1.30, 1.65) : crand(0.9, 1.25));
      const slotSeed = seed * 17 + k * 5 + 1;
      const geos = CORAL_KIT[type](slotSeed, s);
      const ang = (k / picks.length) * Math.PI * 2 + rnd() * 0.9;
      const rad = (k === 0 ? 0.04 : 0.24 + rnd() * 0.42) * size;
      const yaw = rnd() * Math.PI * 2;
      const rot = new THREE.Matrix4().makeRotationY(yaw);
      const at = new THREE.Vector3(Math.cos(ang) * rad, 0.16 * size, Math.sin(ang) * rad);
      if (type === 4 && z >= HERO_SCAN_Z_MIN) {
        // Retire hero-distance procedural finger cylinders; keep PRNG advance
        // exact, drop the cylinder geometries, and defer to the CC0 Porites
        // compressa finger-coral scan in reef.js (base grounded in rubble).
        for (const g of geos) g.dispose();
        pendingHeroScans.push({
          family: 'porites',
          replacedKit: 'coralFinger',
          localPos: [at.x, -0.02, at.z],
          yaw,
          targetH: 0.92 * s,
          seed: slotSeed,
          isHero: k === 0,
        });
        continue;
      }
      for (const g of geos) {
        g.applyMatrix4(rot);
        g.translate(at.x, at.y, at.z);
        typed.push({ g, type });
        if (type === 3) (fanParts || (fanParts = [])).push(g);
        else parts.push(g);
      }
    }
    // the colony's own body: a lumpy dome under the branches. A thicket on a
    // bare rock reads as dead twigs; a thicket on a mound of coral reads as a
    // colony.
    {
      const body = new THREE.SphereGeometry(0.52 * size, 22, 12, 0, Math.PI * 2, 0, Math.PI / 2);
      const p = body.attributes.position;
      for (let i = 0; i < p.count; i++) {
        const x = p.getX(i), y = p.getY(i), z = p.getZ(i);
        const lump = 1 + 0.09 * Math.sin(x * 7 + seed) * Math.sin(z * 6.3 + seed * 1.3)
                       + 0.05 * Math.sin(y * 11 + seed);
        p.setXYZ(i, x * lump, y * 0.72 * lump, z * lump);
      }
      body.computeVertexNormals();
      paintCoral(body, CORAL_PAL[2][0], CORAL_PAL[2][1]);
      body.translate(0, 0.06 * size, 0);
      parts.push(body);
    }
    // one continuous height gradient across the whole colony, so the colour
    // runs from the shaded base to the pale growing tips without seams
    let clusterH = 1;
    for (const t of typed) {
      t.g.computeBoundingBox();
      clusterH = Math.max(clusterH, t.g.boundingBox.max.y);
    }
    for (const t of typed) {
      const pal = CORAL_PAL[t.type];
      paintCoral(t.g, pal[0], pal[1], 0, clusterH);
    }
    const merged = mergeGeometries(parts, false);
    if (!merged) return null;
    const mesh = new THREE.Mesh(merged, coralMat);
    mesh.position.set(x, y, z);
    mesh.castShadow = true;
    mesh.receiveShadow = true;
    scene.add(mesh);
    (window.__corals || (window.__corals = [])).push(mesh);
    for (const slot of pendingHeroScans) {
      heroCoralSlots.push({
        ...slot,
        parent: mesh,
        bommieX: x,
        bommieZ: z,
        bommieY: y,
      });
    }
    // the sea fan is its own mesh so the gentle current can sway it
    if (fanParts) {
      const fm = mergeGeometries(fanParts, false);
      if (fm) {
        // soft-body sway, anchored at the stalk: a rigid rotation of the whole
        // mesh slides the embedded base through the colony and reads as dead
        // plastic (REEF-03). Quadratic-in-height vertex bend keeps the base
        // still and moves the tips ~2% of fan height. shortcut: shadow depth
        // pass is unbent; at a ~2 cm tip offset the desync is unmeasurable,
        // upgrade to a custom depth material if the sway amplitude grows.
        fm.computeBoundingBox();
        const fanMat = coralMat.clone();
        const baseCompile = fanMat.onBeforeCompile;
        const phase = seed * 6.283;
        fanMat.onBeforeCompile = (shader) => {
          baseCompile(shader);
          shader.uniforms.uFanTime = sharedUniforms ? sharedUniforms.uTime : { value: 0 };
          shader.uniforms.uFanPhase = { value: phase };
          shader.uniforms.uFanY0 = { value: fm.boundingBox.min.y };
          shader.uniforms.uFanY1 = { value: fm.boundingBox.max.y };
          shader.vertexShader =
            'uniform float uFanTime; uniform float uFanPhase;\nuniform float uFanY0; uniform float uFanY1;\n'
            + shader.vertexShader.replace('#include <begin_vertex>', `#include <begin_vertex>
              float fsw = clamp((transformed.y - uFanY0) / max(uFanY1 - uFanY0, 0.01), 0.0, 1.0);
              fsw = fsw * fsw;
              float famp = (uFanY1 - uFanY0) * 0.022;
              transformed.x += (sin(uFanTime * 0.55 + uFanPhase) * 0.6
                              + sin(uFanTime * 1.31 + uFanPhase * 2.0) * 0.4) * famp * fsw;
              transformed.z += sin(uFanTime * 0.41 + uFanPhase * 0.7) * famp * 0.5 * fsw;`);
        };
        patchCausticField(fanMat, sharedUniforms); // clone() dropped the kit's patched compile
        const fan = new THREE.Mesh(fm, fanMat);
        fan.position.copy(mesh.position);
        fan.castShadow = true;
        scene.add(fan);
        (window.__reefFans || (window.__reefFans = [])).push(fan);
        swayers.push(fan);
      }
    }
    // the fish read these as grazing stations, so keep a rough crown height
    heads.push({ x, z, r: 1.25 * size, h: 2.6 * size, baseY: y, top: y + 2.4 * size });
    return mesh;
  }

  const coralHeads = [];
  const bommieCenters = [];
  {
    // Reef zonation, not a scattering: bommies grow in clusters whose bases
    // touch or slightly interpenetrate (real colonies fuse into shared rubble),
    // satellites sit 0.5-1.1 x combined footprint from their anchor. Nothing
    // is evenly spaced; a few solo bommies keep the flat sand reads.
    // [anchorX, anchorZ, anchorS, seedBase, dx, dz, ds, ...triples]
    //
    // ANCHOR X/Z ARE SOLVED, NOT CHOSEN. pilot/reef_fusion_planner.js measures the gap
    // between every bommie and the nearest scan rock / scan coral IN THE SAND-LINE BAND
    // (y -8.12..-7.15, where bodies emerge from the seabed - fusing two bases down at
    // y=-9 would be invisible) and slides whole colonies until that gap lands in the
    // 0.05-0.30 fusion window without breaching 0.05 against anything else. Those are
    // RIGID translations, so only the anchor moves and the authored satellite offsets
    // stay valid - the colony keeps its shape, it just grows against a rock now. Before
    // this, __reefIntegration counted 22 bommies with nothing within 0.30 at the
    // junction; 14 colonies were moved 0.1-8.5 units to join one.
    const clusters = [
      [-16.62, -21.3, 1.35, 37,  1.6, 1.0, -0.30,  -1.22, 1.87, -0.40],
      [ 2.42, -26.59, 1.20, 23,  1.75, 1.15, -0.30],
      [16.07, -22.09, 1.15, 51,  1.59, 0.92, -0.25],
      [-19.5, -11.55, 1.05, 67,  1.7, 1.05, -0.15],
      [ 9.26, -10.02, 1.45, 113, 1.77, 1.03, -0.33, -1.3, 1.03, -0.55,  0.93, -1.60, -0.50],
      [ -9.77, -11.53, 1.00, 97, 1.43, 1.05, -0.15],
      [-19.03, -2.57, 0.95, 149, 1.3, 0.7, -0.15],
      [ 11.4,  7.38, 1.20, 181,  1.76, -0.73, -0.35, -1.23, 1.29, -0.40],
      [-17.53, 12.36, 1.50, 223, -1.85, 0.82, -0.48,  1.34, 1.62, -0.45],
      [-1.15,  19.9, 1.35, 241,  2.0, 1.28, -0.35, -1.55, 1.62, -0.30],
      [17.83, 12.70, 1.25, 233,  2.26, -1.22, -0.30],
    ];
    // ONE SOLO MOVED 0.28 UNITS (2026-11-10): this bommie sat 0.269 from a scan rock, INSIDE the
    // planner's 0.05-0.30 window, yet pilot/reef_silhouette_probe.js measured 10.8 px of bare sand
    // between them at the shipped camera — the window's ceiling was set in world units and never
    // checked against the lens. ~40 px/unit at that depth, so 0.30 can show ~12 px of daylight.
    // Slid along the join normal to land at gap 0.082, where the ray-walk reads the pair's own surface
    // over the join (seam 0 px). Seed 79 kept, so the bommie's SHAPE is byte-identical; only x/z moved.
    const solos = [
      [-3.62, -23.12, 1.10, 11], [23.9, 4.2, 0.95, 197], [-23.95, 10.53, 1.00, 211],
      [-6.34, 19.33, 1.10, 251], [22.6, 22.05, 1.15, 257], [26.74, 17.4, 1.00, 263],
      [-27.08, 22.06, 1.00, 269], [20.74, -16.52, 0.90, 61], [-0.658, -17.13, 0.85, 79],
    ];
    const spots = [];
    let colony = 0;
    for (const c of clusters) {
      const id = colony++;
      spots.push([c[0], c[1], c[2], c[3], id]);
      for (let k = 4; k + 3 <= c.length; k += 3)
        spots.push([c[0] + c[k], c[1] + c[k + 1], c[2] * (1 + c[k + 2]), c[3] + k, id]);
    }
    // every solo is a colony of one, so "colony" is a total grouping over the bommies
    for (const s of solos) spots.push([s[0], s[1], s[2], s[3], colony++]);
    // bommieCenters is pushed in SPOTS order, which is also the order coralBommie
    // pushes into window.__corals, so index i here is bommie i there. Element 3 is the
    // colony id: probes must not report an anchor<->satellite join as two bodies
    // interpenetrating - they are one colony, authored to fuse.
    for (const [x, z, s, seed, ci] of spots) {
      const m = coralBommie(x, z, seed, s, coralHeads);
      if (m) m.userData.colony = ci;
      bommieCenters.push([x, z, s, ci]);
    }
    window.__bommies = bommieCenters;   // probe/debug: authored bommie spots + colony id
  }

  // a scatter of small colonies, so the sand between the bommies is not bare:
  // one merged mesh, so 110 extra corals cost a single draw call. Most specks
  // recruit around the bommie clusters (reef recruits fall near the parent),
  // the rest keep open sand from looking printed.
  function coralSpecks() {
    const parts = [];
    const rnd = kitSeed(4242);
    const kinds = [0, 4, 5, 2, 6];
    for (let i = 0; i < 110; i++) {
      const type = kinds[(rnd() * kinds.length) | 0];
      const s = crand(0.20, 0.48);
      const geos = CORAL_KIT[type](9000 + i * 7, s);
      const rot = new THREE.Matrix4().makeRotationY(rnd() * Math.PI * 2);
      let at;
      if (bommieCenters.length && rnd() < 0.72) {
        const [bx, bz, bs] = bommieCenters[(rnd() * bommieCenters.length) | 0];
        const ang = rnd() * Math.PI * 2;
        const r = bs * 1.3 + 0.6 + rnd() * rnd() * bs * 3.4;
        const px = bx + Math.cos(ang) * r, pz = bz + Math.sin(ang) * r;
        at = new THREE.Vector3(Math.max(-30, Math.min(30, px)), -8.06,
                               Math.max(-34, Math.min(26, pz)));
      } else {
        // outer rubble apron around a bommie (deterministic golden-angle sector from i;
        // 0 rnd() and 2 crand() calls on every path so PRNG streams after specks stay bit-identical)
        if (bommieCenters.length) {
          const bc = bommieCenters[(i * 7) % bommieCenters.length];
          const ang = i * 2.399963 + crand(-0.30, 0.30);
          const r = bc[2] * (4.6 + 2.8 * ((i * 0.61803398875) % 1)) + crand(-0.7, 0.7);
          const px = bc[0] + Math.cos(ang) * r, pz = bc[1] + Math.sin(ang) * r;
          at = new THREE.Vector3(Math.max(-30, Math.min(30, px)), -8.06,
                                 Math.max(-34, Math.min(16, pz)));
        } else {
          at = new THREE.Vector3(crand(-30, 30), -8.06, crand(-34, 16));
        }
      }
      for (const g of geos) {
        g.applyMatrix4(rot);
        g.translate(at.x, at.y, at.z);
        paintCoral(g, CORAL_PAL[type][0], CORAL_PAL[type][1]);
        parts.push(g);
      }
    }
    const merged = mergeGeometries(parts, false);
    if (!merged) return null;
    const m = new THREE.Mesh(merged, coralMat);
    // named so probes and shot scripts can exclude it: specks are placed FROM the bommie
    // colonies, so they shift whenever a colony moves, which would confound any A/B of
    // the colonies themselves
    m.name = 'speckField';
    m.castShadow = true;
    m.receiveShadow = true;
    scene.add(m);
    return m;
  }
  coralSpecks();

  return { coralHeads, swayers };
}
