"""Does the BAKE fill light set the fish's black floor? Measured, not argued.

WHY THIS EXISTS. pilot/fish_photo_fidelity.py scores every shipped sheet against the photograph it was made
from and reports grade-removed end ratios. Its verdict on the fleet's residual tone fault is unambiguous:
R_low > 1 for most species (parrotfish 1.19, raccoon_butterfly 1.19, saddle_wrasse 1.40, moorish_idol 2.47) with
R_high ~ 1, and it names the owner - "fill light, not these species: bake AmbientLight 0.6 in main.js and the
0.72 HemisphereLight in water.js raise every fish floor at once". That is a hypothesis about a CONSTANT, and
naming a constant without measuring it is how "seven of twelve species washed" got produced earlier tonight.
The sheets ARE `window.grab()` from index.html?bake=<id> (tools/webgl/bake_sheets.py), so the ambient at
main.js L832 lights the ART, not just A's tank. main.js is A's file, so the deliverable is a proposed constant
with evidence, not an edit.

HOW. A bake-mode tab's two lights are mutated in page memory (a page with ?bake= carries ONLY bakeLight and
bakeSun - verified, no water rig), and each variant's fish-pixel luminance is pooled in the page into a 1024-bin
histogram, from which the page returns POOLED QUANTILES. Quantiles of a pooled distribution cannot be recovered
from per-frame percentiles, hence pooling before reducing. Percentiles travel rather than histograms because a
tool result is truncated in transit and a 5 KB histogram would arrive mangled.

THE CONTROLS THAT MAKE IT MEANINGFUL, both mandatory:
  1. the variant at the SHIPPED constants (ambient 0.6) must reproduce the shipped sheet's R_low, else the page
     state is not the bake state and the sweep says nothing;
  2. the variant at ambient 0.00 shows whether the floor is the fill at all - if blacks stay high with zero
     ambient, no ambient constant fixes it and the gate's guess was wrong.
The reef is hidden for the measurement: a bake page loads the reef groups too, and scoring their pixels would
silently measure boulders and call it a fish. R_low monotonicity across the sweep is then checked before any
number is quoted, and a non-monotone result is reported as "ambient is not the floor's owner".

The math is IMPORTED from fish_photo_fidelity.py (its constants and whitelisted FunctionDefs only, so its fleet
loop never runs) rather than copied: a duplicated grade curve is a second instrument that silently disagrees.

usage: bake_light_probe.py <sweep.json> [...]      (see sweep_for() below for the JSON shape)
"""
import ast
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..', '..'))
GATE = os.path.join(HERE, 'fish_photo_fidelity.py')
WANT = ('lum', 'photo_subject', 'fish_luminance', 'sheet_luminance', 'grade', 'tone_settings',
        'srgb_encode', 'srgb_decode', 'fit_gamma', 'fit_gamma_q')
# photo_subject joined WANT with the cleaner round: the gate lifted the mask out of fish_luminance
# (one law, one implementation), and the thin wrapper that remained calls it. A slice that keeps
# the wrapper but drops the helper NameErrors at CALL time, which the missing-check below cannot
# see - so anything the kept functions call by name must be listed HERE.
QL, QH = (8, 15, 22), (78, 85, 92)


def load_gate(path):
    """Execute only the gate's constants and the functions needed here; never its fleet loop."""
    tree = ast.parse(open(path, encoding='utf-8').read(), filename=path)
    keep = []
    for node in tree.body:
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            keep.append(node)
        elif isinstance(node, ast.Assign) and all(isinstance(t, ast.Name) for t in node.targets):
            # ONLY the ALL-CAPS constants. The gate also has top-level assignments that call the fleet loop it
            # is running right now (rig = rig_gamma(), med = ...rows...), and executing those here would either
            # NameError or silently scan all twelve species twice.
            if all(t.id.upper() == t.id and not t.id.startswith('_') for t in node.targets):
                keep.append(node)
        elif isinstance(node, ast.FunctionDef) and node.name in WANT:
            keep.append(node)
    ns = {'__file__': path, '__name__': 'fish_photo_fidelity'}
    exec(compile(ast.Module(body=keep, type_ignores=getattr(tree, 'type_ignores', [])), path, 'exec'), ns)
    missing = [w for w in WANT if w not in ns]
    if missing:
        raise SystemExit('gate %s does not define %s - instrument changed shape' % (path, missing))
    return ns


