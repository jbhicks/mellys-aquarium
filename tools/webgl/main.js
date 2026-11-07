// The same fish, the same swim wave - but live.
//
// The Roku channel bakes six frames per species because BrightScript has no
// way to deform a mesh. Here the wave that produced those frames is the thing
// itself: the maths from tools/fish-3d/render_fish.py runs in a vertex shader,
// so the fish swims continuously, and the tail lags the peduncle by a beat
// exactly as it does in the baked sheets.
//
//   amp = 0.26 * ((s - 0.16)/0.84)^2.2 * L
//   lag = 0.13 * ((s - 0.86)/0.14)^1.4
//   x  += amp * sin(2pi(phi - 0.80 s - lag))
//   y  += tail * sin(2pi(phi - 0.90 s - lag*0.6)) + 0.026 L sin(2pi phi)
//
// then the pitch lean (about the body axis) and the yaw breathing.
//
// The art is our own: the same projected skins the Roku build uses, the same
// sand and caustic sheets (tools/fish-render/scenery/), lit by the reef rig.
import * as THREE from 'three';
import { GLTFLoader } from './vendor/GLTFLoader.js';

const hud = document.getElementById('hud');
const renderer = new THREE.WebGLRenderer({ antialias: true });
renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
renderer.setSize(innerWidth, innerHeight);
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.05;
renderer.outputColorSpace = THREE.SRGBColorSpace;
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.VSMShadowMap;
document.body.appendChild(renderer.domElement);

const scene = new THREE.Scene();
scene.background = new THREE.Color(0x07557a);
scene.fog = new THREE.FogExp2(0x0b6284, 0.010);

const camera = new THREE.PerspectiveCamera(32, innerWidth / innerHeight, 0.1, 400);
camera.position.set(0, 0.6, 46);
camera.lookAt(0, 0.2, 0);

// ---- the reef's light rig, the same one the baked sheets use ---------------
// sun overhead, soft cool fill from the camera side, warm bounce off the
// sand, blue-green ambient (the water itself).
const topSun = new THREE.DirectionalLight(0xfff2dc, 1.9);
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
topSun.shadow.radius = 8;
topSun.shadow.blurSamples = 8;
if ('intensity' in topSun.shadow) topSun.shadow.intensity = 0.45;
scene.add(topSun);
const coolFill = new THREE.DirectionalLight(0xbfe4ff, 0.6);
coolFill.position.set(10, 2, 18);
scene.add(coolFill);
const sandBounce = new THREE.DirectionalLight(0xffd9a8, 0.45);
sandBounce.position.set(-2, -8, 6);
scene.add(sandBounce);
scene.add(new THREE.HemisphereLight(0x3f7f9e, 0x24444f, 0.62));

// ---- water backdrop --------------------------------------------------------
// a soft vertical gradient, not a photo: deep blue at the top, lighter
// green-blue near the sand, with the light coming from above.
const backdrop = new THREE.Mesh(
  new THREE.PlaneGeometry(240, 140),
  new THREE.ShaderMaterial({
    depthWrite: false,
    fog: false,
    uniforms: {
      uTop: { value: new THREE.Color(0x063d5e) },
      uMid: { value: new THREE.Color(0x0a6890) },
      uLow: { value: new THREE.Color(0x1a7f96) },
    },
    vertexShader: `
      varying vec2 vUv;
      void main() {
        vUv = uv;
        gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
      }`,
    fragmentShader: `
      varying vec2 vUv;
      uniform vec3 uTop, uMid, uLow;
      void main() {
        float y = vUv.y;
        vec3 c = mix(uLow, uMid, smoothstep(0.0, 0.55, y));
        c = mix(c, uTop, smoothstep(0.5, 1.0, y));
        // a broad soft shaft of light down the middle
        float glow = exp(-pow((vUv.x - 0.5) * 2.4, 2.0)) * 0.10 * smoothstep(0.15, 1.0, y);
        gl_FragColor = vec4(c + glow, 1.0);
      }`,
  })
);
backdrop.position.set(0, 10, -48);
scene.add(backdrop);

// ---- sand ------------------------------------------------------------------
const texLoader = new THREE.TextureLoader();
const sandTex = texLoader.load('/tools/webgl/assets/sand_tile.png');
sandTex.colorSpace = THREE.SRGBColorSpace;
sandTex.wrapS = sandTex.wrapT = THREE.RepeatWrapping;
sandTex.repeat.set(7, 7);
sandTex.anisotropy = renderer.capabilities.getMaxAnisotropy();
const sand = new THREE.Mesh(
  new THREE.PlaneGeometry(400, 400),
  new THREE.MeshStandardMaterial({ map: sandTex, color: 0xcfc6ad, roughness: 1.0 })
);
sand.rotation.x = -Math.PI / 2;
sand.position.set(0, -8, 0);
sand.receiveShadow = true;
scene.add(sand);

