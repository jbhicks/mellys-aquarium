// REEF-06 composed-reef baker — candidate C: one continuous reef form.
// Renders a single shared 3D reef set to color, linear-depth and object-ID
// passes, then POSTs PNG data URLs to a shot server for Python to split.
import * as THREE from 'three';
import { GLTFLoader } from './vendor/GLTFLoader.js';
import { tuneScanMaterial } from './coral.js';
import { createWater } from './water.js';

const W = 1280, H = 720;
const DEPTH_FAR = 120.0;

const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
renderer.setPixelRatio(1);
renderer.setSize(W, H);
renderer.setClearColor(0x000000, 0);
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.4;
renderer.outputColorSpace = THREE.SRGBColorSpace;
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.VSMShadowMap;

const scene = new THREE.Scene();
scene.background = null;
scene.fog = new THREE.FogExp2(0x0a4a6e, 0.010);

const camera = new THREE.PerspectiveCamera(32, W / H, 0.1, 400);
camera.position.set(0, 2.6, 48);
camera.lookAt(0, -1.4, -8);

// ---- light rig (matches water.js / main.js) --------------------------------
const topSun = new THREE.DirectionalLight(0xfff2dc, 2.0);
topSun.position.set(2, 14, 5);
topSun.castShadow = true;
topSun.shadow.mapSize.set(2048, 2048);
topSun.shadow.camera.left = -26;
topSun.shadow.camera.right = 26;
topSun.shadow.camera.top = 20;
topSun.shadow.camera.bottom = -20;
topSun.shadow.camera.near = 1;
topSun.shadow.camera.far = 60;
topSun.shadow.bias = -0.0008;
topSun.shadow.radius = 4;
topSun.shadow.blurSamples = 6;
if ('intensity' in topSun.shadow) topSun.shadow.intensity = 0.85;
scene.add(topSun);
scene.add(new THREE.DirectionalLight(0xbfe4ff, 0.6).position.set(10, 2, 18));
scene.add(new THREE.DirectionalLight(0xffd9a8, 0.45).position.set(-2, -8, 6));
scene.add(new THREE.HemisphereLight(0x3f7f9e, 0x24444f, 1.6));
scene.add(new THREE.AmbientLight(0x24444f, 0.7));





// ---- object-ID bookkeeping -------------------------------------------------
const objects = [];
let nextId = 1;
function addObject(root, name) {
  scene.add(root);
  root.updateMatrixWorld(true);
  const box = new THREE.Box3().setFromObject(root);
  const cz = box.getCenter(new THREE.Vector3()).z;
  let group = 1;                       // 0=far, 1=mid, 2=fg
  if (cz < -22) group = 0;
  else if (cz > 4) group = 2;
  const id = group * 1000 + (nextId++);
  root.userData.oid = id;
  root.userData.group = group;
  root.traverse((o) => { if (o.isMesh) o.userData.oid = id; });
  objects.push({ id, name, root, group });
  return id;
}

async function loadGLB(path) {
  return new Promise((res, rej) => { new GLTFLoader().load(path, res, undefined, rej); });
}

function normalizeCoral(root, h, stand) {
  root.updateMatrixWorld(true);
  const inv = new THREE.Matrix4().copy(root.matrixWorld).invert();
  const meshes = [];
  root.traverse((o) => {
    if (!o.isMesh) return;
    const m = new THREE.Matrix4().multiplyMatrices(inv, o.matrixWorld);
    o.geometry.applyMatrix4(m);
    // REEF-06c: recompute the box from vertices. applyMatrix4 only transforms the
    // CACHED box (corner-growing under rotation), and every normalisation number
    // below — scale-to-h and the x/z re-centre — is only honest on the exact box.
    o.geometry.computeBoundingBox();
    o.position.set(0, 0, 0);
    o.quaternion.identity();
    o.scale.set(1, 1, 1);
    o.updateMatrix();
    meshes.push(o);
  });
  root.position.set(0, 0, 0);
  root.quaternion.identity();
  root.scale.set(1, 1, 1);
  // REEF-06c (the mid_stag anomaly, DECISION-LOG 2026-11-22): geometry is now baked
  // into ROOT space, but meshes whose parents are intermediate empties still inherit
  // those parents' transforms at draw time — the double-apply that `refine_coral.py`
  // removed from the production scans on 2026-11-16. Only staghorn_coral_small.glb
  // still carries such a wrapper (a Sketchfab_model node with T[14.97,12.94,8.99] +
  // a Z-up quaternion), which is why it alone rendered ~20 u right of its authored
  // x=4 and undersized (the wrapper also inflated the box the scale-to-h used).
  // Re-parent every mesh straight onto the (now identity) root: nothing is left
  // to double-apply, for this asset or any future one.
  for (const o of meshes) { o.parent.remove(o); root.add(o); }
  root.updateMatrixWorld(true);
  if (stand) {
    const rot = new THREE.Matrix4().makeRotationX(-Math.PI / 2);
    root.traverse((o) => { if (o.isMesh) o.geometry.applyMatrix4(rot); });
  }
  let box = new THREE.Box3().setFromObject(root);
  const size = box.getSize(new THREE.Vector3());
  const s = h / Math.max(size.y, 1e-6);
  const sc = new THREE.Matrix4().makeScale(s, s, s);
  root.traverse((o) => { if (o.isMesh) o.geometry.applyMatrix4(sc); });
  root.updateMatrixWorld(true);
  box = new THREE.Box3().setFromObject(root);
  const ctr = box.getCenter(new THREE.Vector3());
  const off = new THREE.Vector3(-ctr.x, -box.min.y, -ctr.z);
  root.traverse((o) => { if (o.isMesh) o.geometry.translate(off.x, off.y, off.z); });
  root.updateMatrixWorld(true);
}

