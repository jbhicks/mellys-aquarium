"""identity_mark_check.py - the IDENTITY-MARK RETENTION law (v0.25.25 round, stage 3c).

Every species DECLARES the pixel marks that identify it - measured against its OWN
reference photo, never against another fish - and the law requires each mark to
SURVIVE the pipeline. Two failure classes minted it, both measured 2026-11-14:
  * the washed spotfin (pre-v24 bytes): the art faithfully shipped the desaturated
    individual its old reference happened to photograph - body saturation 0.39x the
    adopted photo, near-white 7.5% vs the photo's 2.7%, and an overpainted navy band
    reading 2.94% vivid-blue where the real fish has 0.20%. A sheet can be crisp,
    gated, human-approved art and still be the WRONG ANIMAL.
  * the puffer's fin yellow (current production sheet, open defect): the strongly
    saturated fin-yellow class retains only 0.71 of the photo's pixel fraction at
    the sheet, while the TANK RENDER at the same moment reads 1.5x it - the pigment
    is lost in the BAKE (cell resolution), not in the rig. That class stays in
    KNOWN_DEFECTS below until stage (a) promotes the larger-cell art.

Stations (the triple makes loss attributable to an owner):
  REF    - source photo subject pixels. Border-colour mask + largest blob + closing
           (fish_photo_fidelity's law), saturated-green population rejected when the
           mask swallows reef (>15% - the cleaner_wrasse law). SPOTFIN is the
           exception the v24 round proved: a dark band on deep water defeats ANY
           border-colour key, so its ref mask comes from the committed --bgfield key
           (prep_fish_skin.py, deterministic, photo-only - never from the art).
  RENDER - J-fish-<id>.png tank render ∩ its -sil true silhouette (the sheet_facing
           legacy mask law). Reported, and guarded against the rig destroying what
           the art kept; the binding floors below are SHIP-vs-REF.
  SHIP   - images/fish/<stem>_r.png VISIBLE pixels (alpha>8). The identity ink lives
           in semi-transparent membranes; an alpha>=250 mask erases exactly the fin
           classes this law is about (measured on the puffer).

Class definitions (stored sRGB; hue from the green-law formula):
  ink L<0.35x body-median | chroma_dark ink & sat>=0.35 | near_white L>245
  yellow 45-80deg sat>=0.30 | yellow_vivid 45-80 sat>=0.55 | orange 15-45 sat>=0.30
  blue 170-255 sat>=0.20 | blue_vivid 170-255 sat>=0.45 | purple 255-330 sat>=0.45
  body_sat_med = median HSV saturation of body px (the wash level metric)

Band derivation: every floor/ceiling below is calibrated ON THE CURRENT BYTES from
the fleet measurement run of 2026-11-15 (the ratios printed in each row's comment,
full table in identity_mark_gate.json). Marks whose PHOTO side is a mask artifact
(convict/achilles/humu warm-water purple, puffer reef purple, ornate low-sat blue) or
whose divergence is an approved ART decision (cleaner dark-animal vs light art ink;
saddle purple-photo vs green art; parrotfish red face vs blue art) are NOT declared
and say so in the report instead of silently passing.

Negative control, run against committed pre-v24 bytes on every invocation: the
washed sheet MUST fail at least three declared spotfin rules (a law that cannot
catch the fish it was minted for guards nothing).

usage: python identity_mark_check.py [--json out.json]
       python identity_mark_check.py --selftest
exit 0 = every declared mark retained, control convicted, defects guard intact.
"""
import hashlib
import json
import os
import subprocess
import sys

import numpy as np
from PIL import Image
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
PHOTO = os.path.join(ROOT, 'tools', 'fish-photo', 'src')
FISH = os.path.join(ROOT, 'images', 'fish')
SHOTS = os.path.join(ROOT, 'tools', 'webgl', 'shots')
PREP = os.path.join(ROOT, 'tools', 'fish-3d', 'prep_fish_skin.py')

CATALOG = ['yellow_tang', 'anthias', 'convict_tang', 'achilles_tang', 'moorish_idol',
           'humuhumu', 'raccoon_butterfly', 'ornate_butterfly', 'saddle_wrasse',
           'parrotfish', 'spotfin', 'stripebelly_puffer', 'cleaner_wrasse']
