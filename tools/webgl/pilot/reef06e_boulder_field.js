// REEF-06e L2 — do the CC0 Poly Haven boulders (the REEF-06c vocabulary that now
// ships in the promoted mid_reef) take the SHARED caustic field the way the
// tuned rock_09 does? The bake stores each family with its own scanned albedo,
// so this must be measured on the real materials, not assumed.
//
// Law replicated from pilot/caustics_audit.js (field A/B, raycast windows,
// orientation modulation pow(N.y, uCFExp)): here the scene is FROZEN GEOMETRY,
// so the temporal delta is the moving field itself, and the field A/B (uField
// 1-vs-0 at identical uTime) isolates the field term exactly.
//
// The rig is the production one: water.js createWater (the same light rig the
// baked sheets use + the shared uTime/uCausticA/uCausticB/uField uniforms) and
// water.js patchCausticField on every material — including the 4 CC0 families
// and rock_09 as the in-family reference. Materials are tuned exactly as
// reef_bake.js's placeRock does (color 1.6/1.35/1.05, rough 1.0, metal 0), so
// what is measured is the ALBEDO's response, i.e. the bytes that shipped.
import * as THREE from 'three';
import { GLTFLoader } from '../vendor/GLTFLoader.js';
import { createWater, patchCausticField } from '../water.js';

const W = 1280, H = 720;
const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
renderer.setPixelRatio(1);
renderer.setSize(W, H);
renderer.setClearColor(0x000000, 0);
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.4;
renderer.outputColorSpace = THREE.SRGBColorSpace;
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.VSMShadowMap;
document.body.appendChild(renderer.domElement);

const scene = new THREE.Scene();
scene.fog = new THREE.FogExp2(0x0a4a6e, 0.010);
const camera = new THREE.PerspectiveCamera(32, W / H, 0.1, 400);
camera.position.set(0, 2.6, 48);
camera.lookAt(0, -1.4, -8);

const { shared } = createWater(scene, renderer);

function loadGLB(path) {
  return new Promise((res, rej) => { new GLTFLoader().load(path, res, undefined, rej); });
}

const FAMILIES = [
  ['boulder_01', '/tools/webgl/assets/reef/intake/boulder_01/boulder_01_1k.glb'],
  ['namaqualand_boulder_04', '/tools/webgl/assets/reef/intake/namaqualand_boulder_04/namaqualand_boulder_04_1k.glb'],
  ['namaqualand_boulder_06', '/tools/webgl/assets/reef/intake/namaqualand_boulder_06/namaqualand_boulder_06_1k.glb'],
  ['rock_07', '/tools/webgl/assets/reef/intake/rock_07/rock_07_1k.glb'],
  ['rock_09_REF', '/tools/webgl/assets/reef/rock_09/rock_09_2k.gltf'],
];
const SPOT = { boulder_01: -16, namaqualand_boulder_04: -8, namaqualand_boulder_06: 0,
               rock_07: 8, rock_09_REF: 16 };

const bodies = [];   // { name, root, mat: [materials] }
async function build() {
  for (const [name, path] of FAMILIES) {
    const gltf = await loadGLB(path);
    const root = gltf.scene;
    root.updateMatrixWorld(true);
    const box = new THREE.Box3().setFromObject(root);
    const bh = Math.max(box.max.y - box.min.y, 0.001);
    const mats = [];
    root.traverse((o) => {
      if (!o.isMesh) return;
      o.castShadow = true; o.receiveShadow = true;
      o.material = o.material.clone();
      o.material.color.setRGB(1.6, 1.35, 1.05);      // reef_bake.js placeRock
      o.material.roughness = 1.0;
      o.material.metalness = 0.0;
      patchCausticField(o.material, shared);          // the shared field
      mats.push(o.material);
    });
    const s = 5.0 / bh;                              // uniform scale, crown 5 u
    root.scale.set(s, s, s);
    root.position.set(SPOT[name], -8.6, -16);         // base planted into the bed
    root.rotation.y = 0.6;                           // one yaw for all families
    scene.add(root);
    root.updateMatrixWorld(true);
    bodies.push({ name, root, mats });
  }
  document.getElementById('status').textContent = 'done; ' + bodies.length + ' families';
  window.__boulderReady = true;
}

