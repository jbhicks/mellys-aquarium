"""fish_gate.py - one command: is a fish change GOOD? Run after ANY change to
a fish GLB, skin, sheet, exporter, decimator, or the swim shader (see
pilot/GATES.md for what each test catches and which incident minted it).

Order = pipeline order, so a failure names the stage to fix (stages themselves
are independent analysers and run concurrently; output prints in this order):
  1. topology  fish_topology_probe.py  - solid/textured/ink/COLOR_0 on the GLBs
  1c finattr   fish_fin_coverage.py    - COLOR_0 red channel real on every
          pipeline GLB (zero-or-constant coverage = the RGB-skin alpha bug,
          2026-11-12) + every injected shader uniform actually wired (uSpd law)
  2. axis      fish_axis_probe.py      - s-gradient vs the flip flag (whole fleet)
  2b eyefacing fish_eye_facing_probe.py - the EYE in the skin must sit at s~0
          (file-space anatomy; catches authored-s inversions the axis probe can
          only note - the puffer fault, 2026-11-12)
  3. facing    sheet_facing_probe.py   - sheets filmed nose-right (whole fleet)
  4. gait      sheet_gait_probe.py     - travelling wave not mirrored in PNGs
  4b pigment   pigment_gate.py         - dark head-feature coverage/contrast vs
          the photo, frame LEVELLED + anchored to the gated sheet orientation
          (Fix A 2026-11-13: the raw diagonal photo window was a 2x-inflated
          fake reference). NO-VERDICT (unalignable photo) blocks, never greens.
  4c landmarks pigment_landmarks.py    - per fault class (BAND / REAR) true-black
          ink MASS vs photo at export resolution (Fix B 2026-11-13); band-paled
          and blotch-erased fail independently - pigment_controls.py proves it.
          Anchors to the facing gate's orientation law, it is not a facing test.
  4d idmarks identity_mark_check.py    - IDENTITY-MARK RETENTION law (2026-11-15):
           per-species declared marks (dark ink, chroma classes, wash ceilings)
           measured REF photo -> RENDER (J+sil) -> SHIPPED sheet; per-class bands
           fleet-calibrated; pre-v24 washed spotfin is the standing negative control;
           open defects guarded in KNOWN_DEFECTS (they must keep failing).
  5. ship      zip_verify_art.py       - cells/corners/fill in the packaged zip
  6. photo     fish_photo_fidelity.py  - tone vs each species' OWN photograph
                                          (optional: --photo; slow)
  7. tank      fish_tank_fidelity.py   - render vs photo, true-SIL masks
  7b holes     render_holes_probe.py   - decimation-dust see-through in the J
          render (the tang shell fault the human eye found, 2026-11-12)
  7c sholes    sheet_holes_probe.py    - enclosed background holes + edge clips
          in the SHIPPING SHEETS (file space, every catalog swim/turn sheet):
          body-interior see-through / membrane dust (FrontSide film-cull fault;
          DoubleSide bake fix 2026-11-13) / flickering big gaps / edge clip 

Usage: python fish_gate.py [stems...] [--photo] [--skip-zip]
Exit 0 = every stage green (or absent for the given stems). Non-zero = the
number of failed stages. Stages 2-4,6 are fleet-level: they always run whole.
Note: 4b/4c register photos to sheets (roll search) - ~35 s / ~30 s per fleet pass.
Timings 2026-11-20 (GPU/speed pass): full --photo run is wall ~80 s, stage-sum ~170 s;
the table at the end of every run is the source of truth for stage cost.
"""
import os
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))

STAGES = [
    ('topology', ['fish_topology_probe.py'], True),
    ('finattr',  ['fish_fin_coverage.py'], False),
    ('axis',     ['fish_axis_probe.py'], False),
    ('eyefacing', ['fish_eye_facing_probe.py'], False),
    ('facing',   ['sheet_facing_probe.py'], False),
    ('gait',     ['sheet_gait_probe.py'], False),
    ('pigment',  ['pigment_gate.py'], True),
    ('landmarks', ['pigment_landmarks.py'], True),
    ('idmarks',  ['identity_mark_check.py'], False),
    ('ship',     ['zip_verify_art.py'], False),
    ('photo',    ['fish_photo_fidelity.py'], False),
    ('tank',     ['fish_tank_fidelity.py'], True),
    ('holes',    ['render_holes_probe.py'], True),
    ('sholes',   ['sheet_holes_probe.py'], True),
]


def _skip_reason(name, photo, skip_zip):
    if name == 'photo' and not photo:
        return 'skipped (add --photo)'
    if name == 'tank' and not photo:
        return 'skipped (add --photo; needs fresh J-fish-* shots via pilot/capture_fish.js)'
    if name == 'ship' and skip_zip:
        return 'skipped (--skip-zip)'
    return None


def main():
    argv = [a for a in sys.argv[1:]]
    photo = '--photo' in argv
    skip_zip = '--skip-zip' in argv
    stems = [a for a in argv if not a.startswith('--')]

    # Stages are independent read-only analysers, so they run concurrently;
    # output is still printed in pipeline order (a failure names its stage).
    jobs, skips = [], {}
    for name, script, per_species in STAGES:
        why = _skip_reason(name, photo, skip_zip)
        if why:
            skips[name] = why
            continue
        cmd = [sys.executable, os.path.join(HERE, script[0])]
        if per_species and stems:
            cmd += stems
        jobs.append((name, cmd))
    t0 = time.perf_counter()

    def _run(cmd):
        st = time.perf_counter()
        r = subprocess.run(cmd, cwd=HERE, capture_output=True, text=True)
        return r, time.perf_counter() - st

    with ThreadPoolExecutor(max_workers=6) as pool:
        futures = {name: pool.submit(_run, cmd) for name, cmd in jobs}
        results = {name: fut.result() for name, fut in futures.items()}

    fails, timings = [], []
    for name in list(skips) + [n for n, _ in jobs]:
        if name in skips:
            print('== %s: %s' % (name, skips[name]))
            continue
        r, dt = results[name]
        print('== %s ==' % name)
        sys.stdout.write(r.stdout)
        if r.stderr.strip():
            sys.stdout.write(r.stderr)
        print('--> %.1fs' % dt)
        timings.append((name, dt, r.returncode))
        if r.returncode != 0:
            fails.append(name)
            print('--> %s FAILED (exit %d)' % (name, r.returncode))
    print('\n%-12s %8s' % ('stage', 'seconds'))
    for name, dt, code in sorted(timings, key=lambda t: -t[1]):
        print('%-12s %8.1f %s' % (name, dt, '' if code == 0 else 'FAILED'))
    print('wall %.1fs (sequential stage-sum %.1fs)' % (time.perf_counter() - t0,
                                                       sum(t[1] for t in timings)))
    print('\nfish_gate: %s' % ('ALL GREEN' if not fails else 'FAILED STAGES: ' + ', '.join(fails)))
    sys.exit(len(fails))


if __name__ == '__main__':
    main()