PHOTO_ALIAS = {'spotfin': 'spotfin_butterflyfish_jacobson'}
JID = {'yellow_tang': 'yellow', 'convict_tang': 'convict', 'achilles_tang': 'achilles',
       'humuhumu': 'humuhumu', 'parrotfish': 'parrot', 'moorish_idol': 'moorish',
       'raccoon_butterfly': 'raccoon', 'ornate_butterfly': 'ornate',
       'saddle_wrasse': 'saddle', 'anthias': 'anthias', 'spotfin': 'spotfin',
       'stripebelly_puffer': 'puffer', 'cleaner_wrasse': 'cleaner'}
REF_KEY_BGFIELD = {'spotfin'}   # border-colour key provably drops the ink (v24 round)
UNDISCLOSED = {   # measured, deliberately not judged - reasons in module docstring
    'convict_tang': 'purple 11% photo side is warm-water cast inside the blob',
    'achilles_tang': 'green 10% photo side is reef inside the blob',
    'moorish_idol': 'ink ceiling unset: photo border-mask under-counts the black bars',
    'humuhumu': 'purple 27% photo side is water cast; ink ceiling unset for the same',
    'ornate_butterfly': 'blue 28% photo side is low-sat water inside the blob',
    'saddle_wrasse': 'photo purple 9.9% vs art green 32%: approved art decision (2026-11)',
    'parrotfish': 'photo red 12.6% vs art 0%: approved blue-art decision (2026-11)',
    'cleaner_wrasse': 'ink 20.8% photo (dark animal) vs 3.5% art: approved station-cleaner',
    'stripebelly_puffer': 'photo purple 10.6% is reef inside the blob',
}
# species -> class -> (kind, params, 'measured SHIP/REF calibration 2026-11-15')
#   keep=(frac_floor, sat_floor) on retentions vs REF (None = that leg not judged)
#   cap_abs=<max sheet px%>, also fails at >2x the ref px% for a 0-reference class
MARKS = {
    'yellow_tang': {
        'yellow': ('keep', (0.90, 0.70), 'S 1.12/0.77'),
    },
    'convict_tang': {
        'ink': ('keep', (0.80, 0.45), 'S 1.05/0.52'),
        'yellow': ('keep', (0.80, 0.85), 'S 0.92/0.96'),
    },
    'achilles_tang': {
        'ink': ('keep', (0.80, 0.60), 'S 2.60/0.75'),
        'orange': ('keep', (0.55, 0.85), 'S 0.67/0.98'),
        'blue': ('keep', (0.50, 0.70), 'S 0.65/0.88  (the eye-ring identity)'),
    },
    'moorish_idol': {
        'ink': ('keep', (0.80, None), 'S 6.34/-'),
        'yellow': ('keep', (0.55, 0.70), 'S 0.65/0.79'),
    },
    'humuhumu': {
        'ink': ('keep', (0.80, 0.40), 'S 1.55/0.50'),
        'orange': ('keep', (0.60, 0.85), 'S 0.70/0.91'),
        'yellow': ('keep', (0.80, 0.80), 'S 4.25/0.94'),
    },
    'raccoon_butterfly': {
        'ink': ('keep', (0.80, 0.80), 'S 1.45/1.35'),
        'orange': ('keep', (0.60, 0.70), 'S 0.85/0.77'),
        'yellow': ('keep', (0.80, 0.70), 'S 1.14/0.79'),
    },
    'ornate_butterfly': {
        'ink': ('keep', (0.60, 0.70), 'S 0.77/0.83'),
        'orange': ('keep', (0.80, 0.70), 'S 1.04/0.80'),
        'yellow': ('keep', (0.80, 0.75), 'S 1.13/0.86'),
    },
    'saddle_wrasse': {
        'blue': ('keep', (0.70, 0.80), 'S 0.95/0.91'),
        'orange': ('keep', (0.80, 0.80), 'S 1.07/0.94'),
    },
    'parrotfish': {
        'blue': ('keep', (0.60, 0.65), 'S 0.92/0.75'),
    },
    'anthias': {
        'orange': ('keep', (0.80, 0.60), 'S 1.29/0.77'),
        'purple': ('keep', (0.80, 0.80), 'S 1.22/0.98'),
    },
    'spotfin': {
        'ink': ('keep', (0.80, 0.50), 'S 1.35/0.66'),
        'chroma_dark': ('keep', (0.50, None), 'S 0.94/- | pre24 2.5x ceiling'),
        'blue_vivid': ('cap_abs', 1.0, 'ref 0.20 | v24 0.09 | pre24 2.94 FAIL'),
        'near_white': ('cap_abs', 4.0, 'ref 2.7 | v24 0.0 | pre24 7.5 FAIL'),
        'body_sat': ('keep', (0.55, None), 'level metric | v24 0.67 | pre24 0.39 FAIL'),
        'yellow': ('keep', (0.60, 0.75), 'S 0.73/0.85 (pre24 passes THIS one - the'),
    },
    'stripebelly_puffer': {
        'ink': ('keep', (0.80, 0.50), 'S 1.07/0.59'),
        'yellow_vivid': ('keep', (0.75, 0.85), 'S 0.71/0.88 FAILS = KNOWN_DEFECT (a)'),
    },
    'cleaner_wrasse': {
        'blue_vivid': ('keep', (0.60, 0.75), 'S 0.70/0.84 (stripe identity)'),
        'yellow': ('keep', (0.80, 0.65), 'S 1.13/0.73'),
    },
}
# Open defects the law MUST keep catching until the art stage heals them. Removing a
# row is part of that stage's promotion commit; if the sheet starts PASSING while the
# row is listed, this script FAILS - a healed defect must be promoted, not tolerated.
# (stripebelly_puffer, yellow_vivid) was the founding guarded defect: 0.71 frac
# retention at the old 90 px cell. Stage (a) promoted the 120 px re-cut (2026-11-15,
# sheet reads 0.82/0.89 -> PASS); the row is removed in that promotion commit, and
# the standing pre-v24 spotfin control below keeps the law's teeth proven.
KNOWN_DEFECTS = {
}
CONTROL_SHEET = os.path.join(HERE, 'testdata', 'spotfin_pre-v24_r.png')
CONTROL_MUST_FAIL = 3
GREEN_MIN_FRAC = 0.15   # fish_photo_fidelity's green-swallow law, same threshold


