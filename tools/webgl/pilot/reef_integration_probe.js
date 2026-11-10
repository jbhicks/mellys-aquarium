// Reef INTEGRATION probe - does the reef read as one place, or as objects set down
// next to each other?
//
// reef_spacing_probe.js measures ground-plane BBOX gaps, and its own header records
// why that is not enough: rounded boulders overlap in bbox while their surfaces are
// still ~0.6 apart. It also only ever looked at window.__corals - the coral scans and
// the authored bommies - so the CC0 scan rocks (rock_09, ~44 instances) were never in
// the comparison at all. "Rocks and coral look like they belong together" therefore had
// no measurement behind it, and the coral geometry has since been re-decimated by the
// density pass, invalidating the old numbers regardless.
//
// This measures SURFACES, and it measures the WHOLE bed:
//   base gap     nearest real vertex between the lower third of two bodies - the join
//                truth, because a natural reef fuses at the base, not in mid-water
//   all gap      nearest vertex anywhere (catches branches crossing through each other)
//   grounded     lowest vertex vs the sand plane (a floating bommie is a bug, not art)
//   isolation    how many neighbours each body has within fusing distance
// Law being tested (from the reef notes): bases fuse at 0.05-0.30; nothing sits in the
// 0 < gap < 0.05 sliver uninvited (z-fighting); no body floats; no body is stranded
// further than one visual step from everything else.
//
// usage (studio page, after the reef has finished loading):
//   const src = await (await fetch('/tools/webgl/pilot/reef_integration_probe.js')).text();
//   (0, eval)(src);
//   await window.__reefIntegration();          // or { sandY: -8.0, fuse: 0.30 }
window.__reefIntegration = async function (opts) {
  opts = opts || {};
  const T = await import('three');
  const S = window.__scene;
  if (!S) return { err: 'no window.__scene' };
  const sandY = opts.sandY === undefined ? -8.02 : opts.sandY;
  const FUSE = opts.fuse === undefined ? 0.30 : opts.fuse;
  const GRP = opts.group === undefined ? 0.80 : opts.group;
  const sampleMax = opts.samples || 200;
  // Whole-body nearest-vertex distance is O(n^2) on the FULL cloud, and the bed has
  // ~150 bodies, so it is scored on every COARSE-th point instead. At stride 5 that
  // still resolves the 0.05 intersection band against bodies a metre across, but it
  // means `all` is a slight OVERESTIMATE - so treat intersections as "confirmed by
  // sampling", never as a bound. Base gaps use the dense cloud: that is the metric
  // the fusion law is actually stated in.
  const COARSE = opts.coarse === undefined ? 5 : opts.coarse;

  const waitLoad = async () => {
    let last = -1, stable = 0;
    for (let i = 0; i < 60; i++) {
      const n = (window.__corals || []).length;
      if (n === last) { if (++stable > 4) break; } else { stable = 0; last = n; }
      await new Promise(r => setTimeout(r, 500));
    }
  };
  if (!opts.skipWait) await waitLoad();

  // ---- collect every body on the bed ------------------------------------------
  // Names live on the MESH OBJECT for GLB clones ('rock_09_LOD0'), on the GEOMETRY
  // for the authored kit, and on neither for the fish, so all three are tested -
  // testing only geometry.name silently classified all 44 scan rocks as nothing and
  // the reef came back looking like coral alone, which is the exact thing being asked
  // about. Shells are classed as specks: rubble has no business in a fusion law.
  const corals = new Set(window.__corals || []);
  const bodies = [];
  const classify = (root) => {
    let rock = 0, fish = 0, shell = 0;
    root.traverse(o => {
      if (!o.isMesh) return;
      const g = o.geometry;
      if (g && g.attributes && g.attributes.aFish) { fish = 1; return; }
      const nm = (o.name || '') + ' ' + ((g && g.name) || '');
      if (/rock|boulder/i.test(nm)) rock++;
      if (/scallop|shell/i.test(nm)) shell++;
    });
    if (fish) return null;
    if (rock) return 'scanRock';
    if (shell) return 'speck';
    if (/speck/i.test(root.name || '')) return 'speck';
    return null;
  };

  const add = (root, kind, label) => {
    root.updateWorldMatrix(true, true);
    const bb = new T.Box3().setFromObject(root);
    if (!isFinite(bb.min.x)) return;
    if (bb.max.x - bb.min.x > 60) return;                 // backdrop / sand sheet
    const pts = [], base = [], coarse = [];
    const v = new T.Vector3();
    const lo = bb.min.y, hi = bb.max.y, hgt = Math.max(hi - lo, 1e-3);
    let seen = 0;
    root.traverse(o => {
      if (!o.isMesh || !o.geometry || !o.geometry.attributes.position) return;
      const p = o.geometry.attributes.position;
      const stride = Math.max(1, Math.floor(p.count / sampleMax));
      for (let i = 0; i < p.count; i += stride) {
        v.fromBufferAttribute(p, i).applyMatrix4(o.matrixWorld);
        pts.push(v.x, v.y, v.z);
        if (v.y - lo <= hgt * 0.34) base.push(v.x, v.y, v.z);
        if ((seen++ % COARSE) === 0) coarse.push(v.x, v.y, v.z);
      }
    });
    if (pts.length < 12) return;
    bodies.push({
      kind, label: label || root.name || '', pts, base, coarse,
      x: (bb.min.x + bb.max.x) / 2, z: (bb.min.z + bb.max.z) / 2,
      bb, minY: bb.min.y, maxY: bb.max.y,
      w: bb.max.x - bb.min.x, d: bb.max.z - bb.min.z,
    });
  };

  // Bommies are ONE merged Mesh pushed straight into the scene (coral.js, mine);
  // scan corals are GLTF scene clones, i.e. Groups (main.js CORAL_SCANS, A's). Same
  // window.__corals list, different owners - and a fix has to be routed to the right
  // tree, so they are separate kinds here rather than one "coral" bucket.
  (window.__corals || []).forEach(o => add(o, o.isMesh ? 'bommie' : 'scanCoral'));
  S.children.forEach(o => {
    if (corals.has(o)) return;
    const kind = classify(o);
    if (kind) add(o, kind);
  });

  // ---- pairwise surface distance ---------------------------------------------
  const near = (A, B, m) => {
    const dx = Math.max(0, Math.max(A.bb.min.x - B.bb.max.x, B.bb.min.x - A.bb.max.x));
    const dz = Math.max(0, Math.max(A.bb.min.z - B.bb.max.z, B.bb.min.z - A.bb.max.z));
    if (Math.hypot(dx, dz) > m) return null;
    const pa = A.base.length ? A.base : A.pts, pb = B.base.length ? B.base : B.pts;
    let best = Infinity;
    for (let i = 0; i < pa.length; i += 3) {
      const ax = pa[i], ay = pa[i + 1], az = pa[i + 2];
      for (let j = 0; j < pb.length; j += 3) {
        const dxx = ax - pb[j], dyy = ay - pb[j + 1], dzz = az - pb[j + 2];
        const d = dxx * dxx + dyy * dyy + dzz * dzz;
        if (d < best) best = d;
      }
    }
    let allBest = Infinity;
    const qa = A.coarse.length ? A.coarse : A.pts, qb = B.coarse.length ? B.coarse : B.pts;
    for (let i = 0; i < qa.length; i += 3) {
      const ax = qa[i], ay = qa[i + 1], az = qa[i + 2];
      for (let j = 0; j < qb.length; j += 3) {
        const dxx = ax - qb[j], dyy = ay - qb[j + 1], dzz = az - qb[j + 2];
        const d = dxx * dxx + dyy * dyy + dzz * dzz;
        if (d < allBest) allBest = d;
      }
    }
    return { base: Math.sqrt(best), all: Math.sqrt(allBest) };
  };

  const pairs = [];
  for (let a = 0; a < bodies.length; a++) {
    for (let b = a + 1; b < bodies.length; b++) {
      const m = near(bodies[a], bodies[b], GRP * 2.5);
      if (!m) continue;
      pairs.push({
        a, b,
        ak: bodies[a].kind, bk: bodies[b].kind,
        ax: +bodies[a].x.toFixed(1), az: +bodies[a].z.toFixed(1),
        bx: +bodies[b].x.toFixed(1), bz: +bodies[b].z.toFixed(1),
        base: +m.base.toFixed(3), all: +m.all.toFixed(3),
      });
    }
  }
  pairs.sort((p, q) => p.base - q.base);

  const bandOf = v => (v < 0.05 ? 'sliver' : v <= FUSE ? 'fusing' : v <= GRP ? 'grouped' : 'apart');
  const counts = { sliver: 0, fusing: 0, grouped: 0 };
  // Two different "close" failures, because the reef notes carry two laws: < 0.05 is
  // interpenetration / z-fighting, and the 0.05-0.30 window is the FUSION target. A
  // single band choice would hide that, so the whole distribution is reported.
  const hist = { '<0.05': 0, '0.05-0.15': 0, '0.15-0.30': 0, '0.30-0.80': 0, '0.80-2.00': 0 };
  const nbrs = new Array(bodies.length).fill(0);
  const nbrsG = new Array(bodies.length).fill(0);
  const deep = [];
  pairs.forEach(p => {
    const b = bandOf(p.base);
    if (b !== 'apart') counts[b]++;
    if (p.base < 0.05) hist['<0.05']++;
    else if (p.base <= 0.15) hist['0.05-0.15']++;
    else if (p.base <= 0.30) hist['0.15-0.30']++;
    else if (p.base <= 0.80) hist['0.30-0.80']++;
    else hist['0.80-2.00']++;
    if (p.base <= FUSE) { nbrs[p.a]++; nbrs[p.b]++; }
    if (p.base <= GRP) { nbrsG[p.a]++; nbrsG[p.b]++; }
    if (p.all < 0.05) deep.push(p);
  });

  // ---- groundedness, judged PER KIND -----------------------------------------
  // A single sand line cannot be the law: the coral scans and bommies are planted at
  // y=-8.02 (their cut bases sit on the sand) while the CC0 scan rocks are placed at
  // y=-9.0, ~1 unit BELOW it on purpose, because a boulder should look partly buried
  // (main.js, rocks block). Against one plane that reads as 44 bugs. So compare each
  // body with the MEDIAN of its own kind and flag only the outliers, which is the
  // question anyone asking "is anything floating?" actually means.
  const byKind = {};
  bodies.forEach(o => { (byKind[o.kind] = byKind[o.kind] || []).push(o); });
  const settle = {}, offGround = [];
  for (const [kind, list] of Object.entries(byKind)) {
    const ys = list.map(o => o.minY).sort((a, b) => a - b);
    const med = ys[ys.length >> 1];
    settle[kind] = { n: list.length, medianBaseY: +med.toFixed(2),
                      vsSand: +(med - sandY).toFixed(2),
                      spread: +(ys[ys.length - 1] - ys[0]).toFixed(2) };
    list.forEach(o => {
      if (Math.abs(o.minY - med) > 0.25) {
        offGround.push({ kind, x: +o.x.toFixed(1), z: +o.z.toFixed(1),
                         baseY: +o.minY.toFixed(2), offKindMedian: +(o.minY - med).toFixed(2) });
      }
    });
  }
  // and the one thing that IS a bug in any kind: a base above the sand line at all
  const floating = bodies.map((o, i) => ({ i, kind: o.kind, x: +o.x.toFixed(1), z: +o.z.toFixed(1), above: +(o.minY - sandY).toFixed(2) }))
    .filter(o => o.above > 0.30);

  // Two tiers of isolation, because "no body within fusing distance" is not the same
  // complaint as "no body within sight of anything": the first is a reef that reads as
  // set-down objects, the second is a lone rock in the desert.
  const nearestBase = new Array(bodies.length).fill(99);
  pairs.forEach(p => {
    if (p.base < nearestBase[p.a]) nearestBase[p.a] = p.base;
    if (p.base < nearestBase[p.b]) nearestBase[p.b] = p.base;
  });
  const big = bodies.map((o, i) => ({
    i, kind: o.kind, x: +o.x.toFixed(1), z: +o.z.toFixed(1),
    w: +o.w.toFixed(1), fusedWith: nbrs[i], groupedWith: nbrsG[i],
    nearestBaseGap: nearestBase[i] === 99 ? null : +nearestBase[i].toFixed(2),
  })).filter(o => o.kind !== 'speck' && o.w > 0.35);
  const unfused = big.filter(o => o.fusedWith === 0);
  const isolated = big.filter(o => o.groupedWith === 0);
  const unfusedByKind = {};
  unfused.forEach(o => { unfusedByKind[o.kind] = (unfusedByKind[o.kind] || 0) + 1; });

  // ---- the actual clause-2 question: do DIFFERENT kinds fuse together? --------
  // "rocks and coral look like they are a part of each other" is a statement about
  // CROSS-kind contact, and a reef can pass an overall fusion rate while being two
  // separate worlds - all coral touching coral, all rocks touching rock.
  const cross = {};
  pairs.forEach(p => {
    if (p.base > FUSE) return;
    const k = [p.ak, p.bk].sort().join('<->');
    cross[k] = (cross[k] || 0) + 1;
  });
  const kinds = {};
  bodies.forEach(o => { kinds[o.kind] = (kinds[o.kind] || 0) + 1; });
  const bs = pairs.map(p => p.base).sort((x, y) => x - y);

  return {
    bodies: bodies.length, kinds,
    pairsWithinGroup: pairs.length,
    bands: counts,
    crossKindFusions: cross,
    settle,
    offGroundCount: offGround.length,
    offGround: offGround.slice(0, 12),
    baseGapMedian: bs.length ? +bs[bs.length >> 1].toFixed(3) : null,
    baseGapMin: bs.length ? bs[0] : null,
    baseGapHist: hist,
    objectsFused: nbrs.filter(n => n > 0).length,
    bigBodies: big.length,
    unfusedCount: unfused.length,
    unfusedByKind: unfusedByKind,
    unfusedWorst: unfused.filter(o => o.nearestBaseGap === null || o.nearestBaseGap > 0.6).slice(0, 16),
    isolatedCount: isolated.length,
    isolated: isolated.slice(0, 12),
    floatingCount: floating.length,
    floating: floating.slice(0, 10),
    intersectingCount: deep.length,
    nearest: pairs.slice(0, 12).map(p => ({
      pair: p.ak + '[' + p.ax + ',' + p.az + '] / ' + p.bk + '[' + p.bx + ',' + p.bz + ']',
      base: p.base, all: p.all,
    })),
    tightest: deep.slice(0, 10).map(p => ({
      pair: p.ak + '[' + p.ax + ',' + p.az + '] / ' + p.bk + ',' + p.bz, all: p.all, base: p.base,
    })),
  };
};
