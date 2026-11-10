// Reef SILHOUETTE probe - at a join, does the camera see reef, or does it see sand and water?
//
// WHY THIS EXISTS. reef_integration_probe.js measures SURFACE distance in world units and found real
// faults (rocks planted below the visible seabed, stranded corals, a 0.035 graze). But "rocks and coral
// look like they are a part of each other naturally" is a claim about the IMAGE, not about world
// distance: two bodies 0.28 apart can fuse invisibly where they overlap in the frame, and two bodies
// 0.05 apart can still show a thread of sand between them when the camera looks along the join. So half
// of clause 2 of the objective had never been measured. This measures it.
//
// THE QUESTION, IN THE FORM A RAYCAST CAN ANSWER
//   At the screen position of a join, what is nearest to the camera?
//     a surface of body A or B  -> the pair is closed here, it reads as one object
//     a surface of a third body -> closed, but NOT by this pair (reported separately)
//     sand / backdrop / water   -> OPEN: the eye sees ground between two rocks that should be fused
//   For an open join the walk continues while the pixel shows ground and STOPS at a reef surface, and
//   the two stoppers are named. A run bounded by A on one side and B on the other is a seam BETWEEN THE
//   PAIR - the fault clause 2 is about. A run that runs out into a third body is not this pair's fault,
//   and is counted separately instead of being called closed.
//
// FOUR DEAD DRAFTS, RECORDED BECAUSE EACH FAILURE WAS A WRONG ASSUMPTION, NOT A MISCALCULATION
//   1. Sampling the segment between the two nearest sand-line points: skipped 22 of 22 joins, because
//      those two surfaces face EACH OTHER inside the crevice, so the camera is occluded from both
//      anchors even when a seam is obvious. Anchors may LOCATE a join; they must not define it.
//   2. A fixed 52 px chord window: a pair 1.5 units apart has its silhouettes ~150 px either side of
//      the join midpoint, so the fan touched neither body and said "not visible" for geometric reasons.
//      Windows are now sized from the pair's own projected separation.
//   3. Requiring an open run to be bracketed EXACTLY by A and B. The WIDE CONTROL pairs - bodies 8-11
//      units apart, which cannot possibly be touching - then measured 0 px, because in a crowded reef a
//      third body always intervenes. Bracketing by the pair is a property of the ANSWER, not of the gap.
//   4. The cost optimization itself. Testing entries in ascending distance and returning the FIRST entry
//      that produced any hit is WRONG when a huge far object (the backdrop, whose bounding sphere starts
//      closer to the camera than anything) is tested early: it won over rocks standing in front of it.
//      Control 3 caught it - it disagreed on 3 of 5 joins, printing "open:1 vs A:0". The cast now keeps
//      the nearest hit and stops only when an entry's LOWER bound exceeds that hit distance, which is
//      exact. The same control run also exposed that stopping the walk on ANY surface, sand included,
//      clamps every open join to one sample pitch - so widths were measuring the probe, not the reef.
//
// CONTROLS - four instruments tonight printed confident numbers that a control then refused:
//   0 module identity - THREE.Mesh must BE the scene meshes' constructor, else Raycaster meets foreign
//      types and reports phantom gaps.
//   1 projection+tag  - rays through a real body's own surface samples must hit at the expected distance
//      AND name that body via userData.__probeBody, or a zero means "blind", not "closed".
//   2 open water      - a patch of known water must read as ground, not reef.
//   3 ordered-vs-exhaustive - the pruned cast and an exhaustive cast must agree join for join. This is
//      the control that caught defect 4; a fast path nobody checks is a fast path that lies.
//   4 POSITIVE        - WIDE pairs cannot be fused, so they MUST show an open seam whose width is
//      comparable to their separation. Until the reported width scales with the gap, the probe cannot
//      measure what it claims to, and every tight join's zero is worth nothing.
//   5 NEGATIVE        - interpenetrating joins (jun < 0.05) must read closed; if they show a seam the
//      probe is turning projection error into daylight.
//
// Truncation is reported (TRUNCATED_BY_BUDGET) so a partial sweep can never pose as a clean one. The
// shipped camera is the primary view because that is what the human sees; opts.orbits > 1 sweeps
// azimuths and puts the camera back, with the restore MEASURED. Fish only ever occlude, never expose,
// so "closed" is the conservative reading and a fish over the join is reported as such.
/* global window */

