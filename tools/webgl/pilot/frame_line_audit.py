#!/usr/bin/env python3
"""frame_line_audit.py - do the two structural frame laws still hold, measured instead of eyeballed?

WHY THIS EXISTS. Two quality-loop laws are structural: *no decorative plane edge may end inside the frame*, and
*far sand dissolves without a horizon seam*. Both sit on the witness list as "line-free frame", and until
2026-12-05 nothing re-runnable measured either one. The verdict came from a human looking at a still, which is
exactly the shape of gap the same witness pass found on the other side of the reef (nothing measured apparent
density either). The caustics audit measures moving light; this measures lines.

HOW IT FINDS A LINE. Sobel gradient, then from each strong edge pixel a RAY is probed along that pixel's own edge
tangent: at every step the ridge (the strongest edge pixel within +-probe px, perpendicular to the ray) is
recorded, and the ray dies when the ridge loses support. A curve loses support quickly; a plane edge does not.
Rays describing the same edge are merged, because a thin edge has two boundary rows and every ridge pixel is a
seed. Three earlier algorithms are worth naming, because each was wrong in a way only a control could show:

  * walking ALONG the tangent reported a 27 px chord as a 200 px line (the walk had doubled back on itself), and
    shredded a planted 340 px straight line into 40-70 px fragments by hopping between the two boundary rows of a
    thin edge and starving on the visited mask;
  * comparing edge angles mod 360 instead of mod 180 made the very first version blind to every line in the tank
    while still printing a reassuring CLEAR;
  * an rms thickness test read a gentle reef arc of 700 px as a plane edge, because such an arc stays inside
    2.5 px of its own chord - so the test is the SAGITTA (maximum deviation from the chord), which a plane edge
    keeps near zero at any length.

CALIBRATION, which is why the numbers mean anything. A frame-wide pixel heuristic needs anchors first: this repo
has already convicted a fleet on a probe's own fault (FISH-ART-10 E1 - 15 of 21 "fails" were the probe). So:

    python3 tools/webgl/pilot/line_audit_controls.py           # build the three control frames
    python3 tools/webgl/pilot/frame_line_audit.py --selftest   # detector vs the geometry that was drawn

`--selftest` fails if the synthetic 440 px and 453 px lines, or the planted 340 px hard line, 360 px faint seam
and 380 px soft ramp, are not detected at their drawn lengths. The untouched baseline frame (the same reef,
nothing drawn) is what the planted counts are compared against, so "the reef has edges" cannot be mistaken for
"the audit found a plane edge".

WHAT IT MEASURES, per frame:
  1. STRAIGHT EDGES THAT END IN FRAME: lines >= --min-len px whose ridge stays within --sagitta px of its own
     chord, and whose two endpoints both sit more than 8 px from the border. That is a plane edge ending in
     shot, which the law forbids.
  2. A HORIZONTAL STEP: per row, the signed luma jump to the row below, column by column. A painted gradient or
     a light taper is spread over many rows; a seam is one row where a large share of the frame width jumps
     together. Reported rows need both a big mean jump and wide agreement.

Verdict lines: `LINE-AUDIT CLEAR` / `LINE-AUDIT FLAGGED` per frame, plus a roll-up. Report only: it changes no
art, no uniform, no gate, and fails nothing. Frames are fetched from the shot server and decoded in the page, so
the numbers describe the same PNG bytes a human is shown.

usage:
    python3 tools/webgl/pilot/frame_line_audit.py                       # the six witness frames
    python3 tools/webgl/pilot/frame_line_audit.py --selftest            # prove the detector first
    python3 tools/webgl/pilot/frame_line_audit.py --frames WIT-B-low-sand --min-len 140
    python3 tools/webgl/pilot/frame_line_audit.py --frames WITTEST-planted --debug-band 296,304
"""
import argparse
import json
import math
import sys
import os
HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
from browser_args import strip_live_reload  # noqa: E402

from playwright.sync_api import sync_playwright

ARGS = ["--no-sandbox", "--disable-dev-shm-usage", "--use-gl=angle", "--use-angle=swiftshader",
        "--enable-unsafe-swiftshader"]

