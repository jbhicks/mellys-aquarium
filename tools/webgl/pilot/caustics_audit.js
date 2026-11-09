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
  // -- 2. fish dapple: nearest validly-projected fish, body-luma window
  let fish = null;
  const cands = [...window.__fleet].sort((a, b) =>
    a.mesh.position.distanceTo(C.position) - b.mesh.position.distanceTo(C.position));
  for (const f of cands) {
    const q = f.mesh.position.clone().project(C);
    if (q.z < 1 && q.x > -0.8 && q.x < 0.8 && q.y > -0.7 && q.y < 0.7) { fish = f; break; }
  }
  let fishD = null;
  if (fish) {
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
    fishD = { id: fish.spec && fish.spec.id, px: n, meanL: n ? Math.round(mean / n) : 0,
      dPct: n ? Math.round(1000 * dd / n / Math.max(mean / n, 1)) / 10 : 0, clipped: clip };
  }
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
  uTime.value = t0; K.render(); window.pauseAll(false);
  return { bands, fishD, mats };
})().then(r => { window.__causticsAuditResult = r; });
window.__causticsAudit = async () => {
  // poll until the IIFE above finishes (renders + probes take a few seconds)
  for (let i = 0; i < 60; i++) {
    if (window.__causticsAuditResult) return window.__causticsAuditResult;
    await new Promise(res => setTimeout(res, 500));
  }
  return { err: 'audit did not finish' };
};