window.__reefSilhouette = async function (opts) {
  opts = opts || {};
  const S = window.__scene, CAM = window.__camera, R = window.__renderer;
  if (!S || !CAM || !R) return { err: 'no window.__scene/__camera/__renderer' };
  if (typeof window.__reefIntegration !== 'function') {
    return { err: 'load pilot/reef_integration_probe.js first - it owns the definition of a body' };
  }
  const THREE = await import('/tools/webgl/vendor/three.module.js');
  let anyMesh = null;
  S.traverse(o => { if (!anyMesh && o.isMesh) anyMesh = o; });
  if (!anyMesh) return { err: 'no mesh in scene' };
  if (anyMesh.constructor !== THREE.Mesh) {
    return { err: 'three module identity MISMATCH - a duplicate Raycaster reports phantom gaps' };
  }
  const bodyRoot = (o) => {
    for (let p = o; p; p = p.parent) {
      if (p.userData && p.userData.__probeBody !== undefined) return p.userData.__probeBody;
    }
    return null;
  };
  const isFish = (o) => {
    for (let p = o; p; p = p.parent) {
      const g = p.geometry;
      if (g && g.attributes && g.attributes.aFish) return true;
    }
    return false;
  };

  const integ = await window.__reefIntegration({
    withPoints: true, skipWait: opts.skipWait === undefined ? true : !!opts.skipWait });
  if (integ.err) return { err: 'integration probe failed: ' + integ.err };
  const allJoins = (integ.joins || []).filter(j => j.junPt);
  if (!allJoins.length) return { err: 'integration probe returned no joins' };
  const FUSE_MAX = opts.maxJun === undefined ? 0.30 : opts.maxJun;
  // ALL fuse-band joins, not a widest-first slice: an earlier pass asked for 40 sorted by descending
  // jun and so NEVER measured a join under 0.05, which left the negative control with nothing to
  // check. Coverage of the tight end is the point of this probe, not an afterthought.
  const joins = allJoins.filter(j => j.jun <= FUSE_MAX).slice(0, opts.maxJoins || 500);
  // Wide controls must be NEIGHBOURS that are visibly apart, not the 8-11 unit "joins" the distance
  // probe also emits - those sit off-frame and can never be measured, so they cannot control anything.
  const ctlLo = opts.ctlMin === undefined ? 0.40 : opts.ctlMin;
  const ctlHi = opts.ctlMax === undefined ? 1.50 : opts.ctlMax;
  const wideCtl = allJoins.filter(j => j.jun >= ctlLo && j.jun <= ctlHi).slice(0, opts.controlWide === undefined ? 14 : opts.controlWide);
  if (!joins.length) return { err: 'no joins within ' + FUSE_MAX };

  const W = R.domElement.width, H = R.domElement.height;
  const rc = new THREE.Raycaster();
  rc.far = 400;
  const ndc = new THREE.Vector2();
  const va = new THREE.Vector3(), vb = new THREE.Vector3();

  const allMeshes = [], byBody = [], fishMesh = [], groundMesh = [];
  S.traverse(o => { if (o.isMesh && o.visible !== false) allMeshes.push(o); });
  allMeshes.forEach(o => {
    if (isFish(o)) { fishMesh.push(o); return; }
    const b = bodyRoot(o);
    if (b !== null) (byBody[b] || (byBody[b] = [])).push(o); else groundMesh.push(o);
  });
  const pts = integ.bodyPts || [];

  // Occluder entries with a valid LOWER bound on hit distance (|cam-centre| - radius), ascending.
  // Ground meshes are NOT in this list: they are one or two low-poly meshes, always tested, and they
  // provide the first UPPER bound, which is what makes the pruning bite.
  // Fish are NOT occluders for this question. A fish swimming in front of a join says nothing about
  // whether that pair reads as one object, and leaving them in made the same test report 77% one pass
  // and 2% the next purely on where the animals happened to be. They are measured separately as a
  // transient-occlusion statistic, never as closure evidence.
  let order = [];
  const buildOrder = () => {
    order = [];
    for (let i = 0; i < pts.length; i++) {
      const ms = byBody[i];
      if (!ms || !ms.length || !pts[i].bs) continue;
      const bs = pts[i].bs;
      order.push({ body: i, meshes: ms, centre: new THREE.Vector3(bs[0], bs[1], bs[2]), r: bs[3] });
    }
    order.forEach(e => { e.near = CAM.position.distanceTo(e.centre) - e.r; });
    order.sort((x, y) => x.near - y.near);
  };

  const project = (v) => { const p = v.clone().project(CAM);
    return { x: (p.x * 0.5 + 0.5) * W, y: (-p.y * 0.5 + 0.5) * H, z: p.z }; };
  const right = new THREE.Vector3().setFromMatrixColumn(CAM.matrixWorld, 0);

  // What does the camera see at this pixel? {bg}|{body}|{fish} + distance. Exact: an entry is skipped
  // only once its lower bound exceeds a hit already in hand, so nothing nearer can be passed over.
  const castAt = (px, py, exhaustive) => {
    ndc.set((px / W) * 2 - 1, -((py / H) * 2 - 1));
    rc.setFromCamera(ndc, CAM);
    if (exhaustive) {
      const hits = rc.intersectObjects(allMeshes, false);
      // Same rule as the pruned path: fish are passed through. If one path ignored them and the other
      // did not, the agreement control below would report a disagreement that was really just an animal.
      for (let k = 0; k < hits.length; k++) {
        const o = hits[k].object;
        if (isFish(o)) continue;
        const b = bodyRoot(o);
        return b === null ? { bg: true, dist: hits[k].distance } : { body: b, dist: hits[k].distance };
      }
      return { bg: true, dist: Infinity };
    }
    let best = null;
    for (let m = 0; m < groundMesh.length; m++) {
      const h = rc.intersectObject(groundMesh[m], false);
      if (h.length && (best === null || h[0].distance < best.dist)) best = { bg: true, dist: h[0].distance };
    }
    for (let i = 0; i < order.length; i++) {
      const e = order[i];
      if (best !== null && e.near > best.dist) break;
      let d = null;
      for (let m = 0; m < e.meshes.length; m++) {
        const h = rc.intersectObject(e.meshes[m], false);
        if (h.length && (d === null || h[0].distance < d)) d = h[0].distance;
      }
      // `order` holds reef bodies only (fish are excluded above), so a hit here is always a body.
      if (d !== null && (best === null || d < best.dist)) best = { body: e.body, dist: d };
    }
    return best || { bg: true, dist: Infinity };
  };

  // Is a fish covering this pixel? Cast ONLY against fish, and compare against `refDist`, the distance
  // of whatever the fusion cast found there. A fish behind that surface hides nothing, so it must not
  // be counted. This is reported, never used as evidence: the camera is static, so an animal drifting
  // across a join is a momentary occlusion in the shipped view - it neither closes a seam nor opens one.
  const fishCovers = (px, py, refDist) => {
    if (!fishMesh.length || !(refDist > 0)) return false;
    ndc.set((px / W) * 2 - 1, -((py / H) * 2 - 1));
    rc.setFromCamera(ndc, CAM);
    const hits = rc.intersectObjects(fishMesh, false);
    for (let k = 0; k < hits.length; k++) if (hits[k].distance < refDist) return true;
    return false;
  };

  const AXES = [0, Math.PI / 2, Math.PI / 4, (3 * Math.PI) / 4];
  const measureJoin = (j, exhaustive) => {
    va.fromArray(j.junPt, 0); vb.fromArray(j.junPt, 3);
    const pa = project(va), pb = project(vb);
    if (!isFinite(pa.x) || !isFinite(pb.x) || pa.z > 1 || pb.z > 1) return { skip: 'unprojectable' };
    const mx = (pa.x + pb.x) / 2, my = (pa.y + pb.y) / 2;
    const gapPx = Math.hypot(pa.x - pb.x, pa.y - pb.y);
    const win = Math.max(12, Math.min(opts.windowPx || 240, gapPx * 0.5 + 30));
    if (mx < -win || mx > W + win || my < -win || my > H + win) return { skip: 'offscreen' };
    const c = castAt(mx, my, exhaustive);
    if (!c.bg) {
      const cls = c.body === j.a ? 'A' : c.body === j.b ? 'B' : 'O';
      return { seamPx: 0, otherPx: 0, coveredBy: cls, gapPx: +gapPx.toFixed(1), winPx: +win.toFixed(1) };
    }
    // Open at the join: walk outward until a REEF surface stops us, naming who stopped each side.
    // Exponential probe then bisect, NOT a linear march: a wide-open join would otherwise cost
    // win/pitch rays per direction (hundreds), which cannot finish in a budget - and a truncated
    // sweep of the bed must never be mistaken for a clean one. Bisection locates the silhouette edge
    // to ~1 px for ~log2(win) + log2(win) casts instead of win of them.
    const axisAng = gapPx > 1e-6 ? Math.atan2(pb.y - pa.y, pb.x - pa.x) : 0;
    const edgeTol = opts.pitchPx || 1.0;
    let seamPx = 0, otherPx = 0, unbracketedPx = 0;
    const probe = (dist, dx, dy, sgn) =>
      castAt(mx + dx * dist * sgn, my + dy * dist * sgn, exhaustive);
    const outward = (dx, dy, sgn) => {
      // returns { stopper|null, dist } - dist is where the reef begins, or win if never reached
      let lo = 0, hi = null, d = Math.max(2, edgeTol);
      while (d <= win) {
        const h = probe(d, dx, dy, sgn);
        if (!h.bg) { hi = d; break; }
        lo = d; d *= 2.2;
      }
      if (hi === null) return { stopper: null, dist: Math.min(win, Math.max(lo, d / 2.2)) };
      // refine: reef at hi, open at lo
      for (let k = 0; k < 9 && hi - lo > edgeTol; k++) {
        const mid = (lo + hi) / 2;
        if (probe(mid, dx, dy, sgn).bg) lo = mid; else hi = mid;
      }
      const h = probe(hi, dx, dy, sgn);
      const stopper = !h.bg && h.body !== undefined
        ? (h.body === j.a ? 'A' : h.body === j.b ? 'B' : 'O') : 'O';
      return { stopper, dist: hi };
    };
    for (const a of AXES) {
      const ang = axisAng + a, dx = Math.cos(ang), dy = Math.sin(ang);
      const e1 = outward(dx, dy, 1), e2 = outward(dx, dy, -1);
      const width = e1.dist + e2.dist;
      const both = e1.stopper && e2.stopper ? [e1.stopper, e2.stopper].sort().join('') : null;
      if (both === 'AB') seamPx = Math.max(seamPx, width);
      else if (both) otherPx = Math.max(otherPx, width);
      else unbracketedPx = Math.max(unbracketedPx, width);
    }
    return { seamPx: +seamPx.toFixed(1), otherPx: +otherPx.toFixed(1),
             unbracketedPx: +unbracketedPx.toFixed(1), openAtJoin: true,
             fishOver: fishCovers(mx, my, c.dist),
             coveredBy: 'open', gapPx: +gapPx.toFixed(1), winPx: +win.toFixed(1),
             clamped: seamPx >= win || otherPx >= win || unbracketedPx >= win };
  };

  const home = { pos: CAM.position.clone(), q: CAM.quaternion.clone() };
  const look = opts.lookAt || new THREE.Vector3(0, -4.5, 0);
  const orbits = Math.max(1, Math.min(8, opts.orbits || 1));
  const dist = Math.hypot(CAM.position.x - look.x, CAM.position.z - look.z);
  const az0 = Math.atan2(CAM.position.x - look.x, CAM.position.z - look.z);
  const BUDGET = opts.budgetMs === undefined ? 26000 : opts.budgetMs;
  const t0 = performance.now();
  let budgetHit = false, casts = 0;

  const runSet = (list, tag) => {
    const acc = [];
    for (let oi = 0; oi < orbits; oi++) {
      if (oi > 0) {
        const a = az0 + (oi * 2 * Math.PI / orbits);
        CAM.position.set(look.x + Math.sin(a) * dist, CAM.position.y, look.z + Math.cos(a) * dist);
        CAM.lookAt(look);
      }
      S.updateMatrixWorld(true); CAM.updateMatrixWorld(true);
      buildOrder();
      for (const j of list) {
        if (performance.now() - t0 > BUDGET) { budgetHit = true; break; }
        const r = measureJoin(j, false); casts++;
        const bp = pts[j.a], bq = pts[j.b];
        acc.push({ orbit: oi, tag: tag, i: j.a + '-' + j.b, jun: j.jun, cross: j.ak !== j.bk, ak: j.ak, bk: j.bk,
          a: bp ? bp.label : '?', b: bq ? bq.label : '?', x: +va.x.toFixed(1), z: +va.z.toFixed(1),
          skip: r.skip || null, seamPx: r.seamPx === undefined ? null : r.seamPx,
          otherPx: r.otherPx === undefined ? null : r.otherPx,
          unbracketedPx: r.unbracketedPx === undefined ? null : r.unbracketedPx,
          coveredBy: r.coveredBy || null, gapPx: r.gapPx === undefined ? null : r.gapPx,
          clamped: !!r.clamped, fishOver: !!r.fishOver });
      }
      if (budgetHit) break;
    }
    return acc;
  };

  const ctlOut = runSet(wideCtl, 'control-wide');
  const mainOut = budgetHit ? [] : runSet(joins, 'fuse');

  // CONTROL 3: the pruned cast must classify exactly as the exhaustive one does
  let agree = null;
  {
    const sample = joins.slice(0, 6);
    let same = 0; const diff = [];
    S.updateMatrixWorld(true); buildOrder();
    for (const j of sample) {
      const a = measureJoin(j, false), b = measureJoin(j, true);
      const ka = (a.skip || a.coveredBy) + ':' + a.seamPx + ':' + a.otherPx;
      const kb = (b.skip || b.coveredBy) + ':' + b.seamPx + ':' + b.otherPx;
      if (ka === kb) same++; else diff.push(ka + ' vs ' + kb);
    }
    agree = { n: sample.length, agreed: same, differed: diff.length, examples: diff.slice(0, 3) };
  }

  CAM.position.copy(home.pos); CAM.quaternion.copy(home.q); CAM.updateMatrixWorld(true);
  const drift = Math.max(CAM.position.distanceTo(home.pos),
    2 * Math.acos(Math.min(1, Math.abs(home.q.dot(CAM.quaternion)))));

  // ---- collapse camera angles PER JOIN, worst case wins ----
  // A fish only ever OCCLUDES: it can hide a seam from one angle and cannot invent one. So the honest
  // per-join verdict is the WIDEST daylight seen from any angle, and a join counts as unmeasured only
  // if every angle was blocked. Reporting per-orbit rows instead would let a single swim-past read as
  // "clean", which is precisely the false negative this whole file exists to avoid.
  const best = new Map();
  for (const o of mainOut) {
    if (o.tag !== 'fuse') continue;
    const prev = best.get(o.i);
    if (!prev) best.set(o.i, o);
    else {
      const rank = x => (x.seamPx === null || x.seamPx === undefined ? -1 : x.seamPx);
      const rankP = x => (x.otherPx || 0);
      if (rank(o) > rank(prev) || (rank(o) === rank(prev) && rankP(o) > rankP(prev))) best.set(o.i, o);
    }
  }
  const main = Array.from(best.values());
  const done = main.filter(o => o.seamPx !== null && o.seamPx !== undefined);
  const openJ = done.filter(o => o.coveredBy === 'open');
  const seam = openJ.filter(o => o.seamPx > 0).map(o => o.seamPx).sort((x, y) => x - y);
  const q = p => (seam.length ? seam[Math.min(seam.length - 1, Math.floor(seam.length * p))] : null);
  const ctlOpen = ctlOut.filter(o => o.coveredBy === 'open');
  // POSITIVE control must SCALE with the gap: width comparable to separation, not pinned at one pitch
  let scaleR = null;
  {
    const ptsC = ctlOut.filter(o => o.gapPx && (o.seamPx > 0 || o.otherPx > 0 || o.unbracketedPx > 0))
      .map(o => [o.gapPx, Math.max(o.seamPx || 0, o.otherPx || 0, o.unbracketedPx || 0)]);
    if (ptsC.length >= 3) {
      const mx1 = ptsC.reduce((a, b) => a + b[0], 0) / ptsC.length;
      const my1 = ptsC.reduce((a, b) => a + b[1], 0) / ptsC.length;
      let num = 0, dx2 = 0, dy2 = 0;
      ptsC.forEach(([x, y]) => { num += (x - mx1) * (y - my1); dx2 += (x - mx1) ** 2; dy2 += (y - my1) ** 2; });
      scaleR = dx2 > 0 && dy2 > 0 ? +(num / Math.sqrt(dx2 * dy2)).toFixed(2) : null;
    }
  }

  // CONTROL 1, self-referential: aim rays at a body's OWN surface samples and test them against that
  // body's own meshes only. The previous version cast against the whole scene, so the same test printed
  // 77% one pass and 2% the next purely because animals were drifting in front of a far coral - a
  // "control" that a fish can flip certifies nothing. Against its own meshes the only ways to fail are
  // a broken projection or a broken body tag, which is exactly what this has to prove.
  let proj = null;
  {
    const cand = pts.map((o, i) => ({ i, n: o.pts ? o.pts.length : 0, kind: o.kind }))
      .sort((a, b) => b.n - a.n)[0];
    const own = cand ? (byBody[cand.i] || []) : [];
    if (cand && own.length) {
      const p2 = pts[cand.i].pts, stride = Math.max(3, Math.floor(p2.length / 60 / 3) * 3);
      let selfHit = 0, onScene = 0, named = 0, n2 = 0;
      S.updateMatrixWorld(true); buildOrder();
      for (let k = 0; k < p2.length; k += stride) {
        const v = new THREE.Vector3(p2[k], p2[k + 1], p2[k + 2]);
        const p = project(v);
        if (p.x < 0 || p.x > W || p.y < 0 || p.y > H || p.z > 1) continue;
        n2++;
        ndc.set((p.x / W) * 2 - 1, -((p.y / H) * 2 - 1));
        rc.setFromCamera(ndc, CAM);
        if (rc.intersectObjects(own, false).length) selfHit++;
        const h = castAt(p.x, p.y, false);
        const expect = CAM.position.distanceTo(v);
        if (Math.abs(h.dist - expect) < 0.35) onScene++;
        if (h.body === cand.i) named++;
      }
      proj = { kind: cand.kind, cast: n2,
               selfRayPct: n2 ? Math.round(100 * selfHit / n2) : 0,
               sceneCastNearerThanSurfacePct: n2 ? Math.round(100 * onScene / n2) : 0,
               namedCorrectBodyPct: n2 ? Math.round(100 * named / n2) : 0 };
    }
  }
  const reason = {};
  main.filter(o => o.skip).forEach(o => { reason[o.skip] = (reason[o.skip] || 0) + 1; });
  const tight = done.filter(o => o.jun < 0.05);
  const water = castAt(W * 0.5, H * 0.06, false);

  return {
    canvasW: W, canvasH: H, orbits: orbits, cameraDriftAfterRestore: +drift.toFixed(6),
    fuseBandJoins: joins.length, measured: done.length, skippedFuse: main.length - done.length,
    skipReasons: reason, TRUNCATED_BY_BUDGET: budgetHit, casts: casts,
    elapsedMs: Math.round(performance.now() - t0),
    closedByPair: done.filter(o => o.coveredBy === 'A' || o.coveredBy === 'B').length,
    closedByThird: done.filter(o => o.coveredBy === 'O').length, openAtJoin: openJ.length,
    seam: { n: seam.length, medianPx: q(0.5), p75Px: q(0.75), maxPx: seam.length ? seam[seam.length - 1] : null,
            over3px: seam.filter(v => v > 3).length, over8px: seam.filter(v => v > 8).length },
    thirdFilledRuns: openJ.filter(o => o.otherPx > 3).length,
    unbracketedRuns: openJ.filter(o => o.unbracketedPx > 3).length,
    clampedWindows: openJ.filter(o => o.clamped).length,
    worst: openJ.slice().sort((x, y) => y.seamPx - x.seamPx).slice(0, 14),
    controls: {
      moduleIdentity: true, projection: proj,
      openWater: { cls: water.bg ? 'ground/water' : 'REEF', dist: +Math.min(water.dist, 999).toFixed(1) },
      prunedCastAgreesWithExhaustive: agree,
      positiveWidePairs: { n: ctlOut.length, open: ctlOpen.length,
        seamOrRunPx: ctlOpen.map(o => +Math.max(o.seamPx || 0, o.otherPx || 0, o.unbracketedPx || 0).toFixed(0)),
        gapPx: ctlOpen.map(o => o.gapPx),
        widthTracksGap: scaleR, skips: ctlOut.filter(o => o.skip).map(o => o.skip + '@' + o.jun).slice(0, 5) },
      negativeInterpenetrating: { n: tight.length,
        openCount: tight.filter(o => o.coveredBy === 'open').length,
        maxSeamPx: tight.length ? Math.max(...tight.map(o => o.seamPx || 0)) : null },
    },
  };
};