AUDIT = r"""
async ([url, opt]) => {
  const img = await createImageBitmap(await (await fetch(url)).blob());
  const cv = new OffscreenCanvas(img.width, img.height);
  const ctx = cv.getContext('2d');
  ctx.drawImage(img, 0, 0);
  const d = ctx.getImageData(0, 0, img.width, img.height).data;
  const W = img.width, H = img.height, N = W * H;

  const L = new Float32Array(N);
  for (let j = 0, i = 0; j < N; j++, i += 4)
    L[j] = 0.2126 * d[i] + 0.7152 * d[i + 1] + 0.0722 * d[i + 2];

  // Sobel magnitude, plus the edge TANGENT (the gradient turned through 90 degrees)
  const mag = new Float32Array(N), ang = new Float32Array(N);
  for (let y = 1; y < H - 1; y++) {
    for (let x = 1; x < W - 1; x++) {
      const i = y * W + x;
      const gx = (L[i - W + 1] + 2 * L[i + 1] + L[i + W + 1])
               - (L[i - W - 1] + 2 * L[i - 1] + L[i + W - 1]);
      const gy = (L[i + W - 1] + 2 * L[i + W] + L[i + W + 1])
               - (L[i - W - 1] + 2 * L[i - W] + L[i - W + 1]);
      const m = Math.hypot(gx, gy);
      mag[i] = m;
      if (m > 1) ang[i] = Math.atan2(gy, gx) + Math.PI / 2;
    }
  }
  // a tangent is a direction, not a vector: the two sides of one edge point 180 degrees apart
  const fold180 = v => ((v % Math.PI) + Math.PI) % Math.PI;

  const TH = opt.minGrad;
  // THE RIDGE PROBE, shared by the ray walk and the chord re-probe. It takes the strongest edge pixel across the
  // ray, but subtracts a penalty for leaving the offset it had a step earlier, because a crossing edge is exactly
  // the case where the strongest pixel is the WRONG one: a synthetic 453 px diagonal crossed at its middle by a
  // brighter horizontal was snapped off the diagonal at the crossing and reported as two ~230 px runs. With the
  // penalty, a line continues through scenery it passes behind, which is what the law needs to know about.
  const probeRidge = (px0, py0, nx, ny, prev) => {
    let bestI = -1, bestScore = -1e9, bestOff = 0, bestM = 0;
    for (let o = -opt.probe; o <= opt.probe; o++) {
      const cx = Math.round(px0 + o * nx), cy = Math.round(py0 + o * ny);
      if (cx < 1 || cy < 1 || cx >= W - 1 || cy >= H - 1) continue;
      const i = cy * W + cx;
      if (mag[i] <= bestM && prev === null) continue;
      const score = mag[i] - (prev === null ? 0 : opt.drift * Math.abs(o - prev));
      if (score > bestScore) { bestScore = score; bestI = i; bestOff = o; bestM = mag[i]; }
    }
    return { i: bestI, off: bestOff, m: bestM };
  };

  const runs = [];
  const claimed = new Uint8Array(N);
  for (let y = 2; y < H - 2; y++) {
    for (let x = 2; x < W - 2; x++) {
      const seed = y * W + x;
      if (claimed[seed] || mag[seed] < TH) continue;
      let t = fold180(ang[seed]);
      if (t > Math.PI / 2) t -= Math.PI;                     // keep the ray pointing rightwards
      const ux = Math.cos(t), uy = Math.sin(t), npx = -uy, npy = ux;
      const TH2 = TH * opt.supportFrac;
      // walk a KNOWN chord and record the ridge offset at every 1 px along it. A missing ridge sample is a GAP
      // (null), not a stop: a plane edge that runs behind coral is still a plane edge, so the walk only gives up
      // after opt.maxGap px of nothing, and the window test below decides how much gap a line may contain.
      const probeChord = (ax, ay, bx, by) => {
        const dx = bx - ax, dy = by - ay, dl = Math.hypot(dx, dy) || 1;
        const ux2 = dx / dl, uy2 = dy / dl, npx2 = -uy2, npy2 = ux2;
        const out = [];
        let miss = 0, prev = null;
        for (let s = 0; s <= dl; s++) {
          const px0 = ax + s * ux2, py0 = ay + s * uy2;
          const r = probeRidge(px0, py0, npx2, npy2, prev);
          if (r.i < 0 || r.m < TH2) { out.push(null); if (++miss > dl) break; continue; }
          miss = 0; prev = r.off;
          out.push([s, r.off, r.m, r.i % W, (r.i / W) | 0]);
        }
        return out;
      };
      // the longest stretch whose ridge stays within opt.sagitta px of the line, allowing short gaps inside it.
      // Length is measured in PIXELS ALONG THE LINE (positions), never in samples: a run that skipped 26 px of
      // occluder is 26 px longer than the samples suggest, and index arithmetic reported it short.
      const longestWindow = samples => {
        const OFF = opt.probe;
        const counts = new Int32Array(2 * opt.probe + 1);
        // offsets are integers in +-probe, so a histogram holds the window exactly
        const add = (v, d) => { counts[v + OFF] += d; };
        // NB: two DIFFERENT scans. Using one low-to-high scan for both ends - as the first version did - made
        // maxOff() return the minimum, the bow test never fired, and the probe reported 2,155 "straight lines" per
        // frame, every gentle reef arc among them, while the planted edges drowned below the report cap.
        const minOff = () => { for (let i = 0; i < counts.length; i++) if (counts[i] > 0) return i - OFF; return 0; };
        const maxOff = () => { for (let i = counts.length - 1; i >= 0; i--) if (counts[i] > 0) return i - OFF; return 0; };
        let best = null, lo = 0, live = 0;
        for (let hi = 0; hi < samples.length; hi++) {
          const sm = samples[hi];
          if (!sm) {
            // a gap: keep the window open while it is short, else start again after it
            let g = hi; while (g < samples.length && !samples[g]) g++;
            if (g - hi > opt.maxGap) {
              for (let k = lo; k < hi; k++) if (samples[k]) add(samples[k][1], -1);
              lo = g; hi = g - 1; live = 0; continue;
            }
            continue;
          }
          add(sm[1], 1); live++;
          while (live && maxOff() - minOff() > opt.sagitta) {
            if (samples[lo]) { add(samples[lo][1], -1); live--; }
            lo++;
          }
          // drop leading holes: they carry no ridge, so they cannot anchor a window (they may sit INSIDE one,
          // which is the whole point of the gap tolerance, but never at its start)
          while (lo <= hi && !samples[lo]) lo++;
          if (!live || lo > hi) continue;
          const len = samples[hi][0] - samples[lo][0];
          if (!best || len > best.len) best = { len, i0: lo, i1: hi, live };
        }
        return best;
      };
      const sampleRay = () => {
        const samples = [];
        for (const dir of [1, -1]) {
          let miss = 0, prev = null;
          for (let s = (dir === 1 ? 0 : 1); s <= opt.maxWalk; s++) {
            const bx = x + dir * s * ux, by = y + dir * s * uy;
            const r = probeRidge(bx, by, npx, npy, prev);
            if (r.i < 0 || r.m < TH2) {
              // step out of the gap by the ray's own advance, so the walk stays on its line
              samples.push([dir * s, 0, 0, Math.round(bx), Math.round(by), 1]);
              if (++miss > opt.maxGap) break;
              continue;
            }
            miss = 0; prev = r.off;
            samples.push([dir * s, r.off, r.m, r.i % W, (r.i / W) | 0, 0]);
          }
        }
        samples.sort((p, q) => p[0] - q[0]);
        return samples;
      };
      const asChord = samples => {                            // re-index offsets around the first sample
        const base = samples[0][0];
        return samples.map(s => [s[0] - base, s[1], s[2], s[3], s[4], s[5]]);
      };
      let samples = asChord(sampleRay()).map(s => (s[5] ? null : s));
      if (samples.length < opt.minPixels) continue;
      for (const sm of samples) if (sm) claimed[sm[4] * W + sm[3]] = 1;   // no neighbour re-reports this edge
      let win = longestWindow(samples);
      // GROW the find along its own fitted line: re-probe a chord extended past both ends, keep the longest
      // window, repeat while it grows. Re-probing only the window's own span - as the first version did - could
      // recover a bow but never length, so a 453 px diagonal came back as 60-85 px fragments that only the merge
      // step stitched together, and vanished entirely once --min-len rose above the fragment size. A line that is
      // really there must survive its own threshold.
      const frameLimit = (px, py, dx, dy) => {          // px we may still step along (dx,dy) inside the frame
        let lim = 1e9;
        if (Math.abs(dx) > 1e-6) lim = Math.min(lim, dx > 0 ? (W - 3 - px) / dx : (2 - px) / dx);
        if (Math.abs(dy) > 1e-6) lim = Math.min(lim, dy > 0 ? (H - 3 - py) / dy : (2 - py) / dy);
        return Math.max(0, lim);
      };
      for (let round = 0; round < 4; round++) {
        if (!win || win.i1 <= win.i0) break;
        const g0 = samples[win.i0], g1 = samples[win.i1];
        const gd = Math.hypot(g1[3] - g0[3], g1[4] - g0[4]) || 1;
        const gux = (g1[3] - g0[3]) / gd, guy = (g1[4] - g0[4]) / gd;
        const back = Math.min(opt.extend, gd, frameLimit(g0[3], g0[4], -gux, -guy));
        const fwd = Math.min(opt.extend, gd, frameLimit(g1[3], g1[4], gux, guy));
        const grown = probeChord(g0[3] - gux * back, g0[4] - guy * back, g1[3] + gux * fwd, g1[4] + guy * fwd);
        const gw = longestWindow(grown);
        if (!gw || gw.len <= win.len + 2) break;
        samples = grown; win = gw;
      }
      if (!win || win.len < opt.minLen) continue;
      const s0 = samples[win.i0], s1 = samples[win.i1];
      let grad = 0;
      for (let i = win.i0; i <= win.i1; i++) if (samples[i]) grad += samples[i][2];
      const bows = (() => { let mn = 99, mx = -99;
        for (let i = win.i0; i <= win.i1; i++) if (samples[i]) {
          mn = Math.min(mn, samples[i][1]); mx = Math.max(mx, samples[i][1]); } return mx - mn; })();
      runs.push({ len: win.len + 1, px: win.live,
                  support: Math.round(win.live / (win.len + 1) * 100) / 100,
                  sagitta: bows, mean_grad: Math.round(grad / Math.max(1, win.live) * 10) / 10,
                  angle_deg: Math.round(Math.atan2(s1[4] - s0[4], s1[3] - s0[3]) * 180 / Math.PI * 10) / 10,
                  a: [s0[3], s0[4]], b: [s1[3], s1[4]], kept: false });
    }
  }

  // the window test already enforced length and straightness, so what is left is ridge continuity. It has to allow
  // a real occlusion: 26 px hidden behind coral in a 300 px line is 91% support.
  runs.sort((a, b) => b.len - a.len);
  const lines = runs.filter(r => r.support >= 0.8);
  for (const r of lines) r.kept = true;

  // merge the rays that describe ONE edge. Midpoint proximity left a single drawn 440 px line reported as seven
  // segments of 117..440 px, so the test is whether the two chords actually OVERLAP along their shared direction.
  const along = (r, p) => {
    const ax = r.b[0] - r.a[0], ay = r.b[1] - r.a[1], al = Math.hypot(ax, ay) || 1;
    return ((p[0] - r.a[0]) * ax + (p[1] - r.a[1]) * ay) / al;
  };
  const overlap = (p, q) => {
    const lo = Math.max(Math.min(p.a[0], p.b[0]), Math.min(q.a[0], q.b[0]));
    const hi = Math.min(Math.max(p.a[0], p.b[0]), Math.max(q.a[0], q.b[0]));
    return hi - lo;                                        // x-projection overlap is enough for near-axis lines
  };
  const perp = (r, p) => {
    const ax = r.b[0] - r.a[0], ay = r.b[1] - r.a[1], al = Math.hypot(ax, ay) || 1;
    return Math.abs((p[0] - r.a[0]) * ay - (p[1] - r.a[1]) * ax) / al;
  };
  const merged = [];
  for (const r of lines) {
    const midR = [(r.a[0] + r.b[0]) / 2, (r.a[1] + r.b[1]) / 2];
    // three tests: same direction, chords that actually overlap, AND close together across the line. Without the
    // last one, every horizontal edge in the frame (a plane edge, a rock top, a fish) merges into one monster.
    const hit = merged.find(m => Math.abs(((m.angle_deg - r.angle_deg + 90) % 180) - 90) < 4
                                 && Math.abs(along(m, r.a) - along(m, m.a)) < m.len
                                 && overlap(m, r) > 0.5 * Math.min(m.len, r.len)
                                 && perp(m, midR) <= opt.mergeGap);
    if (!hit) { merged.push(Object.assign({ copies: 1, max_grad: r.mean_grad }, r)); continue; }
    hit.copies++; hit.max_grad = Math.max(hit.max_grad, r.mean_grad); hit.sagitta = Math.max(hit.sagitta, r.sagitta);
    const pts = [hit.a, hit.b, r.a, r.b];
    let far = pts[0], near = pts[0];
    for (const p of pts) for (const q of pts)
      if (Math.hypot(p[0] - q[0], p[1] - q[1]) > Math.hypot(far[0] - near[0], far[1] - near[1])) { far = p; near = q; }
    if (Math.hypot(far[0] - near[0], far[1] - near[1]) > hit.len)
      Object.assign(hit, { len: Math.round(Math.hypot(far[0] - near[0], far[1] - near[1])), a: near, b: far });
  }

  const border = 8, inside = p => p[0] > border && p[1] > border && p[0] < W - border && p[1] < H - border;
  const inFrame = merged.filter(r => inside(r.a) && inside(r.b));

  // THE STEP TEST, for the second law: a horizon seam, or a decorative sheet edge crossing part of the frame.
  // It looks for a row where a stretch of the frame width jumps the same way at once. Two measured corrections
  // got it here. First, it asked 90% of the WHOLE width to agree, which no partial-width seam can satisfy - on
  // the planted control a 12 luma step across 28% of the frame scored zero - so it became a sliding band of at
  // least --step-min-frac of the width. Then the band test alone proved useless: the untouched reef frame scored
  // 1,987 such rows against 1,984 with three edges planted, i.e. the count was entirely background. What a
  // gradient cannot fake is SHARPNESS. A seam is one row pair, so the rows two above and two below are calm; a
  // painted taper or a caustic band spreads the same change across those rows too. sharpness = the band's jump
  // divided by the neighbouring rows' jump in the same columns, and only rows above --step-sharp are reported.
  const bandN = Math.max(8, Math.round(W * opt.stepMinFrac / 40));      // in samples (every 4th column)
  const STRIDE = 4, NS = Math.floor((W - 4) / STRIDE) + 1;
  const Drow = [];                                                      // Drow[y][i] = L[y+1] - L[y-1]
  for (let y = 2; y < H - 3; y++) {
    const dv = new Float32Array(NS);
    for (let i = 0; i < NS; i++) {
      const x = 2 + i * STRIDE;
      dv[i] = L[(y + 1) * W + x] - L[(y - 1) * W + x];
    }
    Drow.push(dv);
  }
  const steps = [];
  let stepsRaw = 0;
  // the frame's own sharpness population, so a reported row can be stated against it instead of against a
  // threshold nobody anchored: "this row is 5.5x sharper, and the frame's median candidate is 1.2x"
  const sharpAll = [];
  for (let y = 2; y < H - 3; y++) {
    const dv = Drow[y - 2];
    if (!dv || dv.length < bandN * 2) continue;
    let sumPos = 0, sumNeg = 0, posN = 0, negN = 0;
    const win = [];
    for (let i = 0; i < dv.length; i++) {
      win.push(dv[i]);
      if (dv[i] > 0) { sumPos += dv[i]; posN++; } else { sumNeg += dv[i]; negN++; }
      if (win.length > bandN) {
        const out = win.shift();
        if (out > 0) { sumPos -= out; posN--; } else { sumNeg -= out; negN++; }
      }
      if (win.length < bandN) continue;
      const meanPos = posN ? sumPos / posN : 0, meanNeg = negN ? -sumNeg / negN : 0;
      const up = Math.abs(meanPos) >= Math.abs(meanNeg), mag = up ? meanPos : meanNeg;
      const share = (up ? posN : negN) / bandN;
      if (mag < opt.rowJump || share < opt.rowCoherence) continue;
      stepsRaw++;
      const x0 = 2 + (i - bandN + 1) * STRIDE, x1 = 2 + i * STRIDE;
      // The same columns, two rows up and two rows down. A seam is a COHERENT shift, so the comparison has to be
      // the SIGNED band mean, whose texture part cancels: the mean-absolute version used first read ~11 luma of
      // ordinary reef grain and buried a 14 luma seam (measured: D[565] +13.0 with 82% of columns agreeing, its
      // neighbours +2.4 and -1.5, sharpness 1.3 against a bar of 4 - a correct seam scored as background noise).
      const nb = (yy) => { const row = Drow[yy - 2]; if (!row) return 0;
        let s = 0; for (let k = i - bandN + 1; k <= i; k++) s += row[k]; return Math.abs(s / bandN); };
      const neigh = (nb(y - 2) + nb(y + 2)) / 2;
      const sharp = mag / (neigh + 1);
      sharpAll.push(sharp);
      if (sharp < opt.stepSharp) continue;
      const prevStep = steps.length ? steps[steps.length - 1] : null;
      if (prevStep && prevStep.y === y && prevStep.x1 >= x0 - 8 && prevStep.up === up) {
        prevStep.x1 = x1;                                    // extend the previous band on the same row
        prevStep.sharp = Math.max(prevStep.sharp, Math.round(sharp * 10) / 10);
      } else steps.push({ y, x0, x1, mean_jump: Math.round((up ? mag : -mag) * 100) / 100,
                          share: Math.round(share * 100) / 100, up,
                          sharp: Math.round(sharp * 10) / 10, neigh: Math.round(neigh * 10) / 10 });
    }
  }
  steps.sort((a, b) => b.sharp * (b.x1 - b.x0) - a.sharp * (a.x1 - a.x0));

  let edgePx = 0;
  for (let i = 0; i < N; i++) edgePx += mag[i] >= TH ? 1 : 0;
  // Band texture: EVERY adjacent-pixel step inside rows 0..bandClear, both axes, sorted. The line detector above
  // only reports steps that are strong AND straight AND long, which is right for finding a plane edge and useless for
  // saying "nothing is up there". A region claim needs the whole distribution: if p99.9 is under a luma, no line of
  // any length or direction is hiding in that band, and the claim does not depend on the detector's thresholds.
  let texture = null;
  if (opt.bandClear) {
    const rows = Math.min(opt.bandClear, H);
    const st = [];
    for (let y = 0; y < rows; y++) for (let x = 1; x < W; x++) st.push(Math.abs(L[y * W + x] - L[y * W + x - 1]));
    for (let y = 1; y < rows; y++) for (let x = 0; x < W; x++) st.push(Math.abs(L[y * W + x] - L[(y - 1) * W + x]));
    st.sort((a, b) => a - b);
    const at = (q) => Math.round(st[Math.floor(q * (st.length - 1))] * 100) / 100;
    let over = 0;
    for (const s of st) if (s > 4) over++;
    texture = {rows: [0, rows], samples: st.length, p50: at(0.5), p99_9: at(0.999), max: at(1), over4: over};
  }
  let band = null;
  if (opt.debugBand) {
    band = runs.filter(r => { const my = (r.a[1] + r.b[1]) / 2;
                              return my >= opt.debugBand[0] && my <= opt.debugBand[1]; })
               .slice(0, 10)
               .map(r => Object.assign({}, r, { kept: merged.indexOf(r) >= 0 || inFrame.indexOf(r) >= 0 }));
  }
  const q = p => { if (!sharpAll.length) return 0;
    const s = Float32Array.from(sharpAll).sort(); return Math.round(s[Math.floor(p * (s.length - 1))] * 10) / 10; };
  return { size: [W, H], n_edge_px: edgePx, n_rays: runs.length, n_lines: merged.length,
           n_in_frame: inFrame.length,
           // --selftest sets full: a matcher reading a truncated top-N list calls a control "MISSED" that is
           // simply 30th in line, so a passing/failing selftest would depend on the report cap. The printed
           // default stays small.
           lines: (opt.full ? inFrame : inFrame.slice(0, 10)),
           other_lines: (opt.full ? merged.filter(r => inFrame.indexOf(r) < 0)
                                  : merged.filter(r => inFrame.indexOf(r) < 0).slice(0, 6)),
           steps: (opt.full ? steps : steps.slice(0, 8)), n_steps: steps.length, n_steps_raw: stepsRaw,
           sharp_p50: q(0.5), sharp_p90: q(0.9), sharp_max: q(1.0), band: band, texture: texture };
}
"""