// ---- caustics: two scrolling light nets just above the sand ----------------
function causticLayer(url, opacity, scale, speed) {
  const tex = texLoader.load(url);
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.wrapS = tex.wrapT = THREE.RepeatWrapping;
  tex.repeat.set(scale, scale);
  const mat = new THREE.MeshBasicMaterial({
    map: tex,
    transparent: true,
    opacity: opacity,
    blending: THREE.AdditiveBlending,
    depthWrite: false,
    fog: false,
  });
  const mesh = new THREE.Mesh(new THREE.PlaneGeometry(400, 400), mat);
  mesh.rotation.x = -Math.PI / 2;
  mesh.position.set(0, -7.92, 0);
  scene.add(mesh);
  return { tex, speed };
}
const caustics = [
  causticLayer('/images/scenery/caustic_a.png', 0.42, 10.0, 0.012),
  causticLayer('/images/scenery/caustic_b.png', 0.34, 7.0, -0.017),
];

// ---- light shafts drifting down from above --------------------------------
const shaftTex = texLoader.load('/images/scenery/shafts.png');
shaftTex.colorSpace = THREE.SRGBColorSpace;
const shafts = new THREE.Mesh(
  new THREE.PlaneGeometry(90, 60),
  new THREE.MeshBasicMaterial({
    map: shaftTex,
    transparent: true,
    opacity: 0.16,
    blending: THREE.AdditiveBlending,
    depthWrite: false,
    fog: false,
  })
);
shafts.position.set(-4, 9, -14);
scene.add(shafts);

// ---- the fish -------------------------------------------------------------
const uniforms = {
  uPhase: { value: 0 },
  uPivot: { value: new THREE.Vector3() },
  uLen: { value: 13.5 },
  uTime: { value: 0 },
  uCaustic: { value: null },
};

// the same light net that plays on the sand is projected onto the fish, so it
// reads as one body of water rather than a model in front of a backdrop
const fishCaustic = texLoader.load('/images/scenery/caustic_a.png');
fishCaustic.colorSpace = THREE.SRGBColorSpace;
fishCaustic.wrapS = fishCaustic.wrapT = THREE.RepeatWrapping;
uniforms.uCaustic.value = fishCaustic;

let fish = null;

const loader = new GLTFLoader();
loader.load('/tools/fish-3d/build/gltf/yellow_tang.glb', (gltf) => {
  fish = gltf.scene.children[0];
  const geo = fish.geometry;
  geo.computeBoundingBox();
  const bb0 = geo.boundingBox;

  // the exporter packs two values per vertex into COLOR_0:
  //   r = "this vertex is fin geometry", g = "how far along the body it is"
  const col = geo.attributes.color;
  const aFish = new Float32Array(col.count * 2);
  for (let i = 0; i < col.count; i++) {
    aFish[i * 2] = col.getX(i);
    aFish[i * 2 + 1] = col.getY(i);
  }
  geo.setAttribute('aFish', new THREE.BufferAttribute(aFish, 2));

  // centre the sculpt on its own origin so rotation and the shader pivot
  // are about the body, not about whatever corner the sculptor left it at
  const c = bb0.getCenter(new THREE.Vector3());
  geo.translate(-c.x, -c.y, -c.z);
  geo.computeBoundingBox();
  const bb = geo.boundingBox;
  uniforms.uLen.value = bb.max.z - bb.min.z; // Blender's body axis is Z here
  uniforms.uPivot.value.set(0, 0, 0);

  const mat = new THREE.MeshPhysicalMaterial({
    map: fish.material.map,
    roughness: 0.48,
    metalness: 0.0,
    clearcoat: 0.5,
    clearcoatRoughness: 0.35,
    color: 0xfff6d8,
    transparent: false,
  });
  mat.onBeforeCompile = (shader) => {
    shader.uniforms.uPhase = uniforms.uPhase;
    shader.uniforms.uPivot = uniforms.uPivot;
    shader.uniforms.uLen = uniforms.uLen;
    shader.uniforms.uTime = uniforms.uTime;
    shader.uniforms.uCaustic = uniforms.uCaustic;
    shader.vertexShader = shader.vertexShader
      .replace('#include <common>', `#include <common>
        attribute vec2 aFish;
        uniform float uPhase;
        uniform vec3 uPivot;
        uniform float uLen;
        varying float vFin;
        varying vec3 vWorld;`)
      .replace('#include <begin_vertex>', `
        float s = aFish.y;
        float fin = aFish.x;
        float amp = 0.26 * pow(clamp((s - 0.16) / 0.84, 0.0, 1.0), 2.2) * uLen;
        float lag = 0.13 * pow(clamp((s - 0.86) / 0.14, 0.0, 1.0), 1.4);
        float ph = uPhase;
        float tail = clamp((s - 0.88) / 0.12, 0.0, 1.0) * 0.02 * uLen;
        vec3 transformed = vec3(position);
        transformed.x += amp * sin(6.2831853 * (ph - 0.80 * s - lag));
        transformed.y += tail * sin(6.2831853 * (ph - 0.90 * s - lag * 0.6))
                       + 0.026 * uLen * sin(6.2831853 * ph);
        // pitch lean about the body axis, then the yaw breathing
        vec3 q = transformed - uPivot;
        float thp = radians(2.1) * sin(6.2831853 * (ph + 0.12));
        float thy = radians(4.0) * sin(6.2831853 * ph);
        float cp = cos(thp), sp = sin(thp);
        q = vec3(q.x, q.y * cp - q.z * sp, q.y * sp + q.z * cp);
        float cy = cos(thy), sy = sin(thy);
        q = vec3(q.x * cy + q.z * sy, q.y, -q.x * sy + q.z * cy);
        transformed = q + uPivot;
        vFin = fin;
        vWorld = (modelMatrix * vec4(transformed, 1.0)).xyz;`);
    shader.fragmentShader = shader.fragmentShader
      .replace('#include <common>', `#include <common>
        varying float vFin;
        varying vec3 vWorld;
        uniform float uTime;
        uniform sampler2D uCaustic;`)
      .replace('#include <color_fragment>', `#include <color_fragment>
        // a fin is a thin membrane: lighter, warmer, with ray striations
        if (vFin > 0.5) {
          float rays = 0.88 + 0.12 * sin(vMapUv.x * 220.0);
          diffuseColor.rgb = mix(diffuseColor.rgb, vec3(0.97, 0.91, 0.74), 0.35) * rays;
        }
        // dappled light from the surface, sliding across the body
        vec2 cuv = vec2(vWorld.x * 0.075 + uTime * 0.010,
                        vWorld.z * 0.075 - uTime * 0.007);
        vec3 caustic = texture2D(uCaustic, cuv).rgb;
        diffuseColor.rgb *= 0.93 + 0.14 * caustic;`);
  };
  mat.customProgramCacheKey = () => 'aquarium-fish';

  fish.material = mat;
  fish.castShadow = true;
  fish.receiveShadow = false;
  // local nose is -Z; turn it to +X so a flank view looks down +Z
  fish.rotation.y = -Math.PI / 2;
  fish.position.set(-16, 1.0, 2);
  scene.add(fish);

  const dbg = {
    verts: geo.attributes.position.count,
    len: +uniforms.uLen.value.toFixed(2),
    hasMap: !!mat.map,
    mapSize: mat.map ? [mat.map.image.width, mat.map.image.height] : null,
    uvRange: (() => {
      const u = geo.attributes.uv.array;
      let lo = 1e9, hi = -1e9;
      for (let i = 0; i < u.length; i += 2) { if (u[i] < lo) lo = u[i]; if (u[i] > hi) hi = u[i]; }
      return [+lo.toFixed(2), +hi.toFixed(2)];
    })(),
  };
  window.__dbg = dbg;
  hud.textContent = 'loaded - swimming live (the same wave the baked sheets use)';
}, undefined, (err) => {
  hud.textContent = 'load failed: ' + err;
});

