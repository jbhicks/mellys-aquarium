// Clause-3 check that does NOT consult spec.flip.
//
// window.__noseLead({ seconds: 12 }) -> per-fish verdict on whether the nose is ahead of the tail.
//
// WHY A SECOND RIG WHEN forward_motion_probe.js EXISTS. That rig computes the nose as
//   Vector3(0,0, f.flip ? -1 : 1)
// i.e. it asks the SAME flag the renderer uses which way the fish faces. When the flag is wrong, the rig is
// wrong with it and reports the fish healthy - it is structurally blind to the humuhumu fault (its own header
// records a previous false "spotfin 100% backwards" from the same class of axis mistake, in the other
// direction). So a GREEN from that rig can never prove a flip fix; it only proves the heading tracks velocity.
//
// THIS FILE GRADES THE ART, NOT THE FLAG. The loft pipeline authors s = 0 at the nose and 1 at the tail
// (main.js L546-547; the shader's amplitude pow(clamp((s-0.16)/0.84)) keeps the stiff end at s=0, which is why
// s=0 must lead). That number lives in the geometry as aFish.y / COLOR_0.g, so the nose is identified by
// reading vertices and never asking flip. The probe then asks a purely kinematic question: is the s~0 end of
// the body AHEAD of the s~1 end along the velocity vector? A fish travelling tail-first fails, whatever its
// flag says.
//
// SELF-CHECK (a verdict is worthless without one): every species also reports the local s-axis angle against
// the renderer's own nose convention. Species the flag and the art agree on should report both ~0 deg. A
// species where the two DISAGREE by ~180 deg is exactly a flip bug, and it is named as one.
//
// Load it on the studio page (fetch + eval, or paste) and call it:
//   await __noseLead({ seconds: 12 })

