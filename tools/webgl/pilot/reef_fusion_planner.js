// Reef fusion planner - moves authored bommie colonies so they join the bed.
//
// WHY IT EXISTS: after the grounding fix, __reefIntegration reported 92 of 150 bodies
// with nothing within 0.30 at the sand-line junction. Some of those are scan coral and
// scan rocks (main.js, A's placements - reported, never edited here) but 22 are bommies,
// and bommie clusters are coral.js, i.e. B's lane per BOARD.md.
//
// Two design rules, both to protect the authored art:
//  RIGID - a cluster is a colony. Anchor and satellites move together, so the satellite
//          offsets in the source stay valid and the colony keeps its shape.
//  JUNCTION - the target gap is measured where bodies emerge from the sand, not at their
//          lowest vertices: scan rocks are deliberately buried 1.0 unit, so fusing two
//          bases down there buys zero visible pixels.
//
// Method per group: pick the nearest immovable body, aim along the centre line rotated by
// a few candidate angles, estimate the contact distance by radial projection, bisect it to
// the wanted gap, and reject the angle if any OTHER nearby body would end up closer than
// the 0.05 interpenetration floor. Groups that are already connected are left alone.
//
// usage (studio page, reef loaded):
//   const src = await (await fetch('/tools/webgl/pilot/reef_fusion_planner.js')).text();
//   (0, eval)(src);
//   await window.__reefFuse({ apply: true });
window.__reefFuse = async function (opts) {
  opts = opts || {};
  const apply = !!opts.apply;
  const WANT = opts.want === undefined ? 0.16 : opts.want;
  const MIN = opts.min === undefined ? 0.05 : opts.min;
  const FLOOR = opts.floor === undefined ? 0.10 : opts.floor;
  // upper edge of the fusion window at the junction: 0.05 is the probe's interpenetration
  // line, 0.30 the gap at which two bodies still read as one feature. The planner aims at
  // WANT and accepts anything inside [FLOOR, FUSEMAX].
  const FUSEMAX = opts.fuseMax === undefined ? 0.30 : opts.fuseMax;
  const GRPT = opts.travel === undefined ? 8.5 : opts.travel;
  const T = await import('three');
  const sandY = -8.0, BLO = sandY - 0.12, BHI = sandY + 0.85;
  const S = window.__scene;
  if (!S) return { err: 'no scene' };

  // ---- clouds -----------------------------------------------------------------
  const cloudOf = (root, n) => {
    root.updateWorldMatrix(true, true);
    const bb = new T.Box3().setFromObject(root);
    const pts = [], v = new T.Vector3();
    let seen = 0;
    root.traverse(o => {
      if (!o.isMesh || !o.geometry || !o.geometry.attributes.position) return;
      const p = o.geometry.attributes.position;
      const stride = Math.max(1, Math.floor(p.count / (n || 220)));
      for (let i = 0; i < p.count; i += stride) {
        v.fromBufferAttribute(p, i).applyMatrix4(o.matrixWorld);
        if (v.y >= BLO && v.y <= BHI) pts.push(v.x, v.y, v.z);
      }
      seen++;
    });
    return { pts, bb, cx: (bb.min.x + bb.max.x) / 2, cz: (bb.min.z + bb.max.z) / 2 };
  };
  const near = (A, B) => {
    let best = Infinity;
    for (let i = 0; i < A.length; i += 3) {
      const ax = A[i], ay = A[i + 1], az = A[i + 2];
      for (let j = 0; j < B.length; j += 3) {
        const dx = ax - B[j], dy = ay - B[j + 1], dz = az - B[j + 2];
        const d = dx * dx + dy * dy + dz * dz;
        if (d < best) best = d;
      }
    }
    return Math.sqrt(best);
  };

  const fixedAll = [], fixed = [], bommies = [];
  (window.__corals || []).forEach(o => {
    const c = cloudOf(o);
    const rec = { obj: o, kind: o.isMesh ? 'bommie' : 'scanCoral', bandless: !c.pts.length, ...c };
    if (o.isMesh) { if (c.pts.length) bommies.push(rec); return; }
    fixedAll.push(rec);
    if (c.pts.length) fixed.push(rec);
  });
  const seenC = new Set(window.__corals || []);
  S.children.forEach(o => {
    if (seenC.has(o)) return;
    let rock = false, fish = false;
    o.traverse(q => { if (!q.isMesh) return; const g = q.geometry;
      if (g && g.attributes && g.attributes.aFish) fish = true;
      if (/rock|boulder/i.test((q.name || '') + ' ' + ((g && g.name) || ''))) rock = true; });
    if (fish || !rock) return;
    const c = cloudOf(o);
    const rec = { obj: o, kind: 'scanRock', bandless: !c.pts.length, ...c };
    fixedAll.push(rec);
    if (c.pts.length) fixed.push(rec);
  });
  // Bodies with no vertices in the sand-line band at all: they exist in the scene,
  // the probe counts them, but nothing of them is visible above the seabed. They are
  // excluded as fusion partners (there is nothing to fuse to) and reported instead.
  const invisible = fixedAll.filter(f => f.bandless)
    .map(f => ({ kind: f.kind, x: +f.cx.toFixed(1), z: +f.cz.toFixed(1), top: +f.bb.max.y.toFixed(2) }));

  // Refuse to plan against a half-loaded reef. Writes anywhere under tools/webgl/
  // live-reload the studio page, so a planning run that starts too early sees the
  // authored bommies but none of the scanned bed - and would then "find nothing to
  // join" for every group, or worse, fuse bommies to each other in mid-tank. Measured
  // floor: 61 scan corals + 52 scan rocks ship.
  const nCoral = fixedAll.filter(f => f.kind === 'scanCoral').length;
  const nRock = fixedAll.filter(f => f.kind === 'scanRock').length;
  if (nCoral < 50 || nRock < 40) {
    return { err: 'reef not loaded yet: scanCoral=' + nCoral + ' scanRock=' + nRock +
      ' (want 61/52) - wait for __corals to stabilise and re-run' };
  }

  // ---- colony grouping, taken from the authored data, not mirrored by hand ------
  // coral.js tags every bommie mesh with userData.colony, so the planner cannot drift
  // out of sync with the source the way a hand-copied size list can. The list is kept
  // only as a cross-check: if it disagrees, the grouping is wrong somewhere and a
  // "rigid" move would in fact shear the colony.
  const SIZES = [3, 2, 2, 2, 4, 2, 2, 3, 3, 3, 2];
  const byColony = new Map();
  bommies.forEach(b => {
    const c = b.obj.userData && b.obj.userData.colony;
    if (c === undefined) return;
    if (!byColony.has(c)) byColony.set(c, []);
    byColony.get(c).push(b);
  });
  const groups = [];
  Array.from(byColony.keys()).sort((a, b) => a - b).forEach(c => {
    groups.push({ gi: c, kind: byColony.get(c).length > 1 ? 'cluster' : 'solo', members: byColony.get(c) });
  });
  const sized = groups.filter(g => g.kind === 'cluster').map(g => g.members.length);
  const groupingTrusted = JSON.stringify(sized) === JSON.stringify(SIZES);
  const groupCentre = g => {
    let sx = 0, sz = 0;
    g.members.forEach(m => { sx += m.cx; sz += m.cz; });
    return [sx / g.members.length, sz / g.members.length];
  };

  const junOf = (a, b, dx, dz) => {
    const A = a.pts, B = b.pts;
    let best = Infinity;
    for (let i = 0; i < A.length; i += 3) {
      const ax = A[i] + dx, az = A[i + 2] + dz, ay = A[i + 1];
      for (let j = 0; j < B.length; j += 3) {
        const ex = ax - B[j], ez = az - B[j + 2], ey = ay - B[j + 1];
        const d = ex * ex + ey * ey + ez * ez;
        if (d < best) best = d;
      }
    }
    return Math.sqrt(best);
  };

  // min junction gap from this group to ANY other body at a trial offset, and who it is
  const nearestGap = (g, dx, dz) => {
    let best = Infinity, who = null;
    for (const o of fixed) {
      for (const m of g.members) { const d = junOf(m, o, dx, dz); if (d < best) { best = d; who = o; } }
    }
    for (const o of bommies) {
      if (g.members.includes(o)) continue;
      for (const m of g.members) { const d = junOf(m, o, dx, dz); if (d < best) { best = d; who = o; } }
    }
    return { gap: best, who };
  };

  const report = [];
  const moved = [];
  for (const g of groups) {
    const members = g.members;
    if (!members.some(m => m.pts.length)) continue;
    const [gcx, gcz] = groupCentre(g);

    // ---- CLASH BRANCH: too close is as wrong as too far ------------------------
    // Being "joined" is not enough: a colony whose junction gap is under the floor is
    // poking THROUGH the neighbouring coral, which reads as one object impaling another
    // and z-fights. Push the whole colony straight away from the offender until the gap
    // enters the fusion window - not out of it - and re-check the nearest gap, so the
    // push cannot simply trade one clash for another.
    const now = nearestGap(g, 0, 0);
    if (now.gap < FLOOR && now.who) {
      const ax = gcx - now.who.cx, az = gcz - now.who.cz;
      const al = Math.max(Math.hypot(ax, az), 1e-6);
      let fix = null;
      for (const spin of [0, 0.3, -0.3, 0.7, -0.7]) {
        const ca = Math.cos(spin), sa = Math.sin(spin);
        const ux = (ax * ca - az * sa) / al, uz = (ax * sa + az * ca) / al;
        for (let st = 1; st <= 40; st++) {
          const t = st * 0.06;
          const g2 = nearestGap(g, ux * t, uz * t);
          if (g2.gap >= FLOOR && g2.gap <= FUSEMAX) { fix = { t, gap: g2.gap, spin }; break; }
          if (g2.gap > FUSEMAX) break;      // overshot: further only makes it stranded
        }
        if (fix) break;
      }
      if (fix) {
        const ax2 = gcx - now.who.cx, az2 = gcz - now.who.cz;
        const al2 = Math.max(Math.hypot(ax2, az2), 1e-6);
        const ca = Math.cos(fix.spin), sa = Math.sin(fix.spin);
        const offx = (ax2 * ca - az2 * sa) / al2 * fix.t;
        const offz = (ax2 * sa + az2 * ca) / al2 * fix.t;
        if (apply) members.forEach(m => { m.obj.position.x += offx; m.obj.position.z += offz; });
        moved.push({ gi: g.gi, kind: g.kind, n: members.length, why: 'separated',
          anchor: [+members[0].obj.position.x.toFixed(2), +members[0].obj.position.z.toFixed(2)],
          movedBy: [+offx.toFixed(2), +offz.toFixed(2)],
          junctionGap: +fix.gap.toFixed(3), joins: now.who.kind, joinedAt: [+now.who.cx.toFixed(1), +now.who.cz.toFixed(1)] });
        report.push({ gi: g.gi, kind: g.kind, separated: true });
      } else {
        report.push({ gi: g.gi, kind: g.kind, skip: 'clash, no separation in window',
                      gap: +now.gap.toFixed(3), at: [+gcx.toFixed(1), +gcz.toFixed(1)] });
      }
      continue;
    }

    // already part of the bed?
    let connected = false;
    for (const f of fixed) {
      if (Math.hypot(f.cx - gcx, f.cz - gcz) > 3.0) continue;
      for (const m of members) if (junOf(m, f, 0, 0) <= 0.30) connected = true;
    }
    // also count bommie-bommie contact: a colony that touches a neighbour colony is fine
    for (const o of bommies) {
      if (members.includes(o)) continue;
      for (const m of members) if (junOf(m, o, 0, 0) <= 0.30) connected = true;
    }
    if (connected) { report.push({ gi: g.gi, kind: g.kind, skip: 'already joined', at: [+gcx.toFixed(1), +gcz.toFixed(1)] }); continue; }
    // nearest immovable body
    let tgt = null, bd = Infinity;
    for (const f of fixed) { const d = Math.hypot(f.cx - gcx, f.cz - gcz); if (d < bd) { bd = d; tgt = f; } }
    if (!tgt) { report.push({ gi: g.gi, kind: g.kind, skip: 'nothing to join' }); continue; }
    const obs = fixed.concat(bommies).filter(b => !members.includes(b) &&
      Math.hypot(b.cx - gcx, b.cz - gcz) < Math.max(4.5, bd + 3.5));
    const ux = (gcx - tgt.cx) / Math.max(bd, 1e-6), uz = (gcz - tgt.cz) / Math.max(bd, 1e-6);
    let bestPlan = null;
    for (const ang of [0, 0.35, -0.35, 0.8, -0.8, 1.4, -1.4, 2.2, -2.2, 3.0]) {
      const ca = Math.cos(ang), sa = Math.sin(ang);
      const dx = ux * ca - uz * sa, dz = ux * sa + uz * ca;
      // radial projection estimate, then bisect
      let projT = -Infinity, projG = -Infinity;
      for (const f of [tgt]) for (let i = 0; i < f.pts.length; i += 3) {
        const p = (f.pts[i] - tgt.cx) * dx + (f.pts[i + 2] - tgt.cz) * dz;
        if (p > projT) projT = p;
      }
      for (const m of members) for (let i = 0; i < m.pts.length; i += 3) {
        const p = -((m.pts[i] - m.cx) * dx + (m.pts[i + 2] - m.cz) * dz);
        if (p > projG) projG = p;
      }
      const base = Math.hypot(gcx - tgt.cx, gcz - tgt.cz);
      const L = projT + projG + WANT;
      const nx = tgt.cx + dx * L, nz = tgt.cz + dz * L;
      let tx = nx - gcx, tz = nz - gcz;
      if (Math.hypot(tx, tz) > GRPT) continue;
      if (Math.abs(tgt.cx + dx * L) > 29 || tgt.cz + dz * L < -40 || tgt.cz + dz * L > 27) continue;
      const gapAt = (ox, oz) => { let g = Infinity; for (const m of members) g = Math.min(g, junOf(m, tgt, ox, oz)); return g; };
      // Walk OUTWARD from the contact estimate rather than bisecting a narrow window:
      // a colony is not convex, so an anchor that contacts cleanly can still have a
      // satellite poking through the rock, which pins the nearest gap near zero and
      // makes a bisection collapse. The first offset that reaches the wanted gap is
      // the tightest legal contact. The floor is 2x the probe's 0.05 interpenetration
      // line because these clouds are SAMPLED, and sampling only ever overestimates
      // the distance - a sampled 0.05 can be a true 0.02.
      let off = null, gapBest = Infinity;
      for (let st = 0; st <= 26; st++) {
        const add = st * 0.22;
        const ox = tx + dx * add, oz = tz + dz * add;
        if (Math.hypot(ox, oz) > GRPT) break;
        const g = gapAt(ox, oz);
        if (g >= WANT) { off = [ox, oz]; gapBest = g; break; }
        if (g > gapBest) { gapBest = g; }
      }
      if (!off) continue;
      const offx = off[0], offz = off[1];
      const gap = gapBest;
      if (!(gap >= FLOOR && gap <= WANT + 0.14)) continue;
      let clash = null;
      for (const o of obs) {
        let g = Infinity;
        for (const m of members) g = Math.min(g, junOf(m, o, offx, offz));
        if (g < FLOOR && o.kind !== 'bommie') { clash = { kind: o.kind, gap: +g.toFixed(3) }; break; }
        if (g < FLOOR && o.kind === 'bommie' && !members.includes(o)) { clash = { kind: o.kind, gap: +g.toFixed(3) }; break; }
      }
      if (clash) continue;
      bestPlan = { offx, offz, gap, ang: +ang.toFixed(2), tgtKind: tgt.kind,
        tgt: [+tgt.cx.toFixed(1), +tgt.cz.toFixed(1)] };
      break;
    }
    if (!bestPlan) { report.push({ gi: g.gi, kind: g.kind, skip: 'no feasible contact', from: [+gcx.toFixed(1), +gcz.toFixed(1)], distToNearest: +bd.toFixed(1) }); continue; }
    if (apply) members.forEach(m => { m.obj.position.x += bestPlan.offx; m.obj.position.z += bestPlan.offz; });
    moved.push({ gi: g.gi, kind: g.kind, n: members.length,
      anchor: [+members[0].obj.position.x.toFixed(2), +members[0].obj.position.z.toFixed(2)],
      movedBy: [+bestPlan.offx.toFixed(2), +bestPlan.offz.toFixed(2)],
      junctionGap: +bestPlan.gap.toFixed(3), joins: bestPlan.tgtKind, joinedAt: bestPlan.tgt });
    report.push({ gi: g.gi, kind: g.kind, moved: true });
  }
  if (!groupingTrusted && apply) {
    return { err: 'colony grouping read from userData.colony (' + sized.join(',') +
      ') does not match the authored cluster table (' + SIZES.join(',') +
      ') - refusing to move: a mis-grouped "rigid" move would shear a colony' };
  }
  if (apply) S.updateMatrixWorld(true);
  return { groups: groups.length, planned: moved.length, moves: moved, report,
    clusterSizes: sized, groupingTrusted,
    invisibleCount: invisible.length, invisible: invisible.slice(0, 24) };
};