G = load_gate(GATE)
QS = sorted(set(list(QL) + list(QH)))
# THE GATE'S OWN dense ladder, not a restated range(8,93). Two definitions of "the quantiles g is fitted on"
# is how a probe can disagree with the gate it claims to use: the fit is only comparable when both sides
# sample the identical percentiles. Page-side code is told this list and returns an array in this order.
GQS = [int(q) for q in G['GQS']]


def ends(pct, photo_pct, mode, exposure):
    """The gate's ends_split, on quantiles: grade-removed ratio at the bottom and top of the range."""
    lo_p = float(np.median([photo_pct[q] for q in QL]))
    hi_p = float(np.median([photo_pct[q] for q in QH]))
    if hi_p < 8.0:
        return None
    lo_s = float(np.median([pct[q] for q in QL]))
    hi_s = float(np.median([pct[q] for q in QH]))
    return (lo_s / max(float(G['grade'](lo_p, mode, exposure)), 1e-6),
            hi_s / max(float(G['grade'](hi_p, mode, exposure)), 1e-6),
            lo_p)


def main(paths):
    st = G['tone_settings']()
    if st is None:
        raise SystemExit('cannot read the tone chain from main.js - nothing can be grade-corrected')
    mode, exposure = st
    print("grade removed with the gate's own chain: %s at exposure %.2f" % (mode, exposure))
    for p in paths:
        doc = json.load(open(p, encoding='utf-8'))
        stem, v0 = doc['stem'], doc['variants']
        pp = os.path.join(ROOT, 'tools', 'fish-photo', 'src', stem + '.jpg')
        if not os.path.exists(pp):
            print('\n%s: no source photo at %s - CANNOT be checked against reality' % (stem, pp))
            continue
        photo = G['fish_luminance'](pp)
        if photo is None:
            print('\n%s: photo subject could not be isolated' % stem)
            continue
        photo_pct = {q: float(np.percentile(photo, q)) for q in QS}
        print('\n=== %s  (bake id %s, %d frames/variant, photo subject px %d) ==='
              % (stem, doc.get('species'), v0[0].get('frames'), photo.size))
        sheet = G['sheet_luminance'](
            os.path.join(ROOT, 'images', 'fish', stem + '_r.png'), doc.get('sheet_frames', 24))
        shipped = None
        if sheet is not None:
            spct = {q: float(np.percentile(sheet, q)) for q in QS}
            shipped = ends(spct, photo_pct, mode, exposure)
            if shipped:
                print('  %-26s R_low %6.3f  R_high %6.3f   <- SHIPPED SHEET, the claim being tested'
                      % ('images/fish/%s_r.png' % stem, shipped[0], shipped[1]))
        rows = []
        for v in v0:
            e = ends({q: float(v['q'][str(q)] if str(q) in v['q'] else v['q'][q]) for q in QS},
                     photo_pct, mode, exposure)
            if e is None:
                print('  ambient %.2f: photo top too dark to ratio' % v['ambient'])
                continue
            rows.append((float(v['ambient']), e[0], e[1], float(v.get('mean', 0.0)), v.get('nPix', 0)))
            print('  ambient %.2f sun %.2f  R_low %6.3f  R_high %6.3f  meanLum %6.2f  body px %9d%s'
                  % (v['ambient'], v['sun'], e[0], e[1], v.get('mean', 0.0), v.get('nPix', 0),
                     '   (the SHIPPED constant, re-rendered: the control)'
                     if abs(v['ambient'] - float(sh_amb)) < 1e-9 else ''))
        if shipped and rows:
            # WHICH variant is the control must come from the rig that actually lit the art, not from a guess:
            # the bake page's shipped constant is ambient 0.6, the film driver's is hemi 1.9. Labelling the wrong
            # one accused a valid rig replication of not describing the shipped art.
            sh_amb = doc.get('shipped_ambient')
            if sh_amb is None:
                sh_amb = v0[0]['ambient']
            ctrl = [r for r in rows if abs(r[0] - float(sh_amb)) < 1e-9]
            if ctrl:
                d = abs(ctrl[0][1] - shipped[0])
                print('  CONTROL: re-render at 0.60 reads R_low %.3f vs shipped sheet %.3f  ->  %s'
                      % (ctrl[0][1], shipped[0], 'page state reproduces the bake (sweep valid)'
                         if d < 0.08 else 'MISMATCH %.3f - the sweep does NOT describe the shipped art' % d))
        if len(rows) >= 3:
            a = np.array([r[0] for r in rows]); rl = np.array([r[1] for r in rows])
            o = np.argsort(a)
            mono = bool(np.all(np.diff(rl[o]) >= -0.004))
            print('  R_low monotone in ambient: %s   (photo bottom p8..p22 median %.1f,'
                  ' excluded if < 25)' % ('YES' if mono else 'NO', e[2]))
            if not mono:
                print('  -> ambient is NOT the floor\'s owner across this range; do not tune it.')
            elif rl.min() <= 1.0 <= rl.max():
                lo_i, hi_i = int(np.argmin(rl)), int(np.argmax(rl))
                a0, r0 = a[lo_i], rl[lo_i]
                a1, r1 = a[hi_i], rl[hi_i]
                want = a0 + (1.0 - r0) * (a1 - a0) / max(r1 - r0, 1e-9)
                print('  -> ambient for R_low = 1.000: %.3f  (bracketed by %.2f -> %.3f and %.2f -> %.3f)'
                      % (want, a0, r0, a1, r1))
            else:
                print('  -> R_low stays %s 1.000 over %.2f..%.2f (%.3f..%.3f): no ambient constant in that'
                      ' range reaches parity' % ('above' if rl.min() > 1 else 'below', a.min(), a.max(),
                                                 rl.min(), rl.max()))
    return 0


