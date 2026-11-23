// Caustics / wet-specular "living light" audit (witness rig, BOARD line 39).
// Run inside the live studio page via browser.evaluate the same way
// turn_film_driver.js is used:
//   const src = await (await fetch('/tools/webgl/pilot/caustics_audit.js')).text();
//   eval(src); return await window.__causticsAudit();
//
// Measures, on the live composed frame, the three laws the audit exists for:
//  1. SAND DAPPLE MOVES - render at uTime t and t+55, mean |rel luminance
//     delta| over smooth sand (edge-excluded so coral/fish silhouettes never
//     masquerade as dapple); sampled per row band so the cfade taper (painted
//     light -> 0 toward the seabed line) is measured, not assumed.
//  2. FISH CARRY THE DAPPLE - same delta restricted to a projected fish-body
//     window (uCaustic modulates diffuse 0.93..1.07).
//  3. WET, NOT CLIPPED - vertical lum profile across a pinned tang flank:
//     a sheen band means back/median > 1.15; metalness-0 + ACES means the
//     248..255 clip row count must be 0. Coral must read MATTE (rough ~0.9).
(async function audit() {
  const R = window.__renderer, C = window.__camera, S = window.__scene, K = window.__composer;
  const T = await import('three');
  window.pauseAll(true);
  let uTime = null;
  S.traverse(o => { const u = o.material && o.material.uniforms; if (u && u.uTime && !uTime) uTime = u.uTime; });
  if (!uTime) return { err: 'shared uTime uniform not found' };
  const cv = R.domElement, W = cv.width, H = cv.height;
  const oc = new OffscreenCanvas(W, H), cx = oc.getContext('2d', { willReadFrequently: true });
  const lum = (d, i) => 0.2126 * d[i] + 0.7152 * d[i + 1] + 0.0722 * d[i + 2];
  const shot = (tv) => { uTime.value = tv; K.render(); cx.drawImage(cv, 0, 0);
    return cx.getImageData(0, 0, W, H).data; };
  const t0 = uTime.value;
  const A = shot(t0), B = shot(t0 + 55);
  // Law-4 support: the same instant with the shared field OFF, so the field's
  // direct luminance contribution on solids can be isolated from sway/fish
  // motion (temporal deltas on solids are motion-contaminated by definition).
  let OFF = null, EXP0 = null;
  const SH = window.__shared;
  if (SH && SH.uField) { SH.uField.value = 0; OFF = shot(t0); SH.uField.value = 1; }
  if (SH && SH.uCFExp) { SH.uCFExp.value = 0; EXP0 = shot(t0); SH.uCFExp.value = 2; }
  // -- 1. sand dapple per row band, smooth pixels only
  const bands = [];
  for (let b = 0; b < 6; b++) {
    const y0 = Math.round(H * (0.55 + b * 0.075)), y1 = y0 + Math.round(H * 0.06);
    let n = 0, dd = 0, pk = 0, mean = 0;
    for (let y = y0; y < y1; y += 2) for (let x = 8; x < W - 8; x += 2) {
      const i = (y * W + x) * 4, la = lum(A, i);
      if (la < 90 || la > 225) continue;
      if (Math.abs(la - lum(A, i + 8)) > 16 || Math.abs(la - lum(A, i - 8)) > 16 ||
          Math.abs(la - lum(A, i + 8 * W)) > 16 || Math.abs(la - lum(A, i - 8 * W)) > 16) continue;
      const dl = Math.abs(la - lum(B, i));
      n++; mean += la; dd += dl; pk = Math.max(pk, dl);
    }
    bands.push({ yPct: Math.round((y0 + y1) / 2 / H * 100), px: n,
      meanL: n ? Math.round(mean / n) : 0,
      dPct: n ? Math.round(1000 * dd / n / (mean / n)) / 10 : 0,
      peakPct: n ? Math.round(100 * pk / Math.max(mean / n, 1)) : 0 });
  }
  // -- 2. fish dapple: EVERY validly-projected fish body (up to 6), each with
  // its window center's screen height so the per-fish delta can be judged
  // against the sand band at the same depth. Was: nearest fish only - the
  // single-sample caveat REEF-06e L2 (DECISION-LOG 2026-11-23), re-measured
  // multi-sample the same day. fishD stays = nearest for backward compat.
  const cands = [...window.__fleet].sort((a, b) =>
    a.mesh.position.distanceTo(C.position) - b.mesh.position.distanceTo(C.position));
  const fishDs = [];
  for (const fish of cands) {
    const q0 = fish.mesh.position.clone().project(C);
    if (!(q0.z < 1 && q0.x > -0.8 && q0.x < 0.8 && q0.y > -0.7 && q0.y < 0.7)) continue;
    const pA = fish.mesh.position.clone().add(new T.Vector3(fish.len * 0.35, 0.2, 0));
    const pB = fish.mesh.position.clone().add(new T.Vector3(-fish.len * 0.35, -0.2, 0));
    const [a, b] = [pA, pB].map(v => { const q = v.project(C);
      return [(q.x * 0.5 + 0.5) * W, (-q.y * 0.5 + 0.5) * H]; });
    const x0 = Math.max(2, Math.round(Math.min(a[0], b[0]))), x1 = Math.min(W - 2, Math.round(Math.max(a[0], b[0])));
    const y0 = Math.max(2, Math.round(Math.min(a[1], b[1]))), y1 = Math.min(H - 2, Math.round(Math.max(a[1], b[1])));
    let n = 0, dd = 0, mean = 0, clip = 0;
    for (let y = y0; y < y1; y++) for (let x = x0; x < x1; x++) {
      const i = (y * W + x) * 4, la = lum(A, i);
      if (la < 45 || la > 235) continue;
      n++; mean += la; dd += Math.abs(la - lum(B, i));
      if (A[i] > 251 && A[i + 1] > 251 && A[i + 2] > 251) clip++;
    }
    // NO fieldPct here: the `uField` A/B only reaches patchCausticField
    // materials (rocks/corals); fish dapple rides the separate multiplicative
    // uCaustic sampler (fish-shader.js). A fish fieldPct is instrument
    // misapplication - it reads 0 no matter what the fish law does (found the
    // hard way, REEF-06e L2 close-out 2026-11-23; see DECISION-LOG).
    fishDs.push({ id: fish.spec && fish.spec.id, px: n,
      meanL: n ? Math.round(mean / n) : 0,
      dPct: n ? Math.round(1000 * dd / n / Math.max(mean / n, 1)) / 10 : 0,
      clipped: clip, z: Math.round(fish.mesh.position.z * 10) / 10,
      yPct: Math.round((y0 + y1) / 2 / H * 100) });
    if (fishDs.length >= 6) break;
  }
  const fishD = fishDs[0] || null;
  // -- 3. materials: wet fish vs matte coral
  const mats = { fish: [], coral: [] };
  for (const f of cands.slice(0, 3)) {
    const m = f.mesh.material;
    mats.fish.push({ id: f.spec && f.spec.id, rough: m.roughness, cc: m.clearcoat, metal: m.metalness });
  }
  for (const g of (window.__corals || []).slice(0, 3)) {
    g.traverse(o => { if (o.material && mats.coral.length < 3)
      mats.coral.push({ rough: o.material.roughness, metal: o.material.metalness }); });
  }
  // -- 4. SOLIDS carry the light field too (REEF-04 "sand, rocks, coral, fish"
  // clause): crown-top windows (up-facing) vs camera-side flanks (side-facing).
  // Windows are placed by RAYCASTING actual surface hits with matching normals
  // (a bbox-center projection lands off-surface on non-convex solids and lets
  // sand dapple masquerade as rock dapple). The gate is fieldPct: the field's
  // own luminance contribution (same instant, field ON vs OFF) — top must be
  // live and exceed flank (the surface-orientation law); pre-patch fieldPct=0.
  const pick = (list) => {
    const seen = [];
    for (const g of list) {
      const bb = new T.Box3().setFromObject(g);
      if (!Number.isFinite(bb.max.x) || bb.max.y < -6.0) continue;
      const c = bb.getCenter(new T.Vector3());
      const q = c.clone().project(C);
      const r = bb.getSize(new T.Vector3()).length() * 0.5;
      const area = (2 * r / q.distanceTo(C.position)) ** 2;
      if (q.z < 1 && q.x > -0.75 && q.x < 0.75 && q.y > -0.6 && q.y < 0.75)
        seen.push({ g, bb, area });
    }
    return seen.sort((a, b) => b.area - a.area).slice(0, 4);
  };
  const sample = (pt, ny) => {
    const q = pt.clone().project(C);
    if (q.z >= 1) return null;
    const cxp = Math.round((q.x * 0.5 + 0.5) * W), cyp = Math.round((-q.y * 0.5 + 0.5) * H);
    let n = 0, dd = 0, mean = 0, clip = 0;
    for (let y = cyp - 4; y <= cyp + 4; y++) for (let x = cxp - 4; x <= cxp + 4; x++) {
      if (x < 2 || y < 2 || x >= W - 2 || y >= H - 2) continue;
      const i = (y * W + x) * 4, la = lum(A, i);
      if (Math.abs(la - lum(A, i + 8)) > 20 || Math.abs(la - lum(A, i - 8)) > 20 ||
          Math.abs(la - lum(A, i + 8 * W)) > 20 || Math.abs(la - lum(A, i - 8 * W)) > 20) continue;
      n++; mean += la; dd += Math.abs(la - lum(B, i));
      if (A[i] > 251 && A[i + 1] > 251 && A[i + 2] > 251) clip++;
    }
    if (!n) return null;
    const row = { px: n, meanL: Math.round(mean / n), dPct: Math.round(1000 * dd / n / Math.max(mean / n, 1)) / 10, clip,
      at: [Math.round(pt.x), Math.round(pt.y), Math.round(pt.z)], ny: ny !== undefined ? Math.round(ny * 100) / 100 : undefined };
    // fieldPct: the shared field's own luminance contribution at this instant
    // (field ON vs OFF, same time) — motion-immune, the actual law-4 gate
    if (OFF) {
      let fd = 0, fd0 = 0;
      for (let y = cyp - 4; y <= cyp + 4; y++) for (let x = cxp - 4; x <= cxp + 4; x++) {
        const i = (y * W + x) * 4, la = lum(A, i);
        if (Math.abs(la - lum(A, i + 8)) > 20 || Math.abs(la - lum(A, i - 8)) > 20 ||
            Math.abs(la - lum(A, i + 8 * W)) > 20 || Math.abs(la - lum(A, i - 8 * W)) > 20) continue;
        fd += Math.abs(la - lum(OFF, i));
        if (EXP0) fd0 += Math.abs(lum(EXP0, i) - lum(OFF, i));
      }
      row.fieldPct = Math.round(1000 * fd / n / Math.max(mean / n, 1)) / 10;
      // retention = modulated field / unmodulated field (exp 0). Orientation law
      // predicts ~pow(N.y,2): high on crown tops, low on flanks. Uses the
      // shader's own interpolated normals, not our raycast face normal.
      if (EXP0 && fd0 > 0.5) row.retention = Math.round(100 * fd / fd0) / 100;
    }
    return row;
  };
  const solidRows = { rockTop: [], rockFlank: [], coralTop: [], coralFlank: [] };
  const rc = new T.Raycaster();
  const DOWN = new T.Vector3(0, -1, 0);
  const worldN = (h) => h.normal ? h.normal.clone().transformDirection(h.object.matrixWorld) : null;
  for (const [kind, list] of [['rock', window.__rocks || []], ['coral', window.__corals || []]]) {
    for (const { g, bb } of pick(list)) {
      const c = bb.getCenter(new T.Vector3());
      rc.set(new T.Vector3(c.x, bb.max.y + (bb.max.y - bb.min.y) + 1, c.z), DOWN);
      const up = rc.intersectObject(g, true).find(h => (worldN(h)?.y ?? 0) > 0.85);
      if (up) { const st = sample(up.point, worldN(up).y); if (st) solidRows[kind + 'Top'].push(st); }
      const dir = c.clone().sub(C.position).normalize();
      rc.set(C.position.clone(), dir);
      const side = rc.intersectObject(g, true).find(h => {
        const wn = worldN(h); return wn && wn.dot(dir) < -0.25 && wn.y < 0.35;
      });
      if (side) { const sf = sample(side.point, worldN(side).y); if (sf) solidRows[kind + 'Flank'].push(sf); }
    }
  }
  const agg = (arr) => {
    if (!arr.length) return null;
    const px = arr.reduce((s, r) => s + r.px, 0);
    const out = { windows: arr.length, px,
      meanL: Math.round(arr.reduce((s, r) => s + r.meanL * r.px, 0) / px),
      dPct: Math.round(10 * arr.reduce((s, r) => s + r.dPct * r.px, 0) / px) / 10,
      clip: arr.reduce((s, r) => s + r.clip, 0) };
    if (arr.every(r => r.fieldPct !== undefined))
      out.fieldPct = Math.round(10 * arr.reduce((s, r) => s + r.fieldPct * r.px, 0) / px) / 10;
    const rr = arr.filter(r => r.retention !== undefined);
    if (rr.length) {
      const p = rr.reduce((s, r) => s + r.px, 0);
      out.retention = Math.round(100 * rr.reduce((s, r) => s + r.retention * r.px, 0) / p) / 100;
    }
    out.rows = arr.map(r => ({ at: r.at, ny: r.ny, px: r.px, meanL: r.meanL, dPct: r.dPct,
      fieldPct: r.fieldPct, retention: r.retention }));
    return out;
  };
  const solids = {};
  for (const k of Object.keys(solidRows)) solids[k] = agg(solidRows[k]);
  uTime.value = t0; K.render(); window.pauseAll(false);
  return { bands, fishD, fishDs, mats, solids };
})().then(r => { window.__causticsAuditResult = r; });
window.__causticsAudit = async () => {
  // poll until the IIFE above finishes (renders + probes take a few seconds)
  for (let i = 0; i < 60; i++) {
    if (window.__causticsAuditResult) return window.__causticsAuditResult;
    await new Promise(res => setTimeout(res, 500));
  }
  return { err: 'audit did not finish' };
};
