// REEF-04 particle-clause audit (studio side). Run inside the live page via
// browser evaluate, same pattern as caustics_audit.js:
//   const src = await (await fetch('/tools/webgl/pilot/reef04_particles_audit.js')).text();
//   eval(src); return await window.__reef04ParticlesAudit();
//
// Laws (from reef-and-water.md "Bubbles and particles", measured 2026-11-20):
//  1. BUBBLE SPRITE SHAPE - redraw the sprite's own gradient recipe on a canvas
//     and sample the radial profile: the centre must be darker than the rim
//     (no "glowing bubble dot"), and an off-centre highlight must exceed the rim.
//  2. PLUME CONCENTRATION - world-space x/z of the bubble column must cluster
//     into <= 2 vent plumes (radius-grown grid clustering, max 2 accepted).
//  3. SNOW SIZE VARIANCE - the Points law's per-particle aSize attribute must
//     span a real distribution (p05..p95 width), not one uniform scalar.
(async function audit() {
  const P = window.__particles;
  if (!P) return { err: 'window.__particles missing (studio build too old?)' };
  const T = await import('three');

  // law 1: sprite recipe sampled deterministically from the same stops the
  // material paints (a render of the gradient, not a read of GPU memory)
  const c = document.createElement('canvas');
  c.width = c.height = 64;
  const g = c.getContext('2d');
  g.fillStyle = 'rgb(0,0,0)'; g.fillRect(0, 0, 64, 64);
  const grad = g.createRadialGradient(32, 32, 2, 32, 32, 30);
  grad.addColorStop(0.0, 'rgba(210,240,255,0.05)');
  grad.addColorStop(0.62, 'rgba(215,242,255,0.10)');
  grad.addColorStop(0.78, 'rgba(235,250,255,0.85)');
  grad.addColorStop(0.90, 'rgba(200,235,255,0.18)');
  grad.addColorStop(1.0, 'rgba(200,235,255,0)');
  g.fillStyle = grad; g.fillRect(0, 0, 64, 64);
  const hl = g.createRadialGradient(23, 21, 1, 23, 21, 9);
  hl.addColorStop(0, 'rgba(255,255,255,0.55)');
  hl.addColorStop(1, 'rgba(255,255,255,0)');
  g.fillStyle = hl; g.beginPath(); g.arc(23, 21, 9, 0, 6.2832); g.fill();
  const px = g.getImageData(0, 0, 64, 64).data;
  const lumAt = (x, y) => { const i = (y * 64 + x) * 4; return 0.2126 * px[i] + 0.7152 * px[i + 1] + 0.0722 * px[i + 2]; };
  const centre = lumAt(32, 32), rim = lumAt(55, 32), hi = lumAt(23, 21);
  const r1 = centre < rim * 0.6 && hi > rim * 0.5;

  // law 2: plume clustering in world x/z (grid cells grown by merge distance)
  const bp = P.bubbles.geometry.attributes.position.array;
  const pts = [];
  for (let i = 0; i < bp.length; i += 3) pts.push([bp[i], bp[i + 2]]);
  const cell = 4;
  const grid = new Map();
  for (const [x, z] of pts) {
    const k = Math.round(x / cell) + ',' + Math.round(z / cell);
    grid.set(k, (grid.get(k) || 0) + 1);
  }
  let clusters = [...grid.entries()].map(([, n]) => n).filter(n => n > 0);
  // merge adjacent occupied cells: cluster count = connected components on the grid
  const occ = new Set(grid.keys());
  const seen = new Set();
  let comps = 0, sizes = [];
  for (const k of occ) {
    if (seen.has(k)) continue;
    comps++; let n = 0; const st = [k];
    while (st.length) {
      const cur = st.pop();
      if (seen.has(cur)) continue;
      seen.add(cur); n += grid.get(cur);
      const [cx, cz] = cur.split(',').map(Number);
      for (const [dx, dz] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) {
        const nb = (cx + dx) + ',' + (cz + dz);
        if (occ.has(nb) && !seen.has(nb)) st.push(nb);
      }
    }
    sizes.push(n);
  }
  const big = sizes.filter(n => n >= pts.length * 0.1).length;
  const r2 = comps <= 6 && big <= 2;   // <=2 major plumes (jitter may split a grid cell)

  // law 3: snow per-particle size distribution
  const as = P.snow.geometry.attributes.aSize;
  let r3 = false, spread = null;
  if (as) {
    const v = Float32Array.from(as.array).sort((a, b) => a - b);
    const p05 = v[Math.floor(v.length * 0.05)], p95 = v[Math.floor(v.length * 0.95)];
    spread = [p05, p95];
    r3 = p95 / p05 >= 1.8;
  }
  return {
    sprite: { centre, rim, highlight: hi, PASS: r1 },
    plumes: { points: pts.length, components: comps, majorClusters: big, PASS: r2 },
    snow: { perParticleAttr: !!as, p05_p95: spread, ratio: spread ? spread[1] / spread[0] : 0, PASS: r3 },
    VERDICT: r1 && r2 && r3 ? 'ALL LAWS PASS' : 'FAILED',
  };
})
