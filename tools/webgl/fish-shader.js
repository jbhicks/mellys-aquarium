// The fish: skin material + the swim wave shader. Everything that deforms and
// shades a FISH lives here; what swims is main.js. Two laws earned the hard
// way and enforced by this file:
//   1. the shader is the spec - the device bake path runs the same maths to
//      bake sprite frames, so a live-only tweak silently desyncs the fleet
//      art (film/bake passes bakeId and stays RAW: saturation boost is a
//      pixel op at assembly, fish_gate law).
//   2. GLSL float literals need a decimal point (String(1.0) === "1" broke
//      every fish once, 54ce862) - keep fstr() for anything interpolated.
// FISH-MOVE-03 re-derives normals from the wave's analytic slope; the
// __fishNrmFix witness toggle (main.js) MUST keep pointing at fishNrmFix.
import * as THREE from 'three';

// PSYCHE pass: fish vibrance multiplier (1.0 = off), applied to the film path
// too since the 11-18 re-bake arc. Interpolated into the fragment shader
// below; see docs/AUTONOMOUS-2026-11-18.md Decision 4.
const FISH_SAT = 1.65;
// PSYCHE contrast: hue-preserving luma expansion around 0.5 (1.0 = off). The
// 11-18 figure-ground probe measured fish sitting AT water luminance (Weber
// -0.009..-0.17 for the dark/blue rows) - vibrance cannot fix same-value blend.
// Kept OFF for baking: dark-bodied sheet art (luma50~27) clamps to black under
// this expansion and sheet saturation DROPS (measured 11-18, achilles 0.30 ->
// 0.21). Its value is the lit studio view, if ever re-enabled there.
const FISH_CONTRAST = 1.0;
// GLSL needs a float literal; String(1.0) === "1" is an int there (54ce862).
const fstr = (x) => (Number.isInteger(x) ? x.toFixed(1) : String(x));
// FISH-MOVE-03 (2026-11-19): the wave displaces vertices but the chunk order
// finalizes vNormal from REST normals (defaultnormal runs before begin_vertex),
// so the body swam lit as a flat cylinder while its surface tilted up to ~79
// deg (measured analytic). This re-derives the normal from the displacement's
// analytic slope. Witness toggle: 0 = the rest-normal law EXACTLY (mix is
// identity), 1 = corrected. Plan gate + A/B evidence: DECISION-LOG.
export const fishNrmFix = { value: 1.0 };

