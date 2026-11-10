// Reef fidelity probe - measures what a decimation budget costs, in shading.
//
// "Incredibly low poly" is a taste claim until it is measured, and the census only
// counts triangles, which says nothing about how a surface SHADES. This renders the
// full-res scan (ground truth), the shipped decimation and any candidate with the
// SAME camera rig and their own scanned materials, then scores each decimation
// against the reference as per-pixel luminance RMSE over every pixel either covers.
// Faceting shows up where it belongs: on the shaded silhouette, worst at grazing
// angles, which is why 'graze' is in the view set.
//
// Usage (studio page; fetch + eval, it is not auto-loaded like the film drivers):
//   const src = await (await fetch('/tools/webgl/pilot/reef_fidelity_probe.js')).text();
//   (0, eval)(src);
//   await window.__reefFidelity({ dir: 'brain/brain_coral', tags: { ref: '', small: '_small', refined: '_refined' } });
// Suffixes are file suffixes, so a species with no candidate just omits that tag.
window.__reefFidelity = async function (opts) {
  const T = await import('three');
  const { GLTFLoader } = await import('/tools/webgl/vendor/GLTFLoader.js');
  const dir = opts.dir;
  const tags = opts.tags;
  const W = opts.size || 760;
  const H = W;
  const R = new T.WebGLRenderer({ antialias: true, alpha: true });
  R.setSize(W, H);
  const RT = new T.WebGLRenderTarget(W, H, { samples: 4 });
  const buf = new Uint8Array(W * H * 4);
  const load = f => new Promise((res, rej) => new GLTFLoader().load(
    '/tools/webgl/assets/reef/coral/' + f, res, undefined, rej));

  // front / three-quarter / grazing - the last is where flat facets betray a mesh
  const VIEWS = { front: [0, 0.12, 1], threeq: [0.7, 0.3, 0.7], graze: [0.97, 0.1, 0.22] };
  const lum = {}, cov = {}, tris = {};
  let span = null;

  for (const [tag, suf] of Object.entries(tags)) {
    let g;
    try { g = await load(dir + suf + '.glb'); }
    catch (e) { tris[tag] = 'MISSING'; continue; }
    const sc = g.scene;
    let nTri = 0;
    sc.traverse(o => {
      if (!o.isMesh) return;
      nTri += (o.geometry.index ? o.geometry.index.count : o.geometry.attributes.position.count) / 3;
      // scans ship single-sided with interior faces; DoubleSide keeps the reference
      // and its decimations comparing the same pixels instead of the same holes
      if (o.material) (Array.isArray(o.material) ? o.material : [o.material]).forEach(m => { m.side = T.DoubleSide; });
    });
    const box = new T.Box3().setFromObject(sc);
    const ctr = new T.Vector3(); box.getCenter(ctr);
    const size = new T.Vector3(); box.getSize(size);
    sc.position.sub(ctr);
    if (span === null) span = Math.max(size.x, size.y, size.z) * 0.62;
    const scene = new T.Scene();
    const k1 = new T.DirectionalLight(0xffede0, 2.6); k1.position.set(-4, 6, 5);
    const k2 = new T.DirectionalLight(0x6fa8d8, 1.0); k2.position.set(5, 2, -3);
    scene.add(sc, k1, k2, new T.AmbientLight(0x244a6e, 0.55));
    const cam = new T.OrthographicCamera(-span, span, span, -span, 0.01, span * 12);
    lum[tag] = {}; cov[tag] = {}; tris[tag] = Math.round(nTri);
    for (const [v, off] of Object.entries(VIEWS)) {
      const d = new T.Vector3(off[0], off[1], off[2]).normalize().multiplyScalar(span * 6);
      cam.position.copy(d); cam.up.set(0, 1, 0); cam.lookAt(0, 0, 0); cam.updateProjectionMatrix();
      R.setRenderTarget(RT); R.setClearColor(0x000000, 0); R.clear();
      R.render(scene, cam);
      R.readRenderTargetPixels(RT, 0, 0, W, H, buf);
      const L = new Float32Array(W * H), A = new Uint8Array(W * H);
      for (let i = 0; i < W * H; i++) {
        L[i] = 0.2126 * buf[i * 4] + 0.7152 * buf[i * 4 + 1] + 0.0722 * buf[i * 4 + 2];
        A[i] = buf[i * 4 + 3] > 128 ? 1 : 0;
      }
      lum[tag][v] = L; cov[tag][v] = A;
    }
    R.setRenderTarget(null);
  }

  const out = { tris: tris, vs_reference: {} };
  const ref = tags.ref === undefined ? null : 'ref';
  const refKey = Object.keys(tags)[0];
  for (const tag of Object.keys(tags)) {
    if (tag === refKey || !lum[tag]) continue;
    if (!lum[refKey]) { out.error = 'no reference loaded'; return out; }
    out.vs_reference[tag] = {};
    for (const v of Object.keys(VIEWS)) {
      const a = lum[refKey][v], b = lum[tag][v];
      const ca = cov[refKey][v], cb = cov[tag][v];
      let se = 0, n = 0, mx = 0, disagree = 0, refPx = 0, tagPx = 0;
      for (let i = 0; i < W * H; i++) {
        if (!ca[i] && !cb[i]) continue;
        if (ca[i]) refPx++;
        if (cb[i]) tagPx++;
        if (ca[i] !== cb[i]) disagree++;
        const d = Math.abs(a[i] - b[i]);
        se += d * d; n++; if (d > mx) mx = d;
      }
      out.vs_reference[tag][v] = {
        rmse: +(Math.sqrt(se / Math.max(n, 1))).toFixed(2),
        maxPixel: +mx.toFixed(0),
        silhouettePxDiff: disagree,
        coverageRatio: +(tagPx / Math.max(refPx, 1)).toFixed(3),
      };
    }
  }
  RT.dispose(); R.dispose();
  return out;
};