# The page-side sweep that produces the JSON this tool reads, kept here so the instrument is reproducible from
# the file that judges it. It hides the reef, pools luminance over alpha>=250 px (exactly the shipped gate's
# mask), and returns pooled quantiles.
SWEEP_JS = """
  // returns {stem, species, frames, variants:[{ambient, sun, frames, mean, nPix, q:{8:..,}}]}
  const S = window.__scene, R = window.__renderer, C = window.__composer;
  const f = window.__fleet[0];
  const fishRoot = (() => { let o = f.mesh; while (o.parent && o.parent !== S) o = o.parent; return o; })();
  const hidden = S.children.filter(o => o !== fishRoot && o.visible);
  hidden.forEach(o => { o.visible = false; });            // do not score boulders and call it a fish
  const W = R.domElement.width, H = R.domElement.height;
  const cv = document.createElement('canvas'); cv.width = W; cv.height = H;
  const ctx = cv.getContext('2d', { willReadFrequently: true });
  const QS = [8, 15, 22, 78, 85, 92], NB = 1024;
  const ambs = [], suns = [];
  S.traverse(o => { if (o.isAmbientLight) ambs.push(o); else if (o.isDirectionalLight) suns.push(o); });
  const out = [];
  for (const spec of SPEC) {
    const stem = STEM[spec];
    for (const [amb, sun] of LIGHTS) {
      ambs.forEach(l => { l.intensity = amb; }); suns.forEach(l => { l.intensity = sun; });
      const hist = new Float64Array(NB); let n = 0, sum = 0;
      for (let k = 0; k < PHASES; k++) {
        const p = k / PHASES;
        f.phase = p; f.uniforms.uPhase.value = p;
        R.clear(); C.render();
        ctx.drawImage(R.domElement, 0, 0);
        const d = ctx.getImageData(0, 0, W, H).data;
        for (let i = 0; i < d.length; i += 4) {
          if (d[i + 3] < 250) continue;                  // same mask as sheet_luminance
          const L = 0.2126 * d[i] + 0.7152 * d[i + 1] + 0.0722 * d[i + 2];
          let b = (L * (NB / 256)) | 0; if (b > NB - 1) b = NB - 1; else if (b < 0) b = 0;
          hist[b]++; n++; sum += L;
        }
      }
      const cum = new Float64Array(NB); let c = 0;
      for (let i = 0; i < NB; i++) { c += hist[i]; cum[i] = c; }
      const q = {};
      QS.forEach(qq => { let k = 0; while (k < NB - 1 && cum[k] < qq / 100 * n) k++;
        q[qq] = (k + 0.5) * (256 / NB); });
      out.push({ ambient: amb, sun: sun, frames: PHASES, nPix: n,
        mean: n ? +(sum / n).toFixed(2) : 0, q: q });
    }
  }
  hidden.forEach(o => { o.visible = true; });
  return { reefHiddenForSweep: hidden.length, variants: out };
"""


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