async function prepareScan(path, h, stand) {
  const gltf = await loadGLB('/tools/webgl/assets/reef/coral/' + path);
  const root = gltf.scene;
  normalizeCoral(root, h, stand);
  root.traverse((o) => {
    if (!o.isMesh) return;
    o.castShadow = true;
    o.receiveShadow = true;
    const mats = Array.isArray(o.material) ? o.material : [o.material];
    for (const m of mats) if (m) tuneScanMaterial(m);
  });
  return root;
}

function cloneScan(root, x, z, y, yaw, scale, name) {
  const g = root.clone(true);
  g.position.set(x, y, z);
  g.rotation.y = yaw;
  g.scale.setScalar(scale);
  addObject(g, name);
}

function placeRock(rockRoot, x, z, h, yaw, name, y = -9.8, yScale = 1.0) {
  const obj = rockRoot.scene.clone(true);
  obj.updateMatrixWorld(true);
  const b = new THREE.Box3().setFromObject(obj);
  const bh = Math.max(b.max.y - b.min.y, 0.001);
  obj.traverse((o) => {
    if (!o.isMesh) return;
    o.castShadow = true;
    o.receiveShadow = true;
    o.material = o.material.clone();
    o.material.color.setRGB(1.6, 1.35, 1.05);
  });
  const s = h / bh;
  obj.scale.set(s, s * yScale, s);
  obj.position.set(x, y, z);
  obj.rotation.y = yaw;
  const id = addObject(obj, name);
  // REEF-06c: report the placed crown so hero corals can be LANDED on it instead
  // of floated (the honest 06b first-true-view measured 5/6 colonies 86-128 px
  // above the rock under them). Box3 after placement == the object's real top.
  obj.updateMatrixWorld(true);
  const top = new THREE.Box3().setFromObject(obj).max.y;
  return { id, top, x, z };
}

