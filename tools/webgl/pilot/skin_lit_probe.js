// Is a species' contrast fault in the SKIN or in the FILMING? Run on a ?bake=<id> page.
//
// Two passes over the SAME fish, same framing, same alpha>=250 body mask:
//   albedo - a MeshBasicMaterial carrying the fish's own texture. Basic materials ignore lights, so whatever
//            deviation shows up here was authored into the skin by tools/fish-3d/prep_fish_skin.py.
//   lit    - the real film rig v2 (key 0xffede0/2.6, cool fill 0xbfe4ff/1.0, hemi 0x9fd8ff->0x5a6a50/1.9),
//            exactly as pilot/swim_film_driver.js installs it after removing every scene light.
// Both render into an unsigned-byte RT with no tone mapping (three skips tone mapping for targets), which is
// what the shipped film path does; pilot_bake.py then grades. So the LIT pass is graded here per pixel with the
// baker's own ACES@1.05+sRGB, and the ALBEDO pass is NOT - its bytes are already sRGB texture values, and
// grading them again would invent a second tone chain the pipeline never applies. Each variant therefore
// carries `graded`, and pilot/skin_vs_lit_probe.py applies the photo's correction only where it belongs.
//
// LIMITATION, stated rather than hidden: a skin's pixel distribution is weighted by UV AREA, not by how much
// of the fish the camera sees, and it contains overlapped/repeated islands. So albedo-vs-photo is weaker
// evidence than lit-vs-photo. It is used only for the question "is the deviation already present before any
// light is applied", which the asymmetry does not affect.
window.__skinLitProbe = async function (stem, phases, ladder) {
  const S = window.__scene, R = window.__renderer, CAM = window.__camera;
  const T = await import('three');
  const fish = window.__fleet[0];
  if (!fish) return { err: 'no bake fish (load the page with ?bake=<id>)' };
  phases = phases || 3;
  window.pauseAll(true);
  const oldBg = S.background, oldFog = S.fog; S.background = null; S.fog = null;
  const savedLights = S.children.filter(o => o.isLight); savedLights.forEach(l => S.remove(l));
  const key = new T.DirectionalLight(0xffede0, 2.6); key.position.set(-4, 6, 5); S.add(key);
  const fill = new T.DirectionalLight(0xbfe4ff, 1.0); fill.position.set(2, -1, 6); S.add(fill);
  const hemi = new T.HemisphereLight(0x9fd8ff, 0x5a6a50, 1.9); S.add(hemi);
  const rig = new Set([key, fill, hemi]);
  fish.mesh.position.set(0, 0.3, -5);
  fish.mesh.rotation.set(0, Math.PI / 2 - 24 * Math.PI / 180, 0);
  if (fish.uniforms.uPivot) fish.uniforms.uPivot.value.set(0, 0, 0);
  if (fish.uniforms.uAmp) fish.uniforms.uAmp.value = 0.615;
  if (fish.uniforms.uBob) fish.uniforms.uBob.value = 0.012;
  const orig = fish.mesh.material;
  orig.metalness = 0;
  const albedo = new T.MeshBasicMaterial({ map: orig.map, side: orig.side, transparent: false });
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
  const QS = [8, 15, 22, 78, 85, 92], NB = 1024;
  // The gamma fit needs the DENSE quantile ladder, and the ladder is PASSED IN rather than hard-coded: it
  // must be the gate's own GQS (np.arange(8,93,1), 85 points), because a g fitted on different percentiles
  // than the fleet gate's is not comparable with the fleet gate's number. The previous version fit on the 6
  // end quantiles and returned g 1.21 for yellow_tang, whose shipped sheet the same gate measures at 0.93 -
  // an instrument that cannot reproduce a known number must not be quoted.
  const GQ = (ladder && ladder.length) ? ladder : (function () {
    const a = []; for (let x = 8; x <= 92; x++) a.push(x); return a;
  })();
  const buf = new Uint8Array(3200 * 1800 * 4);
  const run = (mat, doGrade) => {
    fish.mesh.material = mat;
    const hist = new Float64Array(NB); let n = 0, sum = 0;
    // THE BYTE CENSUS, and why a graded percentile is not enough here. ACES's black point (input ~0.00186
    // linear, the root of its numerator) sits almost exactly one 8-bit LINEAR step (1/255 = 0.0039) above the
    // buffer floor, so a stored black pixel cannot say whether the skin was black, the lighting was black, or
    // the negative simply had no room left to be anything else. The raw bytes can. Counting body pixels by RT
    // byte value PER PASS separates them: zeros in both passes = authored black skin; zeros only when lit =
    // the capture's bottom range. Counted on channel MAX, so "0" means genuinely black in all three channels.
    // It accumulates inside the pose loop: read after it, the buffer holds only the LAST pose while n has
    // pooled every pose, and the two numbers could not be divided by each other.
    const bytes = [0, 1, 2, 4, 8];
    const census = {};
    bytes.forEach(t => { census['le' + t] = 0; });
    for (let k = 0; k < phases; k++) {
      fish.uniforms.uPhase.value = k / phases; fish.mesh.updateMatrixWorld(true);
      for (const ch of S.children) { if (ch === fish.mesh || rig.has(ch)) continue; ch.visible = false; }
      R.setRenderTarget(RT); R.clear(0, 0, 0, 0); R.render(S, CAM);
      R.readRenderTargetPixels(RT, 0, 0, 3200, 1800, buf); R.setRenderTarget(null);
      for (let i = 0; i < buf.length; i += 4) {
        if (buf[i + 3] < 250) continue;
        const r = buf[i] / 255, g = buf[i + 1] / 255, b = buf[i + 2] / 255;
        const L = (doGrade ? gradeLum(r, g, b) * 255 : 0.2126 * buf[i] + 0.7152 * buf[i + 1] + 0.0722 * buf[i + 2]);
        let bi = (L * (NB / 256)) | 0; if (bi > NB - 1) bi = NB - 1; else if (bi < 0) bi = 0;
        hist[bi]++; n++; sum += L;
        const mx = Math.max(buf[i], buf[i + 1], buf[i + 2]);
        for (const t of bytes) if (mx <= t) census['le' + t]++;
      }
    }
    const cum = new Float64Array(NB); let c = 0;
    for (let i = 0; i < NB; i++) { c += hist[i]; cum[i] = c; }
    const at = qq => { let k = 0; while (k < NB - 1 && cum[k] < qq / 100 * n) k++; return +((k + 0.5) * (256 / NB)).toFixed(3); };
    const q = {};
    QS.forEach(qq => { q[qq] = at(qq); });
    // dense ladder travels as an ORDERED ARRAY, not an object: JSON object key order is a convention,
    // and a 85-point fit silently mis-paired with the photo's percentiles would be a quiet disaster.
    return { n, mean: n ? +(sum / n).toFixed(2) : 0, q: q, gq: GQ.map(at), ladder: GQ,
      census: census };
  };
  // BOTH passes are graded. The RT has no sRGB encoding and three decodes an sRGB texture to linear before
  // shading, so the albedo bytes are LINEAR light too - not the texture's own encoded values. Leaving that pass
  // ungraded made it a comparison of photo^2.2 against photo, which reported a faithful skin as CRUSHED. The
  // lit pass was validated against the shipped sheet exactly because it applies this same chain.
  const a = run(albedo, true);       // no lights can touch a basic material: this is the authored skin
  const l = run(orig, true);         // the shipped rig, at the shipped intensities
  fish.mesh.material = orig;
  for (const ch of S.children) if (ch.__wv !== undefined) { ch.visible = ch.__wv; delete ch.__wv; }
  rig.forEach(x => S.remove(x)); savedLights.forEach(x => S.add(x));
  S.background = oldBg; S.fog = oldFog; RT.dispose(); albedo.dispose();
  window.pauseAll(false);
  return {
    stem: stem, frames: phases, hasMap: !!(orig && orig.map),
    mapSize: orig.map && orig.map.image ? [orig.map.image.width, orig.map.image.height] : null,
    variants: [
      { mode: 'albedo', graded: true, frames: phases, nPix: a.n, mean: a.mean, q: a.q,
        gq: a.gq, ladder: a.ladder },
      { mode: 'lit', graded: true, frames: phases, nPix: l.n, mean: l.mean, q: l.q,
        gq: l.gq, ladder: l.ladder }
    ]
  };
};
// installed by (0,eval) on a ?bake=<id> page; call window.__skinLitProbe('<art stem>', <phases>)
