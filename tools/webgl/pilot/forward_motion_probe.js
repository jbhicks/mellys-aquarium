// Clause-3 rig: does every fish actually swim FORWARD, and is the motion smooth?
//
// window.__forwardMotion({ seconds: 20 }) -> per-fish verdict + a RED/GREEN call.
//
// This file exists because two wrong verdicts were almost shipped from it. Both had the
// same shape: a metric that looked like it was measuring the fish was measuring the probe.
//
// TRAP 1 - the nose axis is NOT one constant across the fleet.
// main.js L732/L1149 set
//   yaw = atan2(vel.x, vel.z) + (spec.flip ? PI : 0)
// so a flipped species' art is turned an extra half-turn and its nose is local -Z, while
// an unflipped one's is +Z. Measured: unflipped fish reach |dot(nose, vel)| ~0.99 on +Z;
// the flipped ones (humuhumu, butterfly/copperband, spotfin) only agree on -Z. An earlier
// sweep assumed +Z for all and reported spotfin "100% backwards" and butterfly 71% - pure
// artifact. The axis is therefore derived from the same flag the renderer uses, and the
// run REFUSES to produce a verdict if any species disagrees with it (axisCheck below).
//
// TRAP 2 - a stopped fish has no travel direction to compare a heading against.
// With a low absolute speed gate, a hovering fish contributes samples whose "travel" is
// sub-0.1 unit/s noise. Measured on a yellow tang pinned at (1.08, -4.79, -19.29) doing
// 0.08 u/s while facing its coral: |heading error| swept 108 -> 180 -> -110 deg over 0.6 s
// with the yaw not moving at all, which a naive probe calls "8.6 s of sustained backwards
// swimming". It is the animal equivalent of a car idling at a junction. So judgement is
// restricted to MOVING samples, scaled by each fish's OWN cruise speed (a 2.4 u/s cruiser
// and a slow puffer are not held to the same absolute threshold), and the backwards-rate
// WITHOUT that gate is still reported so the difference stays visible.
//
// WHY A DURATION, NOT A PER-FRAME SIGN, EVEN ONCE MOVING
// Yaw chases velocity through a lag filter (mesh.rotation.y += d * dt * 2.6) plus a lead
// term of up to +/-0.30 rad, so any hard reversal transiently shows a large error. A 0.1 s
// excursion is a turn; staying tail-first to one's own travel for seconds is a fish that
// reads as swimming backwards. Both are reported.
//
// hover-at-a-coral is EXCLUDED from the fault column by design: while hovering the code
// deliberately faces the coral, not the travel (L1147), and real reef fish hold position
// and drift astern while picking at it. Counted and shown, never blamed.
//
// Law of the rig: do NOT pauseAll() - this measures time. Keep the tab focused, or
// requestAnimationFrame is suspended and the window silently shrinks.

