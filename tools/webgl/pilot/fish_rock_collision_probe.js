// FISH-vs-BOULDER collision probe — is the boulder ridge avoided, entered, or
// never approached? The steering law (main.js ~L1479) reads window.__reefHeads,
// which is built from CORAL only (authored kit + photogrammetry heads); the CC0
// rock_09 boulders land in window.__rocks and are never consulted. This probe
// samples the live fleet against every rock's world AABB.
//
// SwiftShader renders ~1 frame per few seconds, so a wall-clock window barely
// advances the fish; like fish_arc_duration_probe.py, this PUMPS the page's rAF
// queue on a 16 ms interval with rendering disabled, so N ticks == N sim frames
// at real speed (positions are data; the render is not needed to read them).
//
// A fish is a point at its body centre; the rock's actual surface is inside the
// AABB (boulders are rounded), so an AABB entry is an UPPER BOUND on true
// penetration — if the measurement is zero here, the defect cannot exist; if it
// is non-zero, the depth distribution decides how real it is (deep entries are
// true surface hits, shallow ones are rounded-corner grazes). lowPasses counts
// samples inside a rock's x/z column but ABOVE its crown — the "diving fish"
// margin the current y-band laws happen to enforce.
//
// usage (studio page, reef loaded, motion RUNNING):
//   const src = await (await fetch('/tools/webgl/pilot/fish_rock_collision_probe.js')).text();
//   (0, eval)(src);
//   await window.__fishRockCollisions({ ticks: 4000 });
window.__fishRockCollisions = async function (opts) {
  opts = opts || {};
  const TICKS = opts.ticks || 4000;
  const T = await import('three');
  const rocks = (window.__rocks || []).map((o) => {
    const b = new T.Box3().setFromObject(o);
    return { b, top: b.max.y };
  });
  if (!rocks.length) return { err: 'no window.__rocks' };
  const fleet = window.__fleet || [];
  if (!fleet.length) return { err: 'no window.__fleet' };

  const signed = (p, b) => {
    // negative inside all axes; positive = min gap to the box surface
    const dx = Math.max(b.min.x - p.x, p.x - b.max.x);
    const dy = Math.max(b.min.y - p.y, p.y - b.max.y);
    const dz = Math.max(b.min.z - p.z, p.z - b.max.z);
    const inside = dx <= 0 && dy <= 0 && dz <= 0;
    if (inside) return -Math.max(dx, dy, dz); // depth into the box (shallowest axis)
    return Math.hypot(Math.max(dx, 0), Math.max(dy, 0), Math.max(dz, 0));
  };
  const overCrown = (p, b) => {
    const dx = Math.max(b.min.x - p.x, p.x - b.max.x);
    const dz = Math.max(b.min.z - p.z, p.z - b.max.z);
    return dx <= 0 && dz <= 0 && p.y > b.max.y ? p.y - b.max.y : null;
  };

  const perFish = new Map(); // idx -> {spec, insideSamples, worst, minGap, lowPasses}
  let samples = 0;
  const sampleOnce = () => {
    samples++;
    for (let i = 0; i < fleet.length; i++) {
      const f = fleet[i];
      if (!f || !f.pos) continue;
      const rec = perFish.get(i) ||
        { spec: (f.spec && (f.spec.name || f.spec.id)) || ('fish' + i),
          insideSamples: 0, worst: 0, minGap: Infinity, lowPasses: 0, minCrownClear: Infinity };
      for (const rk of rocks) {
        const d = signed(f.pos, rk.b);
        if (d < 0) { rec.insideSamples++; rec.worst = Math.max(rec.worst, -d); }
        else if (d < rec.minGap) rec.minGap = d;
        const c = overCrown(f.pos, rk.b);
        if (c !== null) { rec.lowPasses++; rec.minCrownClear = Math.min(rec.minCrownClear, c); }
      }
      perFish.set(i, rec);
    }
  };

  // pump the page's rAF queue at real speed with the expensive render stubbed
  let queue = [];
  const realRaf = window.requestAnimationFrame;
  const realRender = window.__composer ? window.__composer.render : null;
  window.requestAnimationFrame = (cb) => { if (!queue.includes(cb)) queue.push(cb); };
  if (window.__composer) window.__composer.render = () => {};
  const pump = setInterval(() => {
    const q = queue; queue = [];
    const now = performance.now();
    for (const cb of q) cb(now);
    sampleOnce();
  }, 16);
  await new Promise((done) => setTimeout(done, TICKS * 16));
  clearInterval(pump);
  window.requestAnimationFrame = realRaf;
  if (realRender && window.__composer) window.__composer.render = realRender;

  const rows = [...perFish.values()];
  rows.sort((a, b) => b.insideSamples - a.insideSamples);
  return {
    ticks: TICKS, samples, rocks: rocks.length, fish: rows.length,
    fishInside: rows.filter((r) => r.insideSamples > 0).length,
    fishOverCrown: rows.filter((r) => r.lowPasses > 0).length,
    top: rows.slice(0, 8).map((r) => ({
      spec: r.spec, insideSamples: r.insideSamples,
      worstDepth: +r.worst.toFixed(2), minGap: r.minGap === Infinity ? null : +r.minGap.toFixed(2),
      lowPasses: r.lowPasses,
      minCrownClear: r.minCrownClear === Infinity ? null : +r.minCrownClear.toFixed(2),
    })),
  };
};
