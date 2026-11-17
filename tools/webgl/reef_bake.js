// REEF-06 composed-reef baker.
// Renders one shared 3D reef set to color, linear-depth and object-ID passes,
// then POSTs PNG data URLs to a shot server for Python to split into layers.
import * as THREE from 'three';
import { GLTFLoader } from './vendor/GLTFLoader.js';
import { buildCorals, tuneScanMaterial, crand } from './coral.js';

const W = 1280, H = 720;
const DEPTH_FAR = 120.0;          // must match composed_reef.py

const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
renderer.setPixelRatio(1);
renderer.setSize(W, H);
renderer.setClearColor(0x000000, 0);
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.3;
renderer.outputColorSpace = THREE.SRGBColorSpace;
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.VSMShadowMap;

const scene = new THREE.Scene();
scene.background = null;
scene.fog = new THREE.FogExp2(0x0a4a6e, 0.010);

const camera = new THREE.PerspectiveCamera(32, W / H, 0.1, 400);
camera.position.set(0, 2.6, 48);
camera.lookAt(0, -1.4, -8);

// ---- light rig (matches water.js / main.js) -------------------------------
const topSun = new THREE.DirectionalLight(0xfff2dc, 2.2);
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
scene.add(new THREE.HemisphereLight(0x3f7f9e, 0x24444f, 1.3));
scene.add(new THREE.AmbientLight(0x24444f, 0.55));

// ---- object-ID bookkeeping -------------------------------------------------
const objects = [];               // { id, name, root }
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

// ---- reef composition (candidate A: live-scene reef set) -------------------

// Mid-ground authored bommies + speck field
buildCorals(scene);
// Tag every mesh the coral kit added as an object (one id per top-level mesh)
for (const c of scene.children.slice()) {
  if (c.isMesh || c.isGroup) {
    if (!c.userData.oid) addObject(c, c.name || 'coral_kit');
  }
}

async function loadGLB(path) {
  return new Promise((res, rej) => {
    new GLTFLoader().load(path, res, undefined, rej);
  });
}