// ---- measurement (caustics_audit sample/agg law, frozen geometry) ----------
async function probe() {
  const T = THREE;
  const oc = new OffscreenCanvas(W, H), cx = oc.getContext('2d', { willReadFrequently: true });
  const lum = (d, i) => 0.2126 * d[i] + 0.7152 * d[i + 1] + 0.0722 * d[i + 2];
  const render = () => {
    renderer.render(scene, camera);
    cx.drawImage(renderer.domElement, 0, 0);
    return cx.getImageData(0, 0, W, H).data;
  };
  const t0 = 1234.5;                       // fixed field phase (deterministic)
  shared.uTime.value = t0;
  const ON = render();
  shared.uField.value = 0; const OFF = render(); shared.uField.value = 1;
  shared.uCFExp.value = 0; const EXP0 = render(); shared.uCFExp.value = 2;
  shared.uTime.value = t0 + 55;            // motion of the field itself
  const T55 = render(); shared.uTime.value = t0;

  const rc = new T.Raycaster();
  const DOWN = new T.Vector3(0, -1, 0);
  const worldN = (h) => h.normal ? h.normal.clone().transformDirection(h.object.matrixWorld) : null;
  const sample = (pt) => {
    const q = pt.clone().project(camera);
    if (q.z >= 1) return null;
    const cxp = Math.round((q.x * 0.5 + 0.5) * W), cyp = Math.round((-q.y * 0.5 + 0.5) * H);
    let n = 0, fd = 0, fd0 = 0, dd = 0, mean = 0, clip = 0;
    for (let y = cyp - 4; y <= cyp + 4; y++) for (let x = cxp - 4; x <= cxp + 4; x++) {
      if (x < 2 || y < 2 || x >= W - 2 || y >= H - 2) continue;
      const i = (y * W + x) * 4, la = lum(ON, i);
      if (Math.abs(la - lum(ON, i + 8)) > 20 || Math.abs(la - lum(ON, i - 8)) > 20 ||
          Math.abs(la - lum(ON, i + 8 * W)) > 20 || Math.abs(la - lum(ON, i - 8 * W)) > 20) continue;
      n++; mean += la;
      fd += Math.abs(la - lum(OFF, i));
      fd0 += Math.abs(lum(EXP0, i) - lum(OFF, i));
      dd += Math.abs(la - lum(T55, i));
      if (ON[i] > 251 && ON[i + 1] > 251 && ON[i + 2] > 251) clip++;
    }
    if (!n) return null;
    const row = { px: n, meanL: Math.round(mean / n), clip,
      fieldPct: Math.round(1000 * fd / n / Math.max(mean / n, 1)) / 10,
      dPct: Math.round(1000 * dd / n / Math.max(mean / n, 1)) / 10 };
    if (fd0 > 0.5) row.retention = Math.round(100 * fd / fd0) / 100;
    return row;
  };
  const out = {};
  for (const { name, root } of bodies) {
    const bb = new T.Box3().setFromObject(root);
    const c = bb.getCenter(new T.Vector3());
    const r = { };
    rc.set(new T.Vector3(c.x, bb.max.y + 3, c.z), DOWN);
    const up = rc.intersectObject(root, true).find(h => (worldN(h)?.y ?? 0) > 0.85);
    if (up) r.top = sample(up.point);
    const dir = c.clone().sub(camera.position).normalize();
    rc.set(camera.position.clone(), dir);
    const side = rc.intersectObject(root, true).find(h => {
      const wn = worldN(h); return wn && wn.dot(dir) < -0.25 && wn.y < 0.35;
    });
    if (side) r.flank = sample(side.point);
    out[name] = r;
  }
  shared.uTime.value = t0; renderer.render(scene, camera);
  return { families: out, rig: 'createWater + patchCausticField, placeRock material law',
           uTime: t0 };
}
window.__boulderProbe = probe;

build().catch((e) => {
  document.getElementById('status').textContent = 'ERROR: ' + e.message;
  console.error(e);
});