# What line_audit_controls.py DREW, as endpoints: the only numbers the selftest may trust, and a different file
# writes them, so drift in the controls reddens the selftest instead of quietly changing what "detected" means.
# Kind matters because the two laws need different detectors: a PLANE EDGE is a line test (long, straight, ends
# inside the frame), a SEAM is a step test (a row where a band of the frame jumps the same way at once).
CONTROLS = [("line", "WITTEST-synthetic", (100, 200), (540, 200), "horizontal, 440 px"),
            ("cover", "WITTEST-synthetic", (80, 360), (420, 60), "diagonal, 453 px, crossed at its middle"),
            ("line", "WITTEST-synthetic", (20, 340), (319, 340), "line with a 26 px hole, 299 px end to end"),
            ("line", "WITTEST-synthetic", (200, 40), (300, 40), "box top, 100 px"),
            ("line", "WITTEST-planted", (360, 300), (700, 300), "hard planted line, 340 px"),
            ("step", "WITTEST-planted", (200, 565), (1080, 565), "level step, 14 luma across 69% of the frame"),
            ("line", "WITTEST-planted", (520, 470.5), (899, 470.5), "soft planted step edge, 380 px")]


def angle_diff(a, b):
    """direction difference, mod 180, in degrees"""
    d = abs((a - b + 90) % 180 - 90)
    return d


