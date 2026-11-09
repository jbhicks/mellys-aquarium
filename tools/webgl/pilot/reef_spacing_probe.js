// Reef spacing probe — run in the studio page console (needs window.__corals).
// Measures ground-plane bbox gaps between bommie/coral root objects.
// Natural-reef look target (suggested): >= 1/3 of objects touching a neighbor
// (gap < 0.3), no pair 0 < gap < 0.15 (magnetic-sheet look), no intersections
// of visual bodies except intentional joins. Prints stats + worst pairs.
// 2026-11-09 baseline (slot B, clustered coral.js, round-2 vertex-level pass):
// 37 authored bommies in 11 anchor+satellite clusters + 9 solos. Bbox gaps are
// NOT the join truth (bboxes of rounded boulders overlap while surfaces are
// ~0.6 apart), so the join metric here is nearest-vertex surface gap (sand-
// clipped): all 17 anchor->satellite pairs measure real gap 0.05-0.30; several
// bommies surface-fuse into A's scan rocks (0.05-0.26). Bbox stats: 76% of 37
// bommies touch a neighbor, 13 touching bommie-bommie pairs, fused groups up
// to 8 incl scan rocks. Final seam call = pilot/B-reef-*_s.png renders.
(() => {
  const roots = Array.isArray(window.__corals) ? window.__corals : Array.from(window.__corals.children);
  const items = [];
  roots.forEach((o, i) => {
    let x0 = 1e9, x1 = -1e9, z0 = 1e9, z1 = -1e9;
    o.updateWorldMatrix(true, true);
    o.traverse(ch => {
      if (!ch.isMesh || !ch.visible || !ch.geometry) return;
      const g = ch.geometry;
      if (!g.boundingBox) g.computeBoundingBox();
      const bb = g.boundingBox.clone().applyMatrix4(ch.matrixWorld);
      x0 = Math.min(x0, bb.min.x); x1 = Math.max(x1, bb.max.x);
      z0 = Math.min(z0, bb.min.z); z1 = Math.max(z1, bb.max.z);
    });
    if (x1 === -1e9) return;
    items.push({ name: o.name || o.type + i, x0, x1, z0, z1 });
  });
  const pairs = [];
  for (let a = 0; a < items.length; a++) for (let b = a + 1; b < items.length; b++) {
    const A = items[a], B = items[b];
    const dx = Math.max(0, Math.max(A.x0 - B.x1, B.x0 - A.x1));
    const dz = Math.max(0, Math.max(A.z0 - B.z1, B.z0 - A.z1));
    pairs.push({ a: A.name, b: B.name, gap: Math.round(Math.hypot(dx, dz) * 100) / 100 });
  }
  pairs.sort((p, q) => p.gap - q.gap);
  const g = pairs.map(p => p.gap);
  return {
    objects: items.length,
    touching_lt_0_3: g.filter(v => v < 0.3).length,
    magnetic_0_15_to_0_3: g.filter(v => v >= 0.15 && v < 0.3).length,
    min: g[0], median: g[g.length >> 1],
    worst: pairs.slice(0, 12),
  };
})()