// ---- motion ----------------------------------------------------------------
const clock = new THREE.Clock();
let phase = 0;
let paused = false;
let dir = 1;              // +1 swims right (nose +X)
let x = -16;

function frame() {
  requestAnimationFrame(frame);
  const dt = Math.min(clock.getDelta(), 0.05);
  if (!paused) {
    phase = (phase + dt * (0.42 + 0.12 * Math.abs(Math.sin(phase * 6.2831853)))) % 1.0;
    uniforms.uPhase.value = phase;

    x += dir * dt * 2.3;
    if (x > 17) { dir = -1; }
    if (x < -17) { dir = 1; }

    if (fish) {
      const target = dir > 0 ? -Math.PI / 2 : Math.PI / 2;
      let d = target - fish.rotation.y;
      while (d > Math.PI) d -= Math.PI * 2;
      while (d < -Math.PI) d += Math.PI * 2;
      fish.rotation.y += d * Math.min(1, dt * 3.5);
      // a slow wander in depth and height, and a little bank into the turn
      fish.position.x = x;
      fish.position.y = 1.0 + Math.sin(phase * 6.2831853) * 0.35;
      fish.position.z = 2 + Math.sin(phase * 3.1415927) * 1.6;
      fish.rotation.z = -d * 0.10;
    }

    for (const c of caustics) {
      c.tex.offset.x += dt * c.speed;
      c.tex.offset.y += dt * c.speed * 0.35;
    }
    uniforms.uTime.value = clock.elapsedTime;
    shafts.material.opacity = 0.13 + 0.035 * Math.sin(clock.elapsedTime * 0.4);
  }
  renderer.render(scene, camera);
}

// frame the tank the same way whatever the window shape: vertical framing
// stays fixed, so a portrait window crops the swim lane rather than zooming out
function fit() {
  camera.aspect = innerWidth / innerHeight;
  camera.updateProjectionMatrix();
  renderer.setSize(innerWidth, innerHeight);
}
addEventListener('resize', fit);

// let a tool grab a frame without depending on a visible window, and pin the
// cycle to a known phase to compare two beats
window.grab = () => {
  renderer.render(scene, camera);
  return renderer.domElement.toDataURL('image/png');
};
window.setPhase = (p) => {
  paused = true;
  phase = p % 1.0;
  uniforms.uPhase.value = phase;
  renderer.render(scene, camera);
  return phase;
};
window.setFishX = (v) => {
  x = v;
  if (fish) fish.position.x = v;
  renderer.render(scene, camera);
  return v;
};

fit();
frame();