def lum(rgb):
    return 0.2126 * rgb[..., 0] + 0.7152 * rgb[..., 1] + 0.0722 * rgb[..., 2]


def hsv(rgb):
    r, g, b = [rgb[..., i] for i in range(3)]
    mx = np.maximum(np.maximum(r, g), b)
    mn = np.minimum(np.minimum(r, g), b)
    sat = (mx - mn) / np.maximum(mx, 1e-6)
    hue = np.degrees(np.arctan2(1.732 * (g - b), 2 * r - g - b + 1e-9)) % 360.0
    return hue, sat


def class_masks(rgb, med):
    h, s = hsv(rgb)
    L = lum(rgb)
    ink = L < 0.35 * med
    def chroma(lo, hi, sf):
        return (h >= lo) & (h < hi) & (s >= sf)
    return {
        'ink': ink,
        'chroma_dark': ink & (s > 0.35),
        'near_white': L > 245,
        'yellow': chroma(45, 80, 0.30),
        'yellow_vivid': chroma(45, 80, 0.55),
        'orange': chroma(15, 45, 0.30),
        'blue': chroma(170, 255, 0.20),
        'blue_vivid': chroma(170, 255, 0.45),
        'purple': chroma(255, 330, 0.45),
    }


def station_stats(rgb, alpha=None):
    """-> {class: (frac%, mean sat%)} over the station's pixel population."""
    if alpha is None:
        alpha = np.full(rgb.shape[0], 255.0)
    body = alpha >= 250
    if not body.any():
        body = alpha > 8
    med = float(np.median(lum(rgb)[body]))
    masks = class_masks(rgb, med)
    h, s = hsv(rgb)
    out = {k: (float(m.mean()) * 100,
               float(s[m].mean()) * 100 if m.any() else 0.0) for k, m in masks.items()}
    out['body_sat'] = (None, float(np.median(s) * 100))   # level metric (frac N/A)
    out['_px'] = int(rgb.shape[0])
    return out


def ref_station(stem):
    pp = os.path.join(PHOTO, PHOTO_ALIAS.get(stem, stem) + '.jpg')
    if not os.path.exists(pp):
        return None
    if stem in REF_KEY_BGFIELD:
        import tempfile
        tmp = tempfile.mkdtemp(prefix='idmk')
        out = os.path.join(tmp, 'r.png')
        r = subprocess.run([sys.executable, PREP, pp, out, '--bgfield', '--nose', 'right'],
                           capture_output=True, text=True)
        if r.returncode:
            raise RuntimeError('bgfield ref key failed for %s: %s' % (stem, r.stderr[-400:]))
        d = np.load(out.replace('.png', '.loft.npz'), allow_pickle=True)
        rgb = d['crop'].astype(np.float32)[d['mask']]
        return station_stats(rgb)
    img = np.asarray(Image.open(pp).convert('RGB')).astype(np.float32)
    hh, ww = img.shape[:2]
    border = np.concatenate([img[:8].reshape(-1, 3), img[-8:].reshape(-1, 3),
                             img[:, :8].reshape(-1, 3), img[:, -8:].reshape(-1, 3)])
    dist = np.sqrt(((img - np.median(border, axis=0)) ** 2).sum(axis=2))
    m = dist > np.percentile(dist, 55)
    lab, n = ndimage.label(m)
    if not n:
        return None
    m = lab == (int(np.argmax(ndimage.sum(m, lab, range(1, n + 1)))) + 1)
    if m.sum() < 0.004 * hh * ww:
        return None
    rgb = img[ndimage.binary_closing(m, np.ones((9, 9)))]
    h, s = hsv(rgb)
    green = (h >= 80) & (h < 170) & (s >= 0.25)
    if green.mean() >= GREEN_MIN_FRAC:          # green-swallow law
        rgb = rgb[~green]
    return station_stats(rgb)