// ---- candidate C: continuous back ridge / mid wall / side frames -----------
async function composeCandidateC() {
  const rock = await loadGLB('/tools/webgl/assets/reef/rock_09/rock_09_2k.gltf');
  // REEF-06c de-clone source (REEF-06a intake, CC0 Poly Haven, vetted; the git-
  // ignored intake tree, NOT production assets/reef): the honest REEF-06b gate
  // convicted the rock_09-only mid wall — pairs 0.919/0.932/0.943 + a 5-member
  // family cluster, owners mid_rock clones 1013/1016/1017/1020. Three of those
  // four pillars now wear vetted boulder silhouettes at varied yaw.
  const [boulder01, boulder04, boulder06, rock07] = await Promise.all([
    loadGLB('/tools/webgl/assets/reef/intake/boulder_01/boulder_01_1k.glb'),
    loadGLB('/tools/webgl/assets/reef/intake/namaqualand_boulder_04/namaqualand_boulder_04_1k.glb'),
    loadGLB('/tools/webgl/assets/reef/intake/namaqualand_boulder_06/namaqualand_boulder_06_1k.glb'),
    loadGLB('/tools/webgl/assets/reef/intake/rock_07/rock_07_1k.glb'),
  ]);

  // Back ridge: low, overlapping boulders at the seabed line (z ~ -30)
  const farSpots = [
    [-30, -31, 4.4, 0.10], [-23, -30, 5.0, -0.15], [-16, -31, 4.6, 0.25],
    [-9, -29, 5.2, -0.05], [-2, -30, 4.8, 0.12], [5, -31, 5.0, -0.18],
    [12, -29, 5.4, 0.08], [19, -30, 4.7, -0.22], [26, -31, 5.1, 0.14],
  ];
  for (const [x, z, h, yaw] of farSpots) placeRock(rock, x, z, h, yaw, 'far_rock', -10.2);


  // Mid wall: tall, relatively thin pillars so clusters span the full mid-reef
  // vertical band without closing the open sand channels.
  // REEF-06c: each entry carries an ASSET tag; `bhNorm` is the ratio between the
  // asset's own Y span and the crown height it produces (rock_09 crowns at
  // ~1.57h because of the yScale; the intake boulders crown at ~1.0h), so the h
  // column keeps ONE meaning across assets: h = authored crown height above the
  // base line, which keeps the wall's silhouette envelope when assets are swapped.
  const midSpots = [
    // cluster 1 (left)
    ['rock', -11.5, -18, 3.4, 0.30], ['rock', -14.0, -19.5, 2.9, -0.20], ['rock', -8.5, -19, 2.6, 0.10],
    // cluster 2 (left-centre) — was rock_09 clone 1013: now boulder_01
    ['b01', -3.5, -18, 5.2, 0.85], ['rock', -6.0, -20, 2.6, -0.25], ['rock', -0.5, -19, 2.4, 0.05],
    // cluster 3 (right-centre) — was rock_09 clone 1016: now boulder_06
    ['b06', 4.5, -18, 5.1, 1.35], ['rock', 1.5, -20, 2.8, 0.25], ['rock', 7.0, -19, 2.5, -0.10],
    // cluster 4 (right) — was rock_09 clone 1020: now rock_07
    ['rock', 11.5, -18, 3.5, 0.05], ['r07', 8.5, -19.5, 4.6, 0.65], ['rock', 14.0, -19, 2.5, 0.20],
    // cluster 5 (far right, anchor coverage)
    ['rock', 18.5, -18, 1.8, 0.25], ['rock', 17.0, -19.5, 1.5, -0.15],
    // cluster 6 (right extension - widens mid_reef under fg_right)
    ['rock', 23.5, -18, 2.8, 0.15], ['rock', 26.0, -19.5, 2.4, -0.20], ['rock', 28.5, -18, 2.0, 0.10],
  ];
  const midY = -12.5;
  const ASSETS = { rock: rock, b01: boulder01, b06: boulder06, r07: rock07 };
  const midPlaced = [];
  for (let i = 0; i < midSpots.length; i++) {
    const [asset, x, z, h, yaw] = midSpots[i];
    // rock_09 keeps the historical pillar semantics (yScale 1.6, table h in units
    // of the asset Y span -> crown ~1.57h); the boulder swaps use uniform scale
    // like the REEF-06a/b boulder placements, table h = crown height directly.
    midPlaced.push(asset === 'rock'
      ? placeRock(ASSETS.rock, x, z, h, yaw, 'mid_rock', midY, 1.6)
      : placeRock(ASSETS[asset], x, z, h, yaw, 'mid_rock_' + asset, midY, 1.0));
  }

  // REEF-06c hero boulder: namaqualand_boulder_04 closing the right corner at
  // the REEF-06b sweep optimum (x27 z-15.5 h6.5 yaw1.2 base y -14.16: C2 0.115
  // PASS, G2 bit-identical, zero new C1 repeats, max IoU 0.696 vs rock_09).
  placeRock(boulder04, 27, -15.5, 6.5, 1.2, 'mid_boulder04', -14.16, 1.0);

  // Foreground frames: modest side boulders close to camera
  placeRock(rock, -13, 7, 4.2, 0.35, 'fg_rock_l', -9.8);
  placeRock(rock, 13, 7, 4.2, -0.35, 'fg_rock_r', -9.8);

  // Hero coral colonies on the mid wall (varied silhouettes, no repeats)
  const [brain, pavona, stag, soft, monti, piece] = await Promise.all([
    prepareScan('brain/brain_coral_small.glb', 2.2, false),
    prepareScan('pavona/pavona_coral_small.glb', 2.0, false),
    prepareScan('staghorn/staghorn_coral_small.glb', 1.5, false),
    prepareScan('soft_coral/soft_coral_set_small.glb', 1.7, true),
    prepareScan('montipora/montipora_coral_v2.glb', 1.5, false),
    prepareScan('coral_piece/coral_piece_small.glb', 1.6, false),
  ]);

  // Hero coral colonies LANDED on the mid-wall crowns (midPlaced indexes below).
  // The old table floated them at a hand-written y (=-8.0+5.x) that measured
  // 86-128 px above the pillar under each colony on the honest 06b bytes; the
  // base now DERIVES from the placed crown, seated deep enough that the contact
  // probe (pilot/reef06c_contacts.py) measures <= a couple of px of daylight
  // under every column (rounded crowns dip below their own bbox top away from
  // the summit, hence the per-colony seats).
  const coralSeats = [
    ['mid_brain_l', 0, [-11, -18], 0.2, 0.85, 0.25],
    ['mid_pavona', 3, [-3, -18], -0.1, 0.80, 0.65],
    ['mid_stag', 6, [4, -18], 0.4, 0.90, 0.30],
    ['mid_soft', 9, [11, -18], -0.3, 0.75, 0.25],
    ['mid_monti', 1, [-13.5, -19], 0.1, 0.78, 0.50],
    ['mid_piece_r', 12, [18.5, -18], 0.2, 0.55, 0.25],
  ];
  const coralScans = { mid_brain_l: brain, mid_pavona: pavona, mid_stag: stag,
                        mid_soft: soft, mid_monti: monti, mid_piece_r: piece };
  for (const [name, supportIdx, [x, z], yaw, scale, seat] of coralSeats) {
    const y = midPlaced[supportIdx].top - seat;
    cloneScan(coralScans[name], x, z, y, yaw, scale, name);
  }

  // Far ridge coral accents (smaller, hazier)
  cloneScan(piece, -22, -31, -8.0 + 2.8, 0.3, 0.7, 'far_piece_l');
  cloneScan(piece, 22, -31, -8.0 + 2.8, -0.2, 0.65, 'far_piece_r');
}

