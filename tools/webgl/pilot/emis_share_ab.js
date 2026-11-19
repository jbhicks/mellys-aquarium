// FISH-ART-06 batch 2 probe: emissive-share A/B on the LIVE fish law.
// Start with fetch+eval on the studio page, then poll (the run is minutes
// of renders; every poll returns fast):
//   eval(await (await fetch('/tools/webgl/pilot/emis_share_ab.js')).text());
//   await window.__emisShareAB()   // -> {running: n} until finished
//
// For each emissive rung below the shipped law (0.7 + color 0x666666), solve
// one diffuse grey holding the shipped fish-pixel level, then decompose each
// species' on-screen level into its EMISSIVE and LIT terms by same-instant
// pixel-delta frames: emissiveIntensity=0 isolates the lit path (delta vs
// both-terms), diffuse colour 0x000000 isolates the emissive path. Fish
// pixels = pixels that move between those frames, so background never
// masquerades as level. Guards: level ratio, near-black share (hollow-humu
// fault), parrotfish blue share (channel-clip fault), clipped px. Materials
// are identified and moved in sRGB hex semantics (getHex/setHex) because
// 0x666666 is STORED linearised (~0.13) under colour management — reading
// color.r would find no law material and setScalar would ship a brighter
// "base" than the real law. Per-species overrides (anthias emis 0.05) are
// excluded by construction: only shipped-law materials are collected.
(async function ab() {
  const R = window.__renderer, K = window.__composer, C = window.__camera;
  const T = await import('three');
  window.pauseAll(true);
  const cv = R.domElement, W = cv.width, H = cv.height;
  const oc = new OffscreenCanvas(W, H), cx = oc.getContext('2d', { willReadFrequently: true });
  const lum = (d, i) => 0.2126 * d[i] + 0.7152 * d[i + 1] + 0.0722 * d[i + 2];
  const shot = () => { K.render(); cx.drawImage(cv, 0, 0); return cx.getImageData(0, 0, W, H).data; };
  window.__emisShareProgress = [];
  const REPS = ['yellow', 'parrot', 'humuhumu', 'raccoon', 'saddle',
    'garibaldi_damselfish', 'pacific_blue_tang', 'cleaner'];
  const RUNGS = [0.5, 0.35, 0.2];
  const SHIP_E = 0.7, SHIP_HEX = 0x666666;
  const grey = v => { const g = Math.max(0, Math.min(255, Math.round(v * 255)));
    return (g << 16) | (g << 8) | g; };
  // the roster is a random draw per load and MAX_FISH is saturated — ensure
  // every fault-history rep exists BEFORE law mats are collected: evict
  // surplus same-species fish to open spawn slots (retire path mirrors the
  // sim's own cull: scene.remove + fleet.splice)
  const retire = (f) => {
    const i = window.__fleet.indexOf(f);
    if (i >= 0) window.__fleet.splice(i, 1);
    window.__scene.remove(f.mesh);
  };
  for (const id of REPS) {
    for (let tries = 0; tries < 3 && !window.__fleet.some(x => x.spec.id === id); tries++) {
      if (window.__spawnSchool?.(id, true)) break;
      const counts = {};
      window.__fleet.forEach(x => { counts[x.spec.id] = (counts[x.spec.id] || 0) + 1; });
      const surplus = Object.entries(counts).filter(([k, n]) => n > 2 && k !== id)
        .sort((a, b) => b[1] - a[1])[0];
      if (!surplus) break;
      const victim = [...window.__fleet].filter(x => x.spec.id === surplus[0]).pop();
      retire(victim);
    }
  }
  const lawMats = [];
  window.__fleet.forEach(f => {
    const m = f.mesh.material;
    if (Math.abs(m.emissiveIntensity - SHIP_E) < 1e-6 && m.color.getHex() === SHIP_HEX)
      lawMats.push(m);
  });
  const setLaw = (e, d01) => lawMats.forEach(m => { m.emissiveIntensity = e; m.color.setHex(grey(d01)); });
  const camHome = C.position.clone(), camQuat = C.quaternion.clone();
  const visHome = window.__fleet.map(f => f.mesh.visible);
  window.__fleet.forEach(f => { f.mesh.visible = false; }); // isolate per measurement

  const aim = (f) => {
    C.position.copy(f.mesh.position).add(new T.Vector3(f.len * 1.7, f.len * 0.45, f.len * 1.7));
    C.lookAt(f.mesh.position);
    C.updateMatrixWorld(true);
    // project() uses matrixWorldInverse, which three only refreshes during a
    // real render — without this the windows compute against the PREVIOUS
    // camera (measured: fish projected 6x too small, windows missed)
    C.matrixWorldInverse.copy(C.matrixWorld).invert();
  };
  const winOf = (f) => {
    // generous len-proportional box around the body (mask-based stats ignore
    // the background it over-captures; a thin band risks height < 12px)
    const pA = f.mesh.position.clone().add(new T.Vector3(f.len * 0.42, f.len * 0.25, 0));
    const pB = f.mesh.position.clone().add(new T.Vector3(-f.len * 0.42, -f.len * 0.25, 0));
    const [a, b] = [pA, pB].map(v => { const q = v.project(C);
      return [(q.x * 0.5 + 0.5) * W, (-q.y * 0.5 + 0.5) * H]; });
    return { x0: Math.max(2, Math.round(Math.min(a[0], b[0]))), x1: Math.min(W - 3, Math.round(Math.max(a[0], b[0]))),
      y0: Math.max(2, Math.round(Math.min(a[1], b[1]))), y1: Math.min(H - 3, Math.round(Math.max(a[1], b[1]))) };
  };
  // one representative fish per species: up to 4 nearest candidates, keep the
  // one that frames the biggest window (a random draw can put the nearest
  // individual at a degenerate framing; skipped fish logged with geometry)
  const targets = [];
  for (const id of REPS) {
    const cands = [...window.__fleet].filter(x => x.spec.id === id && lawMats.includes(x.mesh.material))
      .sort((a, b) => a.mesh.position.distanceTo(C.position) - b.mesh.position.distanceTo(C.position))
      .slice(0, 4);
    let best = null;
    for (const f of cands) {
      aim(f);
      const win = winOf(f);
      const w = win.x1 - win.x0, h = win.y1 - win.y0;
      if (!best || w * h > best.winW * best.winH) best = { f, win, winW: w, winH: h };
    }
    if (best && best.winW >= 16 && best.winH >= 12) targets.push({ id, ...best });
    else window.__emisShareProgress.push({ id, skipped: 'no frameable fish',
      best: best && { winW: best.winW, winH: best.winH,
        at: best.f.mesh.position.toArray().map(v => Math.round(v)) } });
  }
  // stats over the window's FISH pixels (mask = pixels differing between the
  // two single-term frames; background is identical in both)
  const measure = (win, BOTH, LITONLY, EMISONLY) => {
    let n = 0, mean = 0, dark = 0, clip = 0, eSum = 0, lSum = 0, blue = 0;
    for (let y = win.y0; y <= win.y1; y++) for (let x = win.x0; x <= win.x1; x++) {
      const i = (y * W + x) * 4, la = lum(BOTH, i);
      const eMag = Math.abs(la - lum(LITONLY, i));   // what the emissive path adds
      const lMag = Math.abs(la - lum(EMISONLY, i));  // what the lit path adds
      if (eMag < 3 && lMag < 3) continue;            // background
      n++; mean += la; eSum += eMag; lSum += lMag;
      if (la < 24) dark++;
      if (BOTH[i] > 251 && BOTH[i + 1] > 251 && BOTH[i + 2] > 251) clip++;
      if (BOTH[i + 2] > BOTH[i] + 15 && BOTH[i + 2] > BOTH[i + 1] + 8) blue++;
    }
    if (!n) return null;
    return { px: n, meanL: mean / n, darkPct: 100 * dark / n, bluePct: 100 * blue / n, clip,
      emis: eSum / n, lit: lSum / n };
  };
  const statAt = (win, e, d) => {
    setLaw(e, d); const BOTH = shot();
    setLaw(0, d); const LITONLY = shot();     // emissive off: only the lit path
    setLaw(e, 0); const EMISONLY = shot();    // diffuse black: only the emissive path
    return measure(win, BOTH, LITONLY, EMISONLY);
  };

  // --- phase 1: solve the diffuse grey per rung (first target, held level) --
  const { f: f0 } = targets[0];
  aim(f0); f0.mesh.visible = true;
  const win0 = winOf(f0);
  const ship0 = statAt(win0, SHIP_E, 0x66 / 255);
  const solved = {};
  for (const e of RUNGS) {
    let d = 0x66 / 255 + (SHIP_E - e) * 0.5;
    for (let it = 0; it < 5; it++) {
      f0.mesh.visible = true;
      const s = statAt(win0, e, d);
      const err = s ? s.meanL / Math.max(ship0.meanL, 1) : 1;
      d = Math.max(0.08, Math.min(1.0, d / Math.pow(err, 0.85)));
      if (Math.abs(err - 1) < 0.015) break;
    }
    f0.mesh.visible = false;
    solved[e] = Math.round(d * 1000) / 1000;
    window.__emisShareProgress.push({ solved: e, dif: solved[e] });
  }

  // --- phase 2: per species, shipped base + every rung ---------------------
  const table = [];
  for (const { id, f, win } of targets) {
    aim(f); f.mesh.visible = true;
    const b = statAt(win, SHIP_E, 0x66 / 255);
    if (!b) { window.__emisShareProgress.push({ id, skipped: 'no fish px' });
      f.mesh.visible = false; continue; }
    const share = s => Math.round(100 * s.emis / Math.max(s.emis + s.lit, 0.5)) / 100;
    const row = { id, px: b.px, shipped: { emisShare: share(b), meanL: Math.round(b.meanL),
      darkPct: Math.round(10 * b.darkPct) / 10, bluePct: Math.round(10 * b.bluePct) / 10, clip: b.clip } };
    for (const e of RUNGS) {
      const s = statAt(win, e, solved[e]);
      if (!s) continue;
      row['e' + e] = { dif: solved[e], emisShare: share(s),
        levelRatio: Math.round(100 * s.meanL / Math.max(b.meanL, 1)) / 100,
        darkPct: Math.round(10 * s.darkPct) / 10, bluePct: Math.round(10 * s.bluePct) / 10,
        clip: s.clip };
    }
    table.push(row);
    window.__emisShareProgress.push(row);
    f.mesh.visible = false;
  }
  setLaw(SHIP_E, 0x66 / 255);
  window.__fleet.forEach((f, i) => { f.mesh.visible = visHome[i]; });
  C.position.copy(camHome); C.quaternion.copy(camQuat); C.updateMatrixWorld(true);
  window.pauseAll(false);
  window.__emisShareResult = { lawMats: lawMats.length, solved, table,
    spawned: REPS.filter(id => window.__fleet.some(x => x.spec.id === id)),
    skipped: window.__emisShareProgress.filter(r => r.skipped) };
})().catch(e => { window.__emisShareResult = { err: String(e) }; });
window.__emisShareAB = async () => {
  if (window.__emisShareResult) return window.__emisShareResult;
  return { running: (window.__emisShareProgress || []).length };
};