def ship_station(path):
    a = np.asarray(Image.open(path).convert('RGBA')).astype(np.float32)
    m = a[..., 3] > 8
    return station_stats(a[..., :3][m], a[..., 3][m])


def render_station(stem):
    jp = os.path.join(SHOTS, 'J-fish-%s.png' % JID[stem])
    sp = os.path.join(SHOTS, 'J-fish-%s-sil.png' % JID[stem])
    if not (os.path.exists(jp) and os.path.exists(sp)):
        return None
    a = np.asarray(Image.open(jp).convert('RGBA')).astype(np.float32)
    sil = np.asarray(Image.open(sp).convert('RGB')).astype(np.float32)
    if sil.shape[:2] != a.shape[:2]:
        return None
    m = (a[..., 3] >= 128) & (lum(sil) > 60)
    if m.sum() < 500:
        return None
    return station_stats(a[..., :3][m])


def judge(stem, cls, rule, ref, ship):
    kind, params = rule[0], rule[1]
    if kind == 'keep':
        ff, sf = params
        rf, rs = ref[cls]
        if rf is None:                       # level metric (body_sat)
            r = ship[cls][1] / max(rs, 1e-6)
            return (r >= ff,
                    'level %.2f (floor %.2f)  sat %.1f -> %.1f' % (r, ff, rs, ship[cls][1]),
                    r, None)
        fr = ship[cls][0] / max(rf, 1e-6)
        sr = ship[cls][1] / max(rs, 1e-6)
        okf, oks = (ff is None or fr >= ff), (sf is None or sr >= sf)
        return (okf and oks,
                'frac %.2f (floor %s) sat %.2f (floor %s)  %.2f%% -> %.2f%%  sat %.0f -> %.0f'
                % (fr, ff, sr, sf, rf, ship[cls][0], rs, ship[cls][1]), fr, sr)
    if kind == 'cap_abs':
        cap = params
        rf = ref[cls][0] or 0.0
        v = ship[cls][0]
        ceiling = max(cap, 2.0 * rf)
        return (v <= ceiling,
                'px %.2f%% (ceiling %.2f = max(abs %.2f, 2x ref %.2f))' % (v, ceiling, cap, rf),
                None, None)
    raise ValueError(kind)


def control_convictions(ref, sheet_path):
    """Return list of spotfin rule failures for one ship sheet vs ref."""
    ctl = ship_station(sheet_path)
    if ctl is None:
        return None
    caught = []
    for cls, rule in MARKS['spotfin'].items():
        ok, why, _, _ = judge('spotfin', cls, rule, ref, ctl)
        if not ok:
            caught.append('%s (%s)' % (cls, why))
    return caught


def selftest() -> int:
    """Offline: pre-v24 washed control convicts; live spotfin sheet must not match it."""
    print('identity_mark_check --selftest')
    if not os.path.isfile(CONTROL_SHEET):
        print('SELFTEST FAIL: missing control sheet %s' % CONTROL_SHEET)
        return 1
    ref = ref_station('spotfin')
    if ref is None:
        print('SELFTEST FAIL: spotfin ref station missing')
        return 1
    caught = control_convictions(ref, CONTROL_SHEET)
    if caught is None:
        print('SELFTEST FAIL: control sheet unreadable')
        return 1
    ctl_md5 = hashlib.md5(open(CONTROL_SHEET, 'rb').read()).hexdigest()[:12]
    print('  control md5 %s convicted by %d: %s'
          % (ctl_md5, len(caught), '; '.join(caught) if caught else '(none)'))
    if len(caught) < CONTROL_MUST_FAIL:
        print('SELFTEST FAIL: control NOT convicted (got %d, need %d)'
              % (len(caught), CONTROL_MUST_FAIL))
        return 1
    print('ok     pre-v24 washed spotfin convicts >= %d rules' % CONTROL_MUST_FAIL)

    live = os.path.join(FISH, 'spotfin_r.png')
    if not os.path.isfile(live):
        print('SELFTEST FAIL: missing live sheet %s' % live)
        return 1
    live_caught = control_convictions(ref, live)
    if live_caught is None:
        print('SELFTEST FAIL: live spotfin sheet unreadable')
        return 1
    print('  live spotfin convicted by %d: %s'
          % (len(live_caught), '; '.join(live_caught) if live_caught else '(none)'))
    if len(live_caught) >= len(caught):
        print('SELFTEST FAIL: live sheet as washed as pre-v24 control')
        return 1
    print('ok     live spotfin is cleaner than pre-v24 control')
    print('identity_mark_check --selftest PASS')
    return 0