def find_cover(result, p0, p1, slack=14.0, ang_tol=8.0, off_tol=5.0):
    """a reported straight run that CONTAINS the drawn edge, or None.

    Containment, not length equality, because that is what the law is about and because the probe is honest: a
    planted 340 px line drawn on a reef row that is itself straight reads as one 451 px run, and a detector that
    reported 340.0 px there would be clipping evidence, not measuring it. So a control passes when some reported
    line runs along the same direction, lies within off_tol px of the drawn row, and spans the drawn endpoints
    (plus slack, to allow for a run that starts a few px early).
    """
    want_len = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
    want_ang = math.degrees(math.atan2(p1[1] - p0[1], p1[0] - p0[0]))
    best = None
    for e in (result["lines"] or []) + (result["other_lines"] or []):
        if angle_diff(e["angle_deg"], want_ang) > ang_tol:
            continue
        ax, ay = e["b"][0] - e["a"][0], e["b"][1] - e["a"][1]
        al = math.hypot(ax, ay) or 1.0
        ux, uy = ax / al, ay / al
        proj = [((p[0] - e["a"][0]) * ux + (p[1] - e["a"][1]) * uy) for p in (p0, p1)]
        perp = [abs((p[0] - e["a"][0]) * uy - (p[1] - e["a"][1]) * ux) for p in (p0, p1)]
        if min(proj) < -slack or max(proj) > e["len"] + slack or max(perp) > off_tol:
            continue
        if best is None or abs(e["len"] - want_len) < abs(best["len"] - want_len):
            best = e
    return best