function normalizeCoral(root, h, stand) {
  root.updateMatrixWorld(true);
  const inv = new THREE.Matrix4().copy(root.matrixWorld).invert();
  root.traverse((o) => {
    if (!o.isMesh) return;
    const m = new THREE.Matrix4().multiplyMatrices(inv, o.matrixWorld);
    o.geometry.applyMatrix4(m);
    o.position.set(0, 0, 0);
    o.quaternion.identity();
    o.scale.set(1, 1, 1);
    o.updateMatrix();
  });
  root.position.set(0, 0, 0);
  root.quaternion.identity();
  root.scale.set(1, 1, 1);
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

const CORAL_SCANS = [
  { file: 'pavona/pavona_coral_small.glb', h: 2.0, stand: false, places: [
    [5.0, -6.0, 1.4, 1.0], [-11.0, -9.0, 0.2, 0.9], [22.0, 12.0, 2.8, 0.85],
    [-23.0, 16.0, 1.9, 0.8], [-4.0, 3.0, 0.6, 0.7], [17.0, -4.0, 2.3, 0.75],
    [-27.0, -3.0, 1.2, 0.8], [8.0, 18.0, 2.0, 0.7],
    [-10.0, -24.0, 1.4, 0.95], [8.0, -26.0, 1.1, 0.9], [-22.0, -18.0, 0.9, 0.8],
    [18.0, -16.0, 1.0, 0.85],
  ] },
  { file: 'soft_coral/soft_coral_set_small.glb', h: 1.7, stand: true, places: [
    [7.0, -18.0, 0.9, 1.0], [-17.0, -14.0, 2.4, 0.85], [21.0, -18.0, 1.3, 0.8],
    [-9.0, 1.0, 0.4, 0.9], [3.0, -12.0, 2.0, 0.75], [14.0, 6.0, 1.1, 0.7],
    [-19.0, 8.0, 2.7, 0.8], [1.0, 22.0, 0.8, 0.65],
    [-16.0, -26.0, 1.2, 0.9], [4.0, -22.0, 1.0, 0.85], [22.0, -24.0, 1.1, 0.8],
  ] },
  { file: 'coral_piece/coral_piece_small.glb', h: 1.9, stand: false, places: [
    [-14.0, -9.0, 1.0, 1.0], [12.0, 3.0, 2.3, 0.9], [-6.0, -24.0, 0.6, 0.8],
    [19.0, -8.0, 1.8, 0.85], [-24.0, -28.0, 2.7, 0.9], [8.0, -24.0, 1.2, 0.8],
    [-2.0, 8.0, 2.1, 0.75], [25.0, 4.0, 0.5, 0.7],
  ] },
  { file: 'coral/coral_small.glb', h: 2.2, stand: false, places: [
    [-16.0, -26.0, 0.8, 1.0], [15.0, -27.0, 2.5, 0.85], [22.0, 20.0, 1.4, 0.8],
    [-27.0, 20.0, 2.9, 0.9], [-1.0, -20.0, 1.7, 0.85], [10.0, -30.0, 0.3, 0.75],
  ] },
  { file: 'brain/brain_coral_small.glb', h: 2.2, stand: false, places: [
    [13.0, -19.0, 0.9, 1.0], [-13.0, -21.0, 2.6, 0.9], [25.0, -7.0, 0.3, 0.8],
    [-25.0, 5.0, 1.5, 0.85], [4.0, 15.0, 2.2, 0.7],
    [2.0, -32.0, 1.1, 0.9], [-24.0, -30.0, 1.0, 0.85],
  ] },
  { file: 'rose_brain/rose_brain_coral_small.glb', h: 2.4, stand: false, places: [
    [-2.0, -25.0, 0.6, 1.0], [18.0, -23.0, 2.4, 0.85], [-19.0, -5.0, 1.2, 0.75],
    [6.0, -16.0, 1.6, 0.7],
  ] },
  { file: 'fan_med/fan_coral_med_small.glb', h: 2.6, stand: true, places: [
    [11.0, -11.0, 0.7, 1.0], [-6.0, -16.0, 2.9, 0.9], [24.0, -2.0, 1.5, 0.8],
    [-20.0, 12.0, 0.3, 0.85], [3.0, 26.0, 1.9, 0.7],
    [-8.0, -30.0, 1.3, 0.9], [14.0, -28.0, 1.2, 0.85],
  ] },
  { file: 'staghorn/staghorn_coral_small.glb', h: 1.5, stand: false, places: [
    [-12.0, -13.0, 1.1, 1.0], [16.0, -16.0, 2.2, 0.9], [-4.0, 7.0, 0.5, 0.8],
    [27.0, 16.0, 1.8, 0.85], [-27.0, -8.0, 2.6, 0.9], [20.0, -14.0, 0.9, 0.8],
  ] },
  { file: 'montipora/montipora_coral_v2.glb', h: 1.5, stand: false, places: [
    [-15.0, -6.0, 0.8, 1.0], [14.0, 10.0, 2.1, 0.9], [-21.0, 22.0, 1.5, 0.8],
    [7.0, -29.0, 0.4, 0.9], [26.0, -22.0, 2.8, 0.85],
  ] },
  { file: 'pocillopora/pocillopora_coral_v2.glb', h: 0.9, stand: false, places: [
    [-8.0, -12.0, 1.2, 1.0], [18.0, 2.0, 0.5, 0.9], [-14.0, 16.0, 2.4, 0.8],
    [10.0, 26.0, 1.8, 0.75], [-26.0, -12.0, 0.9, 0.85],
  ] },
  { file: 'porites/porites_coral_v2.glb', h: 1.1, stand: false, places: [
    [-3.0, -16.0, 2.0, 1.0], [23.0, -10.0, 0.7, 0.9], [-18.0, -2.0, 1.1, 0.85],
    [16.0, 21.0, 2.6, 0.8], [-8.0, 29.0, 0.2, 0.7],
  ] },
];

async function loadCoralScans() {
  for (const def of CORAL_SCANS) {
    let gltf;
    try {
      gltf = await loadGLB('/tools/webgl/assets/reef/coral/' + def.file);
    } catch (e) { console.warn('coral scan missing:', def.file); continue; }
    const root = gltf.scene;
    normalizeCoral(root, def.h, def.stand);
    root.traverse((o) => {
      if (!o.isMesh) return;
      o.castShadow = true;
      o.receiveShadow = true;
      const mats = Array.isArray(o.material) ? o.material : [o.material];
      for (const m of mats) if (m) tuneScanMaterial(m);
    });
    for (const [x, z, yaw, sc] of def.places) {
      const g = root.clone(true);
      g.position.set(x, -8.02, z);
      g.rotation.y = yaw;
      g.scale.setScalar(sc);
      addObject(g, def.file + ':' + x + ',' + z);
    }
  }
}

async function loadRocks() {
  let rock;
  try { rock = await loadGLB('/tools/webgl/assets/reef/rock_09/rock_09_2k.gltf'); }
  catch (e) { console.warn('rock09 load failed', e); return; }
  const rocks = [
    // mid-ground ridge / rubble apron
    [-8, -27, 1.5, 0.4], [-1, -33, 1.2, 1.1], [-13, -20, 1.3, 2.0],
    [10, -22, 1.4, 0.8], [16, -16, 1.1, 1.7], [-19, -14, 1.2, 2.4],
    [-12, -8, 0.9, 0.9], [8, -11, 0.8, 1.5], [-2, -16, 1.0, 2.8],
    [25, -40, 1.6, 0.3], [-30, -41, 1.4, 1.9],
    [-7, -23, 0.55, 1.2], [-4, -24, 0.62, 2.4], [0, -26, 0.58, 0.3],
    [3, -24, 0.60, 1.9], [-16, -16, 0.55, 2.8], [-12, -15, 0.60, 0.7],
    [-18, -12, 0.52, 1.5], [6, -16, 0.58, 2.1], [9, -15, 0.55, 0.6],
    [13, -14, 0.56, 2.6], [17, -12, 0.52, 1.1], [-6, -9, 0.50, 2.2],
    [-14, -30, 4.6, 0.5], [-6, -34, 2.4, 1.2], [4, -31, 4.2, 2.0],
    [16, -33, 2.2, 0.8], [24, -28, 3.4, 1.7], [-24, -26, 1.9, 2.4],
    [-18, -18, 3.6, 1.1], [12, -26, 2.0, 0.3], [20, -20, 2.8, 2.0],
    [-11, -22, 4.4, 1.4], [8, -17, 1.8, 0.9], [-2, -24, 3.2, 1.8],
    [28, -34, 2.6, 0.5], [-30, -20, 3.8, 1.2], [3, -28, 2.1, 2.3],
    [-25, -34, 4.8, 0.9], [26, -24, 1.6, 1.6], [-20, -27, 3.0, 2.2],
    [10, -23, 1.5, 1.2], [30, -28, 2.4, 0.6], [-33, -27, 3.2, 1.7],
    [-1, -10, 0.56, 1.4], [3, -9, 0.52, 0.2], [8, -8, 0.48, 2.9],
    [12, -8, 0.50, 1.0], [-14, -5, 0.48, 2.3], [-9, -5, 0.46, 0.5],
    [18, -20, 0.58, 1.7], [-24, -16, 0.52, 2.0],
    // REEF-06 foreground frames: large side boulders close to camera
    [-16, 8, 5.5, 1.9], [16, 8, 5.2, 0.6],
  ];
  for (const [x, z, h, yaw] of rocks) {
    const obj = rock.scene.clone(true);
    obj.updateMatrixWorld(true);
    const b = new THREE.Box3().setFromObject(obj);
    const bh = Math.max(b.max.y - b.min.y, 0.001);
    obj.traverse((o) => {
      if (!o.isMesh) return;
      o.castShadow = true;
      o.receiveShadow = true;
      o.material = o.material.clone();
      o.material.color.setRGB(1.18, 1.05, 0.88);
    });
    obj.scale.setScalar(h / bh);
    obj.position.set(x, -9.0, z);
    obj.rotation.y = yaw;
    addObject(obj, 'rock_' + x + '_' + z);
  }
}

async function loadShells() {
  let sg;
  try { sg = await loadGLB('/tools/webgl/assets/reef/scallop/scallop_small.glb'); }
  catch (e) { console.warn('scallop load failed', e); return; }
  const shell = sg.scene;
  shell.updateMatrixWorld(true);
  const sbox = new THREE.Box3().setFromObject(shell);
  const ctr = sbox.getCenter(new THREE.Vector3());
  const ssz = sbox.getSize(new THREE.Vector3());
  if (ssz.z <= ssz.x && ssz.z <= ssz.y) shell.rotation.x = -Math.PI / 2;
  else if (ssz.x <= ssz.y) shell.rotation.z = Math.PI / 2;
  shell.position.set(-ctr.x, -ctr.y, -ctr.z);
  shell.updateMatrixWorld(true);
  const dropped = new THREE.Box3().setFromObject(shell);
  shell.position.y -= dropped.min.y;
  shell.traverse((o) => {
    if (!o.isMesh) return;
    o.castShadow = true;
    o.receiveShadow = true;
    const ms = Array.isArray(o.material) ? o.material : [o.material];
    for (const m of ms) {
      if (!m) continue;
      if (m.map) m.map.colorSpace = THREE.SRGBColorSpace;
      m.roughness = 0.86;
      m.metalness = 0.0;
      m.color = new THREE.Color(0xf3e4c9);
    }
  });
  const fit = new THREE.Box3().setFromObject(shell);
  const horiz = Math.max(fit.max.x - fit.min.x, fit.max.z - fit.min.z);
  const spots = [
    [-13.0, 14.0, 1.15, 0.5], [-6.0, 20.0, 0.95, 2.1], [2.0, 12.0, 1.05, 1.2],
    [9.0, 18.0, 0.90, 3.3], [16.0, 8.0, 1.00, 0.8], [-20.0, 5.0, 1.05, 2.6],
    [20.0, 22.0, 1.00, 1.7], [-2.0, 28.0, 0.95, 2.9], [27.0, 12.0, 0.95, 0.2],
    [-27.0, 15.0, 1.05, 1.4], [7.0, 4.5, 0.85, 2.2], [-12.0, -2.0, 0.90, 0.9],
    [14.0, -1.0, 0.85, 3.0], [-18.0, -8.0, 0.95, 1.8], [3.0, 2.0, 0.80, 2.4],
    [-6.0, 9.0, 0.85, 0.4], [24.0, -3.0, 0.90, 1.1], [-24.0, 20.0, 1.00, 2.0],
    [-11.0, 25.0, 1.05, 1.6], [4.0, 17.0, 0.90, 0.7], [17.0, 22.0, 0.95, 2.7],
    [-30.0, 14.0, 0.90, 1.9], [11.0, 28.0, 1.10, 0.5], [-17.0, 31.0, 1.00, 2.3],
    [30.0, 6.0, 0.85, 1.4], [-2.0, 15.0, 0.75, 0.9], [22.0, 30.0, 0.95, 2.0],
  ];
  for (const [x, z, w, yaw] of spots) {
    const grp = new THREE.Group();
    grp.add(shell.clone(true));
    grp.position.set(x, -8.05 - Math.random() * 0.08, z);
    grp.rotation.set(crand(-0.10, 0.10), yaw, crand(-0.10, 0.10));
    grp.scale.setScalar(w / horiz);
    addObject(grp, 'shell_' + x + '_' + z);
  }
}

// ---- render passes ---------------------------------------------------------
function createTarget() {
  return new THREE.WebGLRenderTarget(W, H, {
    minFilter: THREE.NearestFilter,
    magFilter: THREE.NearestFilter,
    format: THREE.RGBAFormat,
    type: THREE.UnsignedByteType,
    stencilBuffer: false,
    depthBuffer: true,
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
  vertexShader: `
    void main() {
      gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
    }`,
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
  const img = new ImageData(new Uint8ClampedArray(buf), w, h);
  ctx.putImageData(img, 0, 0);
  return canvas.toDataURL('image/png');
}

async function post(name, dataUrl) {
  const port = new URLSearchParams(location.search).get('shotPort') || '8082';
  const url = 'http://127.0.0.1:' + port + '/shot?name=' + name;
  const r = await fetch(url, {
    method: 'POST',
    body: dataUrl,
    headers: { 'Content-Type': 'text/plain' },
  });
  if (!r.ok) throw new Error('shot post failed ' + name);
}

async function main() {
  document.getElementById('status').textContent = 'loading scans...';
  await Promise.all([loadCoralScans(), loadRocks()]);
  // shells omitted for REEF-06: they read as scattered white confetti in the
  // baked layers and add no structural mass.
  document.getElementById('status').textContent = 'tuning materials...';
  scene.traverse((o) => {
    if (!o.isMesh) return;
    const mats = Array.isArray(o.material) ? o.material : [o.material];
    for (const m of mats) if (m) {
      m.roughness = 1.0;
      m.metalness = 0.0;
      m.color.multiplyScalar(1.0);
    }
  });
  document.getElementById('status').textContent = 'settling textures...';
  await new Promise((r) => setTimeout(r, 1200));   // let GLB textures upload
  renderer.compile(scene, camera);

  const colorT = createTarget();
  const depthT = createTarget();
  const idT = createTarget();

  document.getElementById('status').textContent = 'rendering color pass...';
  const colorBuf = renderToPixels(colorT, null);
  document.getElementById('status').textContent = 'rendering depth pass...';
  const depthBuf = renderToPixels(depthT, depthMaterial);
  document.getElementById('status').textContent = 'rendering id pass...';
  setIdMaterials();
  const idBuf = renderToPixels(idT, null);
  restoreMaterials();

  document.getElementById('status').textContent = 'posting color...';
  await post('reef_color', bufToPng(colorBuf, W, H));
  document.getElementById('status').textContent = 'posting depth...';
  await post('reef_depth', bufToPng(depthBuf, W, H));
  document.getElementById('status').textContent = 'posting id...';
  await post('reef_id', bufToPng(idBuf, W, H));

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
