// Photogrammetry coral scans, CC0 boulders (rock_09), and scallops.
// Carved verbatim out of main.js (particles.js / fish.js precedent: moved code
// byte-identical; scene, shared, and coralHeads enter createReefLoader as
// factory params).
import * as THREE from 'three';
import { GLTFLoader } from './vendor/GLTFLoader.js';
import { patchCausticField } from './water.js';
import { crand, tuneScanMaterial, heroCoralSlots } from './coral.js';

// ---- photogrammetry coral scans -------------------------------------------
export const CORAL_SCANS = [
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
  { file: 'coral_piece/Spongia_graminea_tampa_SI_CC0_150k.glb', h: 1.9, stand: false,
    // REEF-03 swap batch: CC0 demosponge scan for the LOW-PIECE roles; tint
    // measured 2026-11-20 (pilot/reef03_tint_ab.py, own-silhouette medians).
    // The (12,3) tube-bouquet showpiece keeps the CC-BY source mesh (below).
    tint: [1.268, 1.281, 3.943], places: [
    [-14.0, -9.0, 1.0, 1.0], [-6.0, -24.0, 0.6, 0.8], [19.0, -8.0, 1.8, 0.85],
    [-24.0, -28.0, 2.7, 0.9], [8.0, -24.0, 1.2, 0.8], [-2.0, 8.0, 2.1, 0.75],
    [25.0, 4.0, 0.5, 0.7],
  ] },
  { file: 'coral_piece/coral_piece_small.glb', h: 1.9, stand: false, places: [
    [12.0, 3.0, 2.3, 0.9],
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
    [-2.0, -25.9, 0.6, 1.0], [18.0, -23.0, 2.4, 0.85], [-19.0, -5.0, 1.2, 0.75],
    [6.0, -16.0, 1.6, 0.7],
  ] },
  { file: 'fan_med/fan_coral_med_small.glb', h: 2.6, stand: true, places: [
    // REEF-09 mid + V-72=E far: FanCoralSkin → tracked crossed cutout
    // (assets/cutouts/fan_far_card.glb). Mid: [24,-2]/[-20,12]/[11,-11]
    // measured PASS. Far: [-6,-16]/[-8,-30]/[14,-28] per V-72 option E.
    // Near keep: [3,26] stays the scan.
    { x: 11.0, z: -11.0, yaw: 0.7, sc: 1.0, cutout: true },
    { x: -6.0, z: -16.0, yaw: 2.9, sc: 0.9, cutout: true },
    { x: 24.0, z: -2.0, yaw: 1.5, sc: 0.8, cutout: true },
    { x: -20.0, z: 12.0, yaw: 0.3, sc: 0.85, cutout: true },
    [3.0, 26.0, 1.9, 0.7],
    { x: -8.0, z: -30.0, yaw: 1.3, sc: 0.9, cutout: true },
    { x: 14.0, z: -28.0, yaw: 1.2, sc: 0.85, cutout: true },
  ] },
  { file: 'staghorn/staghorn_coral_small.glb', h: 1.5, stand: false, places: [
    [-12.0, -13.0, 1.1, 1.0], [16.0, -16.0, 2.2, 0.9], [-4.0, 7.0, 0.5, 0.8],
    [27.0, 16.0, 1.8, 0.85], [-27.0, -8.0, 2.6, 0.9], [20.0, -14.0, 0.9, 0.8],
  ] },
  // 2026-11-16: the v2 AI coral sculpts (provenance CREDITS.md). Sizes are
  // measured bounding boxes from the GLBs; placements sit mid-ground and
  // distance, clear of the existing scan spots.
  { file: 'montipora/Montipora_verrilli_auaensis_SI_CC0_150k.glb', h: 1.5, stand: false,
    // REEF-03 swap batch: CC0 scan geometry (name kept; see CREDITS reconciliation);
    // tint measured 2026-11-20 (pilot/reef03_tint_ab.py, own-silhouette medians).
    tint: [0.378, 0.5, 0.512], places: [
    [-15.0, -6.0, 0.8, 1.0], [14.0, 10.0, 2.1, 0.9], [-21.0, 22.0, 1.5, 0.8],
    [7.0, -29.0, 0.4, 0.9], [26.0, -22.0, 2.8, 0.85],
  ] },
  { file: 'pocillopora/pocillopora_coral_v2.glb', h: 0.9, stand: false, places: [
    [-8.0, -12.0, 1.2, 1.0], [18.0, 2.0, 0.5, 0.9], [-14.0, 16.0, 2.4, 0.8],
    [10.0, 26.0, 1.8, 0.75], [-26.0, -12.0, 0.9, 0.85],
  ] },
  { file: 'porites/Porites_compressa_divaricans_SI_CC0_150k.glb', h: 1.5, stand: false,
    // REEF-03 swap batch: CC0 ʻekuʻeku chunk scan (form condition: equidimensional
    // fragment vs the v2 dome — h raised 1.1->1.5, the family ceiling is montipora's
    // 1.5; cluster-per-slot coverage stays the named upgrade). Tint measured
    // 2026-11-20 (pilot/reef03_tint_ab.py, own-silhouette medians).
    tint: [1.478, 1.459, 1.633], places: [
    [-3.0, -16.0, 2.0, 1.0], [23.0, -10.0, 0.7, 0.9], [-18.0, -2.0, 1.1, 0.85],
    [16.0, 21.0, 2.6, 0.8], [-8.0, 29.0, 0.2, 0.7],
  ] },
];