def main():
    if '--selftest' in sys.argv[1:]:
        sys.exit(selftest())
    out_json = None
    if '--json' in sys.argv:
        out_json = sys.argv[sys.argv.index('--json') + 1]
    fails, reports, defect_rows, review_flags = [], [], [], []
    report = {}
    for stem in CATALOG:
        ref = ref_station(stem)
        sp = os.path.join(FISH, stem + '_r.png')
        ship = ship_station(sp) if os.path.exists(sp) else None
        ren = render_station(stem)
        if ref is None or ship is None:
            fails.append('%s: station missing (ref %s, ship %s)' % (stem, bool(ref), bool(ship)))
            continue
        rows = []
        for cls, rule in MARKS[stem].items():
            ok, why, fr, sr = judge(stem, cls, rule, ref, ship)
            key = (stem, cls)
            if key in KNOWN_DEFECTS:
                if ok:
                    fails.append('%s/%s: HEALED but still listed in KNOWN_DEFECTS (%s) - '
                                 'promote the art and remove the row' % (stem, cls, KNOWN_DEFECTS[key]))
                else:
                    defect_rows.append('  %-22s %s  OPEN DEFECT (guarded, failing): %s'
                                       % (stem + '/' + cls, why, KNOWN_DEFECTS[key]))
                continue
            if not ok:
                fails.append('%s/%s: %s' % (stem, cls, why))
            # render leg: annotate; and guard the rig (what the art kept, the tank must show)
            rend = ''
            if ren is not None and rule[0] == 'keep' and ren[cls][0] is not None:
                rr = ren[cls][0] / max(ref[cls][0], 1e-6)
                rend = '  render-frac-ret %.2f' % rr
                if ok and rr < 0.35:
                    review_flags.append('  REVIEW %s/%s: sheet retains the mark but the tank render '
                                        'reads %.2f x ref (<0.35) - rig attribution needed'
                                        % (stem, cls, rr))
            rows.append('  %-14s %-13s %s | %s%s' % (stem, cls, 'ok  ' if ok else 'FAIL', why, rend))
        report[stem] = {'ref': ref, 'ship': ship,
                        'render': ren, 'rules': {c: MARKS[stem][c][2] for c in MARKS[stem]}}
        print('\n'.join(rows))
        if stem in UNDISCLOSED:
            print('  %-14s -- not judged: %s' % (stem, UNDISCLOSED[stem]))

    print('\nKNOWN_DEFECTS guard:')
    print('\n'.join(defect_rows) if defect_rows else '  (none failing: promote + remove rows)')

    # negative control: committed pre-v24 washed bytes must be convicted by the law
    caught = control_convictions(report['spotfin']['ref'], CONTROL_SHEET) or []
    ctl_md5 = hashlib.md5(open(CONTROL_SHEET, 'rb').read()).hexdigest()[:12]
    print('\nNEGATIVE CONTROL pre-v24 spotfin (md5 %s): convicted by %d rule(s): %s'
          % (ctl_md5, len(caught), '; '.join(caught)))
    if len(caught) < CONTROL_MUST_FAIL:
        fails.append('control NOT convicted (got %d, need %d) - the law is toothless'
                     % (len(caught), CONTROL_MUST_FAIL))

    if review_flags:
        print('\n'.join(review_flags))
    if out_json:
        json.dump(report, open(out_json, 'w'), indent=1, default=float)
        print('report -> %s' % out_json)
    print('\nIDENTITY-MARK RETENTION: %s' % ('ALL RETAINED (defects guarded, control convicted)'
                                              if not fails else 'FAIL (%d)' % len(fails)))
    for f in fails:
        print('  FAIL %s' % f)
    sys.exit(1 if fails else 0)


if __name__ == '__main__':
    main()