// REEF-06c measure-only handle (additive instrumentation; no composition effect):
// per-object projected screen boxes + view depth, verbatim from pilot/reef_hero_bake04.js
// so the C1 forensics (which object owns each skyline) runs on the real candidate
// bake too, not only on the frozen P2 probe page.
function buildHeroReport() {
  camera.updateMatrixWorld(true);
  const rep = [];
  for (const { id, name, root, group } of objects) {
    const box = new THREE.Box3().setFromObject(root);
    let sx0 = 1e9, sx1 = -1e9, sy0 = 1e9, sy1 = -1e9, d0 = 1e9, d1 = -1e9, behind = false;
    for (let i = 0; i < 8; i++) {
      const v = new THREE.Vector3(i & 1 ? box.max.x : box.min.x,
                                  i & 2 ? box.max.y : box.min.y,
                                  i & 4 ? box.max.z : box.min.z);
      const w = v.clone();
      v.project(camera);
      const dp = camera.position.distanceTo(w);
      if (v.z > 1) { behind = true; continue; }
      const sx = (v.x * 0.5 + 0.5) * W, sy = (0.5 - v.y * 0.5) * H;
      sx0 = Math.min(sx0, sx); sx1 = Math.max(sx1, sx);
      sy0 = Math.min(sy0, sy); sy1 = Math.max(sy1, sy);
      d0 = Math.min(d0, dp); d1 = Math.max(d1, dp);
    }
    rep.push({ id, name, group, behind,
               sx: [Math.round(sx0), Math.round(sx1)], sy: [Math.round(sy0), Math.round(sy1)],
               depth: [Math.round(d0 * 10) / 10, Math.round(d1 * 10) / 10],
               wtop: Math.round(box.max.y * 1000) / 1000 });
  }
  return rep;
}

// ---- render passes ---------------------------------------------------------
function createTarget() {
  return new THREE.WebGLRenderTarget(W, H, {
    minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter,
    format: THREE.RGBAFormat, type: THREE.UnsignedByteType,
    stencilBuffer: false, depthBuffer: true,
  });
}

const depthMaterial = new THREE.ShaderMaterial({
  vertexShader: `
    varying float vDepth;
    void main() {
      vec4 mv = modelViewMatrix * vec4(position, 1.0);
      vDepth = -mv.z;
      gl_Position = projectionMatrix * mv;
    }`,
  fragmentShader: `
    varying float vDepth;
    const float FAR = ${DEPTH_FAR.toFixed(1)};
    void main() {
      float d = clamp(vDepth / FAR, 0.0, 1.0);
      float v = floor(d * 16777215.0);
      float r = floor(v / 65536.0); v -= r * 65536.0;
      float g = floor(v / 256.0);
      float b = v - g * 256.0;
      gl_FragColor = vec4(r / 255.0, g / 255.0, b / 255.0, 1.0);
    }`,
});

