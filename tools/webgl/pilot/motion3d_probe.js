// motion3d_probe.js — authoritative swim-kinematics measurement (Phase-10).
//
// Run via browser evaluate against the studio page (:8091). It does NOT use
// screenshots: it replicates main.js injectFishShader's vertex deformation and
// measures the spine in the fish's OWN frame, immune to view projection.
// (The silhouette probe, motion_probe.py, cannot see the lateral wave on a
// broadside/oblique fish — the bending plane is nearly edge-on to the lens.)
//
// Verdict on 2026-11-08, yellow tang, uAmp=1.0 (studio default):
//   head amplitude        0.000 L          (PASS: heads stay rigid)
//   tail amplitude        0.250 L          (live default — energetic)
//   tail amplitude        0.154 L  @uAmp 0.615 — the FILM value, chosen to
//                          match production art continuity (fishcore.py
//                          SWIM_LABRIFORM amp = 0.16 L)
//   wavelength            1.13 L           (PASS real window 0.8-1.3; fishcore
//                                          uses 1.1 — lands the same)
//   phase slope          -0.884 cyc/L      -> crests move nose->tail: the wave
//                                          TRAVELS head->tail (PASS). A negative
//                                          slope IS the forward wave,
//                                          sin(2*pi*(ph - 0.8*s)).
//
// Strouhal context: the CHANNEL advances animPh at 1.2 + spd/(40*sc) beats/s
// (~2.2 Hz for a near-bucket tang at 48 px/s, L~94px) -> St = fA/U ~ 0.68 at
// film amplitude. The SHIPPING production art (amp 0.16 L) plays at the SAME
// rate, i.e. the same St — the channel has always animated tangs at "lively",
// above the sustained-cruise window 0.25-0.4 (that's real-fish *burst* range).
// Baked art inherits the look the product has shipped for a year; lowering it
// (smaller uAmp at film, or a slower animPh law) is an aesthetic decision,
// flagged for the human, not silently taken.
//
// To re-run: paste the function body below into browser.evaluate on :8091
// (fleet must be loaded). Set f.uniforms.uAmp.value before measuring to test
// the film value.
(async () => {
  const f = window.__fleet.find(x => x.spec && x.spec.id === 'yellow' && !x.flip);
  if (!f) return { err: 'no tang' };
  const geo = f.mesh.geometry;
  const pos = geo.attributes.position.array, af = geo.attributes.aFish.array;
  const uLen = f.uniforms.uLen.value, uAmp = f.uniforms.uAmp ? f.uniforms.uAmp.value : 1.0;
  const N = pos.length / 3, PN = 96, stat = 40;
  const disp = (ph, s) => {
    const amp = 0.26 * uAmp * Math.pow(Math.max(0, Math.min(1, (s - 0.16) / 0.84)), 2.2) * uLen;
    const lag = 0.13 * Math.pow(Math.max(0, Math.min(1, (s - 0.86) / 0.14)), 1.4);
    return amp * Math.sin(6.2831853 * (ph - 0.80 * s - lag));
  };
  const re = new Float64Array(stat), im = new Float64Array(stat), cnt = new Array(stat).fill(0);
  for (let p = 0; p < PN; p++) {
    const ph = p / PN, w = 6.2831853 * ph, cw = Math.cos(w), sw = Math.sin(w);
    for (let i = 0; i < N; i += 2) {
      const s = af[i * 2 + 1]; if (s < 0.02) continue;
      const bin = Math.min(stat - 1, Math.floor(s * stat));
      const d = disp(ph, s);
      re[bin] += d * cw; im[bin] += d * sw; cnt[bin]++;
    }
  }
  const out = [];
  for (let bin = 0; bin < stat; bin++) {
    if (!cnt[bin]) continue;
    const a = 2 * re[bin] / cnt[bin], b = 2 * im[bin] / cnt[bin];
    out.push({ s: (bin + 0.5) / stat, ampL: Math.hypot(a, b) / uLen, phi: Math.atan2(a, b) });
  }
  const cw2 = [out[0].phi];
  for (let i = 1; i < out.length; i++) {
    let d = out[i].phi - out[i - 1].phi;
    while (d > Math.PI) d -= 2 * Math.PI; while (d < -Math.PI) d += 2 * Math.PI;
    cw2.push(cw2[i - 1] + d);
  }
  let sx = 0, sy = 0, sxx = 0, sxy = 0; const n = out.length;
  for (let i = 0; i < n; i++) { sx += out[i].s; sy += cw2[i]; sxx += out[i].s * out[i].s; sxy += out[i].s * cw2[i]; }
  const slope = (n * sxy - sx * sy) / (n * sxx - sx * sx);
  const cycPerL = slope / (2 * Math.PI);
  return {
    uLen: Math.round(uLen * 100) / 100, uAmp,
    headAmpL: Math.max(...out.filter(o => o.s < 0.18).map(o => o.ampL)),
    tailAmpL: Math.max(...out.filter(o => o.s > 0.9).map(o => o.ampL)),
    phaseCyclesPerBody: Math.round(cycPerL * 1000) / 1000,
    wavelengthL: Math.round(Math.abs(1 / cycPerL) * 100) / 100,
    waveDir: cycPerL < 0 ? 'HEAD->TAIL (forward wave, correct)' : 'TAIL->HEAD (WRONG)',
    profile: out.filter((_, i) => i % 5 === 0).map(o => o.s.toFixed(2) + ':' + o.ampL.toFixed(3)),
  };
})();