(function () {
  window.__forwardMotion = async function (opts) {
    opts = opts || {};
    const SECONDS = opts.seconds || 20;
    // fraction of a fish's own cruise speed below which "direction of travel" is not a
    // real quantity. 0.25 keeps genuine cruising, darting and slow prowling judged while
    // excluding station-keeping noise.
    const MOVE = opts.moveFraction || 0.25;
    const T = await import('three');
    const F = window.__fleet || [];
    if (!F.length) return { err: 'no window.__fleet' };

    // Keyed by OBJECT IDENTITY, not index: the studio fleet spawns and despawns fish while
    // it runs (measured: the array grew mid-sample, which crashed an index-keyed version of
    // this probe), so a snapshot of the fleet is only valid for one frame.
    const rows = new Map();
    const rowFor = (f) => {
      let r = rows.get(f);
      if (!r) {
        r = { spec: (f.spec && (f.spec.name || f.spec.id || f.spec.glb)) || 'unknown',
          flip: !!(f.spec && f.spec.flip),
          cruise: (f.cruise || f.speed || 1), samples: [], staleGap: [], samplesStale: 0 };
        rows.set(f, r);
      }
      return r;
    };
    F.forEach(f => rowFor(f));

    // nose axis chosen by the renderer's own convention (see header, trap 1)
    const noseOf = (f, q) => new T.Vector3(0, 0, f.flip ? -1 : 1).applyQuaternion(q);

    const step = () => new Promise(r => requestAnimationFrame(r));
    const t0 = performance.now() / 1000;
    let frames = 0;
    while (performance.now() / 1000 - t0 < SECONDS) {
      await step(); frames++;
      const now = performance.now() / 1000;
      F.forEach(f => {
        const r = rowFor(f);
        const vx = f.vel.x, vz = f.vel.z;
        const sp = Math.hypot(vx, vz);
        // SOURCE OF TRUTH FOR ORIENTATION. Measured on this fleet, mesh.quaternion and
        // mesh.rotation.y agree to 0-3 degrees (recorded as staleGap), so either is fine in
        // practice. rotation.y is used because it is what main.js L1157 writes and therefore
        // what clause 3 is about - how far the turn filter is from converging. An earlier
        // revision of this file claimed quaternion reads were "one frame stale" and blamed it
        // for past false alarms. THAT CLAIM IS RETRACTED: the gap measurement refutes it. The
        // false alarms were caused by judging different fish in different runs (the studio
        // respawns them), which is trap 3 below.
        // yaw turns local +Z onto the heading, and flipped species carry +PI (main.js L1149),
        // so the nose in the XZ plane is (sin, cos) of yaw, negated for flipped art.
        const want = Math.atan2(vx, vz);
        const noseYaw = f.mesh.rotation.y + (f.flip ? Math.PI : 0);
        let e = want - noseYaw;
        while (e > Math.PI) e -= 2 * Math.PI;
        while (e < -Math.PI) e += 2 * Math.PI;
        const err = e;
        // kept as a cross-check, not as the metric: how much the render-order staleness
        // described above would have distorted a quaternion-based reading
        const qn = new T.Vector3(0, 0, f.flip ? -1 : 1).applyQuaternion(f.mesh.quaternion);
        const qErr = sp > 0.02 ? Math.atan2(qn.x * vz - qn.z * vx, qn.x * vx + qn.z * vz) : 0;
        r.staleGap.push(Math.abs(Math.abs(err) - Math.abs(qErr)));
        r.samplesStale++;
        r.samples.push({ t: now - t0, e: err, sp: sp, frac: sp / r.cruise,
          mode: f.mode, x: f.pos.x, z: f.pos.z,
          // graze station + state flags, so a sustained tail-first run can be attributed
          // to a cause when it recurs (see backEvents below)
          gx: f.graze && f.graze.h ? f.graze.h.x : null,
          gz: f.graze && f.graze.h ? f.graze.h.z : null,
          fear: +(f.fear || 0).toFixed(2), dash: +(f.dashT || 0).toFixed(2),
          dir: f.dir, school: f.school ? 1 : 0,
          // pose + wave state, for the SMOOTHNESS half of clause 3 (see below)
          y: f.mesh.rotation.y, p: f.mesh.rotation.x, r: f.mesh.rotation.z,
          ph: f.uniforms ? f.uniforms.uPhase.value : 0 });
      });
    }
    const wall = +(performance.now() / 1000 - t0).toFixed(1);

    const BACK = Math.PI * 0.6;                       // 108 deg: tail-first to travel
    const med = a => { if (!a.length) return null; const s = a.slice().sort((x, y) => x - y);
      return s[s.length >> 1]; };

    // axis pre-check, on MOVING samples only (a stationary fish's alignment is meaningless
    // - that is exactly what produced the 0.44 outlier in the first run of this probe)
    const live = Array.from(rows.values());
    const axisCheck = live.map(r => {
      const mv = r.samples.filter(o => o.frac >= MOVE && o.mode !== 'hover');
      if (mv.length < 40) return { spec: r.spec, flip: r.flip, skip: 'not enough moving samples' };
      const aligned = mv.filter(o => Math.abs(o.e) < 0.6).length / mv.length;
      return { spec: r.spec, flip: r.flip, movingSamples: mv.length, alignedFrac: +aligned.toFixed(2) };
    });
    const wrongAxis = axisCheck.filter(a => a.alignedFrac !== undefined && a.alignedFrac < 0.35);
    if (wrongAxis.length) {
      return { err: 'nose axis wrong for: ' + wrongAxis.map(a => a.spec + '(flip=' + a.flip +
          ', aligned ' + a.alignedFrac + ')').join(', ') +
        ' - fix noseOf() before believing any verdict', axisCheck };
    }

    const out = live.map(r => {
      const s = r.samples;
      if (s.length < 60) return { spec: r.spec, skip: 'too few samples', n: s.length };
      const moving = s.filter(o => o.frac >= MOVE);
      const hovering = s.filter(o => o.mode === 'hover');
      // sustained = contiguous time tail-first to travel, measured on moving samples
      let longest = 0, runStart = null, sustainedTotal = 0;
      // A recurrence must arrive carrying its own diagnosis: the defect is INTERMITTENT
      // (seen on two separate loads, missed on three), and the studio respawns fish, so
      // "run it again and hope" is not a verification strategy.
      const backEvents = [];
      let runBuf = [];
      const close = t => {
        if (runStart === null) return;
        const d = t - runStart;
        sustainedTotal += d; if (d > longest) longest = d;
        if (d >= 1.5 && runBuf.length > 4) {
          const b = runBuf;
          const q = (arr, f) => { const v = arr.map(f).sort((x, y) => x - y); return v[v.length >> 1]; };
          let netYaw = 0, netTravel = 0;
          for (let k = 1; k < b.length; k++) {
            netYaw += b[k].y - b[k - 1].y;
            const h = (i) => Math.atan2(b[i].x - b[i - 1].x, b[i].z - b[i - 1].z);
            if (k >= 2) { let dv = h(k) - h(k - 1);
              while (dv > Math.PI) dv -= 2 * Math.PI; while (dv < -Math.PI) dv += 2 * Math.PI;
              netTravel += dv; }
          }
          backEvents.push({ at: +runStart.toFixed(2), dur: +d.toFixed(2),
            modes: Array.from(new Set(b.map(o => o.mode))).join('/'),
            spdMedFracOfCruise: +q(b, o => o.frac).toFixed(2),
            headErrMedDeg: +q(b, o => Math.abs(o.e) * 180 / Math.PI).toFixed(0),
            // a fish whose PATH winds is being steered in circles; one whose body winds while
            // the path holds is caught in its own turn filter. Opposite fixes, opposite files.
            netBodyTurnDeg: +(netYaw * 180 / Math.PI).toFixed(0),
            netPathTurnDeg: +(netTravel * 180 / Math.PI).toFixed(0),
            atCoralPct: +(100 * b.filter(o => o.gx !== null).length / b.length).toFixed(0),
            coralDistMed: (() => { const v = b.filter(o => o.gx !== null)
              .map(o => Math.hypot(o.gx - o.x, o.gz - o.z)).sort((x, y) => x - y);
              return v.length ? +v[v.length >> 1].toFixed(2) : null; })(),
            fearMax: Math.max(...b.map(o => o.fear)),
            dashFrames: b.filter(o => o.dash > 0).length,
            dirFlips: new Set(b.map(o => o.dir)).size });
        }
        runStart = null; runBuf = [];
      };
      for (const o of moving) {
        if (Math.abs(o.e) > BACK && o.mode !== 'hover') {
          if (runStart === null) { runStart = o.t; runBuf = []; }
          if (runBuf.length < 3000) runBuf.push(o);
        }
        else close(o.t);
      }
      close(moving.length ? moving[moving.length - 1].t : 0);

      const backAll = s.filter(o => Math.abs(o.e) > BACK);
      const backMoving = moving.filter(o => Math.abs(o.e) > BACK && o.mode !== 'hover');
      const ang = moving.map(o => Math.abs(o.e)).sort((a, b) => a - b);
      // TRAP FINGERPRINT, learned from 16 captured events. At |error| = 180 deg the turn filter
      // has nothing to choose between: both ways round are equidistant, so the SIGN of the wrapped
      // error is decided by float noise, and L1152's deliberate swim sway re-crosses that boundary
      // twice per beat. The filter then steps left/right/left/right forever while the animal drives
      // straight ahead at cruise speed with its body spun 180 deg - which is what "that fish is
      // swimming backwards" actually is. A large error ALONE is not this (a hard turn has one);
      // the signature is a large error HELD at the antipode, sign flipping constantly, path still
      // straight (netOverPath ~1). Fixing it means breaking the symmetry near +-PI, not steering.
      const antiN = moving.filter(o => Math.abs(Math.abs(o.e) - Math.PI) < 0.12).length;
      let antiFlips = 0;
      for (let k = 1; k < moving.length; k++) {
        const a = Math.sign(moving[k].e), p = Math.sign(moving[k - 1].e);
        if (a && p && a !== p) antiFlips++;
      }
      const antiPct = moving.length ? 100 * antiN / moving.length : 0;
      // ground gained vs ground covered: an oscillating fish has a low ratio and reads as
      // not swimming even when its heading is nominally correct
      let path = 0;
      for (let k = 1; k < moving.length; k++)
        path += Math.hypot(moving[k].x - moving[k - 1].x, moving[k].z - moving[k - 1].z);
      const net = moving.length > 1
        ? Math.hypot(moving[moving.length - 1].x - moving[0].x, moving[moving.length - 1].z - moving[0].z)
        : 0;

      // ---- SMOOTHNESS (the other half of clause 3) --------------------------
      // A fish TURNING is smooth; a fish whose pose RATE stays above what the turn filter
      // can physically produce is what the eye reads as a pop, a stutter, or an animal
      // spinning on the spot. Thresholds are PHYSICAL, not relative to each fish's own
      // median: an earlier build judged rate against a median and dutifully reported that
      // EVERY fish "popped" on 3-11% of frames, because a fish cruising straight has a
      // near-zero median, so any ordinary turn is infinitely many times it. Use the model
      // the code imposes on itself instead - see SUSTAINED_SPIN below.
      // rotation.y is NOT wrapped by the caller (it lerps toward an unwrapped target), so
      // raw deltas are the correct measure here.
      const yawR = [], rollR = [], pitchR = [], spR = [];
      // FRAME-RATE INDEPENDENCE - asserted from source, not inferred from statistics.
      // An earlier build of this probe flagged WAVE_IS_FRAME_BASED when corr(dt, dPhase/dt)
      // went negative. That metric was WRONG and is removed: dividing by dt injects 1/dt
      // structure into the ratio whenever the numerator is not exactly proportional, so a
      // perfectly good time-based wave measured corr ~ -0.5 on every fish. The truth is
      // readable in main.js: L935 dt = Math.min((now - lastT) / 1000, 0.05) (real seconds)
      // and L966 f.phase = (f.phase + dt * (0.52 + 0.20 * min(spd, 4))) % 1.0, i.e. the
      // wave advances per SECOND and scales with swim speed. The observable consequence is
      // still checked below: wave rate must sit in the band that formula predicts.
      const dtS = [], phR = [];

      let phaseBack = 0;
      for (let k = 1; k < s.length; k++) {
        const dt = s[k].t - s[k - 1].t;
        if (dt <= 1e-5) continue;
        yawR.push(Math.abs(s[k].y - s[k - 1].y) / dt * 180 / Math.PI);
        pitchR.push(Math.abs(s[k].p - s[k - 1].p) / dt * 180 / Math.PI);
        rollR.push(Math.abs(s[k].r - s[k - 1].r) / dt * 180 / Math.PI);
        spR.push(Math.abs(s[k].sp - s[k - 1].sp) / dt);
        dtS.push(dt);
        // swim-wave phase: advance per second, allowing the 1->0 wrap
        let d = s[k].ph - s[k - 1].ph;
        if (d < -0.5) d += 1;
        if (d < -1e-6) phaseBack++;
        phR.push(d / dt);
      }
      // SUSTAINED SPIN. The turn filter has a hard physical ceiling: L1157 lerps yaw by
      // d * min(1, dt * 2.6), so the fastest legitimate rotation is 2.6 * PI rad/s ~ 469 deg/s,
      // and only for a fish that is a full half-turn off its own travel. A single frame
      // above 300 deg/s is therefore just a hard turn (and at 170 fps one frame is a very
      // small time slice, so spikes are division artifacts). What cannot happen legitimately
      // is holding a high rate for seconds: that is a fish pirouetting in place, which is
      // exactly the "not smooth / not swimming forward" complaint, so it is judged on
      // CONTIGUOUS TIME, and reported as a fault above ~1.5 s.
      let spinRun = 0, spinLongest = 0, spinStart = null;
      // A recurrence must arrive with its own diagnosis, because the defect is intermittent
      // (one achilles was seen holding ~339 deg/s for 12.9 s, then vanished: the studio
      // respawns fish, so a short window only catches it by luck). Each event therefore
      // records whether the mesh ROTATES ONE WAY (|net|/total ~ 1: a limit cycle - the yaw
      // target sits near the mesh's own antipode, the wrap picks a sign, and the turn filter
      // chases it forever at its ceiling) or ROCKS BACK AND FORTH (~0: a fish legitimately
      // weaving). Those two look identical in a rate histogram and need different fixes.
      const spinTimes = [];
      let buf = [];
      const closeSpin = endT => {
        if (!buf.length) { spinStart = null; return; }
        const a = buf[0], b = buf[buf.length - 1];
        let totalAbs = 0, travelAbs = 0;
        // travel heading from ACTUAL displacement, not f.vel: this is the direction the body
        // genuinely crosses the tank in, which is what an eye judges. Headings first, then
        // wrapped deltas between them - differencing raw positions twice would double-count.
        const heads = [];
        for (let k = 1; k < buf.length; k++) {
          const dx = buf[k].x - buf[k - 1].x, dz = buf[k].z - buf[k - 1].z;
          if (Math.hypot(dx, dz) > 1e-4) heads.push(Math.atan2(dx, dz));
        }
        for (let k = 1; k < heads.length; k++) {
          let dv = heads[k] - heads[k - 1];
          while (dv > Math.PI) dv -= 2 * Math.PI;
          while (dv < -Math.PI) dv += 2 * Math.PI;
          travelAbs += Math.abs(dv);
        }
        for (let k = 1; k < buf.length; k++) totalAbs += Math.abs(buf[k].y - buf[k - 1].y);
        const net = b.y - a.y;
        const span = Math.max(endT - a.t, 1e-3);
        const yawDegS = totalAbs / span * 180 / Math.PI;
        const travDegS = travelAbs / span * 180 / Math.PI;
        spinTimes.push({ at: +a.t.toFixed(2), dur: +(endT - a.t).toFixed(2),
          kind: totalAbs < 1e-4 ? 'undetermined'
            : (Math.abs(net) / totalAbs > 0.85 ? 'ONE-WAY ROTATION' : 'rocking/weaving'),
          turnRatio: totalAbs < 1e-4 ? null : +Math.abs(net / totalAbs).toFixed(2),
          degPerS: +yawDegS.toFixed(0),
          // THE discriminator: does the path wind with the body (steering - the animal is
          // swimming circles, so nothing is broken in the pose code) or does the body wind
          // while the path holds (a runaway turn filter)? Identical in a rate histogram,
          // opposite in cause and in which file the fix belongs to.
          travelRotDegS: +travDegS.toFixed(0),
          cause: yawDegS < 150 ? 'ordinary turn (not a fault)'
            : travDegS > yawDegS * 0.5 ? 'STEERING: swimming circles'
            : 'POSE FILTER: body winds, travel steady',
          modes: Array.from(new Set(buf.map(o => o.mode))).join('/'),
          headErrP95: (() => { const e = buf.map(o => Math.abs(o.e) * 180 / Math.PI).sort((x, y) => x - y);
            return e.length ? +e[Math.floor(e.length * 0.95)].toFixed(0) : null; })(),
          spdMed: (() => { const v = buf.map(o => o.sp).sort((x, y) => x - y); return +v[v.length >> 1].toFixed(2); })(),
          atEdge: buf.some(o => Math.abs(o.x) > 38 || o.z < -37 || o.z > 11) });
        buf = []; spinStart = null;
      };
      for (let k = 1; k < s.length; k++) {
        const dt = s[k].t - s[k - 1].t;
        if (dt <= 1e-5) continue;
        const rate = Math.abs(s[k].y - s[k - 1].y) / dt * 180 / Math.PI;
        if (rate > 300) { if (spinStart === null) spinStart = s[k - 1].t; if (buf.length < 4000) buf.push(s[k]);
          spinRun = s[k].t - spinStart; }
        else { if (spinStart !== null) { if (spinRun > spinLongest) spinLongest = spinRun; closeSpin(s[k].t); spinRun = 0; } }
      }
      if (spinStart !== null) { const d = s[s.length - 1].t - spinStart;
        if (d > spinLongest) spinLongest = d; closeSpin(s[s.length - 1].t); }

      // WAVE RATE, checked against the formula's own band. L966: rate = 0.52 + 0.20 *
      // min(spd, 4) cycles/s, so 0.52..1.32 is the whole legal range for any fish at any
      // speed. Outside it means the wave is running at a speed the shader's spec does not
      // describe (and the baked sheet would inherit whichever the studio had).
      const waveMed = med(phR);

      return {
        // clause-3(b): smoothness
        yawRateMed: med(yawR) === null ? null : +med(yawR).toFixed(0),
        yawRateMax: yawR.length ? +Math.max(...yawR).toFixed(0) : null,
        rollRateMax: rollR.length ? +Math.max(...rollR).toFixed(0) : null,
        spinLongestS: +spinLongest.toFixed(2),
        spinEvents: spinTimes.length,
        spinWindows: spinTimes.slice(0, 4),
        speedJerkMax: spR.length ? +Math.max(...spR).toFixed(1) : null,
        waveHz: phR.length ? +med(phR).toFixed(2) : null,
        waveBackwards: phaseBack,
        waveHz: waveMed === null ? null : +waveMed.toFixed(2),
        waveHzBand: [0.52, 1.32],
        spec: r.spec, flip: r.flip, cruise: +r.cruise.toFixed(2), samples: s.length,
        movingPct: +(100 * moving.length / s.length).toFixed(0),
        hoverPct: +(100 * hovering.length / s.length).toFixed(0),
        // the ungated number, kept so the difference between the two remains auditable
        backUngatedPct: +(100 * backAll.length / s.length).toFixed(0),
        backMovingPct: moving.length ? +(100 * backMoving.length / moving.length).toFixed(0) : null,
        sustainedBackPct: moving.length
          ? +(100 * sustainedTotal / (moving[moving.length - 1].t - moving[0].t)).toFixed(1) : null,
        longestBack: +longest.toFixed(2),
        backEvents: backEvents.slice(0, 6),
        // PROOF for trap 2: how fast was the fish really going when the naive metric
        // called it backwards? Expressed as a fraction of its own cruise speed.
        backSpeedMedFrac: (() => { const m = med(backAll.map(o => o.frac));
          return m === null ? null : +m.toFixed(2); })(),
        headErrP50: ang.length ? +(ang[ang.length >> 1] * 180 / Math.PI).toFixed(0) : null,
        headErrP95: ang.length ? +(ang[Math.floor(ang.length * 0.95)] * 180 / Math.PI).toFixed(0) : null,
        netOverPath: path > 1 ? +(net / path).toFixed(2) : null,
        antipodePct: +antiPct.toFixed(0), antipodeFlips: antiFlips,
        staleGapMax: r.staleGap.length ? +Math.max(...r.staleGap).toFixed(0) : null,
        staleGapMed: med(r.staleGap) === null ? null : +med(r.staleGap).toFixed(0),
        faults: (() => {
          const f = [];
          // (a) the fish must travel in the direction its art faces
          if (moving.length && (100 * backMoving.length / moving.length) > 5) f.push('BACKWARDS');
          // (b) the tail must never beat in reverse
          if (phaseBack) f.push('WAVE_REVERSES(' + phaseBack + ')');
          // (c) the beat rate must live in the band the shader formula defines
          if (waveMed !== null && (waveMed < 0.5 || waveMed > 1.4))
            f.push('WAVE_RATE_OFF_SPEC(' + waveMed.toFixed(2) + ' Hz, spec 0.52-1.32)');
          // (d) a rotation held above the turn filter's own ceiling = pirouetting
          if (spinLongest > 1.5) f.push('SUSTAINED_SPIN(' + spinLongest.toFixed(1) + 's)');
          // (e) THE TRAP. An error HELD at the antipode while the wrapped sign flips every frame
          // is a different defect from a fish that merely turns wide: the turn filter has no way
          // to choose a direction at +-180 deg, so it alternates and never converges, and the
          // animal drives straight ahead at cruise speed backwards. This is the fault that
          // actually reached the screen. It needs a symmetry-break near +-PI, not more steering.
          if (antiPct > 25 && antiFlips > 40)
            f.push('ANTIPODE_TRAP(' + antiPct.toFixed(0) + '% near +-180, ' + antiFlips +
              ' sign flips, netOverPath ' + (path > 1 ? (net / path).toFixed(2) : '-') + ')');
          return f;
        })(),
      };
    });

    const judged = out.filter(o => o.faults);
    const bad = judged.filter(o => o.faults.length);
    return {
      seconds: wall, frames, fish: out.length, moveFraction: MOVE,
      verdict: bad.length ? 'RED' : 'GREEN',
      movingSamplesFaultRate: (() => {
        const m = judged.reduce((a, o) => a + (o.movingPct || 0), 0);
        const b = judged.reduce((a, o) => a + ((o.backMovingPct || 0) * (o.movingPct || 0) / 100), 0);
        return m ? +(100 * b / m).toFixed(2) : null;
      })(),
      medianBackSpeedFrac: med(out.map(o => o.backSpeedMedFrac).filter(v => v !== null)),
      perFish: out, offenders: bad, axisCheck
    };
  };
})();