const idBase = new THREE.ShaderMaterial({
  uniforms: { uId: { value: 0 } },
  vertexShader: `void main() { gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }`,
  fragmentShader: `
    uniform float uId;
    void main() {
      float v = uId;
      float r = floor(v / 65536.0); v -= r * 65536.0;
      float g = floor(v / 256.0);
      float b = v - g * 256.0;
      gl_FragColor = vec4(r / 255.0, g / 255.0, b / 255.0, 1.0);
    }`,
});

function setIdMaterials() {
  const idMats = new Map();
  for (const { id } of objects) {
    const mat = idBase.clone();
    mat.uniforms.uId.value = id;
    idMats.set(id, mat);
  }
  scene.traverse((o) => {
    if (!o.isMesh) return;
    const oid = o.userData.oid;
    if (!oid) return;
    o.userData.oldMat = o.material;
    o.material = idMats.get(oid);
  });
}
function restoreMaterials() {
  scene.traverse((o) => {
    if (!o.isMesh || !o.userData.oldMat) return;
    o.material = o.userData.oldMat;
    o.userData.oldMat = null;
  });
}

function renderToPixels(target, overrideMat) {
  const old = scene.overrideMaterial;
  if (overrideMat) scene.overrideMaterial = overrideMat;
  renderer.setRenderTarget(target);
  renderer.render(scene, camera);
  scene.overrideMaterial = old;
  const buf = new Uint8Array(W * H * 4);
  renderer.readRenderTargetPixels(target, 0, 0, W, H, buf);
  renderer.setRenderTarget(null);
  return buf;
}

function bufToPng(buf, w, h) {
  const canvas = document.createElement('canvas');
  canvas.width = w; canvas.height = h;
  const ctx = canvas.getContext('2d');
  // REEF-06b (2026-11-22): readRenderTargetPixels returns GL rows, i.e. BOTTOM row
  // first, while ImageData is TOP row first. Pasting without a flip stored every
  // REEF-06 pass vertically mirrored (fg boulders at world z=+7 landed in rows
  // 0-379, the far ridge below them; measured in DECISION-LOG REEF-06a-P2 and
  // re-proved in REEF-06b). Flip the buffer row by row before the paste.
  const src = new Uint8ClampedArray(buf);
  const out = new Uint8ClampedArray(src.length);
  const stride = w * 4;
  for (let y = 0; y < h; y++) {
    out.set(src.subarray(y * stride, (y + 1) * stride), (h - 1 - y) * stride);
  }
  ctx.putImageData(new ImageData(out, w, h), 0, 0);
  return canvas.toDataURL('image/png');
}

async function post(name, dataUrl) {
  const port = new URLSearchParams(location.search).get('shotPort') || '8082';
  const r = await fetch('http://127.0.0.1:' + port + '/shot?name=' + name, {
    method: 'POST', body: dataUrl, headers: { 'Content-Type': 'text/plain' },
  });
  if (!r.ok) throw new Error('shot post failed ' + name);
}

async function main() {
  const params = new URLSearchParams(location.search);
  const candidate = params.get('candidate') || 'C';
  document.getElementById('status').textContent = 'composing candidate ' + candidate + '...';
  await composeCandidateC();

  document.getElementById('status').textContent = 'tuning materials...';
  scene.traverse((o) => {
    if (!o.isMesh) return;
    const mats = Array.isArray(o.material) ? o.material : [o.material];
    for (const m of mats) if (m) { m.roughness = 1.0; m.metalness = 0.0; }
  });
  document.getElementById('status').textContent = 'settling textures...';
  await new Promise((r) => setTimeout(r, 1200));
  renderer.compile(scene, camera);

  const colorT = createTarget(), depthT = createTarget(), idT = createTarget();
  document.getElementById('status').textContent = 'rendering color pass...';
  const colorBuf = renderToPixels(colorT, null);
  document.getElementById('status').textContent = 'rendering depth pass...';
  const depthBuf = renderToPixels(depthT, depthMaterial);
  document.getElementById('status').textContent = 'rendering id pass...';
  setIdMaterials();
  const idBuf = renderToPixels(idT, null);
  restoreMaterials();

  await post('reef_color', bufToPng(colorBuf, W, H));
  await post('reef_depth', bufToPng(depthBuf, W, H));
  await post('reef_id', bufToPng(idBuf, W, H));
  window.__heroReport = { objects: buildHeroReport(), boulder: null };
  document.getElementById('status').textContent = 'done; ' + objects.length + ' objects';
  console.log('REEF_BAKE_DONE', objects.length);
}

window.addEventListener('error', (e) => {
  document.getElementById('status').textContent = 'ERROR: ' + e.message;
  console.error(e);
});
main().catch((e) => {
  document.getElementById('status').textContent = 'ERROR: ' + e.message;
  console.error(e);
});