(function () {
  window.__noseLead = async function (opts) {
    opts = opts || {};
    const SECONDS = opts.seconds || 12;
    const MOVE = opts.moveFraction || 0.25;   // below this fraction of cruise, travel dir is not a real quantity
    // A tail-first run must be both WIDER and LONGER than this to be a fault. 108 deg is forward_motion_probe.js's
    // proven BACK threshold, reused rather than reinvented: at 90 deg a fish rounding a coral legitimately spends
    // half a second broadside to its own new heading, which is a turn, not a fish swimming backward. Same reason
    // the hold is 1 s - the shipped antipode fault held for 2-13 s, so a 0.5 s window mostly catches anatomy.
    const BACK = opts.backRad || Math.PI * 0.6;
    const HOLD = opts.holdSeconds || 1.0;
    // species on main.js's RAW path (L501-556): their aFish is synthesised by the renderer, so the flag/art
    // comparison degenerates to a restatement of the flag. Measured here, never judged - see raw_nose_anatomy.py.
    const RAW = opts.rawIds || ['butterfly', 'spotfin'];
    const BACKDEG = BACK * 180 / Math.PI;
    const T = await import('three');
    const F = window.__fleet || [];
    if (!F.length) return { err: 'no window.__fleet' };

    // LOCAL nose-minus-tail direction per geometry, from the authored wave parameter. Cached by geometry uuid:
    // one mesh's worth of vertex math per species, not per frame.
    const axisCache = new Map();
    function localAxis(geo) {
      let a = axisCache.get(geo.uuid);
      if (a) return a;
      const pos = geo.attributes.position, af = geo.attributes.aFish;
      if (!pos || !af) { a = null; axisCache.set(geo.uuid, a); return a; }
      const nx = new T.Vector3(), tx = new T.Vector3();
      let nn = 0, nt = 0;
      for (let i = 0; i < pos.count; i++) {
        const s = af.getY(i);
        if (s <= 0.12) { nx.x += pos.getX(i); nx.y += pos.getY(i); nx.z += pos.getZ(i); nn++; }
        else if (s >= 0.88) { tx.x += pos.getX(i); tx.y += pos.getY(i); tx.z += pos.getZ(i); nt++; }
      }
      if (!nn || !nt) { a = null; axisCache.set(geo.uuid, a); return a; }
      nx.divideScalar(nn); tx.divideScalar(nt);
      const d = nx.sub(tx);
      a = { dir: d.clone().normalize(), s0Frac: nn / pos.count, s1Frac: nt / pos.count };
      axisCache.set(geo.uuid, a);
      return a;
    }

    const step = () => new Promise(r => requestAnimationFrame(r));
    const rows = new Map();
    const rowFor = (f) => {
      let r = rows.get(f);
      if (!r) {
        const spec = f.spec || {};
        r = { id: spec.id || spec.name || '?', flip: !!spec.flip, cruise: f.cruise || f.speed || 1,
          back: 0, fwd: 0, wide: 0, slow: 0, worstDeg: 0, sumDeg: 0, flagVsArtDeg: null, axis: null,
          runStart: null, runLast: 0, events: [], backSustained: 0 };
        rows.set(f, r);
      }
      return r;
    };
    F.forEach(f => rowFor(f));

    const t0 = performance.now() / 1000;
    let frames = 0;
    while (performance.now() / 1000 - t0 < SECONDS) {
      await step(); frames++;
      for (const f of F) {
        const r = rowFor(f);
        const geo = f.mesh.geometry, ax = localAxis(geo);
        if (!ax) { r.err = 'no aFish/position on geometry'; continue; }
        if (r.axis === null) {
          // flag-vs-art cross-check, once per fish: the renderer believes the nose is local (0,0,+1) turned by
          // flip*PI; the authored s says it is ax.dir. ~0 deg = they agree, ~180 = the flag contradicts the art.
          const flagNose = new T.Vector3(0, 0, f.spec && f.spec.flip ? -1 : 1);
          const d = THREEclamp(flagNose.dot(ax.dir));
          r.axis = { flagVsArtDeg: Math.round(Math.acos(d) * 180 / Math.PI),
            axisZ: +ax.dir.z.toFixed(3), axisY: +ax.dir.y.toFixed(3),
            s0Frac: +ax.s0Frac.toFixed(3), s1Frac: +ax.s1Frac.toFixed(3) };
          r.flagVsArtDeg = r.axis.flagVsArtDeg;
        }
        const vx = f.vel.x, vz = f.vel.z, sp = Math.hypot(vx, vz);
        if (sp / r.cruise < MOVE) { r.slow++; continue; }
        // rotate the art's body axis into the world with the mesh's own transform - no flag involved.
        // getWorldQuaternion, not mesh.quaternion: if any parent group is rotated, the local one lies.
        const w = ax.dir.clone().applyQuaternion(f.mesh.getWorldQuaternion(new T.Quaternion()));
        const dot = (w.x * vx + w.z * vz) / sp;
        const deg = Math.acos(THREEclamp(dot)) * 180 / Math.PI;
        const t = performance.now() / 1000 - t0;
        r.sumDeg += deg;
        if (deg > r.worstDeg) r.worstDeg = deg;
        // three bands, not two: <90 = forward, 90..108 = BROADSIDE (a fish mid-turn, legal), >108 = tail-first.
        // Counting 90..108 as backward is what made a convict rounding coral look like a fault.
        if (deg < BACKDEG) {
          if (deg > 90) r.wide++;
          r.fwd++;
          // SUSTAINED vs INSTANTANEOUS. An instantaneous 180 deg sample is a fish mid-turn: the heading filter
          // lags the velocity vector, and no animal keeps its nose off a new heading for long. What clause 3
          // forbids is HOLDING the tail-first pose - the antipode limit cycle the fleet already shipped a fix
          // for (main.js L1153-1160). So runs are timed and only ones over HOLD seconds are counted as faults;
          // a back-percentage alone cannot tell those two cases apart, which is why the first run of this file
          // reported convict at "5.6% back" with no idea whether that was 8 s of pinning or 8 one-frame flickers.
          if (r.runStart !== null) {
            const dur = r.runLast - r.runStart;
            if (dur >= HOLD) { r.events.push(+dur.toFixed(2)); r.backSustained++; }
            r.runStart = null;
          }
        } else {
          r.back++;
          if (r.runStart === null) r.runStart = t;
          r.runLast = t;
        }
      }
    }
    for (const r of rows.values()) {                       // flush a run still open at the cut-off
      if (r.runStart !== null && r.runLast - r.runStart >= HOLD) {
        r.events.push(+(r.runLast - r.runStart).toFixed(2)); r.backSustained++;
      }
    }
    const wall = +(performance.now() / 1000 - t0).toFixed(1);

    function THREEclamp(v) { return Math.max(-1, Math.min(1, v)); }

    const byId = {};
    for (const [f, r] of rows) {
      const judged = r.fwd + r.back;
      const e = (byId[r.id] = byId[r.id] || { n: 0, back: 0, wide: 0, judged: 0, slow: 0, worstDeg: 0,
        flagVsArtDeg: r.flagVsArtDeg, axis: r.axis, flip: r.flip, errs: [], sustained: 0, evWorst: 0, evs: [] });
      e.n++; e.back += r.back; e.wide += r.wide; e.judged += judged; e.slow += r.slow;
      e.sustained += r.backSustained; e.evs.push.apply(e.evs, r.events);
      if (r.events.length) e.evWorst = Math.max(e.evWorst, Math.max.apply(null, r.events));
      e.worstDeg = Math.max(e.worstDeg, r.worstDeg || 0);
      if (judged) e.meanDeg = +(r.sumDeg / judged).toFixed(1);
      if (r.err) e.errs.push(r.err);
    }
    const out = Object.entries(byId).map(([id, e]) => ({
      id, flip: e.flip, flagVsArtDeg: e.flagVsArtDeg, judged: e.judged, slow: e.slow,
      flickerPct: e.judged ? +(100 * e.back / e.judged).toFixed(2) : null,
      broadsidePct: e.judged ? +(100 * e.wide / e.judged).toFixed(2) : null,
      sustained: e.sustained, evWorst: e.evWorst || null, events: e.evs.length ? e.evs : undefined,
      meanDeg: e.meanDeg, worstDeg: +e.worstDeg.toFixed(0), axis: e.axis, errs: e.errs,
      // THE FAULT IS SUSTAINED, NOT INSTANTANEOUS - see the run-timing note above. flagVsArt is reported next to
      // it because a genuinely mis-flagged species shows BOTH: a ~180 deg flag/art disagreement AND sustained
      // tail-first runs. A large flickerPct with flagVsArt ~ 0 is an animal turning, which is legal.
      // RAW-PATH SPECIES ARE NOT JUDGED HERE, only measured. On that path main.js SYNTHESISES s from the same
      // cross-section rule that sets yaw, so ax.dir is +Z by construction and flagVsArt degenerates to "is flip
      // set?" - it would print ~170 deg for butterfly whether the rule were right or wrong. Reporting that as a
      // fault cries wolf on the one species this file cannot see; the question is settled by geometry in
      // raw_nose_anatomy.py instead, from THICKNESS, which the renderer never measures.
      verdict: !e.judged ? 'NO-MOTION' : (RAW.indexOf(id) >= 0 ? 'NOT-ASSESSED (raw path: s is synthesised)'
        : (e.flagVsArtDeg > 90 ? 'FLAG-CONTRADICTS-ART'
          : (e.sustained > 0 ? 'SUSTAINED-BACKWARD' : 'forward'))),
    })).sort((a, b) => (b.sustained - a.sustained) || ((b.flickerPct || 0) - (a.flickerPct || 0)));

    const bad = out.filter(r => r.verdict !== 'forward');
    const totalJudged = out.reduce((s, r) => s + (r.judged || 0), 0);
    const totalBack = out.reduce((s, r) => s + r.back, 0);
    const totalSust = out.reduce((s, r) => s + r.sustained, 0);
    console.table(out);
    const line = out.map(r => `${r.id.padEnd(10)} flip=${String(r.flip).padEnd(5)} flagVsArt=${String(r.flagVsArtDeg).padStart(3)}deg `
      + `sust ${String(r.sustained).padStart(2)}  tail ${(r.flickerPct === null ? 'n/a' : r.flickerPct.toFixed(2) + '%').padStart(6)} `
      + `broad ${(r.broadsidePct === null ? 'n/a' : r.broadsidePct.toFixed(2) + '%').padStart(6)} `
      + `mean ${r.meanDeg === undefined ? ' n/a' : (r.meanDeg + 'deg').padStart(7)} worst ${String(r.worstDeg).padStart(3)}deg  ${r.verdict}`).join('\n');
    return { wall, frames, fish: totalJudged, hold: HOLD, fleetFlickerPct: +(100 * totalBack / (totalJudged || 1)).toFixed(3),
      fleetSustained: totalSust, red: bad.length > 0, summary: bad.length ? 'RED' : 'GREEN', line, rows: out };
  };

  // BACKGROUND RUNNER. A 14 s in-page sampler inside one browser.evaluate is a bad idea: the harness kills the
  // call at 60 s and - worse - a previously timed-out sampler may STILL be running in the page, so the next long
  // evaluate queues behind it and times out too, which is how this file lost two calls. Kick sampling off here,
  // then read window.__noseResult from a separate short evaluate.
  window.__noseLeadRun = function (opts) {
    window.__noseResult = null;
    window.__noseLead(opts).then(r => { window.__noseResult = r; })
      .catch(e => { window.__noseResult = { err: String(e && e.stack || e) }; });
    return 'sampling started';
  };
})();
