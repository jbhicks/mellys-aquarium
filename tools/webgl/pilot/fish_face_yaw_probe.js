// fish_face_yaw_probe.js — FISH-ART-07 diagnosis probe (measure-only, 2026-11-21).
//
// WHY. The human eye reported the queen angelfish reading as a CYCLOPS at nose-on
// yaw on the TV (story docs/stories/fish-anatomy-and-art.md §FISH-ART-07). Three
// suspect classes: (1) sheet face art, (2) bake geometry foreshortening,
// (3) family artifact. This probe measures which one is real. It edits NOTHING:
// it renders the same yaw fan the shipped turn sheets came from, at the device
// DISPLAY SCALE, and quantifies the eye read (separation, cluster shape, pupil
// contrast) on (a) high-res studio renders, (b) those renders downsampled to
// display px, (c) the shipped production sheet bytes, (d) the source photo.
//
// RIG LAW (deliberately identical to pilot/turn_film_driver.js filmTurn2 —
// the exact path the shipped turn2 sheets were baked from, so every pixel here
// is the same light/camera/yaw math the product art came out of):
//   key 0xffede0/2.6 @(-4,6,5), fill 0xbfe4ff/1.0 @(2,-1,6),
//   hemi 0x9fd8ff->0x5a6a50/1.9, 3200x1800 RGBA RT, fov 32, cam (0,0.3,5)
//   -> (0,0.3,-5), uBob 0, uPhase 0.25, uAmp 25% swim (turn law), metalness 0,
//   half-turn law rotation.y = PI/2 + flip - yaw.  Yaw here: 0 = broadside,
//   90 = head-on (camera axis).  No scene randomness anywhere.
//
// DISPLAY SCALE LAW: the device draws a cell of cell_w px at bucket scale 1.22
// (near). The fan's per-species pixel scale k is ANCHORED to the shipped
// turn2 head-on cell: k = (shipped f4 content width x 1.22) / (neg yaw-90
// content width). One scale across the whole fan, like turn_bake's continuity
// law (single factor over the whole yaw set).
//
// EYE-READ METRICS (per frame):
//   blobs   : dark compact connected components (luma < 120 inside alpha),
//             mean luma + mean RGB so the post-hoc reader can reject the blue
//             head trim (pupils are dark & neutral, the trim is blue).
//   row     : DARK-COLUMN CLUSTERS in the eye-row band (the only separation
//             measure that is honest at 2-px pupil scale): how many dark
//             clusters, their centres, widths, all normalised by the opaque
//             head-row width. nClusters==1 with one wide central mass is the
//             cyclops signature, measured, not tasted.
//   geometry: painted pupil centroid -> skin UV -> nearest GLB vertices ->
//             world-local eye position; nose-on projection of the eye pair and
//             the head silhouette width at the same row, straight from
//             vertices (no paint, no texture).
//
// Usage: run via pilot/fish_face_yaw_probe.py (Playwright). Loads on a
// ?bake=<id>&frames=1 page:  window.__fishFaceProbe(id) ->
//   { measures: {...}, images: [{name, dataUrl}, ...] }
// The caller writes the images; nothing is POSTed, no file leaves the page.
(async () => {
'use strict';

const CFG = {
  queen_angelfish: {
    label: 'queen angelfish', cellW: 120,
    turn2: '/images/fish/turn2_queen_angelfish_r.png', t2cells: 5,
    turn1: '/images/fish/turn_queen_angelfish_r.png', t1cells: 3,
    swim: '/images/fish/queen_angelfish_r.png', swimCells: 24,
    photo: '/tools/fish-photo/src/queen_angelfish.jpg',
  },
  moorish: {
    label: 'moorish idol', cellW: 140,
    turn2: '/images/fish/turn2_moorish_idol_r.png', t2cells: 5,
    turn1: '/images/fish/turn_moorish_idol_r.png', t1cells: 3,
    swim: '/images/fish/moorish_idol_r.png', swimCells: 24,
    photo: '/tools/fish-photo/src/moorish_idol.jpg',
  },
  raccoon: {
    label: 'raccoon butterflyfish', cellW: 105,
    turn2: '/images/fish/turn2_raccoon_butterfly_r.png', t2cells: 5,
    turn1: '/images/fish/turn_raccoon_butterfly_r.png', t1cells: 3,
    swim: '/images/fish/raccoon_butterfly_r.png', swimCells: 24,
    photo: '/tools/fish-photo/src/raccoon_butterfly.jpg',
  },
};

const YAWS = [0, 30, 50, 70, 90];           // rig law: 0 broadside -> 90 head-on
const NEAR = 1.22;                          // near depth-bucket draw scale
const DARK_T = 120;                         // generous luma ceiling; picks post-hoc
const A_TH = 8;                             // alpha floor (film law)

async function loadImg(url) {
  return new Promise((res, rej) => {
    const im = new Image();
    im.onload = () => res(im);
    im.onerror = () => rej(new Error('img load failed: ' + url));
    im.src = url;
  });
}
function toCanvas(img, w, h) {
  const c = document.createElement('canvas');
  c.width = w || img.width; c.height = h || img.height;
  const x = c.getContext('2d', { willReadFrequently: true });
  x.drawImage(img, 0, 0, c.width, c.height);
  return c;
}

// ---------------- pixel measurement (pure, deterministic) -------------------

function contentStats(m) {                       // alpha>8 content bbox + area
  let x0 = 1e9, x1 = -1, y0 = 1e9, y1 = -1, area = 0;
  for (let y = 0; y < m.h; y++) {
    const r = y * m.w * 4;
    for (let x = 0; x < m.w; x++) {
      if (m.data[r + x * 4 + 3] > A_TH) {
        area++;
        if (x < x0) x0 = x; if (x > x1) x1 = x;
        if (y < y0) y0 = y; if (y > y1) y1 = y;
      }
    }
  }
  return { x0, x1, y0, y1, w: x1 - x0 + 1, h: y1 - y0 + 1, area };
}

function luma(d, i) { return 0.2126 * d[i] + 0.7152 * d[i + 1] + 0.0722 * d[i + 2]; }

// Fallback eye finder for species whose eye pigment merges into body bands in
// global connected-component space (moorish): scan the shared head uv zone for a
// small dark core surrounded by LIGHT face tissue (periocular ring contrast).
function headZoneEye(skm, pos, uvs) {
  const { data: d, w, h } = skm;
  const mk = new Uint8Array(w * h);
  const x0 = Math.floor(0.86 * w), x1 = Math.ceil(0.945 * w);       // stop before atlas margin
  const y0 = Math.floor((1 - 0.72) * h), y1 = Math.ceil((1 - 0.55) * h);
  for (let y = y0; y < y1; y++) for (let x = x0; x < x1; x++) {
    const i = (y * w + x) * 4;
    if (luma(d, i) < 70 && d[i + 2] <= d[i] + 40) mk[y * w + x] = 1;
  }
  const cs = darkComps(skm, mk).filter(c => c.area >= 150 && c.area <= 0.004 * w * h);
  let best = null;
  for (const c of cs) {
    const cx = Math.round(c.cx), cy = Math.round(c.cy), r = 28;
    let s = 0, n2 = 0;
    for (let y = Math.max(0, cy - r); y < Math.min(h, cy + r); y++)
      for (let x = Math.max(0, cx - r); x < Math.min(w, cx + r); x++) {
        if (mk[y * w + x]) continue;
        s += luma(d, (y * w + x) * 4); n2++;
      }
    const ring = n2 ? s / n2 : 0;
    if (!best || ring > best.ring) best = { c, ring };
  }
  if (!best || best.ring < 100) return null;                       // no light-surrounded eye
  const e = best.c, u = e.cx / w, v = 1 - e.cy / h;
  const pts = [];
  for (let i = 0; i < uvs.count; i++) {
    const du = uvs.getX(i) - u, dv = uvs.getY(i) - v;
    if (du * du + dv * dv <= 0.05 * 0.05) pts.push([pos.getX(i), pos.getY(i), pos.getZ(i)]);
  }
  return pts.length >= 50 ? { e, u, v, pts, ringLuma: Math.round(best.ring * 10) / 10 } : null;
}

// Dark-mask (alpha>A_TH && luma<DARK_T) connected components + row clustering.
function darkMask(m) {                            // Uint8 1 = dark pixel
  const { data: d, w, h } = m;
  const mk = new Uint8Array(w * h);
  for (let p = 0; p < w * h; p++) {
    const i = p * 4;
    if (d[i + 3] <= A_TH) continue;
    const L = luma(d, i);
    if (L >= DARK_T) continue;
    // pupil-ish: dark and NOT pure saturated trim blue (blue rim lit reads ~150
    // luma but shaded blue can be <100 with b >> r; black skin tints dark-neutral)
    if (d[i + 2] > d[i] + 60 && L > 45) continue;
    mk[p] = 1;
  }
  return mk;
}

// Connected components over the dark mask; returns comps sorted darkest-first.
function darkComps(m, mk) {
  const { w, h } = m;
  const lab = new Int32Array(w * h).fill(-1);
  const stack = new Int32Array(w * h);
  const comps = [];
  for (let y = 0; y < h; y++) {
    for (let x = 0; x < w; x++) {
      const p0 = y * w + x;
      if (lab[p0] !== -1 || !mk[p0]) continue;
      let n = 0, sx = 0, sy = 0, sr = 0, sg = 0, sb = 0, sl = 0;
      let mx0 = x, mx1 = x, my0 = y, my1 = y, top = 0;
      stack[top++] = p0; lab[p0] = comps.length;
      while (top > 0) {
        const p = stack[--top];
        const px = p % w, py = (p - px) / w, i = p * 4;
        n++; sx += px; sy += py;
        sr += m.data[i]; sg += m.data[i + 1]; sb += m.data[i + 2]; sl += luma(m.data, i);
        if (px < mx0) mx0 = px; if (px > mx1) mx1 = px;
        if (py < my0) my0 = py; if (py > my1) my1 = py;
        if (px > 0 && lab[p - 1] === -1 && mk[p - 1]) { lab[p - 1] = 0; stack[top++] = p - 1; }
        if (px < w - 1 && lab[p + 1] === -1 && mk[p + 1]) { lab[p + 1] = 0; stack[top++] = p + 1; }
        if (py > 0 && lab[p - w] === -1 && mk[p - w]) { lab[p - w] = 0; stack[top++] = p - w; }
        if (py < h - 1 && lab[p + w] === -1 && mk[p + w]) { lab[p + w] = 0; stack[top++] = p + w; }
      }
      const bw = mx1 - mx0 + 1, bh = my1 - my0 + 1;
      comps.push({ area: n, cx: Math.round((sx / n) * 10) / 10, cy: Math.round((sy / n) * 10) / 10,
        bw, bh, fill: Math.round((n / (bw * bh)) * 1000) / 1000,
        mean: Math.round((sl / n) * 10) / 10,
        rgb: [Math.round(sr / n), Math.round(sg / n), Math.round(sb / n)] });
    }
  }
  comps.sort((a, b) => a.mean - b.mean);
  return comps;
}

// Dark-column clusters in the eye-row band: the honest separation metric at
// 2-px pupil scale. Band = rows [y0b..y1b]; clusters split at opaque gaps.
function rowClusters(m, mk, y0b, y1b, x0, x1) {
  const { w } = m;
  const colHas = new Uint8Array(w);
  const colN = new Uint16Array(w);
  for (let y = y0b; y <= y1b; y++) {
    const r = y * w;
    for (let x = x0; x <= x1; x++) if (mk[r + x]) { colHas[x] = 1; colN[x]++; }
  }
  const clusters = [];
  let start = -1;
  for (let x = x0; x <= x1 + 1; x++) {
    if (x <= x1 && colHas[x]) { if (start < 0) start = x; }
    else if (start >= 0) {
      let sx = 0, sn = 0;
      for (let q = start; q < x; q++) { sx += q * colN[q]; sn += colN[q]; }
      clusters.push({ x0: start, x1: x - 1, wpx: x - start, cx: Math.round((sx / Math.max(1, sn)) * 10) / 10,
        px: sn });
      start = -1;
    }
  }
  return clusters;
}

function headRun(m, rowY) {                       // longest opaque run at the row
  const { data: d, w } = m;
  let best = 0, run = 0;
  for (let x = 0; x < w; x++) {
    if (d[(rowY * w + x) * 4 + 3] > A_TH) run++; else { best = Math.max(best, run); run = 0; }
  }
  return Math.max(best, run);
}

// The eye-read for one frame: blobs + row clusters + contrast ring.
function eyeRead(m) {
  const cs = contentStats(m);
  if (cs.area < 40) return { empty: true };
  const mk = darkMask(m);
  const comps = darkComps(m, mk);
  const minA = Math.max(2, Math.round(0.00004 * cs.area));
  const cands = comps.filter(c => c.area >= minA && c.area <= 0.15 * cs.area && c.fill >= 0.30);
  // pupil pick: dark, neutral (blue trim has b >> r), compact
  const eyes = cands.filter(c => c.mean < 105 && c.rgb[2] <= c.rgb[0] + 25).slice(0, 4);
  const out = {
    content: { w: cs.w, h: cs.h, area: cs.area, x0: cs.x0, y0: cs.y0 },
    darkComps: comps.slice(0, 6),
    eyes: eyes.map(e => ({ ...e, aspect: Math.round((e.bw / e.bh) * 100) / 100 })),
  };
  if (!eyes.length) { out.verdict = 'no-eye-blob'; return out; }
  const e0 = eyes[0];
  out.pupilDia = Math.round(Math.sqrt(e0.bw * e0.bh) * 10) / 10;
  out.pupilLuma = e0.mean;
  // ring contrast around the darkest neutral candidate
  const { data: d, w, h } = m;
  let ring = 0, rn = 0, core = 0, cn = 0;
  const cx = Math.round(e0.cx), cy = Math.round(e0.cy);
  for (let y = Math.max(0, cy - 4); y <= Math.min(h - 1, cy + 4); y++) {
    for (let x = Math.max(0, cx - 4); x <= Math.min(w - 1, cx + 4); x++) {
      const i = (y * w + x) * 4;
      if (d[i + 3] <= A_TH) continue;
      const r = Math.max(Math.abs(x - cx), Math.abs(y - cy));
      if (r <= 1) { core += luma(d, i); cn++; }
      else if (r >= 2 && r <= 3) { ring += luma(d, i); rn++; }
    }
  }
  out.coreLuma = cn ? Math.round(core / cn * 10) / 10 : null;
  out.ringLuma = rn ? Math.round(ring / rn * 10) / 10 : null;
  out.contrast = (out.coreLuma && out.ringLuma != null) ? Math.round(out.ringLuma / out.coreLuma * 100) / 100 : null;
  // eye-row dark clusters
  const band = Math.max(1, Math.round(out.pupilDia / 2));
  const y0b = Math.max(0, cy - band), y1b = Math.min(h - 1, cy + band);
  const cl = rowClusters(m, mk, y0b, y1b, cs.x0, cs.x1);
  out.headRowW = headRun(m, cy);
  const big = cl.filter(c => c.px >= Math.max(1, Math.round(0.5 * out.pupilDia)));
  out.rowClusters = big.map(c => ({ ...c, cxOverHead: Math.round(((c.cx - cs.x0) / Math.max(1, out.headRowW)) * 1000) / 1000 }));
  out.nDarkClusters = big.length;
  if (big.length >= 2) {
    out.sepRowPx = Math.round((big[big.length - 1].cx - big[0].cx) * 10) / 10;
    out.sepRowOverHead = Math.round((out.sepRowPx / Math.max(1, out.headRowW)) * 1000) / 1000;
  }
  if (big.length === 1) {
    out.oneMassWidthOverHead = Math.round((big[0].wpx / Math.max(1, out.headRowW)) * 1000) / 1000;
  }
  // blob-level separation (meaningful at high res only)
  if (eyes.length >= 2) {
    const e1 = eyes[1];
    out.sepPx = Math.round(Math.hypot(e0.cx - e1.cx, e0.cy - e1.cy) * 10) / 10;
    out.sepOverDia = Math.round((out.sepPx / out.pupilDia) * 100) / 100;
  }
  out.onlyOneEye = eyes.length < 2;
  return out;
}

// ---------------- shipped-sheet / photo loading -----------------------------
async function sheetCells(url, n, picks) {
  const im = await loadImg(url);
  const cw = Math.floor(im.width / n);
  const out = [];
  for (const i of picks) {
    const c = document.createElement('canvas');
    c.width = cw; c.height = im.height;
    c.getContext('2d', { willReadFrequently: true })
      .drawImage(im, i * (im.width / n), 0, im.width / n, im.height, 0, 0, cw, im.height);
    out.push({ cell: i, canvas: c });
  }
  out.sheetW = cw; out.sheetH = im.height;
  return out;
}
function canvasMode(c) {
  const x = c.getContext('2d', { willReadFrequently: true });
  const d = x.getImageData(0, 0, c.width, c.height);
  return { data: d.data, w: c.width, h: c.height };
}
function canvasRaw(m) {
  const c = document.createElement('canvas');
  c.width = m.w; c.height = m.h;
  c.getContext('2d').putImageData(new ImageData(m.data, m.w, m.h), 0, 0);
  return c;
}
function scaledMode(m, k) {                       // bilinear (device-like) scale
  const c = document.createElement('canvas');
  c.width = Math.max(1, Math.round(m.w * k)); c.height = Math.max(1, Math.round(m.h * k));
  const x = c.getContext('2d', { willReadFrequently: true });
  x.imageSmoothingEnabled = true;
  x.drawImage(canvasRaw(m), 0, 0, c.width, c.height);
  return canvasMode(c);
}

// Seeded pupil search for opaque images (photos): darkest point -> window ->
// compact dark comps. The photo's shaded body merges into one percolated dark
// mass at global T, so a global blob scan cannot isolate the pupil there.
function photoEye(m) {
  const { data: d, w, h } = m;
  let bi = -1, bl = 1e9;
  for (let p = 0; p < w * h; p += 1) {
    const i = p * 4;
    if (d[i + 3] <= A_TH) continue;
    const L = luma(d, i);
    if (L < bl) { bl = L; bi = p; }
  }
  if (bi < 0) return { error: 'no opaque pixels' };
  const cx = bi % w, cy = (bi - cx) / w;
  const r = 140;
  const x0 = Math.max(0, cx - r), x1 = Math.min(w - 1, cx + r);
  const y0 = Math.max(0, cy - r), y1 = Math.min(h - 1, cy + r);
  const cw = x1 - x0 + 1, ch = y1 - y0 + 1;
  const win = { data: new Uint8ClampedArray(cw * ch * 4), w: cw, h: ch };
  for (let y = 0; y < ch; y++) {
    for (let x = 0; x < cw; x++) {
      const i = ((y0 + y) * w + (x0 + x)) * 4, o = (y * cw + x) * 4;
      win.data[o] = d[i]; win.data[o + 1] = d[i + 1]; win.data[o + 2] = d[i + 2]; win.data[o + 3] = 255;
    }
  }
  const mk = darkMask(win);
  const comps = darkComps(win, mk).filter(c => c.fill >= 0.30 && c.area <= 0.25 * cw * ch);
  const e = comps.find(c => c.rgb[2] <= c.rgb[0] + 25) || comps[0] || null;
  const out = { window: [cx, cy, cw, ch], eye: e && { ...e, aspect: Math.round(e.bw / e.bh * 100) / 100 } };
  if (e) {
    const dia = Math.round(Math.sqrt(e.bw * e.bh) * 10) / 10;
    out.pupilDia = dia;
    let ring = 0, rn = 0;
    const ecx = Math.round(e.cx) + x0, ecy = Math.round(e.cy) + y0, r0 = Math.ceil(dia / 2);
    for (let y = Math.max(0, ecy - 2 * r0); y <= Math.min(h - 1, ecy + 2 * r0); y++) {
      for (let x = Math.max(0, ecx - 2 * r0); x <= Math.min(w - 1, ecx + 2 * r0); x++) {
        const rr = Math.max(Math.abs(x - ecx), Math.abs(y - ecy));
        if (rr < r0 || rr > 2.2 * r0) continue;
        const i = (y * w + x) * 4;
        ring += luma(d, i); rn++;
      }
    }
    out.ringLuma = rn ? Math.round(ring / rn * 10) / 10 : null;
    out.contrast = out.ringLuma != null ? Math.round(out.ringLuma / e.mean * 100) / 100 : null;
    out.eyeXY = [Math.round(e.cx + x0), Math.round(e.cy + y0)];
  }
  return out;
}

// ---------------- the probe --------------------------------------------------
window.__fishFaceProbe = async function (id) {
  const T = await import('three');
  const cfg = CFG[id];
  if (!cfg) return { error: 'no cfg for ' + id };
  const S = window.__scene, C = window.__camera, R = window.__renderer;
  const fish = window.__fleet && window.__fleet[0];
  if (!fish) return { error: 'no bake fish' };
  const measures = { id, label: cfg.label, cellW: cfg.cellW, fan: {}, sheets: {}, geometry: {} };
  const images = [];

  // ---- shipped sheet cells: native + device(1.22) scale ----------------------
  const t2 = await sheetCells(cfg.turn2, cfg.t2cells, [0, 3, 4]);
  const t1 = await sheetCells(cfg.turn1, cfg.t1cells, [1, 2]);
  const sw = await sheetCells(cfg.swim, cfg.swimCells, [0]);
  for (const [tag, list] of [['turn2', t2], ['turn1', t1], ['swim', sw]]) {
    measures.sheets[tag] = { cell: [list.sheetW, list.sheetH], cells: {} };
    for (const { cell, canvas } of list) {
      const native = canvasMode(canvas);
      const dev = scaledMode(native, NEAR);
      measures.sheets[tag].cells['f' + cell] = { native: eyeRead(native), device: eyeRead(dev) };
    }
  }
  const f4cs = contentStats(canvasMode(t2.find(x => x.cell === 4).canvas));

  // ---- studio rig (filmTurn2 law) -------------------------------------------
  window.pauseAll(true);
  const oldBg = S.background, oldFog = S.fog;
  S.background = null; S.fog = null;
  R.setClearColor(0x000000, 0);
  S.children.filter(o => o.isLight).forEach(l => { S.remove(l); });
  const key = new T.DirectionalLight(0xffede0, 2.6); key.position.set(-4, 6, 5); S.add(key);
  const fill = new T.DirectionalLight(0xbfe4ff, 1.0); fill.position.set(2, -1, 6); S.add(fill);
  const hemi = new T.HemisphereLight(0x9fd8ff, 0x5a6a50, 1.9); S.add(hemi);
  const rig = new Set([key, fill, hemi]);
  fish.mesh.position.set(0, 0.3, -5);
  fish.uniforms.uAmp.value = 0.15375; fish.uniforms.uPivot.value.set(0, 0, 0);
  fish.uniforms.uBob.value = 0; fish.uniforms.uPhase.value = 0.25;
  fish.mesh.traverse(ch => { if (ch.material) { ch.material.metalness = 0; ch.material.needsUpdate = true; } });
  R.setPixelRatio(1);
  const RT = new T.WebGLRenderTarget(3200, 1800, { samples: 0 });
  RT.texture.format = T.RGBAFormat; RT.texture.type = T.UnsignedByteType;
  C.fov = 32; C.aspect = 3200 / 1800; C.position.set(0, 0.3, 5); C.up.set(0, 1, 0);
  C.lookAt(0, 0.3, -5); C.updateProjectionMatrix(); C.updateMatrixWorld(true);
  const buf = new Uint8Array(3200 * 1800 * 4);
  const toMode = (b) => {   // flip rows into image orientation
    const out = new Uint8ClampedArray(b.length);
    for (let y = 0; y < 1800; y++) out.set(b.subarray((1799 - y) * 3200 * 4, (1800 - y) * 3200 * 4), y * 3200 * 4);
    return { data: out, w: 3200, h: 1800 };
  };
  const crops = {};
  let negW90 = 0;
  for (const th of YAWS) {
    fish.mesh.rotation.set(0, Math.PI / 2 + (fish.flip ? Math.PI : 0) - th * Math.PI / 180, 0);
    fish.mesh.updateMatrixWorld(true);
    for (const ch of S.children) {
      if (ch === fish.mesh || rig.has(ch)) continue;
      if (ch.__wv === undefined) ch.__wv = ch.visible;
      ch.visible = false;
    }
    R.setRenderTarget(RT); R.clear(0, 0, 0, 0); R.render(S, C);
    R.readRenderTargetPixels(RT, 0, 0, 3200, 1800, buf);
    R.setRenderTarget(null);
    const mode = toMode(buf);
    crops[th] = { mode, cs: contentStats(mode) };
    measures.fan['yaw' + th] = { hi: eyeRead(mode) };
    if (th === 90) negW90 = crops[th].cs.w;
  }
  // fan pixel scale anchored on the shipped head-on cell (single factor law)
  const k = negW90 ? (f4cs.w * NEAR) / negW90 : 0;
  measures.fanScale = { negHeadOnW: negW90, shippedF4ContentW: f4cs.w, k, near: NEAR };
  for (const th of YAWS) {
    const { mode, cs } = crops[th];
    const pad = 6;
    const sw2 = cs.x1 - cs.x0 + 1 + 2 * pad, sh2 = cs.y1 - cs.y0 + 1 + 2 * pad;
    const src = canvasRaw(mode);
    const dc = document.createElement('canvas');
    dc.width = Math.max(1, Math.round(sw2 * k)); dc.height = Math.max(1, Math.round(sh2 * k));
    const dx = dc.getContext('2d', { willReadFrequently: true });
    dx.imageSmoothingEnabled = true;
    dx.drawImage(src, cs.x0 - pad, cs.y0 - pad, sw2, sh2, 0, 0, dc.width, dc.height);
    measures.fan['yaw' + th].device = eyeRead(canvasMode(dc));
    if (th === 90 || th === 50) {
      const hc = document.createElement('canvas');
      hc.width = Math.round(sw2 / 2); hc.height = Math.round(sh2 / 2);
      hc.getContext('2d').drawImage(src, cs.x0 - pad, cs.y0 - pad, sw2, sh2, 0, 0, hc.width, hc.height);
      images.push({ name: 'FISH-ART-07-hi-' + id + '-yaw' + th + '.png', dataUrl: hc.toDataURL('image/png') });
    }
    crops[th].devCanvas = dc;
  }

  // ---- geometry truth: painted eye -> vertices -> nose-on projection ---------
  const geoOut = measures.geometry;
  {
    let child = null;
    fish.mesh.traverse(ch => { if (!child && ch.geometry && ch.geometry.attributes.uv && ch.material && ch.material.map) child = ch; });
    if (child) {
      const skinImg = child.material.map.image;
      const skm = canvasMode(toCanvas(skinImg));
      const skinEyes = darkComps(skm, darkMask(skm)).filter(c => c.fill >= 0.30 && c.mean < 100 &&
        c.rgb[2] <= c.rgb[0] + 25 &&
        c.area >= 0.00004 * skm.w * skm.h && c.area <= 0.02 * skm.w * skm.h).slice(0, 3);
      geoOut.skinDarkBlobs = skinEyes;
      const pos = child.geometry.attributes.position, uvs = child.geometry.attributes.uv;
      // candidate blobs darkest-first; keep the first whose uv-neighbourhood has
      // real verts (atlas-margin blacks have none — moorish guard)
      let island = null;
      for (const e of skinEyes.slice(0, 3)) {
        const u0 = e.cx / skm.w, v0 = 1 - e.cy / skm.h;
        let bestD0 = 1e9;
        for (let i = 0; i < uvs.count; i++) {
          const du = uvs.getX(i) - u0, dv = uvs.getY(i) - v0;
          const dd = du * du + dv * dv;
          if (dd < bestD0) bestD0 = dd;
        }
        if (bestD0 > 0.01 * 0.01) continue;                   // not a real eye patch
        const rad0 = 0.05 * 0.05;                            // forensics-matched ±0.05 uv
        const pts = [];
        for (let i = 0; i < uvs.count; i++) {
          const du = uvs.getX(i) - u0, dv = uvs.getY(i) - v0;
          if (du * du + dv * dv <= rad0) pts.push([pos.getX(i), pos.getY(i), pos.getZ(i)]);
        }
        if (pts.length >= 50) { island = { e, u: u0, v: v0, pts }; break; }
      }
      if (island) geoOut.eyeFinder = 'compact-blob';
      else { island = headZoneEye(skm, pos, uvs); if (island) geoOut.eyeFinder = 'head-zone-ring'; }
      if (island) {
        const e = island.e;
        geoOut.eyeUV = [Math.round(island.u * 10000) / 10000, Math.round(island.v * 10000) / 10000];
        geoOut.pupilTexelDia = Math.round(Math.sqrt(e.bw * e.bh) * 10) / 10;
        const pts = island.pts;
        // two-wall split by lateral sign (both body walls share the eye uv patch)
        let nA = 0, nB = 0, aX = 0, aY = 0, aZ = 0, bX = 0, bY = 0, bZ = 0;
        for (const [x, y, z] of pts) {
          if (x >= 0) { nA++; aX += x; aY += y; aZ += z; } else { nB++; bX += x; bY += y; bZ += z; }
        }
        let wallA = null, wallB = null;
        if (nA >= 10 && nB >= 10) {
          wallA = [aX / nA, aY / nA, aZ / nA];
          wallB = [bX / nB, bY / nB, bZ / nB];
          geoOut.eyeWalls = { a: wallA.map(t => Math.round(t * 1000) / 1000), b: wallB.map(t => Math.round(t * 1000) / 1000),
            verts: [nA, nB] };
        }        geoOut.eyeLocal = { xyz: [
          Math.round(pts.reduce((s, p) => s + p[0], 0) / pts.length * 1000) / 1000,
          Math.round(pts.reduce((s, p) => s + p[1], 0) / pts.length * 1000) / 1000,
          Math.round(pts.reduce((s, p) => s + p[2], 0) / pts.length * 1000) / 1000], verts: pts.length };
        const eyeX = pts.reduce((s, p) => s + p[0], 0) / pts.length, eyeY = pts.reduce((s, p) => s + p[1], 0) / pts.length, eyeZ = pts.reduce((s, p) => s + p[2], 0) / pts.length;
        let zmax = -1e9, zmin = 1e9;
        for (let i = 0; i < pos.count; i++) { const zz = pos.getZ(i);
          zmax = Math.max(zmax, zz); zmin = Math.min(zmin, zz); }
        const bodyLen = zmax - zmin;
        geoOut.pupilTexelOverBodyLen = Math.round(geoOut.pupilTexelDia / bodyLen * 100) / 100; // texel vs local units caveat
        // head zone (forward 22% of body length in local +Z): lateral extents
        let headXmax = 0, headXmaxAtEye = 0;
        for (let i = 0; i < pos.count; i++) {
          if (pos.getZ(i) > zmax - 0.22 * bodyLen) {
            headXmax = Math.max(headXmax, Math.abs(pos.getX(i)));
            if (Math.abs(pos.getY(i) - eyeY) < 0.06 * bodyLen) headXmaxAtEye = Math.max(headXmaxAtEye, Math.abs(pos.getX(i)));
          }
        }
        geoOut.head = { zmax: Math.round(zmax * 1000) / 1000, zmin: Math.round(zmin * 1000) / 1000,
          bodyLen: Math.round(bodyLen * 1000) / 1000,
          headXmax: Math.round(headXmax * 1000) / 1000,
          headXmaxAtEyeRow: Math.round(headXmaxAtEye * 1000) / 1000,
          eyeX: Math.round(eyeX * 1000) / 1000, eyeY: Math.round(eyeY * 1000) / 1000,
          eyeXOverHeadHalfWidth: Math.round((Math.abs(eyeX) / Math.max(1e-6, headXmaxAtEye)) * 1000) / 1000,
          eyeInset: Math.round((headXmaxAtEye - Math.abs(eyeX)) * 1000) / 1000 };
        // anchor sanity: real fish eyes sit laterally; a "pupil" found at the
        // nose-tip seam (walls converge) is a detector false-positive (moorish
        // throat dot) -> void the geometry rows rather than report them
        if (wallA && (Math.abs(wallA[0]) < 0.15 * headXmaxAtEye || Math.abs(wallB[0]) < 0.15 * headXmaxAtEye)) {
          geoOut.eyeWallsRejected = { reason: 'pilot at nose-tip seam, not lateral eye',
            eyeXOfHeadHalf: Math.round(Math.abs(wallA[0]) / headXmaxAtEye * 1000) / 1000 };
          wallA = wallB = null;
          geoOut.eyeWalls = undefined; geoOut.eyeFinder = undefined;
        }
        // nose-on (yaw 90) projection straight from VERTICES (no paint):
        // localToWorld applies the mesh matrix incl. scale — pass RAW local.
        const pv = new T.Vector3();
        const proj = (x, y, z) => { pv.set(x, y, z); fish.mesh.localToWorld(pv); pv.project(C);
          return { x: (pv.x + 1) / 2 * 3200, y: (1 - pv.y) / 2 * 1800 }; };
        if (wallA) {
        const pl = proj(...(wallA || [eyeX, eyeY, eyeZ])), pr = proj(...(wallB || [-eyeX, eyeY, eyeZ]));
        if (wallA) geoOut.eyeWallsProjected = { a: [Math.round(pl.x * 10) / 10, Math.round(pl.y * 10) / 10],
          b: [Math.round(pr.x * 10) / 10, Math.round(pr.y * 10) / 10] };
        const pc = proj(0, eyeY, zmax);   // projected nose tip (sanity: should be image centre)
        const pL = proj(headXmaxAtEye, eyeY, eyeZ), pR = proj(-headXmaxAtEye, eyeY, eyeZ);
        geoOut.noseOn = {
          eyePairPx: Math.round(Math.abs(pl.x - pr.x) * 10) / 10,
          headPairPx: Math.round(Math.abs(pL.x - pR.x) * 10) / 10,
          sepOverHead: Math.round((Math.abs(pl.x - pr.x) / Math.max(1e-6, Math.abs(pL.x - pR.x))) * 1000) / 1000,
          eyeLpx: Math.round(pl.x * 10) / 10, eyeRpx: Math.round(pr.x * 10) / 10,
          noseTipPx: [Math.round(pc.x * 10) / 10, Math.round(pc.y * 10) / 10],
          silhouetteRowWpx: headRun(crops[90].mode, Math.max(0, Math.min(1799, Math.round(pl.y)))),
        };
        geoOut.noseOn.sepOverSilhouette = Math.round((geoOut.noseOn.eyePairPx / Math.max(1, geoOut.noseOn.silhouetteRowWpx)) * 1000) / 1000;
        geoOut.eyeProjected = { eyeL: [Math.round(pl.x), Math.round(pl.y)], eyeR: [Math.round(pr.x), Math.round(pr.y)] };
        // ---- anchor verification: raycast through the projected wall-eye pixels,
        // sample the actual skin texel hit, and stamp crosshairs on the yaw-90
        // render (3x) so a human can confirm the anchor lands on the eye art.
        {
          const ray = (px, py) => {
            const rc = new T.Raycaster();
            rc.setFromCamera(new T.Vector2((px / 3200) * 2 - 1, -((py / 1800) * 2 - 1)), C);
            const hits = rc.intersectObject(fish.mesh, true);
            if (!hits.length || !hits[0].uv) return null;
            const uvv = hits[0].uv;
            const tx = Math.min(skm.w - 1, Math.max(0, Math.round(uvv.x * skm.w)));
            const ty = Math.min(skm.h - 1, Math.max(0, Math.round((1 - uvv.y) * skm.h)));
            const i = (ty * skm.w + tx) * 4;
            return { uv: [Math.round(uvv.x * 1000) / 1000, Math.round(uvv.y * 1000) / 1000],
              dist: Math.round(hits[0].distance * 1000) / 1000,
              rgb: [skm.data[i], skm.data[i + 1], skm.data[i + 2]] };
          };
          geoOut.wallRaycasts = { a: ray(pl.x, pl.y), b: ray(pr.x, pr.y) };
          const { mode, cs } = crops[90];
          const pad = 6, x0 = cs.x0 - pad, y0 = cs.y0 - pad;
          const sw2 = cs.x1 - cs.x0 + 1 + 2 * pad, sh2 = cs.y1 - cs.y0 + 1 + 2 * pad;
          const zc = 3, bar = 30;
          const cA = document.createElement('canvas');
          cA.width = sw2 * zc; cA.height = sh2 * zc + bar;
          const gA = cA.getContext('2d');
          gA.fillStyle = '#101418'; gA.fillRect(0, 0, cA.width, cA.height);
          gA.imageSmoothingEnabled = false;
          gA.drawImage(canvasRaw(mode), x0, y0, sw2, sh2, 0, bar, sw2 * zc, sh2 * zc);
          const cross = (px, py, col, txt) => {
            const zx = (px - x0) * zc, zy = (py - y0) * zc;
            gA.strokeStyle = col; gA.lineWidth = 1;
            gA.beginPath(); gA.moveTo(zx - 14, zy); gA.lineTo(zx + 14, zy);
            gA.moveTo(zx, zy - 14); gA.lineTo(zx, zy + 14); gA.stroke();
            gA.fillStyle = col; gA.font = '11px monospace'; gA.fillText(txt, zx - 12, zy - 18);
          };
          cross(pl.x, pl.y, '#ff3355', 'wallA ' + (geoOut.wallRaycasts.a ? geoOut.wallRaycasts.a.rgb.join(',') : 'MISS'));
          cross(pr.x, pr.y, '#33aaff', 'wallB ' + (geoOut.wallRaycasts.b ? geoOut.wallRaycasts.b.rgb.join(',') : 'MISS'));
          gA.fillStyle = '#e6e6e6'; gA.font = '12px monospace';
          gA.fillText(id + ' nose-on + eye-anchor crosshairs (3x) — finder: ' + (geoOut.eyeFinder || '?'), 6, 14);
          images.push({ name: 'FISH-ART-07-anchor-' + id + '.png', dataUrl: cA.toDataURL('image/png') });
        }
        }
      }
    } else geoOut.error = 'no textured mesh with uv';
  }

  // ---- source photo eye read --------------------------------------------------
  try {
    const ph = await loadImg(cfg.photo);
    const sc = Math.min(1, 1400 / ph.width);
    const pc = toCanvas(ph, Math.round(ph.width * sc), Math.round(ph.height * sc));
    const pm = canvasMode(pc);
    const pe = photoEye(pm);
    measures.photo = { size: [pm.w, pm.h], scale: sc, ...pe };
    // fish silhouette extent at the eye row (head-height proxy): count opaque
    // (non-background) by bg colour seeded at the corner
    const { data: d, w, h } = pm;
    const br = d[0], bgc = d[1], bb = d[2];
    const rowY = pe.eyeXY ? Math.max(0, Math.min(h - 1, pe.eyeXY[1])) : Math.round(h / 2);
    let run = 0;
    for (let x = 0; x < w; x++) {
      const i = (rowY * w + x) * 4;
      const near = Math.abs(d[i] - br) < 40 && Math.abs(d[i + 1] - bgc) < 40 && Math.abs(d[i + 2] - bb) < 40;
      run = near ? 0 : run + 1;
      // longest run computed via best tracker below
      if (near) { measures.photo._b = Math.max(measures.photo._b || 0, run); run = 0; }
    }
    measures.photo.bodyRowW = measures.photo._b || 0;
    delete measures.photo._b;
    if (pe.pupilDia) measures.photo.pupilOverBodyRow = Math.round((pe.pupilDia / Math.max(1, measures.photo.bodyRowW)) * 1000) / 1000;
  } catch (err) { measures.photo = { error: String(err.message || err) }; }

  // ---- evidence images --------------------------------------------------------
  // per-species fan row at display scale (the whole point)
  {
    const pad = 10, head = 18;
    const panels = YAWS.map(th => crops[th].devCanvas);
    const W = panels.reduce((a, c) => a + c.width + pad, pad);
    const H = Math.max(...panels.map(c => c.height)) + head + pad;
    const c = document.createElement('canvas'); c.width = W; c.height = H;
    const x = c.getContext('2d');
    x.fillStyle = '#28303a'; x.fillRect(0, 0, W, H);
    x.fillStyle = '#e6e6e6'; x.font = '12px monospace';
    let px = pad;
    for (let i = 0; i < YAWS.length; i++) {
      x.fillText('yaw ' + YAWS[i] + (YAWS[i] === 90 ? ' (head-on)' : ''), px, 12);
      x.drawImage(panels[i], px, head);
      px += panels[i].width + pad;
    }
    x.fillText(cfg.label + ' - studio fan @device display scale', pad, H - 2);
    images.push({ name: 'FISH-ART-07-fan-' + id + '.png', dataUrl: c.toDataURL('image/png') });
  }
  // shipped sheet cells at device scale (same row law)
  {
    const pad = 10, head = 18;
    const list = [['t2f0 broadside', t2[0]], ['t2f3 67.5', t2[1]], ['t2f4 (head-on)', t2[2]],
      ['t1f2 58', t1[0]], ['t1f3 85', t1[1]], ['swim f0', sw[0]]];
    const cvs = list.map(([, e]) => canvasRaw(scaledMode(canvasMode(e.canvas), NEAR)));
    const W = cvs.reduce((a, c) => a + c.width + pad, pad);
    const H = Math.max(...cvs.map(c => c.height)) + head + pad;
    const c = document.createElement('canvas'); c.width = W; c.height = H;
    const x = c.getContext('2d');
    x.fillStyle = '#28303a'; x.fillRect(0, 0, W, H);
    x.fillStyle = '#e6e6e6'; x.font = '12px monospace';
    let px = pad;
    for (let i = 0; i < cvs.length; i++) {
      x.fillText(list[i][0], px, 12);
      x.drawImage(cvs[i], px, head);
      px += cvs[i].width + pad;
    }
    x.fillText(cfg.label + ' - SHIPPED sheet bytes @near-bucket 1.22x', pad, H - 2);
    images.push({ name: 'FISH-ART-07-sheet-' + id + '.png', dataUrl: c.toDataURL('image/png') });
  }

  // teardown
  S.children.filter(o => rig.has(o)).forEach(l => S.remove(l));
  for (const ch of S.children) if (ch.__wv !== undefined) { ch.visible = ch.__wv; delete ch.__wv; }
  S.background = oldBg; S.fog = oldFog; RT.dispose();
  return { measures, images };
};

window.__fishFaceCfg = CFG;
window.__fishFaceConsts = { YAWS, NEAR, DARK_T, A_TH };
})();