function injectFishShader(mat, uniforms, flip, shared, bakeId) {
  mat.onBeforeCompile = (shader) => {
    shader.uniforms.uPhase = uniforms.uPhase;
    shader.uniforms.uPivot = uniforms.uPivot;
    shader.uniforms.uLen = uniforms.uLen;
    shader.uniforms.uAmp = uniforms.uAmp;
    shader.uniforms.uBob = uniforms.uBob || { value: 0.026 };
    shader.uniforms.uFlip = { value: flip ? 1.0 : 0.0 };
    if (!uniforms.uTurnYaw) uniforms.uTurnYaw = { value: 0.0 };
    shader.uniforms.uTurnYaw = uniforms.uTurnYaw;
    // the fin ripple reads uSpd (effort term); declaring it without connecting
    // it pinned effort at the shader default - the update loop's per-frame
    // f.uniforms.uSpd.value never reached the GPU (fin gate law, 2026-11-12)
    shader.uniforms.uSpd = uniforms.uSpd;
    shader.uniforms.uTime = shared.uTime;
    shader.uniforms.uCaustic = shared.uCaustic;
    shader.uniforms.uNrmFix = fishNrmFix;
    shader.vertexShader = shader.vertexShader
      .replace('#include <common>', `#include <common>
        attribute vec2 aFish;
        uniform float uPhase;
        uniform vec3 uPivot;
        uniform float uLen;
        uniform float uAmp;
        uniform float uBob;
        uniform float uFlip;
        uniform float uSpd;
        uniform float uNrmFix;
        uniform float uTurnYaw;
        varying float vFin;
        varying float vFinU;
        varying vec3 vWorld;`)
      .replace('#include <begin_vertex>', `
        // the triggerfish export carries s tail-first; flip it back so s=0
        // is the nose and the wave grows toward the tail on every species
        float s = mix(aFish.y, 1.0 - aFish.y, uFlip);
        float fin = aFish.x;
        float amp = 0.26 * uAmp * pow(clamp((s - 0.16) / 0.84, 0.0, 1.0), 2.2) * uLen;
        float lag = 0.13 * pow(clamp((s - 0.86) / 0.14, 0.0, 1.0), 1.4);
        float ph = uPhase;
        float tail = clamp((s - 0.88) / 0.12, 0.0, 1.0) * 0.02 * uLen;
        vec3 transformed = vec3(position);
        transformed.x += amp * sin(6.2831853 * (ph - 0.80 * s - lag));
        transformed.y += tail * sin(6.2831853 * (ph - 0.90 * s - lag * 0.6))
                       + uBob * uLen * sin(6.2831853 * ph);
        // pitch lean about the body axis, then the yaw breathing
        vec3 q = transformed - uPivot;
        float thp = radians(2.1) * sin(6.2831853 * (ph + 0.12));
        float thy = radians(4.0) * sin(6.2831853 * ph);
        float cp = cos(thp), sp = sin(thp);
        q = vec3(q.x, q.y * cp - q.z * sp, q.y * sp + q.z * cp);
        float cy = cos(thy), sy = sin(thy);
        q = vec3(q.x * cy + q.z * sy, q.y, -q.x * sy + q.z * cy);
        transformed = q + uPivot;
        // FISH-MOVE-06: analytic C-bend spine deformation for turn poses (head leading, trailing caudal flexion)
        if (abs(uTurnYaw) > 0.001) {
          float sp_pivot = 0.42;
          float psi = uTurnYaw;
          float dth = 0.0;
          float xc = 0.0;
          if (s < sp_pivot) {
            float sh = (sp_pivot - s) / sp_pivot;
            dth = psi * 0.20 * (1.5 * sh - 0.5 * sh * sh * sh);
            xc = -uLen * psi * 0.20 * sp_pivot * (0.75 * sh * sh - 0.125 * sh * sh * sh * sh);
          } else {
            float st = (s - sp_pivot) / (1.0 - sp_pivot);
            dth = -psi * 0.35 * (1.2 * st - 0.2 * st * st * st);
            xc = -uLen * psi * 0.35 * (1.0 - sp_pivot) * (0.6 * st * st - 0.05 * st * st * st * st);
          }
          vec3 bq = transformed - uPivot;
          float cb = cos(dth), sb = sin(dth);
          transformed.x = bq.x * cb - bq.z * sb + xc + uPivot.x;
          transformed.z = bq.x * sb + bq.z * cb + uPivot.z;
        }
        // fins are not stiff paddles: the membrane ripples across its own
        // span, faster and finer than the body wave, quickening with speed.
        // Only the filmed look needs this - the live branch explores; the
        // bake pipeline picks what reads well as frames.
        if (fin > 0.5) {
          float fsz = clamp(abs(position.y) / (0.5 * uLen), 0.0, 1.0);
          float fspan = clamp(abs(position.x) / (0.5 * uLen), 0.0, 1.0);
          float rip = sin(18.0 * s + 9.0 * fsz + 6.0 * fspan + 6.2831853 * ph * 3.4);
          float effort = 0.55 + 0.45 * clamp(uSpd * 0.45, 0.0, 1.6);
          transformed.y += fin * (0.010 + 0.008 * uAmp) * uLen * rip * fsz * effort;
          transformed.z += fin * 0.006 * uLen *
                           sin(14.0 * s - 5.0 * fspan + 6.2831853 * ph * 2.6) * effort;
        }
        vFin = fin;
        vFinU = s;
        // FISH-MOVE-03: the wave tilts this surface by up to ~79 deg (measured),
        // but vNormal was finalized from REST normals before this chunk. Re-derive
        // it from the analytic slope of the SAME terms above: shear x+=X(z),
        // y+=Y(z) maps N -> normalize(N.x, N.y, N.z - Xz*N.x - Yz*N.y); then the
        // rigid pitch/yaw rotation applied to positions must rotate it too.
        // shortcut: the fin membrane-ripple slope is omitted (<=~6 deg secondary);
        // upgrade if a future specular audit sees fin glare.
        {
          float dsdz = -1.0 / max(uLen, 0.001);   // s=0 nose (+z), tail at -z
          float th = 6.2831853 * (ph - 0.80 * s - lag);
          float dA = s > 0.16 ? 0.26 * uAmp * uLen * (2.2 / 0.84)
                              * pow((s - 0.16) / 0.84, 1.2) : 0.0;
          float dlag = s > 0.86 ? 0.13 * (1.4 / 0.14)
                               * pow(clamp((s - 0.86) / 0.14, 0.0, 1.0), 0.4) : 0.0;
          float dXds = dA * sin(th) - amp * cos(th) * 6.2831853 * (0.80 + dlag);
          float thr = 6.2831853 * (ph - 0.90 * s - lag * 0.6);
          float dtail = (s > 0.88 && s < 1.0) ? 0.02 * uLen / 0.12 : 0.0;
          float dYds = dtail * sin(thr)
                     - tail * cos(thr) * 6.2831853 * (0.90 + 0.6 * dlag);
          float Xz = dXds * dsdz, Yz = dYds * dsdz;
          vec3 n = normalize(normal);
          vec3 cn = normalize(vec3(n.x, n.y, n.z - Xz * n.x - Yz * n.y));
          cn = vec3(cn.x, cn.y * cp - cn.z * sp, cn.y * sp + cn.z * cp);
          cn = vec3(cn.x * cy + cn.z * sy, cn.y, -cn.x * sy + cn.z * cy);
          if (abs(uTurnYaw) > 0.001) {
            float sp_pivot = 0.42;
            float psi = uTurnYaw;
            float dth = s < sp_pivot ?
              psi * 0.20 * (1.5 * ((sp_pivot - s) / sp_pivot) - 0.5 * pow((sp_pivot - s) / sp_pivot, 3.0)) :
              -psi * 0.35 * (1.2 * ((s - sp_pivot) / (1.0 - sp_pivot)) - 0.2 * pow((s - sp_pivot) / (1.0 - sp_pivot), 3.0));
            float cb = cos(dth), sb = sin(dth);
            cn = vec3(cn.x * cb - cn.z * sb, cn.y, cn.x * sb + cn.z * cb);
          }
          vNormal = normalize(mix(vNormal, normalMatrix * cn, uNrmFix));
        }
        vWorld = (modelMatrix * vec4(transformed, 1.0)).xyz;`);
    shader.fragmentShader = shader.fragmentShader
      .replace('#include <common>', `#include <common>
        varying float vFin;
        varying float vFinU;
        varying vec3 vWorld;
        uniform float uTime;
        uniform sampler2D uCaustic;`)
      .replace('#include <color_fragment>', `#include <color_fragment>
        // a fin is a thin membrane: lighter, warmer, with ray striations.
        // untextured GLB materials (spotfin) have no vMapUv at all - the
        // compile would fail and the fish vanish, so fall back to the
        // object-space body parameter
        if (vFin > 0.5) {
          #ifdef USE_MAP
            float rays = 0.88 + 0.12 * sin(vMapUv.x * 220.0);
          #else
            float rays = 0.88 + 0.12 * sin(vFinU * 220.0);
          #endif
          diffuseColor.rgb = mix(diffuseColor.rgb, vec3(0.97, 0.91, 0.74), 0.35) * rays;
        }
        // dappled light from the surface, sliding across the body
        vec2 cuv = vec2(vWorld.x * 0.075 + uTime * 0.010,
                        vWorld.z * 0.075 - uTime * 0.007);
        vec3 caustic = texture2D(uCaustic, cuv).rgb;
        diffuseColor.rgb *= 0.93 + 0.14 * caustic;
        // PSYCHE pass (docs/AUTONOMOUS-2026-11-18.md): vibrance — push chroma
        // away from luma by FISH_SAT, clamped so nothing clips. Hue (and so each
        // species' identity + the photo-fidelity gate) is preserved; only the
        // intensity of the existing colours is boosted. Live proof ONLY: the
        // bake export passes 1.0 so device sheets never change without the
        // fish_gate + human sign-off re-bake arc.
        {
          float _l = dot(diffuseColor.rgb, vec3(0.299, 0.587, 0.114));
          // fstr() and quoted "1.0" on purpose: JS String(1.0) === "1", and
          // GLSL ES 1.0 strict validators (swiftshader/ANGLE) reject int where
          // float is required - the bare 1 broke the bake page's whole fish
          // fragment program once already (54ce862; fish vanished from every
          // bake frame 11-18). The film/bake path stays RAW by law (provenance
          // ledger): the sheet's saturation boost is a pixel op at assembly
          // (bake_provenance.json saturation_boost), not this shader.
          diffuseColor.rgb = clamp(mix(vec3(_l), diffuseColor.rgb, ${bakeId ? "1.0" : fstr(FISH_SAT)}), 0.0, 1.0);
          // PSYCHE contrast: pivot-0.5 luma expansion (FISH_CONTRAST, "1.0"=off).
          // 11-18 figure-ground probe: fish sat AT water luminance (Weber
          // -0.17..0.0 for blue/dark rows); chroma boost cannot separate same-
          // value silhouettes - value can. Kept 1.0 (off) pending that call.
          float _l2 = dot(diffuseColor.rgb, vec3(0.299, 0.587, 0.114));
          float _k = ${bakeId ? "1.0" : fstr(FISH_CONTRAST)};
          diffuseColor.rgb = clamp(vec3(clamp((_l2 - 0.5) * _k + 0.5, 0.0, 1.0))
                                   + (diffuseColor.rgb - vec3(_l2)) * _k, 0.0, 1.0);
        }`);
  };
  mat.customProgramCacheKey = () => 'aquarium-fish';
  return mat;
}