def find_step(result, p0, p1, row_slack=2.0, cover=0.55):
    """the share of a drawn seam covered by reported row steps, or None (a seam is a STEP, not a line: its own
    two boundary rows are 1-2 px apart, which no line test can follow, but the row below jumps all at once).
    Pieces are unioned, because coral crossing a seam breaks the reported band the same way it breaks a line."""
    x_lo, x_hi = min(p0[0], p1[0]), max(p0[0], p1[0])
    row = (p0[1] + p1[1]) / 2.0
    spans, best = [], None
    for s in (result["steps"] or []):
        if abs(s["y"] - row) > row_slack:
            continue
        spans.append((max(x_lo, s["x0"]), min(x_hi, s["x1"])))
        if best is None or s["x1"] - s["x0"] > best["x1"] - best["x0"]:
            best = s
    spans.sort()
    covered, cursor = 0, None
    for lo, hi in spans:
        if hi <= lo:
            continue
        if cursor is None or lo > cursor:
            cursor = hi
            covered += hi - lo
        elif hi > cursor:
            covered += hi - cursor
            cursor = hi
    frac = covered / float(x_hi - x_lo)
    return (best, frac) if frac >= cover else None


def coverage(result, p0, p1, ang_tol=8.0, off_tol=4.0):
    """what fraction of a drawn edge is covered by reported straight runs, and how many runs it took.

    A crossing is allowed to SPLIT a line here, and that is deliberate. The law is "no decorative plane edge may
    end inside the frame", and it is satisfied whichever long piece the probe reports, so demanding that one run
    span a whole 453 px diagonal that another edge crosses was a stricter test than the law itself. Reporting the
    split instead of hiding it is the honest measurement: 1.0 means one clean run, 0.55 means the probe saw
    slightly over half of it.
    """
    want = math.hypot(p1[0] - p0[0], p1[1] - p0[1]) or 1.0
    ux, uy = (p1[0] - p0[0]) / want, (p1[1] - p0[1]) / want
    want_ang = math.degrees(math.atan2(p1[1] - p0[1], p1[0] - p0[0]))
    spans = []
    for e in (result["lines"] or []) + (result["other_lines"] or []):
        if angle_diff(e["angle_deg"], want_ang) > ang_tol:
            continue
        perp = [abs((p[0] - p0[0]) * uy - (p[1] - p0[1]) * ux) for p in (e["a"], e["b"])]
        if max(perp) > off_tol:
            continue
        proj = sorted([((p[0] - p0[0]) * ux + (p[1] - p0[1]) * uy) for p in (e["a"], e["b"])])
        spans.append(proj)
    spans.sort()
    covered, cursor = 0.0, None
    for lo, hi in spans:
        if cursor is None or lo > cursor:
            cursor = hi
            covered += hi - lo
        elif hi > cursor:
            covered += hi - cursor
            cursor = hi
    return min(1.0, covered / want), len(spans)


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--url", default="http://127.0.0.1:8091/tools/webgl/",
                    help="any page on the studio origin; used only as a decoder for the frames")
    ap.add_argument("--frames", default="WIT-B-wide,WIT-B-low-sand,WIT-B-corner-left,WIT-B-surface,"
                        "WIT-B-reef-wall,WIT-B-tv-16x9", help="comma list of shot names (or absolute paths)")
    ap.add_argument("--min-grad", type=float, default=28.0, help="Sobel magnitude to call a pixel an edge")
    ap.add_argument("--min-len", type=float, default=90.0, help="report lines at least this many px long")
    ap.add_argument("--sagitta", type=float, default=3.0,
                    help="max px a line may bow away from its own chord (measured: plane edges 1-2, "
                         "700 px arcs on the reef background 4-11)")
    ap.add_argument("--merge-gap", type=float, default=4.0,
                    help="px apart across the line for two parallel chords to be ONE edge")
    ap.add_argument("--probe", type=int, default=3, help="px each side of the ray to look for the ridge")
    ap.add_argument("--max-gap", type=int, default=30,
                    help="px of ridge a line may hide behind scenery and still be one line")
    ap.add_argument("--extend", type=int, default=240,
                    help="px to re-probe past each end of a find, so a line grows to its true length")
    ap.add_argument("--support", type=float, default=0.5, dest="support_frac",
                    help="fraction of --min-grad a ridge pixel needs to keep the ray alive")
    ap.add_argument("--min-px", type=int, default=20, dest="min_pixels")
    ap.add_argument("--max-walk", type=int, default=900)
    ap.add_argument("--row-jump", type=float, default=6.0,
                    help="mean luma of a one-row step worth reporting (the faint planted seam is 12 luma)")
    ap.add_argument("--row-coherence", type=float, default=0.75,
                    help="share of a band's columns that must jump the same way")
    ap.add_argument("--step-min-frac", type=float, default=0.12,
                    help="how much of the frame width a step must cross to be reported (0.12 = 12%%)")
    ap.add_argument("--step-sharp", type=float, default=4.0,
                    help="a reported step must be this many times sharper than its neighbouring rows "
                         "(calibrated on the controls: the reef background sits below this, a planted seam above)")
    ap.add_argument("--drift", type=float, default=12.0,
                    help="luma cost per px of leaving the previous ridge offset: 0 makes crossings jump tracks")
    ap.add_argument("--debug-band", default="", help="y0,y1: dump rays whose midpoint is in that row range")
    ap.add_argument("--selftest", action="store_true", help="check the detector against the control frames")
    ap.add_argument("--expect", default="",
                    help="FRAME:x0,y0,x1,y1[;FRAME:...] - assert a straight run covers each listed edge")
    ap.add_argument("--json", action="store_true",
                    help="print ONLY the JSON array on stdout (the human report goes to stderr); by default the "
                         "array is the printed top few lines per frame, so combine this with --full")
    ap.add_argument("--band-clear", type=int, default=None, metavar="ROWS", dest="band_clear",
                    help="count the candidate lines and row steps that lie ENTIRELY in rows 0..ROWS, per frame. "
                         "This is the only honest way to say a region of a frame is clear: it is computed from "
                         "--full's complete candidate list, not from the printed longest-first list. Needs --full "
                         "for the count to be exhaustive; without it the count is over the top few only, and the "
                         "report says so.")
    ap.add_argument("--full", action="store_true",
                    help="return EVERY candidate line and row step, not the top few. Needed for any claim about a "
                         "region of the frame: a top-N list sorted by length cannot show that a band is clear, "
                         "because the lines it leaves out are simply short. Found the hard way 2026-12-06, when a "
                         "top-10 list was read as 'no lines in the ceiling'")
    a = ap.parse_args()

    frames = [(f, "/tools/webgl/shots/%s.png" % f) if not f.startswith("/") else (f, f)
              for f in [x.strip() for x in a.frames.split(",") if x.strip()]]
    opt = {"minGrad": a.min_grad, "minLen": a.min_len, "sagitta": a.sagitta, "probe": a.probe,
           "supportFrac": a.support_frac, "minPixels": a.min_pixels, "maxWalk": a.max_walk,
           "rowJump": a.row_jump, "rowCoherence": a.row_coherence, "mergeGap": a.merge_gap,
           "maxGap": a.max_gap, "stepMinFrac": a.step_min_frac, "drift": a.drift, "extend": a.extend,
           "stepSharp": a.step_sharp}
    if a.debug_band:
        opt["debugBand"] = [int(v) for v in a.debug_band.split(",")]
    if a.band_clear is not None:
        opt["bandClear"] = a.band_clear
    if a.full:
        opt["full"] = True                          # every candidate, for region-scoped claims (see --full)
    if a.json:
        # --json promises a machine-readable stdout. The prose report used to be printed there too, which made
        # `--json > f.json` unparseable ("Extra data"), and a reader who works around it by cutting at the first
        # "[" gets the array and never notices the truncation. Human report -> stderr, array -> stdout.
        sys.stdout, _json_out = sys.stderr, sys.stdout
    else:
        _json_out = sys.stdout

    with sync_playwright() as pw:
        try:
            b = pw.chromium.launch(executable_path="/usr/bin/chromium", headless=True, args=ARGS)
        except Exception:
            b = pw.chromium.launch(headless=True, args=ARGS)
        pg = b.new_page(viewport={"width": 1280, "height": 800})
        strip_live_reload(pg, a.url)  # strip bus-reload script
        pg.goto(a.url, wait_until="load", timeout=120000)

        if a.selftest:
            # the acceptance command: measured against the geometry that was drawn into the controls, so a
            # detector that has gone blind fails HERE instead of printing CLEAR on a witness frame
            print("selftest against the control frames (build them with pilot/line_audit_controls.py)")
            opt["full"] = True                      # search every edge, not just the printed top few
            print("  (sagitta <= %.1f px, min length %.0f px, ridge >= %.0f luma)"
                  % (a.sagitta, a.min_len, a.min_grad * a.support_frac))
            cache, fails = {}, []
            for kind, frame, p0, p1, why in CONTROLS:
                if frame not in cache:
                    cache[frame] = pg.evaluate(AUDIT, ["/tools/webgl/shots/%s.png" % frame, opt])
                want = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
                if kind == "line":
                    hit = find_cover(cache[frame], p0, p1)
                    got = ("FOUND a run of %d px covering it, bows %.1f px, grad %.0f"
                           % (hit["len"], hit["sagitta"], hit["max_grad"])) if hit else "MISSED"
                elif kind == "cover":
                    frac, n = coverage(cache[frame], p0, p1)
                    hit = frac >= 0.8
                    got = "%3.0f%% of it reported, in %d run%s" % (frac * 100, n, "" if n == 1 else "s")
                    if not hit:
                        got += "  (below the 80 percent bar)"
                else:
                    got_step = find_step(cache[frame], p0, p1)
                    hit = got_step is not None
                    got = ("FOUND at y=%d x%d..%d, %+.1f luma, sharpness %.1fx, %.0f%% of the seam covered"
                           % (got_step[0]["y"], got_step[0]["x0"], got_step[0]["x1"], got_step[0]["mean_jump"],
                              got_step[0]["sharp"], got_step[1] * 100)) if hit else "MISSED"
                print("  %-5s %-18s %-42s %4.0f px -> %s" % (kind, frame, why, want, got))
                if not hit:
                    fails.append("%s: %s not detected" % (kind, why))
            print("SELFTEST %s (%d of %d control edges detected)"
                  % ("PASS" if not fails else "FAIL", len(CONTROLS) - len(fails), len(CONTROLS)))
            for f in fails:
                print("  -", f)
            b.close()
            return 1 if fails else 0

        flagged, all_rows = 0, []
        results = {}
        for name, url in frames:
            try:
                r = pg.evaluate(AUDIT, [url, opt])
            except Exception as e:
                print("%-24s CANNOT DECODE (%s)" % (name, str(e)[:120]))
                continue
            results[name] = r
            all_rows.append({"frame": name, "n_rays": r["n_rays"], "n_lines": r["n_lines"],
                             "n_in_frame": r["n_in_frame"], "n_steps": r["n_steps"],
                             # the step population has to travel with the candidates: without n_steps_raw and the
                             # frame's own sharpness percentiles, a reader of --json sees "593 steps" with no way to
                             # tell that ~12,000 rows were tested and the median candidate is 1.9x. That is the
                             # difference between a measurement and a verdict, which is the whole point of this file.
                             "n_steps_raw": r["n_steps_raw"], "sharp_p50": r["sharp_p50"],
                             "sharp_p90": r["sharp_p90"], "sharp_max": r["sharp_max"],
                             "n_edge_px": r["n_edge_px"], "size": r["size"],
                             "lines": r["lines"], "steps": (r["steps"] if opt.get("full") else r["steps"][:4]),
                              # `full` says which of the two this array is, because a top-N list is NOT a basis
                              # for a claim about a region: absent from the top 10 only means "not among the
                              # longest". Measured the hard way 2026-12-06, when a top-10 list was about to be
                              # reported as "no straight lines in the ceiling band". n_lines/n_steps are the
                              # true counts either way.
                              "full": bool(opt.get("full"))})
            bad = r["n_in_frame"] + r["n_steps"]
            flagged += 1 if bad else 0
            print("\n=== %s  (%dx%d)" % (name, r["size"][0], r["size"][1]))
            print("  funnel: %d edge px over grad %.0f -> %d rays -> %d lines >= %.0f px bowing <= %.1f px off "
                  "their chord -> %d of them ending inside the frame"
                  % (r["n_edge_px"], a.min_grad, r["n_rays"], r["n_lines"], a.min_len, a.sagitta,
                     r["n_in_frame"]))
            for e in r["lines"][:8]:
                print("    %4.0f px angle %+6.1f  (%4d,%4d) -> (%4d,%4d)   bows %.1f px, grad %.0f, %d rays merged"
                      % (e["len"], e["angle_deg"], e["a"][0], e["a"][1], e["b"][0], e["b"][1], e["sagitta"],
                         e["max_grad"], e["copies"]))
            if not r["lines"]:
                print("    none")
            for e in r["other_lines"][:3]:
                print("    (touches a border, so allowed) %4.0f px angle %+6.1f grad %.0f"
                      % (e["len"], e["angle_deg"], e["max_grad"]))
            print("  row steps: jump >= %.1f luma over a band of >= %.0f%% of the width with >= %.0f%% agreeing, "
                  "and >= %.1fx sharper than its neighbouring rows: %d  (%d rows before the sharpness test; the "
                  "frame's own sharpness runs p50 %.1fx, p90 %.1fx, max %.1fx)"
                  % (a.row_jump, a.step_min_frac * 100, a.row_coherence * 100, a.step_sharp, r["n_steps"],
                     r["n_steps_raw"], r["sharp_p50"], r["sharp_p90"], r["sharp_max"]))
            for s in r["steps"][:5]:
                print("    row y=%-4d x %4d..%-4d (%3.0f%% of width)  jump %+6.2f luma  %.0f%% agree  "
                      "sharpness %.1fx (neighbours %.1f luma)"
                      % (s["y"], s["x0"], s["x1"], (s["x1"] - s["x0"]) / r["size"][0] * 100, s["mean_jump"],
                         s["share"] * 100, s["sharp"], s["neigh"]))
            if r.get("band"):
                print("  every ray with its midpoint at rows %s:" % a.debug_band)
                for e in r["band"]:
                    print("    %-6s %4.0f px  bows %.1f  support %.2f  grad %.0f  (%4d,%4d) -> (%4d,%4d)"
                          % ("KEPT" if e["kept"] else "no", e["len"], e["sagitta"], e["support"], e["mean_grad"],
                             e["a"][0], e["a"][1], e["b"][0], e["b"][1]))
            if a.band_clear is not None:
                inb = [e for e in r["lines"] if max(e["a"][1], e["b"][1]) <= a.band_clear]
                inb_s = [s for s in r["steps"] if s["y"] <= a.band_clear]
                scope = ("every candidate (--full)" if opt.get("full")
                         else "ONLY the printed top few - pass --full before quoting this")
                r["band_clear"] = {"rows": [0, a.band_clear], "lines": len(inb), "steps": len(inb_s),
                                    "candidates_scanned": len(r["lines"]), "exhaustive": bool(opt.get("full"))}
                # The report entry was appended to all_rows before this was computed, so copy it across: otherwise
                # the human report carries the band count and the machine record does not, and the two disagree.
                all_rows[-1]["band_clear"] = r["band_clear"]
                print("  rows 0..%d: %d candidate line(s) and %d row step(s) lie entirely inside the band, "
                      "out of %d lines and %d steps in scope (%s)"
                      % (a.band_clear, len(inb), len(inb_s), len(r["lines"]), len(r["steps"]), scope))
                tx = r.get("texture")
                if tx:
                    r["band_clear"]["texture"] = tx
                    all_rows[-1]["band_clear"]["texture"] = tx
                    print("  rows 0..%d texture: %s adjacent-pixel steps, both axes: p50 %s, p99.9 %s, max %s luma; "
                          "%s of them over 4 luma (%.4f%% of the band)"
                          % (a.band_clear, format(tx["samples"], ","), tx["p50"], tx["p99_9"], tx["max"],
                             format(tx["over4"], ","), tx["over4"] / tx["samples"] * 100))
                for e in sorted(inb, key=lambda e: -e["len"])[:3]:
                    print("      %4.0f px  (%4.0f,%4.0f) -> (%4.0f,%4.0f)  grad %.0f"
                          % (e["len"], e["a"][0], e["a"][1], e["b"][0], e["b"][1], e["max_grad"]))
            print("  LINE-AUDIT %s" % ("FLAGGED" if bad else "CLEAR"))
        b.close()
    if a.expect:
        # expectations for real witness frames: an accepted law written as numbers, so a regression in the art
        # reddens this command instead of relying on a human's memory of a still. Each item is
        # FRAME:x0,y0,x1,y1 - a straight edge the frame is SUPPOSED to contain, matched the same way --selftest
        # matches its controls: some reported run must cover it.
        want = []
        # items are separated by ";" because each item's own geometry already uses commas - splitting on commas
        # first turned "FRAME:1226,616,1228,351" into a one-number spec and raised ValueError out of the middle of
        # a run, which is the worst place for an acceptance list to fail (loud, but after the frames were audited).
        for spec in [s.strip() for s in a.expect.split(";") if s.strip()]:
            frame, geom = spec.split(":", 1)
            nums = [float(v) for v in geom.split(",")]
            if len(nums) != 4:
                print("bad --expect item %r: want FRAME:x0,y0,x1,y1 (items separated by ';')" % spec, file=sys.stderr)
                return 2
            x0, y0, x1, y1 = nums
            want.append((frame, (x0, y0), (x1, y1)))
        miss = []
        print("\nexpected edges (the acceptance list):")
        for frame, p0, p1 in want:
            r = results.get(frame)
            hit = find_cover(r, p0, p1) if r else None
            print("  %-22s (%4.0f,%4.0f)-(%4.0f,%4.0f) %5.0f px -> %s" % (frame, p0[0], p0[1], p1[0], p1[1],
                  math.hypot(p1[0] - p0[0], p1[1] - p0[1]),
                  "FOUND a run of %.0f px covering it, bows %.1f px, grad %.0f"
                  % (hit["len"], hit["sagitta"], hit["max_grad"]) if hit else "MISSED"))
            if not hit:
                miss.append("%s (%4.0f,%4.0f)-(%4.0f,%4.0f)" % (frame, p0[0], p0[1], p1[0], p1[1]))
        print("EXPECT %s (%d of %d present)" % ("PASS" if not miss else "FAIL", len(want) - len(miss), len(want)))
        if miss:
            return 1
    if a.json:
        json.dump(all_rows, _json_out, indent=1)
        _json_out.write("\n")
    print("\nLINE-AUDIT ROLL-UP: %d of %d frames flagged (report only, nothing failed)"
          % (flagged, len(frames)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