// bake a downloaded GLB's node transforms into its geometry, then normalise
// it: stand it up if it was captured lying down, scale it to the wanted
// height, and centre it on its own footprint
export function normalizeCoral(root, h, stand) {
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

// REEF-09 / V-72 far-cutout route: crossed 8-face alpha card baked from the
// shipped fan_med scan (coverage 1.078/1.129/1.103). Tracked under
// assets/cutouts/ (outside gitignored assets/reef/); sha256 pinned by
// pilot/fan_card_asset_check.py + fixtures/fan_card_asset_v1.txt.
export const FAN_FAR_CARD_URL = '/tools/webgl/assets/cutouts/fan_far_card.glb';
// Shadow law from V-66: alphaTest 0.5 cuts the depth material by silhouette
// (three r187 getDepthMaterial copies alphaMap/alphaTest/map).
export const FAN_CARD_ALPHA_TEST = 0.5;

export function parseCoralPlace(place) {
  if (Array.isArray(place)) {
    return { x: place[0], z: place[1], yaw: place[2], sc: place[3], cutout: !!place[4] };
  }
  return {
    x: place.x, z: place.z, yaw: place.yaw, sc: place.sc,
    cutout: !!place.cutout,
  };
}

export function prepFanCardMaterials(root, shared) {
  root.traverse((o) => {
    if (!o.isMesh) return;
    o.castShadow = true;
    o.receiveShadow = true;
    const mats = Array.isArray(o.material) ? o.material : [o.material];
    for (let i = 0; i < mats.length; i++) {
      if (!mats[i]) continue;
      // Per-instance clone so a mid-fan A/B cannot leak alpha/opacity into
      // another card group (V-72 shadow witness: material_shared_anywhere).
      const m = mats[i].clone();
      m.transparent = true;
      m.alphaTest = FAN_CARD_ALPHA_TEST;
      m.depthWrite = true;
      mats[i] = m;
      patchCausticField(m, shared);
    }
    o.material = Array.isArray(o.material) ? mats : mats[0];
  });
}

export function createReefLoader(scene, shared, coralHeads) {
async function loadCoralScans() {
  const loader = new GLTFLoader();
  window.__reef05HeroScans = [];
  let fanCardRoot = null;
  const needsFanCard = CORAL_SCANS.some((d) =>
    (d.places || []).some((p) => parseCoralPlace(p).cutout));
  if (needsFanCard) {
    try {
      const cardGltf = await new Promise((res, rej) => {
        try { loader.load(FAN_FAR_CARD_URL, res, undefined, rej); }
        catch (e) { rej(e); }
      });
      fanCardRoot = cardGltf.scene;
      // Card is already sized to the scan proxy; do NOT normalizeCoral.
      prepFanCardMaterials(fanCardRoot, shared);
      window.__fanCardUrl = FAN_FAR_CARD_URL;
    } catch (e) {
      console.warn('REEF-09 fan cutout GLB missing:', FAN_FAR_CARD_URL, e);
      fanCardRoot = null;
      window.__fanCardUrl = null;
    }
  }
  for (const def of CORAL_SCANS) {
    let gltf;
    try {
      gltf = await new Promise((res, rej) => {
        try { loader.load('/tools/webgl/assets/reef/coral/' + def.file, res, undefined, rej); }
        catch (e) { rej(e); }
      });
    } catch (e) { console.warn('coral scan missing:', def.file); continue; }
    const root = gltf.scene;
    normalizeCoral(root, def.h, def.stand);
    root.traverse((o) => {
      if (!o.isMesh) return;
      o.castShadow = true;
      o.receiveShadow = true;
      const mats = Array.isArray(o.material) ? o.material : [o.material];
      for (const m of mats) if (m) tuneScanMaterial(m);
      // REEF-04: scanned corals share the sand's caustic light field
      for (const m of mats) if (m) patchCausticField(m, shared);
      // REEF-03 swap law: measured per-family pigment multiplier (see def.tint)
      if (def.tint) for (const m of mats) if (m) {
        m.color.r *= def.tint[0]; m.color.g *= def.tint[1]; m.color.b *= def.tint[2];
      }
    });
    for (const place of def.places) {
      const { x, z, yaw, sc, cutout } = parseCoralPlace(place);
      let g;
      if (cutout) {
        if (!fanCardRoot) {
          // Flag is on, but the GLB is not on disk yet — keep the scan so the
          // tank still boots; probe handle records the miss.
          console.warn('REEF-09 cutout place falls back to scan (card GLB absent)',
            [x, z, yaw, sc]);
          g = root.clone(true);
          g.userData.reef09Cutout = 'fallback-scan';
        } else {
          g = fanCardRoot.clone(true);
          // Fresh material clones per instance (shared-material A/B law).
          prepFanCardMaterials(g, shared);
          g.userData.reef09Cutout = true;
          g.userData.fanCard = true;
          (window.__fanCards || (window.__fanCards = [])).push(g);
          // Attribution group reefFans owned the V-72 far cutouts; keep the
          // same probe handle for hide-one-group runs on this mid slice.
          (window.__reefFans || (window.__reefFans = [])).push(g);
        }
      } else {
        g = root.clone(true);
      }
      g.position.set(x, -8.02, z);
      g.rotation.y = yaw;
      g.scale.setScalar(sc);
      scene.add(g);
      (window.__corals || (window.__corals = [])).push(g);
      window.__reefHeads.push({
        x, z, r: def.h * 0.45 * sc, h: def.h * sc,
        baseY: -8.0, top: -8.0 + def.h * sc,
      });
    }
    // REEF-05 hero-distance bommie slot replacements: attach real credited
    // photogrammetry geometry directly under the bommie mesh so colony id,
    // __corals count (113), shadows, GTAO, de-light, and caustics all carry
    // through identically with zero extra network fetches.
    const family = def.file.split('/')[0];
    for (const slot of heroCoralSlots) {
      if (slot.family !== family || !slot.parent) continue;
      const g = root.clone(true);
      const sc = slot.targetH / def.h;
      const h1 = Math.sin(slot.seed * 12.9898) * 43758.5453;
      const h2 = Math.sin(slot.seed * 78.233) * 43758.5453;
      const f1 = h1 - Math.floor(h1);
      const f2 = h2 - Math.floor(h2);
      g.position.set(slot.localPos[0], slot.localPos[1], slot.localPos[2]);
      g.rotation.set((f1 - 0.5) * 0.08, slot.yaw, (f2 - 0.5) * 0.08);
      g.scale.set(sc * (0.94 + 0.14 * f1), sc, sc * (0.94 + 0.14 * f2));
      g.userData.reef05HeroScan = true;
      g.userData.replacedKit = slot.replacedKit;
      g.userData.scanFamily = family;
      slot.parent.add(g);
      window.__reef05HeroScans.push(g);
    }
  }
}

async function loadReef() {
  window.__reefLoaded = 0;
  // the authored coral clusters are already in the scene; keep their heads in
  // the grazing list and add the photogrammetry heads as they load
  window.__reefHeads = coralHeads.slice();
  // The VIVID REALITY reef capture (reef_scan_clean/_small.glb, ~24 MB) is
  // out of the scene since 15b783c: a shattered cloud of disconnected
  // flakes that read as floating debris. Its old loader downloaded the
  // whole capture and then placed nothing (the spots list was emptied
  // with the retirement) - removed outright so boot stops fetching 24 MB
  // for zero pixels. The reef is the real coral scans + CC0 boulders +
  // the authored kit; if the capture ever earns a comeback it needs new
  // spots, not just the fetch.
  // Poly Haven CC0 boulders scattered at the foot of the heads: rubble
  // aprons that hide the cut bases instead of a second even shelf
  const rockLoader = new GLTFLoader();
  try {
    const rock = await new Promise((res, rej) => { try { rockLoader.load('/tools/webgl/assets/reef/rock_09/rock_09_2k.gltf', res, undefined, rej); } catch (e) { rej(e); } });
    const rocks = [
      [-8, -27, 1.5, 0.4], [-1, -33, 1.2, 1.1], [-13, -20, 1.3, 2.0],
      [10, -22, 1.4, 0.8], [16, -16, 1.1, 1.7], [-19, -14, 1.2, 2.4],
      [-12, -8, 0.9, 0.9], [8, -11, 0.8, 1.5], [-2, -16, 1.0, 2.8],
      [25, -40, 1.6, 0.3], [-30, -41, 1.4, 1.9],
      // small rubble apron in front of the low heads, covering the turquoise
      // cut edge of the photogrammetry shelf
      [-7, -23, 0.55, 1.2], [-4, -24, 0.62, 2.4], [0, -26, 0.58, 0.3],
      [3, -24, 0.60, 1.9], [-16, -16, 0.55, 2.8], [-12, -15, 0.60, 0.7],
      [-18, -12, 0.52, 1.5], [6, -16, 0.58, 2.1], [9, -15, 0.55, 0.6],
      [13, -14, 0.56, 2.6], [17, -12, 0.52, 1.1], [-6, -9, 0.50, 2.2],
      // the mid-ground ridge: the solid CC0 boulders carry the structure the
      // shattered capture cannot
      [-14, -30, 4.6, 0.5], [-6, -34, 2.4, 1.2], [4, -31, 4.2, 2.0],
      [16, -33, 2.2, 0.8], [24, -28, 3.4, 1.7], [-24, -26, 1.9, 2.4],
      [-18, -18, 3.6, 1.1], [12, -26, 2.0, 0.3], [20, -20, 2.8, 2.0],
      [-11, -22, 4.4, 1.4], [8, -17, 1.8, 0.9], [-2, -23.4, 3.2, 1.8],
      [28, -34, 2.6, 0.5], [-30, -20, 3.8, 1.2], [3, -28, 2.1, 2.3],
      [-25, -34, 4.8, 0.9], [26, -24, 1.6, 1.6], [-20, -27, 3.0, 2.2],
      [10, -23, 1.5, 1.2], [30, -28, 2.4, 0.6], [-33, -27, 3.2, 1.7],
      [-1, -10, 0.56, 1.4], [3, -9, 0.52, 0.2], [8, -8, 0.48, 2.9],
      [12, -8, 0.50, 1.0], [-14, -5, 0.48, 2.3], [-9, -5, 0.46, 0.5],
      [18, -20, 0.58, 1.7], [-24, -16, 0.52, 2.0],
    ];
    for (const [x, z, h, yaw] of rocks) {
      const obj = rock.scene.clone(true);
      obj.updateMatrixWorld(true);
      const b = new THREE.Box3().setFromObject(obj);
      const bh = Math.max(b.max.y - b.min.y, 0.001);
      // REEF-01: this scan's local Y is its THIN axis, so scaling purely by
      // h/bh inflated the footprint ~4.4x and fused the ridge into one mass.
      // Keep the authored height; clamp the plan extent to a boulder-like
      // 1.6x height (pricing: 2210->293 u^2 ground, 62->3 overlapping pairs,
      // ridge silhouette unchanged).
      const plan = Math.max(b.max.x - b.min.x, b.max.z - b.min.z);
      const s = h / bh;
      const k = Math.min(1, (1.6 * h) / (plan * s));
      obj.traverse((o) => {
        if (!o.isMesh) return;
        o.castShadow = true;
        o.receiveShadow = true;
        // PSYCHE pass: cool the grey CC0 rock toward teal/violet rubble
        o.material = o.material.clone();
        o.material.color.setRGB(0.95, 1.05, 1.18);
        // REEF-04: boulders catch the same light field as the sand
        patchCausticField(o.material, shared);
      });
      obj.scale.set(s * k, s, s * k);
      obj.position.set(x, -9.0, z);
      obj.rotation.y = yaw;
      scene.add(obj);
      (window.__rocks || (window.__rocks = [])).push(obj);
    }
  } catch (e) { console.warn('rock09 load failed', e); }

  // CC0 scallop shells (Digital Atlas of Ancient Life): one decimated valve,
  // laid face-up and cloned across the sand at varied scale and yaw.
  try {
    const shellLoader = new GLTFLoader();
    const sg = await new Promise((res, rej) => {
      try { shellLoader.load('/tools/webgl/assets/reef/scallop/scallop_small.glb', res, undefined, rej); }
      catch (e) { rej(e); }
    });
    const shell = sg.scene;
    shell.updateMatrixWorld(true);
    const sbox = new THREE.Box3().setFromObject(shell);
    const ctr = sbox.getCenter(new THREE.Vector3());
    const ssz = sbox.getSize(new THREE.Vector3());
    // lay the flattest axis up so the ribbed valve faces the light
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
    // x, z, target width, yaw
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
    const fit = new THREE.Box3().setFromObject(shell);
    const horiz = Math.max(fit.max.x - fit.min.x, fit.max.z - fit.min.z);
    for (const [x, z, w, yaw] of spots) {
      const grp = new THREE.Group();
      grp.add(shell.clone(true));
      grp.position.set(x, -8.05 - Math.random() * 0.08, z);
      grp.rotation.set(crand(-0.10, 0.10), yaw, crand(-0.10, 0.10));
      grp.scale.setScalar(w / horiz);
      scene.add(grp);
    }
  } catch (e) { console.warn('scallop load failed', e); }
  // the real coral scans: the hero colonies, on the sand and on the mounds
  await loadCoralScans();
}

  return {
    CORAL_SCANS,
    FAN_FAR_CARD_URL,
    FAN_CARD_ALPHA_TEST,
    normalizeCoral,
    parseCoralPlace,
    prepFanCardMaterials: (root) => prepFanCardMaterials(root, shared),
    loadCoralScans,
    loadReef,
  };
}
