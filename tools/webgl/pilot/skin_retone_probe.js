// Per-species SKIN RETONE sweep - the clause-1 lever the rig sweep left standing.
//
// WHY THIS EXISTS. pilot/rig_tone_sweep.js measured the BALANCE axis on the fleet's tone outliers and
// found raccoon_butterfly FLAT (g spans 0.022 across 2.4x) and humuhumu FLAT (0.036): their shipped
// contrast against their own photographs is not created by the light rig - it is authored into the skin
// (skin_tone_probe.py: the skin column explains the residual, r +0.506). Puffer and saddle WERE rig
// levers and are measured/shipped; these two need the art touched. The lever is a contrast-only power
// curve on the stored skin bytes, PIVOTED at each channel's own median:
//
//     s' = p * (s / p) ** gamma,  p = per-channel median of the stored texture
//
// Pivot-at-median is the whole design: a plain power curve changes level AND slope, and the fidelity
// gate reads both (robust = level, g = slope) - an unlevelled retone is an exposure edit wearing a
// contrast costume, the identical confound rig_tone_sweep.js caught on its first raccoon run. With the
// median pinned, gamma moves only the distribution's spread: gamma < 1 compresses toward the median
// (raccoon's CRUSH: sheet g/rig 1.493), gamma > 1 stretches away from it (humuhumu's WASH: 0.865).
//
// HONESTY LAWS, inherited from rig_tone_sweep.js because they are what made that tool trustworthy:
//   - the gamma = 1.0 row IS the shipped skin, rendered through the shipped rig at capture resolution;
//     pilot/rig_tone_sweep.py --axis gamma refuses to name a gamma unless that control reproduces the
//     species' own film negatives (tol 0.08) - i.e. unless the page really is in the baked state;
//   - the measured mean of every row is reported; the analyser voids sweeps whose mean drifts > 8%
//     (here that means the pivot did not hold, and the table is a level sweep, not a contrast one);
//   - the texture swap restores the ORIGINAL map object afterwards (identity, not a reconstruction),
//     and scene children's visibility is saved before being hidden, so the page survives the probe.
//
// What it does NOT do: it does not touch the skin file. It measures the LIT result of a retone so the
// re-export decision (tools/fish-3d/skin_retone.py + GLB re-export + re-film) is made at a number that
// has already reproduced the film negatives. Sampling law: the retone here is applied to the GPU-side
// texture with the same sRGB decode the shipped loader does (colorSpace SRGB, L307 of main.js), and the
// offline retone applies the identical power to the PNG bytes - same curve, same space, one in canvas,
// one in numpy. The shipped sheet is graded by ACES AFTER this, exactly as pilot_bake.py grades it.
//
// Run on a ?bake=<id> page: window.__skinRetoneSweep('<art stem>', 2, [1.0, 0.8, 0.7, 0.6, 1.25])
// A row may also be a PAIR, [gamma, toe]: gamma is the median-pivoted contrast curve, toe is the shadow gain below
// the pivot (see buildLut). Use the pair form when the single knob cannot satisfy both gates - pilot/
// retone_floor_tradeoff.py decides that from sweep bytes before any GPU time is spent.
window.__skinRetoneSweep = async function (stem, phases, gammas) {
  const S = window.__scene, R = window.__renderer, CAM = window.__camera;
  const T = await import('three');
  const fish = window.__fleet[0];
  if (!fish) return { err: 'no bake fish (load the page with ?bake=<id>)' };
  const mat = fish.mesh.material;
  const origMap = mat && mat.map;
  if (!origMap || !origMap.image) return { err: 'fish material carries no skin texture - nothing to retone' };
  phases = phases || 2;
  gammas = gammas || [1.0, 0.85, 0.75, 0.65];
  window.pauseAll(true);
  const oldBg = S.background, oldFog = S.fog; S.background = null; S.fog = null;
  const savedLights = S.children.filter(o => o.isLight); savedLights.forEach(l => S.remove(l));
  const KEY = 2.6, FILL = 1.0, HEMI = 1.9;          // the shipped rig v2 (pilot/swim_film_driver.js L19-21)
  const key = new T.DirectionalLight(0xffede0, KEY); key.position.set(-4, 6, 5); S.add(key);
  const fill = new T.DirectionalLight(0xbfe4ff, FILL); fill.position.set(2, -1, 6); S.add(fill);
  const hemi = new T.HemisphereLight(0x9fd8ff, 0x5a6a50, HEMI); S.add(hemi);
  const rig = new Set([key, fill, hemi]);
  fish.mesh.position.set(0, 0.3, -5);
  fish.mesh.rotation.set(0, Math.PI / 2 - 24 * Math.PI / 180, 0);
  if (fish.uniforms.uPivot) fish.uniforms.uPivot.value.set(0, 0, 0);
  if (fish.uniforms.uAmp) fish.uniforms.uAmp.value = 0.615;
  if (fish.uniforms.uBob) fish.uniforms.uBob.value = 0.012;
  R.setPixelRatio(1);
  const RT = new T.WebGLRenderTarget(3200, 1800, { samples: 0 });
  RT.texture.format = T.RGBAFormat; RT.texture.type = T.UnsignedByteType;
  CAM.fov = 32; CAM.aspect = 3200 / 1800; CAM.position.set(0, 0.3, 5); CAM.up.set(0, 1, 0);
  CAM.lookAt(0, 0.3, -5); CAM.updateProjectionMatrix();
  const ACES_IN = [[0.59719, 0.35458, 0.04823], [0.07600, 0.90834, 0.01566], [0.02840, 0.13383, 0.83777]];
  const ACES_OUT = [[1.60475, -0.53108, -0.07367], [-0.10208, 1.10813, -0.00605], [-0.00327, -0.07276, 1.07602]];
  const mul3 = (m, v) => [0, 1, 2].map(r => m[r][0] * v[0] + m[r][1] * v[1] + m[r][2] * v[2]);
  const gradeLum = (r, g, b) => {
    const c = mul3(ACES_IN, [r * (1.05 / 0.6), g * (1.05 / 0.6), b * (1.05 / 0.6)]);
    const num = c.map(v => v * (v + 0.0245786) - 0.000090537);
    const o = c.map((v, i) => Math.max(num[i] / ((0.983729 * v + 0.4329510) * v + 0.238081), 0));
    const out = mul3(ACES_OUT, o).map(v => Math.min(Math.max(v, 0), 1));
    const e = out.map(v => v <= 0.0031308 ? v * 12.92 : 1.055 * Math.pow(v, 1 / 2.4) - 0.055);
    return 0.2126 * e[0] + 0.7152 * e[1] + 0.0722 * e[2];
  };
  const GQ = []; for (let x = 8; x <= 92; x++) GQ.push(x);      // the fleet gate's own ladder (GQS)
  const NB = 1024, buf = new Uint8Array(3200 * 1800 * 4);
  const measure = () => {
    const hist = new Float64Array(NB); let n = 0, sum = 0;
    for (let k = 0; k < phases; k++) {
      fish.uniforms.uPhase.value = k / phases; fish.mesh.updateMatrixWorld(true);
      for (const ch of S.children) {
        if (ch === fish.mesh || rig.has(ch)) continue;
        if (ch.__wv === undefined) ch.__wv = ch.visible;        // save ONCE so the cleanup restores
        ch.visible = false;
      }
      R.setRenderTarget(RT); R.clear(0, 0, 0, 0); R.render(S, CAM);
      R.readRenderTargetPixels(RT, 0, 0, 3200, 1800, buf); R.setRenderTarget(null);
      for (let i = 0; i < buf.length; i += 4) {
        if (buf[i + 3] < 250) continue;
        const L = gradeLum(buf[i] / 255, buf[i + 1] / 255, buf[i + 2] / 255) * 255;  // stored units - see rig_tone_sweep.js
        let bi = (L * (NB / 256)) | 0; if (bi > NB - 1) bi = NB - 1; else if (bi < 0) bi = 0;
        hist[bi]++; n++; sum += L;
      }
    }
    const cum = new Float64Array(NB); let c = 0;
    for (let i = 0; i < NB; i++) { c += hist[i]; cum[i] = c; }
    const at = qq => { let k = 0; while (k < NB - 1 && cum[k] < qq / 100 * n) k++; return +((k + 0.5) * (256 / NB)).toFixed(3); };
    return { n, mean: n ? sum / n : 0, gq: GQ.map(at) };
  };

  // ---- the retone itself: one canvas of the STORED texture bytes, one LUT pass per gamma.
  const img = origMap.image;
  const W = img.width, H = img.height;
  const oc = document.createElement('canvas'); oc.width = W; oc.height = H;
  const ox = oc.getContext('2d', { willReadFrequently: true });
  ox.drawImage(img, 0, 0);
  const base = ox.getImageData(0, 0, W, H);              // the shipped skin, sRGB-stored bytes
  // per-channel median pivot (stride sample: a median over 2M px adds milliseconds, not truth)
  const piv = [0, 1, 2].map(() => []);
  for (let i = 0; i < base.data.length; i += 4 * 7) { piv[0].push(base.data[i]); piv[1].push(base.data[i + 1]); piv[2].push(base.data[i + 2]); }
  piv.forEach(a => a.sort((x, y) => x - y));
  const P = piv.map(a => a[Math.floor(a.length / 2)] || 1);   // a zero pivot would divide by zero
  const lut = new Uint8Array(256 * 3);
  // THE SECOND KNOB, and why one was not enough. retone_floor_tradeoff.py proved on saddle's own sweep bytes that
  // NO gamma satisfies both gates: every gamma inside the g band (0.90..1.10) leaves the black floor above the gate's
  // 25-unit detection floor, because a median-pivoted power curve moves BOTH ends at once - compress to fix a crush
  // and the shadows rise with the highlights' fall. That is a property of one knob serving two axes, not of the fish,
  // so this family gains a control that is EXACTLY ZERO at and above the pivot:
  //
  //     toe(s) = 1 - t + t*(s/p)   for s < p,   = 1   for s >= p
  //     s'     = p*(s/p)^gamma * toe(s)
  //
  // A shadow GAIN, not a subtractive lift: it goes to (1-t) at black and to 1 at the median, so it cannot touch the
  // top end it would re-crush, it stays strictly monotone (both terms of the derivative are positive), and it never
  // clamps a shadow to flat black the way subtracting units would. Multiplicative is also the same currency as the
  // fault: under a lit rig the dark end is locally linear in albedo, so a gain here reads as the proportional
  // bottom-end move the gate measures in stored units.
  // THE THIRD KNOB: level. retone_floor_tradeoff.py proved gamma+toe cannot move slope and floor, and the cleaner
  // round proved neither is the fault there at all: g/rig 0.939 (in band) with robust 0.63 vs fleet median 1.08 is a
  // pure LEVEL slip, authored in the skin (its unlit midtones sit at x0.71 of the photo's, endpoints matched). A
  // median-pivoted power curve pins its own median by construction, so NO row of that family can fix it. The law:
  //
  //     gain_k(v) = v * k / (1 + v * (k - 1) / 255)
  //
  // A white-pinned gain: 0 stays 0 (cannot make ink), 255 stays exactly 255 (cannot clip a highlight), strictly
  // monotone for k > 0 (derivative 255k / (255 + v(k-1))^2 > 0), and strongest in the midtones it was aimed at.
  // It is applied BEFORE the median-pivoted gamma, so at k = 1 every previously shipped (gamma, toe) row is
  // byte-identical to the committed curve, and the toe keeps its exact shipped form (v/p factors, condition on v).
  // gain and bump are the LEVEL family: gain multiplies (white-pinned), bump ADDS inside a window - and the cleaner's
  // own measurements chose the bump. Its unlit skin matches its photo at BOTH ends (p8 11.7 vs 12.6; p92 185.9 vs
  // 183.9) and sits at x0.71 of it only in the MIDTONES (p50 83.5 vs 117.9); a gain fixes black and white and must
  // therefore route the whole lift through the very midtones it then compresses - k=1.6 bought only +27% of robust,
  // and reaching the fleet's level would need k~3, a blown skin. The law that fits the measured shape exactly:
  //
  //     t = (s - p) / (0.9 * p);   s' = s + A * (1 - t*t)^2   for |t| < 1,   else s' = s
  //
  // A QUARTIC BUMP at the median: +A exactly at the median (the gate's robust is a midtone ratio in absolute stored
  // units, which is why additive is the honest currency), 0 at black (no ink, and the floor - already matched - is not
  // lifted), 0 at and above p + 0.9*p = ~1.9x the median, which covers every texel the photo says is bright. Monotone
  // only while A <= 0.585*p PER CHANNEL - the bump's steepest downslope is 1.711*A/p (max of t(1-t^2) is 2/(3*sqrt3)),
  // so the ceiling follows the SMALLEST channel median: at p=104 it is ~60, at the cleaner's green p=55 it is 32, and
  // bump 35/45 measured against that skin were silently FOLDED LUTs until skin_retone.py's guard aborted the row
  // (2026-11-10). A gain k != 1 shifts where the fold lands, which is why the guard checks the built curve rather
  // than the formula. A non-monotone row is illegal, not just ugly: two inputs, one ink.
  const buildLut = (gamma, toe, gain, bump) => {
    toe = toe || 0;
    gain = gain || 1;
    bump = bump || 0;
    for (let c = 0; c < 3; c++) {
      const p = P[c], hw = 0.9 * p;
      for (let v = 0; v < 256; v++) {
        let s = gain === 1 ? v : (v * gain) / (1 + v * (gain - 1) / 255);
        if (bump) {
          const t = (s - p) / hw;
          if (t > -1 && t < 1) s += bump * (1 - t * t) * (1 - t * t);
        }
        s = p * Math.pow(s / p, gamma);
        if (toe && v < p) s *= (1 - toe + toe * (v / p));
        lut[c * 256 + v] = s < 0 ? 0 : s > 255 ? 255 : s | 0;
      }
    }
    // THE GUARD (skin_retone round, 2026-11-10): skin_retone.py refuses a non-monotone curve, and it
    // was right - the cleaner sweep's bump>=35 rows were measured HERE as silently FOLDED green LUTs
    // (pivot G=55, so an absolute +A lift has slope 1 - 1.711*A/p and crosses zero at A = 0.585*p;
    // a gain > 1 shifts where the fold lands, which is why the ceiling is checked, not computed).
    // Two inputs, one ink: a folded row is illegal, not just ugly, and measuring one is a false number.
    for (let c = 0; c < 3; c++) {
      for (let v = 1; v < 256; v++) {
        if (lut[c * 256 + v] < lut[c * 256 + v - 1])
          throw new Error('channel ' + c + ' LUT is not monotone at [' + v + '] - row is illegal');
      }
    }
  };
  const made = [];
  const retoneTex = (gamma, toe, gain, bump) => {
    buildLut(gamma, toe, gain, bump);
    const d = ox.createImageData(W, H);
    for (let i = 0; i < base.data.length; i += 4) {
      d.data[i] = lut[base.data[i]];
      d.data[i + 1] = lut[256 + base.data[i + 1]];
      d.data[i + 2] = lut[512 + base.data[i + 2]];
      d.data[i + 3] = base.data[i + 3];
    }
    ox.putImageData(d, 0, 0);
    // Every gamma row must be MEASURED before the next overwrite, so each texture needs its own upload
    // snapshot: one CanvasTexture shared over the live canvas would read whatever was drawn LAST, and
    // every row of the table would describe the final gamma.
    const snap = document.createElement('canvas'); snap.width = W; snap.height = H;
    snap.getContext('2d').drawImage(oc, 0, 0);
    const tex = new T.CanvasTexture(snap);
    tex.colorSpace = origMap.colorSpace;                 // same sRGB decode as the shipped loader
    tex.flipY = origMap.flipY;                           // GLTF textures load flipped; a mismatch mirrors the skin
    tex.minFilter = origMap.minFilter; tex.magFilter = origMap.magFilter;
    tex.needsUpdate = true;
    made.push(tex);                                      // disposed at cleanup, AFTER they have been rendered
    return tex;
  };

  const out = [];
  for (const spec of gammas) {
    // A row is a gamma, or [gamma, toe], or [gamma, toe, gain], or [gamma, toe, gain, bump]. The identity shortcut
    // may ONLY fire on the true shipped state: any other row measured against origMap would label a retone as the control.
    const gamma = Array.isArray(spec) ? spec[0] : spec;
    const toe = Array.isArray(spec) ? (spec[1] || 0) : 0;
    const gain = Array.isArray(spec) ? (spec[2] || 1) : 1;
    const bump = Array.isArray(spec) ? (spec[3] || 0) : 0;
    const ident = gamma === 1.0 && !toe && gain === 1 && !bump;
    // A refused row is recorded, not fatal: one illegal row must not delete the measurements of
    // the six legal ones (buildLut's guard throws; the Python twin ABORTs - it owns a write).
    let tex;
    try {
      tex = ident ? origMap : retoneTex(gamma, toe, gain, bump);
    } catch (e) {
      out.push({ mix: +gamma.toFixed(3), gamma: +gamma.toFixed(3), toe: +toe.toFixed(3),
                 gain: +gain.toFixed(3), bump: +bump.toFixed(2),
                 illegal: String(e && e.message || e).slice(0, 140) });
      continue;
    }
    mat.map = tex;
    mat.needsUpdate = true;                              // texture identity changed (no define change, but be explicit)
    const m = measure();
    out.push({ mix: +gamma.toFixed(3), gamma: +gamma.toFixed(3), toe: +toe.toFixed(3), gain: +gain.toFixed(3),
               bump: +bump.toFixed(2), scale: 1.0, nPix: m.n, mean: +m.mean.toFixed(2), gq: m.gq, ladder: GQ });
  }
  mat.map = origMap; mat.needsUpdate = true;
  made.forEach(t => t.dispose());
  for (const ch of S.children) if (ch.__wv !== undefined) { ch.visible = ch.__wv; delete ch.__wv; }
  rig.forEach(x => S.remove(x)); savedLights.forEach(x => S.add(x));
  S.background = oldBg; S.fog = oldFog; RT.dispose();
  window.pauseAll(false);
  return { stem: stem, frames: phases, key: KEY, fill: FILL, hemi: HEMI, pivot: P, mapSize: [W, H], variants: out };
};