export function fishMaterial(skin, uniforms, flip, shared, bakeId, emis = 0.7, dif = null) {
  const mat = new THREE.MeshPhysicalMaterial({
    map: skin,
    roughness: 0.55,
    metalness: 0.0,
    clearcoat: 0.3,
    clearcoatRoughness: 0.5,
    // Diffuse is attenuated (was 0xfff6d8) to stay under channel clip: the
    // three rig lights sum to ~2.7 units, and a bright teal albedo at full
    // multiply clipped its blue channel to white - desaturating the parrotfish
    // from 40% blue texels to 1.3% on screen (measured 2026-11-10; the old
    // tone-mapped fish hid the clip by also crushing blacks - one curve, two
    // faults). Emissive share covers the level. Sweep over (color,emissive):
    // (0.40,0.70) parrot blue 23.7% / humuhumu dark 11.9% / tang medlum 153
    // vs photo+sheet refs; (1.0,0.3) read 1.3% blue - the clip signature.
    color: 0x666666,
    transparent: false,
  });
  // Self-lit, film-curve-exempt skin: the baked 2D art is the tone the fleet
  // is graded against, and it is DISPLAYED RAW - no rig, no tone curve. The
  // tank's ACES pass pushed the humuhumu's mid-tone blue lattice under the
  // near-black floor (measured 2026-11-10: 26-33% near-black and 0.0% blue
  // lit vs 12.9% / 5% in its own reference photo; yellow-only survival read
  // as a hollow black shell). toneMapped=false keeps physical shading but
  // exempts the film curve; the emissive share of the real texture carries
  // most of the level so the attenuated diffuse cannot clip back into grey.
  mat.toneMapped = false;
  mat.emissiveMap = skin;
  mat.emissive = new THREE.Color(0xffffff);
  // Per-species (emis, dif=diffuse color), defaults = the fleet law (measured 2026-11-10).
  // Anthias regressed the pigment gate when re-filmed 2026-11-14: its dark head is SHADING,
  // not pigment (same GLB, skin bytes hash-identical - anthias_feature.py), and the law's
  // white self-lit skin at 0.7 lifts it from film-space lum 34 to 78. Emissive x diffuse
  // grid on the live material (emis_lut_sweep.js): head-dark frac falls 0.126@0.0 ->
  // 0.018@0.7 as emissive lifts it, and at equal BODY level a low-emissive/high-diffuse
  // cell keeps more head than the shipped 0.7/0x666 - level from shading survives, level
  // from self-light does not. This is the per-species material the note below makeFish
  // permits: re-derived from stage-7 numbers. Other species pass nothing => fleet defaults.
  mat.emissiveIntensity = emis;
  if (dif != null) mat.color.setHex(dif);
  return injectFishShader(mat, uniforms, flip, shared, bakeId);
}
