// The fleet: species/GLB registries, sculpt prep, spawning and the per-frame
// behaviour update. Carved verbatim out of main.js (particles.js precedent:
// moved code byte-identical; page globals enter createFish as factory params).
// The shader that deforms these fish is fish-shader.js and remains the spec.
import * as THREE from 'three';
import { GLTFLoader } from './vendor/GLTFLoader.js';
import { mergeGeometries } from './vendor/BufferGeometryUtils.js';
import { fishMaterial } from './fish-shader.js';

export function createFish(scene, renderer, texLoader, shared, BAKE_ID) {
// ---- the fleet -------------------------------------------------------------
// A living population rather than six fixed fish. Schools of varying size
// spawn just off-screen, cross the tank and leave; the Roku behaviour set
// (schooling, burst-and-glide, curiosity, grazing, fear, dashes) runs on top.
const SPECIES = [
  // bob = whole-body vertical oscillation (shader); tangs read bouncy at 0.026, tuned down
  // 2026-11-16: v2 AI-sculpted fleet. These are per-species GLBs with embedded
  // planar skin + fin_s (COLOR_0 aFish), nose=+Z, so no shared-sculpt skin
  // overrides and no flip/flipU flags are needed.
  // yellow reverted: v2 sculpt had a pinched/holed snout; original yellow tang
  // GLB keeps the bulbous snout.
  { id: 'yellow',   glb: 'yellow_tang',  len: [3.6, 4.2], speed: [1.8, 2.6], group: [3, 6], school: 1.0,  band: [-1.5, 3.5], z: [-4, 10],  graze: 0.45, herb: true, bob: 0.012 },
  { id: 'convict',  glb: 'convict_tang_v2', len: [3.2, 3.9], speed: [1.7, 2.5], group: [2, 5], school: 0.9,  band: [-2.5, 2.5], z: [-7, 8],   graze: 0.40, herb: true, bob: 0.012 },
  // Reverted/held species: the v2 sculpts for these read poorly (achilles
  // top-down/cylindrical, parrot blobby, humu flattened). Using pre-v2 GLBs
  // as placeholders until better assets arrive.
  { id: 'achilles', glb: 'achilles_tang_t04', len: [3.8, 4.6], speed: [1.8, 2.7], group: [1, 3], school: 0.55, band: [0.5, 4.5],  z: [-9, 6],   graze: 0.35, herb: true, bob: 0.012,
    skin: '/tools/fish-3d/build/skins/achilles_tang_skin.png' },
  { id: 'humuhumu', glb: 'humuhumu',     len: [3.2, 3.9], speed: [1.5, 2.2], group: [1, 2], school: 0.2,  band: [-2.5, 1.5], z: [-9, 4],   graze: 0.0,  predator: true, aggr: 0.6, bob: 0.012 }, // APPROVALS 16 (human re-film word 2026-11-22): was the 0.026 default; fish_bob_vs_propulsion measured head-bob/tail-swing 0.87, fleet worst
  { id: 'parrot',   glb: 'parrotfish',   len: [4.4, 5.2], speed: [1.5, 2.2], group: [1, 2], school: 0.15, band: [-3.2, 0.5], z: [-2, 11],  graze: 0.75, herb: true, flipU: true, bob: 0.012 },
  { id: 'moorish',  glb: 'moorish_idol_v3', len: [2.8, 3.4], speed: [1.9, 2.7], group: [1, 2], school: 0.3,  band: [-1.0, 3.2], z: [-5, 9],   graze: 0.5,  herb: true, bob: 0.012 },
  { id: 'raccoon',  glb: 'raccoon', len: [2.9, 3.5], speed: [1.8, 2.5], group: [1, 2], school: 0.35, band: [0.2, 3.4],  z: [-6, 7],   graze: 0.4,  herb: true, bob: 0.012 },
  { id: 'ornate',   glb: 'ornate_butterfly_v2',  len: [2.8, 3.4], speed: [1.8, 2.5], group: [1, 2], school: 0.35, band: [0.4, 3.6],  z: [-6, 6],   graze: 0.4,  herb: true, bob: 0.012 },
  // Reverted off the v2 GLB (fleet-wide skin audit, glb_skin_identity.py): the
  // v2 skin is a red cichlid, not the violet-tailed anthias the sheet/photo carry.
  { id: 'anthias',  glb: 'anthias',     len: [2.2, 2.7], speed: [2.4, 3.4], group: [4, 6], school: 0.85, band: [-0.5, 4.0], z: [-3, 12],  graze: 0.15, bob: 0.010, emis: 0.05, dif: 0xc8c8c8 },
  // LIFE-01 garden eel (creature, not fleet): filmOnly = ?bake= reaches it, live
  // pages never spawn it (filter below + creature spawn is a device-side lane).
  // len = the GLB's 12-unit canonical body; the sway rig stands it vertically.
  { id: 'garden_eel', glb: 'garden_eel', len: [11.9, 11.9], speed: [0, 0], group: [1, 1], school: 0, band: [-12, -10.5], z: [-5, -5], graze: 0, bob: 0, filmOnly: true },
  // LIFE-02 giant moray (creature, not fleet): horizontal crevice-emergence body,
  // rear enters shadow in the source. Same filmOnly law as the eel.
  { id: 'moray', glb: 'moray', len: [11.9, 11.9], speed: [0, 0], group: [1, 1], school: 0, band: [-12, -10.5], z: [-5, -5], graze: 0, bob: 0, filmOnly: true },
  // 2026-11-16 new v2 species (no pre-v2 GLB existed).
  { id: 'pacific_blue_tang', glb: 'pacific_blue_tang_v2', len: [3.4, 4.0], speed: [1.7, 2.5], group: [2, 5], school: 0.7,  band: [-1.0, 3.0], z: [-5, 9],   graze: 0.40, herb: true, bob: 0.012 },
  { id: 'green_chromis',     glb: 'green_chromis_v2',     len: [2.0, 2.5], speed: [2.0, 2.8], group: [4, 8], school: 1.0,  band: [0.0, 3.5], z: [-2, 10],  graze: 0.15, herb: true, bob: 0.010 },
  { id: 'garibaldi_damselfish', glb: 'garibaldi_damselfish_v2', len: [3.0, 3.6], speed: [1.4, 2.0], group: [1, 3], school: 0.2,  band: [-1.5, 2.5], z: [-4, 8],   graze: 0.30, herb: true, bob: 0.010 },
  { id: 'mandarin_fish',     glb: 'mandarin_fish_v2',     len: [1.8, 2.2], speed: [0.8, 1.3], group: [1, 1], school: 0.0,  band: [-3.0, -0.5], z: [-6, 5],  graze: 0.0,  bob: 0.006 },
  { id: 'queen_angelfish',   glb: 'queen_angelfish_v4',   len: [3.2, 3.8], speed: [1.3, 1.9], group: [1, 2], school: 0.15, band: [-1.0, 3.0], z: [-4, 9],   graze: 0.35, herb: true, bob: 0.010 },
  { id: 'hawaiian_sergeant', glb: 'hawaiian_sergeant_v2', len: [2.4, 2.9], speed: [1.6, 2.4], group: [3, 6], school: 0.9,  band: [-0.5, 3.0], z: [-3, 9],   graze: 0.20, herb: true, bob: 0.010 },
  // flip:true here is CORRECTED-BY-NECESSITY, not decoration: main.js's raw-path rule picks the nose by the
  // smaller VERTICAL section, and on this disc-shaped sculpt that margin is only 10% (0.489 vs 0.537) - it
  // chose the caudal fin. Thickness (t:h 0.245 vs 0.482, pilot/raw_nose_anatomy.py) says the head is the other
  // end. Because the raw path derives yaw AND the synthesised s from that same rule, one miss lands twice, and
  // this single flag cancels both. Do not "clean it up": removing it swims this fish tail-first.
  { id: 'butterfly', glb: 'copperband',  len: [3.6, 4.4], speed: [1.8, 2.6], group: [1, 2], school: 0.3,  band: [0.5, 4.2],  z: [-9, 5],   graze: 0.3,  herb: true, flip: true,
    // PLACEHOLDER skin, and load-bearing: the copperband sculpt's material is
    // KHR_materials_pbrSpecularGlossiness, which the vendored GLTFLoader logs
    // "Unknown extension" and drops - so prep.map is NULL and this row is the
    // fish's only texture. Remove it and the butterfly renders 80% near-black
    // (measured 2026-11-11). Real fix is a GLB-side spec-gloss conversion or
    // a dedicated skin round; until then, borrowed-but-plausible butterfly art.
    skin: '/tools/fish-3d/build/skins/ornate_butterfly_skin.png' },
  // 2026-11-12 LOFT REBUILD (the humu playbook): the photogrammetry sculpt is a
  // 22-mesh tile explosion whose baked skin is a failed bake (median lum 0) -
  // every sheet baked from it shattered into 10-17 alpha fragments (the 8.3%-fill
  // "ghost", held out of the tank by speciesHeldOut). The loft body is built
  // from our own reference photo's silhouette (nose=left verified by anatomy:
  // pointed snout + dark eye blob at cx 0.26; prep's thin-end law agrees), and
  // its embedded skin IS the photo - the raccoon-skin override is gone with it.
  // Loft convention: nose +Z, s authored 0-at-nose (COLOR_0) - like moorish,
  // NO flip flag; the old raw-path flip debate died with the raw path.
  { id: 'spotfin',  glb: 'spotfin',     len: [3.0, 3.8], speed: [1.6, 2.3], group: [1, 3], school: 0.25, band: [0.0, 3.0],  z: [-7, 4],   graze: 0.35, herb: true },
  { id: 'saddle',   glb: 'saddle',      len: [3.4, 4.2], speed: [2.2, 3.1], group: [1, 1], school: 0.1,  band: [-3.0, 0.2], z: [-6, 5],   graze: 0.6,  herb: true, bob: 0.012 },
  // flip:true is LOAD-BEARING, measured 2026-11-12: this GLB's skin UV ran
  // backwards along the body (corr(u,z) = -1.00; every other loft fish +1.00)
  // because the skin sidecar declared nose=left while fish_cfg authored the
  // geometry nose=right (the photo's face is at x~0.91, eye+beak blobs 20x
  // denser on the right - puffer_truth.py 2026-11-13). The sidecar is now
  // nose=right and the GLB re-exported from the exporter: corr(u,z)=+1.00,
  // mask registration DIRECT, eye probe s@eye 0.18 OK. Canonical asset -
  // runtime flip REMOVED (it would double-flip the fixed file back). Sheets
  // filmed before this were mirror art (stage-3 FILMED-BACKWARD was right).
  { id: 'puffer',   glb: 'puffer',      len: [2.6, 3.1], speed: [1.1, 1.7], group: [1, 1], school: 0.0,  band: [-3.2, -0.5], z: [-5, 6],  graze: 0.5,  bob: 0.006 },
  // the cleaning-station wrasse: not a grazer (it picks, never dips), solitary,
  // mid-water. Gait values are the family's (Labridae = saddle's documented gait).
  { id: 'cleaner',  glb: 'cleaner',     len: [2.2, 2.8], speed: [2.2, 3.0], group: [1, 1], school: 0.0,  band: [-2.5, 1.5], z: [-4, 6],   bob: 0.012 },
];

const GLB = {
  // decimated WebGL copies (preserve COLOR_0/aFish): 34.8MB/993k->2.13MB/16k.
  // humuhumu_webgl is NOT decimated since 2026-11-12: it is the loft export
  // straight from render_fish.py at grid (150,214) = 8.2MB/72k tris, because
  // decimate_fish.py was measured tearing 16-33% odd-thick-ray shells (the
  // "hollow humu"). Copy = humuhumu.glb, byte-identical.
  yellow_tang: '/tools/fish-3d/build/gltf/yellow_tang_webgl.glb',
  // v0.25.24 PART A: per-species tang shells (the m1 morphs fitted to EACH
  // SPECIES' OWN photo, v0.25.23 lineage). 2026-11-15 ruling: the COLLAPSE-
  // decimated LODs tore the thin dorsal/anal fins (353-397 pinholes vs fleet
  // 0-2, render_holes_probe law) - all three *_webgl files are now UNDECIMATED
  // full-loft exports (lod_fish.py mode none, provenance in lod_provenance.json
  // ids yellowlod26/convictlod26/achilleslod26), humuhumu-rebuild law: no
  // decimation step between mesh and file. Bake source: BAKE_GLB below.
  convict_tang: '/tools/fish-3d/build/gltf/convict_tang_webgl.glb',
  achilles_tang: '/tools/fish-3d/build/gltf/achilles_tang_webgl.glb',
  // VERIFY-23 promotion (2026-11-27): rebuilt watertight multi-part sculpt from
  // the real A. achilles silhouette + pinned skin; separate closed fins,
  // COLOR_0 fin_s 5.30%. Live fleet + bake source both point here.
  achilles_tang_t04: '/tools/fish-3d/build/gltf/achilles_tang_t04.glb',
  humuhumu: '/tools/fish-3d/build/gltf/humuhumu_webgl.glb',
  parrotfish: '/tools/fish-3d/build/gltf/parrotfish.glb',
  // a real sculpt with its own texture, not a lofted photo card
  copperband: '/tools/fish-3d/models/copperband_butterflyfish.glb',
  // 2026-11-12: lofted from our own photo (was the 22-mesh tile-explosion
  // photogrammetry sculpt in models/, a 1.42M-vert merge with a failed skin bake)
  spotfin: '/tools/fish-3d/build/gltf/spotfin.glb',
  // our own loft pipeline sculpt: COLOR_0 aFish + embedded skin (8.9MB full-res)
  moorish: '/tools/fish-3d/build/gltf/moorish_idol.glb',
  // loft-pipeline rest-pose exports (render_fish.py FISH_GLTF) for the rest of
  // the photo-real fleet — same conventions as moorish: nose +Z, embedded skin
  // e91f077 accidentally pointed these five at the fishcore models/ stand-ins
  // (raccoon/ornate = the copperband mesh!); restored - measured 2026-11-09:
  // the models/ puffer films a 6%-fill dark blob, the loft GLB 0.63-0.67.
  raccoon: '/tools/fish-3d/build/gltf/raccoon_butterfly.glb',
  ornate: '/tools/fish-3d/build/gltf/ornate_butterfly.glb',
  saddle: '/tools/fish-3d/build/gltf/saddle_wrasse.glb',
  anthias: '/tools/fish-3d/build/gltf/anthias.glb',
  puffer: '/tools/fish-3d/build/gltf/stripebelly_puffer.glb',
  // the station cleaner: first time this species is in the studio rig at all
  // (its shipped art predates the fleet; provenance in the BOARD claim row)
  cleaner: '/tools/fish-3d/build/gltf/cleaner_wrasse.glb',
  // v2 fleet (2026-11-16): render_fish.py FISH_GLTF exports of the AI v2
  // sculpts with planar skin + fin_s attributes (fish_cfg <species>_v2 rows).
  yellow_tang_v2: '/tools/fish-3d/build/gltf/yellow_tang_v2.glb',
  convict_tang_v2: '/tools/fish-3d/build/gltf/convict_tang_v2.glb',
  achilles_tang_v2: '/tools/fish-3d/build/gltf/achilles_tang_v2.glb',
  moorish_idol_v2: '/tools/fish-3d/build/gltf/moorish_idol_v2.glb',
  moorish_idol_v3: '/tools/fish-3d/build/gltf/moorish_idol_v3.glb',  // v3 skin, film prov 2a47568c
  garden_eel: '/tools/fish-3d/build/gltf/garden_eel.glb',  // LIFE-01 creature loft (filmOnly)
  moray: '/tools/fish-3d/build/gltf/moray.glb',  // LIFE-02 creature loft (filmOnly)
  raccoon_butterfly_v2: '/tools/fish-3d/build/gltf/raccoon_butterfly_v2.glb',
  ornate_butterfly_v2: '/tools/fish-3d/build/gltf/ornate_butterfly_v2.glb',
  humuhumu_v2: '/tools/fish-3d/build/gltf/humuhumu_v2.glb',
  parrotfish_v2: '/tools/fish-3d/build/gltf/parrotfish_v2.glb',
  anthias_v2: '/tools/fish-3d/build/gltf/anthias_v2.glb',
  pacific_blue_tang_v2: '/tools/fish-3d/build/gltf/pacific_blue_tang_v2.glb',
  green_chromis_v2: '/tools/fish-3d/build/gltf/green_chromis_v2.glb',
  garibaldi_damselfish_v2: '/tools/fish-3d/build/gltf/garibaldi_damselfish_v2.glb',
  mandarin_fish_v2: '/tools/fish-3d/build/gltf/mandarin_fish_v2.glb',
  queen_angelfish_v2: '/tools/fish-3d/build/gltf/queen_angelfish_v2.glb',
  queen_angelfish_v3: '/tools/fish-3d/build/gltf/queen_angelfish_v3.glb',
  queen_angelfish_v4: '/tools/fish-3d/build/gltf/queen_angelfish_v4.glb',
  hawaiian_sergeant_v2: '/tools/fish-3d/build/gltf/hawaiian_sergeant_v2.glb',
};

// 2026-11-13 bake-source provenance law: SHEETS must be filmed from the closed
// full-quality loft, not from the decimated live LOD. decimate_fish.py tears
// the tang shell (7% odd thick-rays vs 1% in yellow_tang.glb; the see-through
// the human eye named 2026-11-12), and the film/bake boot path otherwise loads
// exactly what the live scene loads (GLB[spec.glb]). The live LOD policy stays
// SEPARATE - since 2026-11-15 the live tang shells ARE the undecimated lofts
// (see GLB map above), so live and bake source differ only by container.
const BAKE_GLB = {
  // 2026-11-16: bake source follows the live fleet choice for each species.
  // yellow/achilles/parrot/humuhumu reverted to pre-v2 GLBs (snout/shape).
  // Non-v2 species fall back to GLB[spec.glb].
  yellow: '/tools/fish-3d/build/gltf/yellow_tang.glb',
  convict: GLB.convict_tang_v2,
  achilles: GLB.achilles_tang_t04,
  humuhumu: '/tools/fish-3d/build/gltf/humuhumu.glb',
  parrot: '/tools/fish-3d/build/gltf/parrotfish.glb',
  // 2026-11-21: v3 face skin (human-approved 2026-11-16 "v3 skin" verdict),
  // rebuilt from moorish_idol_v2.glb + moorish_idol_v3_skin_tex.png, film-
  // provenance sha 2a47568c. Live fleet and bake source both moved: the v3
  // sheets shipped from exactly these bytes.
  moorish: '/tools/fish-3d/build/gltf/moorish_idol_v3.glb',
  ornate: GLB.ornate_butterfly_v2,
  // anthias reverted off v2 (wrong-fish skin, see SPECIES note + glb_skin_identity.py).
  anthias: GLB.anthias,
  pacific_blue_tang: GLB.pacific_blue_tang_v2,
  green_chromis: GLB.green_chromis_v2,
  garibaldi_damselfish: GLB.garibaldi_damselfish_v2,
  mandarin_fish: GLB.mandarin_fish_v2,
  queen_angelfish: GLB.queen_angelfish_v4,
  hawaiian_sergeant: GLB.hawaiian_sergeant_v2,
};

// v2 fleet bake sources (2026-11-16): ?bake=<species>_v2 loads the v2 GLB
// directly (the GLB map already carries the same paths; BAKE_GLB is checked
// before GLB[spec.glb], and there is no decimated LOD to diverge from yet).
for (const k of Object.keys(GLB)) {
  if (k.endsWith('_v2')) BAKE_GLB[k] = GLB[k];
}

const loader = new GLTFLoader();
const gltfCache = new Map();
const fleet = [];
const schools = new Map();
let schoolSeq = 1;
const MAX_FISH = 18;
const MIN_FISH = 10;
let spawnTimer = 1.0;
let turnoverTimer = 4.5;
const clamp = THREE.MathUtils.clamp;
const rand = (a, b) => a + Math.random() * (b - a);

function loadGLB(url) {
  return new Promise((resolve, reject) => loader.load(url, resolve, undefined, reject));
}

// one preparation per sculpt: centre it, measure it, attach fin_s. The
// pipeline GLBs (baked by render_fish.py) already carry fin_s in COLOR_0 and
// are conventioned nose=+Z. A raw downloaded sculpt carries no such data, so
// it is re-axed here: longest extent -> Z, tallest -> Y, thinnest -> X.
function prepare(gltf) {
  const meshes = [];
  gltf.scene.traverse((o) => { if (o.isMesh) meshes.push(o); });
  if (!meshes.length) throw new Error('no mesh in GLB');
  let src = meshes[0];
  const geo = src.geometry;
  geo.computeBoundingBox();
  const bb0 = geo.boundingBox;
  const col = geo.attributes.color;
  if (!col) {
    // raw sculpt: bake its world transform, then find the body axes.
    // Some downloaded sculpts arrive as a 65532-vertex TILE EXPLOSION (16-bit
    // index splitting): the spotfin butterflyfish is 22 meshes tiling one
    // fish. Taking the first mesh only put a single shard in the tank (the
    // "ghost spotfin": ~500 rendered pixels, 2026-11-10). Merge every mesh.
    let raw;
    if (meshes.length > 1) {
      const parts = meshes.map((o) => {
        o.updateWorldMatrix(true, false);
        const g = o.geometry.clone();
        g.applyMatrix4(o.matrixWorld);
        return g;
      });
      raw = mergeGeometries(parts);
      if (!raw) throw new Error('mergeGeometries failed for ' + meshes.length + ' tiles');
    } else {
      src.updateWorldMatrix(true, false);
      raw = geo.clone();
      raw.applyMatrix4(src.matrixWorld);
    }
    raw.computeBoundingBox();
    const size = raw.boundingBox.getSize(new THREE.Vector3());
    const order = [0, 1, 2].sort((a, b) => size.getComponent(a) - size.getComponent(b));
    // new X = thinnest, new Y = tallest, new Z = longest
    const rows = [order[0], order[1], order[2]];
    const perm = new THREE.Matrix4();
    for (let r = 0; r < 3; r++) {
      for (let c = 0; c < 3; c++) perm.elements[c * 4 + r] = c === rows[r] ? 1 : 0;
    }
    if (perm.determinant() < 0) {
      for (let c = 0; c < 3; c++) perm.elements[c * 4] *= -1;
    }
    raw.applyMatrix4(perm);
    // nose is the end with the smaller vertical cross-section
    raw.computeBoundingBox();
    const bb = raw.boundingBox;
    const p = raw.attributes.position;
    const len0 = bb.max.z - bb.min.z;
    let sMax = 0, sMin = 0, nMax = 0, nMin = 0;
    for (let i = 0; i < p.count; i++) {
      const z = p.getZ(i), y = p.getY(i);
      if (z > bb.max.z - len0 * 0.10) { sMax += y; nMax++; }
      if (z < bb.min.z + len0 * 0.10) { sMin += y; nMin++; }
    }
    const spanMax = nMax ? Math.abs(sMax / nMax - (bb.min.y + bb.max.y) / 2) : 0;
    const spanMin = nMin ? Math.abs(sMin / nMin - (bb.min.y + bb.max.y) / 2) : 0;
    if (spanMax > spanMin) {
      raw.applyMatrix4(new THREE.Matrix4().makeRotationY(Math.PI));
      raw.computeBoundingBox();
    }
    // centre on the body
    const cRaw = raw.boundingBox.getCenter(new THREE.Vector3());
    raw.translate(-cRaw.x, -cRaw.y, -cRaw.z);
    raw.computeBoundingBox();
    const bb1 = raw.boundingBox;
    const len = bb1.max.z - bb1.min.z;
    const pos = raw.attributes.position;
    const aFish = new Float32Array(pos.count * 2);
    for (let i = 0; i < pos.count; i++) {
      aFish[i * 2] = 0;
      // nose is +Z, so s grows toward the tail at -Z
      aFish[i * 2 + 1] = (bb1.max.z - pos.getZ(i)) / len;
    }
    raw.setAttribute('aFish', new THREE.BufferAttribute(aFish, 2));
    return {
      geo: raw,
      map: src.material && src.material.map ? src.material.map : null,
      base: src.material || null,
      raw: true,
      len,
    };
  }
  // the exporter packs two values per vertex into COLOR_0:
  //   r = "this vertex is fin geometry", g = "how far along the body it is"
  const aFish = new Float32Array(col.count * 2);
  for (let i = 0; i < col.count; i++) {
    aFish[i * 2] = col.getX(i);
    aFish[i * 2 + 1] = col.getY(i);
  }
  geo.setAttribute('aFish', new THREE.BufferAttribute(aFish, 2));
  // centre on the body so rotation and the shader pivot are about the fish,
  // not about whatever corner the sculptor left it at
  const c = bb0.getCenter(new THREE.Vector3());
  geo.translate(-c.x, -c.y, -c.z);
  geo.computeBoundingBox();
  return {
    geo,
    map: src.material && src.material.map ? src.material.map : null,
    len: geo.boundingBox.max.z - geo.boundingBox.min.z,
  };
}


function makeFish(spec, prep, o) {
  const uniforms = {
    uPhase: { value: Math.random() },
    uPivot: { value: new THREE.Vector3(0, 0, 0) },
    uLen: { value: prep.len },
    // tailbeat amplitude follows the fish's speed: a hovering fish barely
    // moves its tail, a cruising or fleeing one beats hard
    uAmp: { value: 1.0 },
    // whole-body vertical bob (tangs felt bouncy at 0.026)
    uBob: { value: spec.bob != null ? spec.bob : 0.026 },
    // live speed, so the shader can flutter the fins harder in a dash
    uSpd: { value: 1.0 },
  };
  let skin = prep.map;
  if (spec.skin && texLoader) {
    // A declared species skin OVERRIDES the GLB's embedded map: the tang
    // family shares one sculpt (glb: 'yellow_tang') and each species wears
    // its own skin file. The old guard was `&& !prep.map`, but the shared
    // tang GLB carries its embedded yellow skin - so convict and achilles
    // silently swam as yellow tangs ever since their rows were added
    // (stage-7 render bands caught it: both rendered 98% yellow against
    // 21% / 0% in their own refs, 2026-11-10; species with no map at all -
    // spec-gloss sculpts - were the only ones the old guard served).
    skin = texLoader.load(spec.skin);
    skin.colorSpace = THREE.SRGBColorSpace;
    skin.anisotropy = renderer.capabilities.getMaxAnisotropy();
  }
  if (spec.flipU && skin) {
    // parrot skin is labelled nose=left but the photo is nose-right, so the
    // export mapped u back-to-front and the eye landed on the tail
    skin.wrapS = THREE.RepeatWrapping;
    skin.repeat.x = -1;
    skin.offset.x = 1;
  }
  let mat;
  if (skin && prep.raw && prep.base) {
    // raw sculpt: use fishMaterial with the GLB's texture so injectFishShader
    // works on a MeshPhysicalMaterial base. Lights are added in bake mode.
    // `skin`, not `prep.map`: a raw sculpt may still be given a declared
    // species skin (same override law as above; the fish material needs the
    // texture assigned through fishMaterial so the shader's vMapUv exists).
    mat = fishMaterial(skin, uniforms, !!spec.flip, shared, BAKE_ID, spec.emis, spec.dif);
  } else if (skin) {
    mat = fishMaterial(skin, uniforms, !!spec.flip, shared, BAKE_ID, spec.emis, spec.dif);
  } else {
    // no texture or material available: use a white default so the fish
    // isn't black. Swim deformation still applies via injectFishShader.
    const canvas = document.createElement('canvas');
    canvas.width = 4; canvas.height = 4;
    const ctx = canvas.getContext('2d');
    ctx.fillStyle = '#ffffff';
    ctx.fillRect(0, 0, 4, 4);
    const t = new THREE.Texture(canvas);
    t.needsUpdate = true;
    mat = fishMaterial(t, uniforms, !!spec.flip, shared, BAKE_ID, spec.emis, spec.dif);
  }
  // (2026-11-11: the cc/si/emis material overrides added earlier this session
  // were a misread of moorish's flipped-V atlas - removed once the real fault
  // was measured. If a future fish genuinely needs a per-species material,
  // re-derive it from stage-7 numbers, not from a flat-render symptom.)
  const mesh = new THREE.Mesh(prep.geo, mat);
  mesh.castShadow = !BAKE_ID;
  const baseScale = o.len / prep.len;
  if (spec.shapeScale) {
    mesh.scale.set(baseScale * spec.shapeScale[0], baseScale * spec.shapeScale[1], baseScale * spec.shapeScale[2]);
  } else {
    mesh.scale.setScalar(baseScale);
  }
  // local nose is +Z; yaw turns +Z onto the heading (flipped species differ)
  mesh.rotation.order = 'YXZ';
  mesh.rotation.y = Math.atan2(o.dir, 0) + (spec.flip ? Math.PI : 0);
  mesh.position.set(o.x, o.y, o.z);
  scene.add(mesh);
  return {
    mesh, uniforms, spec, school: o.school, flip: !!spec.flip,
    len: o.len,
    phase: uniforms.uPhase.value,
    pos: new THREE.Vector3(o.x, o.y, o.z),
    vel: new THREE.Vector3(o.dir * o.cruise, 0, 0),
    dir: o.dir,
    cruise: o.cruise,
    speed: o.cruise,
    yT: o.y, zT: o.z,
    targetT: rand(1, 6),
    spdPh: Math.random() * 6.2832,
    wobPh: Math.random() * 6.2832,
    bank: 0, pitch: 0, turnRate: 0, turnDir: 0,
    gliding: false, burstT: rand(1, 4),
    // behaviour: cruise -> graze a coral head -> hover/peck -> cruise
    mode: 'cruise', decideT: rand(2, 9), modeT: 0,
    pauseT: 0, graze: null,
    fear: 0, fearX: 0, fearZ: 0,
    dashT: 0, dashCD: rand(10, 26), dashTarget: null,
    tmp: new THREE.Vector3(), tmp2: new THREE.Vector3(),
  };
}

function spawnSchool(spec, atEdge, maxN) {
  const prep = gltfCache.get(spec.glb);
  if (!prep) return 0;
  const room = MAX_FISH - fleet.length;
  if (room <= 0) return 0;
  let n = Math.floor(rand(spec.group[0], spec.group[1] + 0.999));
  n = Math.min(n, room);
  if (maxN !== undefined && maxN !== null) n = Math.min(n, maxN);
  if (n < 1) return 0;
  const dir = Math.random() < 0.5 ? 1 : -1;
  const cruise = rand(spec.speed[0], spec.speed[1]);
  const y0 = rand(spec.band[0], spec.band[1]);
  const z0 = rand(spec.z[0], spec.z[1]);
  const lenBase = rand(spec.len[0], spec.len[1]);
  const school = {
    id: 's' + (schoolSeq++), spec, dir, cruise,
    cx: 0, cy: 0, cz: 0, vx: 0, vy: 0, vz: 0, n: 0,
  };
  schools.set(school.id, school);
  // enter from just outside the camera, or seeded inside for the first look
  const x0 = atEdge
    ? -dir * rand(24, 29)
    : ((((schoolSeq - 1) * 7) % 11) - 5) * 4.2 + rand(-1.0, 1.0);
  for (let i = 0; i < n; i++) {
    const len = lenBase * rand(0.88, 1.12);
    const y = clamp(y0 + rand(-2.0, 2.0), -4.7, 5.0);
    const z = clamp(z0 + rand(-2.6, 2.6), spec.z[0] - 3, spec.z[1] + 3);
    const x = atEdge
      ? x0 - dir * i * (lenBase * 0.95 + 0.5)
      : x0 + rand(-3.5, 3.5);
    fleet.push(makeFish(spec, prep, {
      len, x, y, z, dir, cruise: cruise * rand(0.90, 1.10), school,
    }));
  }
  return n;
}

const __v71Vdir = new THREE.Vector3();
function schoolSpacingConstraint() {
  // V-71 floors: (a) 3D floor — force separation alone could never hold 1.0 BL,
  // the convoy equilibrium sits below it (tmp/v71/convoy_equilibrium.py; measured
  // 0.77/0.63 pre-fix); (b) LATERAL floor, candidate #2 — a 3D floor alone still
  // fuses (43.7-67%, tmp/v71/natural_v13_*): separation spent along the sight
  // line projects to 0.0 fish-widths. Pairs near enough to collide on screen are
  // also floored IN THE VIEW PLANE, orthogonal to the live camera axis.
  let vx = 0, vy = 0, vz = 1;
  if (window.__camera) {
    window.__camera.getWorldDirection(__v71Vdir);
    vx = __v71Vdir.x; vy = __v71Vdir.y; vz = __v71Vdir.z;
  }
  for (let i = 0; i < fleet.length; i++) {
    const a = fleet[i], sa = a.school;
    if (!sa) continue;
    for (let j = i + 1; j < fleet.length; j++) {
      const b = fleet[j];
      if (b.school !== sa) continue;
      let dx = b.pos.x - a.pos.x, dy = b.pos.y - a.pos.y, dz = b.pos.z - a.pos.z;
      const minD = Math.max(a.len, b.len) * 1.0;
      let d2 = dx * dx + dy * dy + dz * dz;
      if (d2 < minD * minD) {                       // (a) 3D floor
        if (d2 < 1e-8) { dx = minD; dy = 0; dz = 0; d2 = minD * minD; }
        const d = Math.sqrt(d2);
        const corr = (minD - d) * 0.5;
        const nx = dx / d, ny = dy / d, nz = dz / d;
        a.pos.x -= nx * corr; a.pos.z -= nz * corr;
        b.pos.x += nx * corr; b.pos.z += nz * corr;
        a.pos.y = clamp(a.pos.y - ny * corr * 0.4, -4.8, 5.0);
        b.pos.y = clamp(b.pos.y + ny * corr * 0.4, -4.8, 5.0);
        dx = b.pos.x - a.pos.x; dy = b.pos.y - a.pos.y; dz = b.pos.z - a.pos.z;
      }
      // (b) the lateral floor — every pair, EVERY frame, including pairs the 3D floor just
      // touched. (Real-JS sim tmp/v71/candidate2_sim.mjs: as an else-branch to (a) it was
      // starved — depth-stacked pairs pushed to exactly the 3D floor re-entered (a) every
      // frame and never reached this check. The Python model avoided this with two passes.)
      {
        const dd = dx * vx + dy * vy + dz * vz;
        let lx = dx - vx * dd, ly = dy - vy * dd, lz = dz - vz * dd;
        let l2 = lx * lx + ly * ly + lz * lz;
        if (l2 >= minD * minD) continue;
        let l = Math.sqrt(l2);
        let nx, ny, nz;
        if (l2 < 0.0625 * minD * minD) {
          // Near-stacked on the sight line: l is noise and its direction points the push
          // nearly anywhere (CPU sim tmp/v71/candidate2_sim.mjs measured: the noise push
          // went vertical, the y-band clamp ate it, and the pair stayed at lateral 0.02 BL
          // forever — the exact stuck state this floor exists to break). Push instead along
          // a deterministic view-plane horizontal axis, parity-decided per pair.
          let fx = -vz, fy = 0, fz = vx;
          if (fx * fx + fz * fz < 1e-6) { fx = 0; fy = vz; fz = -vy; }
          const fn = Math.sqrt(fx * fx + fy * fy + fz * fz) || 1;
          const s = ((i + j) % 2 === 0) ? 1 : -1;
          l = Math.max(l, 0.25 * minD);
          nx = s * fx / fn; ny = s * fy / fn; nz = s * fz / fn;
        } else {
          nx = lx / l; ny = ly / l; nz = lz / l;
        }
        const corr = (minD - l) * 0.5;
        a.pos.x -= nx * corr; a.pos.z -= nz * corr;
        b.pos.x += nx * corr; b.pos.z += nz * corr;
        a.pos.y = clamp(a.pos.y - ny * corr * 0.4, -4.8, 5.0);
        b.pos.y = clamp(b.pos.y + ny * corr * 0.4, -4.8, 5.0);
      }
    }
  }
}

// Cross-school / cross-species body spacing: V-71's floor above separates members
// of one school only. Neighbouring schools otherwise pass straight through each
// other along the sight line (soft 0.38*(lenA+lenB) steering force never holds a
// gap). Gentle positional pass on cross-school pairs ONLY, leaving same-school
// floors and x exit progression alone.
const __fleetCSpaceVdir = new THREE.Vector3();
const __fcsVA = new THREE.Vector3(), __fcsVB = new THREE.Vector3();
const __fcsR = new THREE.Vector3(), __fcsU = new THREE.Vector3();
function fleetBodySpacingConstraint() {
  const cam = (typeof window !== 'undefined' && window.__camera) ? window.__camera : null;
  let vdx = 0, vdy = 0, vdz = -1;
  if (cam) {
    const v = cam.getWorldDirection(__fleetCSpaceVdir);
    vdx = v.x; vdy = v.y; vdz = v.z;
  }
  if (cam) {
    cam.updateMatrixWorld(true);
    __fcsR.setFromMatrixColumn(cam.matrixWorld, 0).normalize();
    __fcsU.setFromMatrixColumn(cam.matrixWorld, 1).normalize();
  }
  for (let i = 0; i < fleet.length; i++) {
    const a = fleet[i];
    for (let j = i + 1; j < fleet.length; j++) {
      const b = fleet[j];
      if (a.school === b.school) continue;
      const maxL = Math.max(a.len, b.len);
      // (1) 3D body-centre floor 0.95 BL (bodies never pass through each other)
      const minD = maxL * 0.95;
      let dx = b.pos.x - a.pos.x, dy = b.pos.y - a.pos.y, dz = b.pos.z - a.pos.z;
      const d2 = dx * dx + dy * dy + dz * dz;
      if (d2 < minD * minD) {
        let nx, ny, nz, d = Math.sqrt(d2);
        if (d < 1e-4) {
          const s = ((i + j) % 2) ? 1 : -1;
          nx = s; ny = 0.2; nz = 0.4;
          const ul = Math.hypot(nx, ny, nz); nx /= ul; ny /= ul; nz /= ul;
          d = 0;
        } else {
          nx = dx / d; ny = dy / d; nz = dz / d;
        }
        const corr = (minD - d) * 0.25;
        a.pos.x -= nx * corr * 0.5; b.pos.x += nx * corr * 0.5;
        a.pos.y = clamp(a.pos.y - ny * corr * 0.8, -4.8, 5.0);
        b.pos.y = clamp(b.pos.y + ny * corr * 0.8, -4.8, 5.0);
        a.pos.z -= nz * corr; b.pos.z += nz * corr;
      }
      if (!cam) continue;
      // (2) image-plane floor in perspective-normalized screen units (x/depth, y/depth):
      // separates near and far fish by screen angle, 0.80 of larger projected BL
      __fcsVA.copy(a.pos).applyMatrix4(cam.matrixWorldInverse);
      __fcsVB.copy(b.pos).applyMatrix4(cam.matrixWorldInverse);
      const depA = Math.max(0.5, -__fcsVA.z), depB = Math.max(0.5, -__fcsVB.z);
      const aNx = __fcsVA.x / depA, aNy = __fcsVA.y / depA;
      const bNx = __fcsVB.x / depB, bNy = __fcsVB.y / depB;
      const minN = 0.62 * Math.max(a.len / depA, b.len / depB);
      const dxn = bNx - aNx, dyn = bNy - aNy;
      const dn2 = dxn * dxn + dyn * dyn;
      if (dn2 < minN * minN) {
        let uxN, uyN, dn = Math.sqrt(dn2);
        if (dn < 0.1 * minN) {
          const s = ((i + j) % 2) ? 1 : -1;
          uxN = 0.86 * s; uyN = 0.5;
          const ul = Math.hypot(uxN, uyN); uxN /= ul; uyN /= ul;
          dn = 0.1 * minN;
        } else {
          uxN = dxn / dn; uyN = dyn / dn;
        }
        const shiftN = (minN - dn) * 0.22;
        const pwx = uxN * __fcsR.x + uyN * __fcsU.x;
        const pwy = uxN * __fcsR.y + uyN * __fcsU.y;
        const pwz = uxN * __fcsR.z + uyN * __fcsU.z;
        const swA = shiftN * depA, swB = shiftN * depB;
        a.pos.x -= pwx * swA * 0.35; b.pos.x += pwx * swB * 0.35;
        a.pos.y = clamp(a.pos.y - pwy * swA, -4.8, 5.0);
        b.pos.y = clamp(b.pos.y + pwy * swB, -4.8, 5.0);
        a.pos.z -= pwz * swA; b.pos.z += pwz * swB;
      }
    }
  }
}

  const fish = { SPECIES, GLB, BAKE_GLB, gltfCache, loadGLB, prepare, makeFish, spawnSchool,
                 fleet, schools };
  fish.update = (dt, elapsedTime) => {
    schoolSpacingConstraint();
    fleetBodySpacingConstraint();
    // school averages for cohesion + alignment
    for (const s of schools.values()) { s.n = 0; s.cx = 0; s.cy = 0; s.cz = 0; s.vx = 0; s.vy = 0; s.vz = 0; }
    for (const f of fleet) {
      const s = f.school;
      if (!s) continue;
      s.n++; s.cx += f.pos.x; s.cy += f.pos.y; s.cz += f.pos.z;
      s.vx += f.vel.x; s.vy += f.vel.y; s.vz += f.vel.z;
    }
    for (const s of schools.values()) {
      if (!s.n) continue;
      s.cx /= s.n; s.cy /= s.n; s.cz /= s.n;
      s.vx /= s.n; s.vy /= s.n; s.vz /= s.n;
    }

    const heads = window.__reefHeads || [];

    for (let i = fleet.length - 1; i >= 0; i--) {
      const f = fleet[i];
      // burst-and-glide: the cruise speed breathes on a slow sine, and the
      // tailbeat follows the speed it produces (Roku v0.24.1)
      f.spdPh += dt * 0.62;
      if (f.spdPh > 6.2832) f.spdPh -= 6.2832;
      const cruise = f.cruise * (0.84 + 0.26 * Math.sin(f.spdPh));
      const spd = Math.hypot(f.vel.x, f.vel.z) + Math.abs(f.vel.y);
      // a reef fish beats its tail about once a second at cruise; the beat
      // quickens in a chase and all but stops while hovering
      f.phase = (f.phase + dt * (0.52 + 0.20 * Math.min(spd, 4))) % 1.0;
      f.uniforms.uPhase.value = f.phase;
      f.uniforms.uAmp.value = clamp(0.45 + spd * 0.30, 0.45, 1.45);
      f.uniforms.uSpd.value = spd;

      if (f.fear > 0) f.fear = Math.max(0, f.fear - dt * 0.55);
      if (f.dashT > 0) {
        f.dashT -= dt;
        if (f.dashT <= 0) { f.dashTarget = null; f.dashCD = rand(16, 34); }
      }

      // curiosity: short hover pauses while cruising
      if (f.pauseT > 0) f.pauseT -= dt;
      else if (f.fear < 0.05 && f.mode === 'cruise' && Math.random() < dt * 0.035) f.pauseT = rand(1.0, 2.6);

      // predators make the occasional short chase at a smaller fish
      if (f.spec.predator && f.dashT <= 0 && f.dashCD > 0) {
        f.dashCD -= dt;
        if (f.dashCD <= 0) {
          let best = null, bd = 18;
          for (const o of fleet) {
            if (o === f || o.len > f.len * 0.95) continue;
            const dx = o.pos.x - f.pos.x, dz = o.pos.z - f.pos.z;
            const d = Math.hypot(dx, dz);
            if (d < bd && dx * f.dir > -4) { bd = d; best = o; }
          }
          if (best) {
            f.dashT = rand(1.0, 1.6);
            f.dashTarget = best;
            best.fear = 1.0;
            best.fearX = Math.sign(best.pos.x - f.pos.x) || 1;
            best.fearZ = Math.sign(best.pos.z - f.pos.z) || 0;
            // the prey's school scatters with it
            for (const o of fleet) {
              if (o !== f && o !== best && o.school === best.school) {
                o.fear = Math.max(o.fear, 0.7);
                o.fearX = Math.sign(o.pos.x - f.pos.x) || 1;
                o.fearZ = Math.sign(o.pos.z - f.pos.z) || 0;
              }
            }
          } else {
            f.dashCD = rand(6, 14);
          }
        }
      }

      // grazing: herbivores drop onto a coral head now and then
      f.decideT -= dt;
      if (f.mode === 'cruise' && f.decideT <= 0) {
        if (f.spec.herb && heads.length && f.fear < 0.1 && Math.random() < f.spec.graze) {
          const h = heads[(Math.random() * heads.length) | 0];
          const a = Math.random() * Math.PI * 2;
          const rr = h.r * 1.05;
          f.graze = {
            h,
            x: h.x + Math.cos(a) * rr,
            y: clamp(h.baseY + h.h * rand(0.35, 0.7), -6.3, -1.4),
            z: h.z + Math.sin(a) * rr,
          };
          f.mode = 'graze';
          f.modeT = 16;
        } else {
          f.decideT = rand(5, 12);
        }
      }
      if (f.mode !== 'cruise') f.modeT -= dt;

      // wander targets inside the species depth band
      if (f.mode === 'cruise') {
        f.targetT -= dt;
        if (f.targetT <= 0) {
          f.yT = clamp(rand(f.spec.band[0], f.spec.band[1]), -4.6, 5);
          f.zT = clamp(rand(f.spec.z[0], f.spec.z[1]), -36, 12);
          f.targetT = rand(4, 9);
        }
      }

      const desired = f.tmp2.set(0, 0, 0);
      let dist = 0;
      if (f.mode === 'cruise') {
        // carry on across the tank with a smooth bounded heading wander (curved
        // 3D paths instead of locked broadside rails) and gentle depth pull
        const yawOff = 0.75 * Math.sin(elapsedTime * 0.60 + f.wobPh) + 0.22 * Math.sin(elapsedTime * 1.35 + f.wobPh * 2.3);
        const hx = f.dir * Math.cos(yawOff);
        const hz = -f.dir * Math.sin(yawOff);
        desired.set(hx * cruise, (f.yT - f.pos.y) * 0.32, hz * cruise + (f.zT - f.pos.z) * 0.22);
        const wv = elapsedTime * 0.36 + f.wobPh;
        desired.z += Math.sin(wv) * f.speed * 0.12;
        desired.y += Math.sin(wv * 0.83 + 1.7) * f.speed * 0.16;
        if (f.pauseT > 0) desired.multiplyScalar(0.3);
      } else {
        const toT = f.tmp.set(f.graze.x - f.pos.x, f.graze.y - f.pos.y, f.graze.z - f.pos.z);
        dist = toT.length();
        toT.normalize();
        desired.copy(toT).multiplyScalar(f.mode === 'graze' ? f.speed * cruise * 0.55 : 0);
      }

      if (f.mode === 'graze' && dist < 2.2) { f.mode = 'hover'; f.modeT = rand(2.5, 6); }
      if (f.mode === 'graze' && f.modeT <= 0) { f.mode = 'cruise'; f.decideT = rand(5, 10); f.targetT = 0; }
      if (f.mode === 'hover' && f.modeT <= 0) { f.mode = 'cruise'; f.decideT = rand(6, 12); f.targetT = 0; }
      if (f.mode === 'hover') {
        desired.x = Math.cos(elapsedTime * 0.6 + f.phase * 6.28) * 0.14;
        desired.z = Math.sin(elapsedTime * 0.6 + f.phase * 6.28) * 0.14;
        desired.y = Math.sin(elapsedTime * 1.5 + f.phase * 6.28) * 0.08;
      }

      // schooling: a gentle pull toward the school's centre and heading,
      // plus hard separation. The pull has to stay weak or a school
      // collapses into one clump instead of travelling as a loose group.
      const s = f.school;
      if (s && s.n > 1 && f.mode === 'cruise' && f.pauseT <= 0) {
        const c = f.spec.school;
        desired.x += ((s.cx - f.pos.x) * 0.10 + (s.vx - f.vel.x) * 0.22) * c;
        desired.y += ((s.cy - f.pos.y) * 0.10 + (s.vy - f.vel.y) * 0.22) * c;
        desired.z += ((s.cz - f.pos.z) * 0.10 + (s.vz - f.vel.z) * 0.22) * c;
      }
      // separation from every neighbour, school or not
      for (const o of fleet) {
        if (o === f) continue;
        const dx = f.pos.x - o.pos.x;
        const dy = f.pos.y - o.pos.y;
        const dz = f.pos.z - o.pos.z;
        const d2 = dx * dx + dy * dy + dz * dz;
        const minD = (o.school === f.school) ? f.len * 1.0 : (f.len + o.len) * 0.50;
        if (d2 > 1e-4 && d2 < minD * minD) {
          const d = Math.sqrt(d2);
          const push = (1 - d / minD) * f.speed * 1.4;
          desired.x += dx / d * push;
          desired.y += dy / d * push * 0.4;
          desired.z += dz / d * push;
        }
      }

      // fear: burst away from the predator, then settle
      if (f.fear > 0.02) {
        desired.x += f.fearX * f.speed * 1.6 * f.fear;
        desired.z += f.fearZ * f.speed * 1.6 * f.fear;
        desired.y += (Math.random() - 0.5) * f.speed * 0.3 * f.fear;
      }

      // dashers steer hard at the target
      if (f.dashT > 0 && f.dashTarget) {
        const t = f.dashTarget;
        const dx = t.pos.x - f.pos.x, dy = t.pos.y - f.pos.y, dz = t.pos.z - f.pos.z;
        const d = Math.hypot(dx, dy, dz) + 1;
        desired.set(dx / d * f.speed * 2.4, dy / d * f.speed * 2.4, dz / d * f.speed * 2.4);
      }

      // reef avoidance (skip the head being grazed)
      for (const h of heads) {
        if (f.graze && h === f.graze.h && f.mode !== 'cruise') continue;
        if (f.pos.y > h.top + 1.2) continue;
        const dx = f.pos.x - h.x;
        const dz = f.pos.z - h.z;
        const d = Math.hypot(dx, dz);
        const rr = h.r * 0.85 + 1.8;
        if (d < rr) {
          const push = 1 - d / rr;
          desired.x += (dx / Math.max(d, 0.4)) * f.speed * 1.1 * push;
          desired.z += (dz / Math.max(d, 0.4)) * f.speed * 1.1 * push;
          if (f.pos.y < h.top - 0.5) desired.y += f.speed * 0.4 * push;
        }
      }

      // steer: a slower lerp for wide arcs, a hard one for a chase
      if (f.leaving && f.dashT <= 0) {
        f.pauseT = 0;
        const yl = 0.42 * Math.sin(elapsedTime * 0.48 + f.wobPh);
        desired.set(f.dir * Math.cos(yl) * f.cruise * 1.08, -f.pos.y * 0.1, -f.dir * Math.sin(yl) * f.cruise * 1.05 - f.pos.z * 0.06);
      }
      const steer = f.dashT > 0 ? 3.5 : (f.mode === 'hover' ? 3.0 : 1.35);
      f.vel.lerp(desired, Math.min(1, dt * steer));

      // speed cap: scared and dashing fish move much faster
      let maxV = f.speed * (1.5 + 1.3 * f.fear);
      if (f.dashT > 0) maxV = f.speed * 2.4;
      const vm = f.vel.length();
      if (vm > maxV) f.vel.multiplyScalar(maxV / vm);

      f.pos.addScaledVector(f.vel, dt);
      f.pos.y = clamp(f.pos.y, -4.8, 5.0);
      f.pos.z = clamp(f.pos.z, -38, 12.5);

      // face the coral while hovering, otherwise face travel
      const speed = Math.max(f.vel.length(), 0.001);
      let yaw;
      if (f.mode === 'hover' && f.graze) {
        yaw = Math.atan2(f.graze.h.x - f.pos.x, f.graze.h.z - f.pos.z) + (f.flip ? Math.PI : 0);
      } else {
        yaw = Math.atan2(f.vel.x, f.vel.z) + (f.flip ? Math.PI : 0);
      }
      // a shallow S-sway on top of the path, stronger at speed
      yaw += Math.sin(f.phase * Math.PI * 2) * (0.025 + 0.012 * Math.min(speed, 3));
      let d = yaw - f.mesh.rotation.y;
      while (d > Math.PI) d -= Math.PI * 2;
      while (d < -Math.PI) d += Math.PI * 2;
      // The nose leads the arc a little, the way a fish's head swings into a turn
      // first - but it must be FADED by the remaining error, not just clamped. lead
      // is driven by this filter's own turnRate, so near the antipode the filter
      // saturates, turnRate swings +-7 rad/s on alternate frames, and lead hits its
      // +-0.30 rad (17 deg) stop and flips sign every frame - a feedback loop that
      // drags the target straight back across the wrap. Measured on a moorish pinned
      // 2.7 s at ~170 deg while driving 1.46x cruise: 413 lead flips in 448 frames,
      // wider authority than the antipode latch band below, so the latch alone could
      // never win. Fading by (1 - |d|/pi) keeps the effect where it is meant to show
      // (finishing a turn) and removes it entirely where it is poison (dead astern).
      const lead = clamp(f.turnRate * 0.075, -0.30, 0.30) * (1 - Math.min(Math.abs(d) / Math.PI, 1));
      d += lead;
      while (d > Math.PI) d -= Math.PI * 2;
      while (d < -Math.PI) d += Math.PI * 2;
      // Dead astern, the two ways round are equidistant, so the SIGN of d is chosen
      // by float noise - and the swim sway added above re-crosses that boundary
      // twice per beat. The lerp below then steps left/right/left/right forever: the
      // fish keeps driving straight ahead at cruise speed with its body spun 180
      // degrees, which is exactly what "that fish swims backwards" looks like. Latch
      // a direction while near the antipode and release it once the turn is won.
      // Only the sign is pinned, so no frame's step size changes and the banked-turn
      // term downstream never sees a jerk. Band is 0.3 rad, just past lead's full
      // 0.30 authority, so the two cannot overlap.
      if (Math.abs(Math.abs(d) - Math.PI) < 0.3) {
        if (!f.turnDir) f.turnDir = d >= 0 ? 1 : -1;
        d = f.turnDir * Math.abs(d);
      } else if (Math.abs(d) < 1.0) {
        f.turnDir = 0;
      }
      const prevYaw = f.mesh.rotation.y;
      f.mesh.rotation.y += d * Math.min(1, dt * (f.dashT > 0 ? 6 : 2.6));
      f.turnRate = (f.mesh.rotation.y - prevYaw) / Math.max(dt, 0.001);
      // banked turn: a fish carves into a turn like a motorcycle, and leans
      // more the faster it goes - the bank angle tracks v * omega (turn rate
      // times speed), not the turn rate alone. Slow drifts barely tilt; a
      // hard turn in a dash rolls the whole body into the arc.
      const bankT = clamp(-f.turnRate * (0.18 + 0.10 * speed), -0.55, 0.55);
      f.bank += (bankT - f.bank) * Math.min(1, dt * 6.0);
      f.mesh.rotation.z = f.bank;
      const pitchT = (f.mode === 'hover' || f.mode === 'graze')
        ? 0.05 + 0.05 * Math.sin(elapsedTime * 2.1 + f.phase * 6.28)
        : clamp(-Math.asin(clamp(f.vel.y / speed, -1, 1)) * 0.55, -0.38, 0.38);
      f.pitch += (pitchT - f.pitch) * Math.min(1, dt * 5.0);
      f.mesh.rotation.x = f.pitch;
      f.mesh.position.copy(f.pos);
      // pecking: short forward lunges at the coral while hovering
      if (f.mode === 'hover' && f.graze) {
        const ph = (elapsedTime * 1.35 + f.wobPh) % 1;
        const lunge = Math.pow(Math.max(0, Math.sin(ph * Math.PI * 2)), 8) * 0.30;
        const dx = f.graze.h.x - f.pos.x, dz = f.graze.h.z - f.pos.z;
        const dl = Math.hypot(dx, dz) || 1;
        f.mesh.position.x += dx / dl * lunge;
        f.mesh.position.z += dz / dl * lunge;
        f.mesh.position.y += Math.sin(ph * Math.PI * 2) * 0.04;
      }

      // a fish that has crossed the frame leaves the tank for good
      if (Math.abs(f.pos.x) > 40 && Math.sign(f.pos.x) === Math.sign(f.dir)) {
        scene.remove(f.mesh);
        fleet.splice(i, 1);
      }
    }

    // scheduled turnover: every few seconds one fish from the most numerous
    // species opts to swim off (flagged, exits normally past |x|>40, never pops)
    turnoverTimer -= dt;
    if (!window.__pauseSpawn && turnoverTimer <= 0) {
      const tc = {};
      for (const f of fleet) if (!f.leaving) tc[f.spec.id] = (tc[f.spec.id] || 0) + 1;
      let maxC = 0;
      for (const k in tc) if (tc[k] > maxC) maxC = tc[k];
      const cands = fleet.filter(f => !f.leaving && tc[f.spec.id] === maxC);
      if (cands.length) cands[(Math.random() * cands.length) | 0].leaving = true;
      turnoverTimer = rand(4.0, 6.5);
    }
    // keep the tank populated: new schools enter from off-screen
    spawnTimer -= dt;
    if (!window.__pauseSpawn && fleet.length < MIN_FISH + 4 && spawnTimer <= 0) {
      for (let k = 0; k < 4 && fleet.length < 17; k++) {
        const counts = {};
        for (const f of fleet) counts[f.spec.id] = (counts[f.spec.id] || 0) + 1;
        const live = SPECIES.filter(sp => !sp.filmOnly && gltfCache.has(sp.glb));
        const fresh = live.filter(sp => !counts[sp.id]);
        const pool = fresh.length ? fresh : live.filter(sp => (counts[sp.id] || 0) < 3);
        const pickFrom = pool.length ? pool : live;
        if (!pickFrom.length) break;
        spawnSchool(pickFrom[(Math.random() * pickFrom.length) | 0], true);
      }
      spawnTimer = rand(1.5, 3.0);
    }
    for (const [id, sc] of schools) {
      if (!fleet.some(f => f.school === sc)) schools.delete(id);
    }
  };
  return fish;
}
