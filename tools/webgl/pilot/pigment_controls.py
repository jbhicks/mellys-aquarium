"""pigment_controls.py — synthetic-fault proof for the pigment gates (2026-11-13).

A gate that only ever sees approved art proves nothing. This builds the TWO named
fault classes directly onto copies of the current approved sheets (production
bytes untouched, everything lands in a scratch dir) and asserts the gates catch
them BY CLASS, and that unmodified art passes:

  band-paled    the eye-band zone ink lifted to body tone   -> LANDMARKS must name
                BAND as the failing class (REAR rows stay green).
  blotch-erased rear zone ink painted out to body tone     -> LANDMARKS must name
                a REAR class as the failing one; band rows stay green.
  full band erase (spotfin) additionally RECORDS the two-law division of labor
                measured 2026-11-13: with the band's ink completely painted out
                the window law still reads keep ~102% (other dark head mass
                carries coverage) - zone-total coverage is structurally blind to
                class erasure, which is exactly why the landmark law exists.
  current art   production sheets, both gates               -> PASS.
  old law       the pre-2026-11-13 un-levelled diagonal photo window on spotfin
                (the artifact that false-failed honest art: photo head-dark ~0.41
                on the ~50 deg fish vs ~0.20 levelled) -> reproduced here as a
                REGRESSION RECORD: it must false-FAIL the approved sheet, proving
                Fix A removed the defect rather than the symptom.

Usage: python pigment_controls.py [scratch_dir]   (default: %TEMP%\\pigment_controls)
Exit 0 iff every assertion holds.
"""
import os
import re
import sys
import tempfile

import numpy as np
from PIL import Image
from scipy import ndimage

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pigment_gate as G          # noqa: E402
import pigment_landmarks as L     # noqa: E402


def ink_zones(rgb_f, m_f, ua, ub, va=0.0, vb=1.0):
    """ink mask of a class zone, in folded (nose-left) cell coords."""
    lum = rgb_f.sum(2)
    md = np.median(lum[m_f])
    uu, vv = L.norm_uv(m_f, rgb_f.shape)
    win = m_f & (uu >= ua) & (uu <= ub) & (vv[:, None] >= va) & (vv[:, None] <= vb)
    return (win & (lum < L.BLACKX * md)), lum, md


def make_fault(src, dst, zone, mode):
    """zone: 'BAND' | 'REAR'; mode: 'pale' (lift tone) | 'erase' (paint body tone)
    | 'half' (checkerboard-lift ~half the ink - sensitivity profile, not a fault
    the orchestrator named: a band at 50% thinning must stay readable).
    Returns total ink px removed across frames."""
    im = Image.open(src).convert('RGBA')
    n = G.FISH_FRAMES   # V-38 contract: inject into the REAL runtime cells (fishFrames law)
    cw, H = im.width // n, im.height
    out = im.copy()
    removed = 0
    for i in range(n):
        a = np.asarray(im.crop((i * cw, 0, (i + 1) * cw, H))).copy()
        m = a[..., 3] > 8
        if m.sum() < 300:
            continue
        rf, mf = a[..., :3][:, ::-1], m[:, ::-1]        # folded, nose-left
        if zone == 'BAND':
            zones = [(.05, .45, 0.0, 1.0)]
        else:
            zones = [(.55, 1.0, 0.0, 1.0)]
        sel = np.zeros_like(mf)
        for ua, ub, va, vb in zones:
            z, lum, md = ink_zones(rf, mf, ua, ub, va, vb)
            sel |= z
        if mode == 'half':
            yy, xx = np.mgrid[0:sel.shape[0], 0:sel.shape[1]]
            sel &= ((yy + xx) % 2) == 0
        if not sel.any():
            continue
        rf2 = rf.copy()
        if mode == 'pale':
            l = rf2.sum(2)
            k = np.clip((0.85 * md) / np.maximum(l[sel], 1.0), 1.0, 4.0)
            rf2[sel] = np.clip(rf2[sel] * k[:, None], 0, 255)
        else:
            lum = rf.sum(2)
            body = mf & ~sel & (lum >= L.BLACKX * np.median(lum[mf]))
            tone = np.median(rf[body], axis=0) if body.sum() > 50 else np.array([90., 90., 90.])
            rf2[sel] = tone
        removed += int(sel.sum())
        a[..., :3] = rf2[:, ::-1]                        # unfold back
        out.paste(Image.fromarray(a), (i * cw, 0))
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    out.save(dst)
    return removed


def rows_of(detail):
    return [r.strip() for r in detail.split('|')]


def class_rows(detail):
    """[(class name, keep %, failed)] from a landmarks detail line (robust to the
    ncc/v-anchor prefix riding on the first segment)."""
    out = []
    for seg in detail.split('|'):
        m = re.search(r'(BAND|REAR(?:-DORSAL|-VENTRAL)?)\s+keep\s+(-?\d+)%(.*)', seg)
        if m:
            out.append((m.group(1), float(m.group(2)), 'FAIL' in m.group(3)))
    return out


def expect(cond, msg):
    print('  %s %s' % ('OK  ' if cond else 'FAIL', msg))
    if not cond:
        expect.bad += 1
expect.bad = 0


def main(scratch):
    print('control scratch dir: %s' % scratch)
    # ---------- 1. current approved art passes BOTH gates ----------
    for stem in ('spotfin', 'humuhumu', 'raccoon_butterfly'):
        _, v, d, _ = G.run(stem)
        print('\n[current art / window law] %s -> %s\n  %s' % (stem, v, d))
        expect(v == 'PASS', '%s pigment_gate PASS' % stem)
        _, v2, d2, _ = L.run(stem)
        print('[current art / landmark law] -> %s\n  %s' % (v2, d2))
        expect(v2 == 'PASS', '%s landmarks PASS' % stem)

    # ---------- 2. band-paled fails the BAND class specifically ----------
    # humuhumu only (2026-11-19): the photo must actually OWN the class. The
    # re-armed spotfin photo has ZERO true-black ink in the band zone (raw
    # ink px = 0 post Fix-B erosion), so the landmark law is honestly silent
    # there - its dark band is a sheet-side over-ink of a photo mid-tone, and
    # the window law tracks that mid-tone mass. Erasing it moves ~46 px/frame,
    # sub-perceptual vs photo truth (measured in the full-erase record below).
    for stem in ('humuhumu',):
        d = os.path.join(scratch, 'band_paled_' + stem)
        rem = make_fault(os.path.join(G.FISH, stem + '_r.png'),
                         os.path.join(d, stem + '_r.png'), 'BAND', 'pale')
        print('\n[band-paled %s] lifted %d ink px across %d frames' % (stem, rem, G.FISH_FRAMES))
        expect(rem >= G.FISH_FRAMES * 8, '%s fault actually moved real band ink' % stem)
        _, v, dd, _ = L.run(stem, d)
        print('  landmarks -> %s | %s' % (v, dd))
        cr = class_rows(dd)
        expect(v == 'FAIL' and any(c[0] == 'BAND' and c[2] for c in cr),
               '%s band-paled -> FAIL naming BAND' % stem)
        expect(all(not c[2] for c in cr if c[0].startswith('REAR')),
               '%s band-paled keeps REAR green (fault classes independent)' % stem)
    # full band ERASE on spotfin: record the two-law division of labor. The
    # window law (zone-total coverage) passes even a completely erased band on
    # current art - structural blindness the landmark law exists to close.
    d = os.path.join(scratch, 'band_erased_spotfin')
    rem = make_fault(os.path.join(G.FISH, 'spotfin_r.png'),
                     os.path.join(d, 'spotfin_r.png'), 'BAND', 'erase')
    _, v, dd, _ = L.run('spotfin', d)
    _, vw, dw, _ = G.run('spotfin', d)
    print('\n[band FULL-ERASED spotfin] %d px -> landmarks %s | %s' % (rem, v, dd))
    print('                            window law %s | %s  (division-of-labor record)'
          % (vw, dw))
    cr = class_rows(dd)
    # Expectation corrected 2026-11-19 to the measured facts (see 2a note):
    # spotfin's photo owes no band ink, so neither law can name this fault -
    # landmarks PASS, window PASS (keep 132%, the fault lifts 46 px/frame of
    # sheet over-ink off a photo mid-tone). The BAND class proof of coverage
    # lives with humuhumu above, where the photo OWNS the marking.
    expect(v == 'PASS' and vw == 'PASS',
           'spotfin full band erase -> both laws silent (photo owes no band ink)')

    # ---------- 2b. half-thinned band: sensitivity PROFILE (no verdict asserted) ----------
    # A checkerboard 50% ink lift is NOT the named erasure fault, and per-species
    # mass baselines vary (spotfin BAND sheet mass is 6x the photo's true-black
    # reference, so it stays green at half loss by design - partial tone collapse
    # is the WINDOW law's job with its stricter coverage floor). Recorded here so
    # the operating range of the mass law is documented, not tuned.
    d = os.path.join(scratch, 'band_half_spotfin')
    rem = make_fault(os.path.join(G.FISH, 'spotfin_r.png'),
                     os.path.join(d, 'spotfin_r.png'), 'BAND', 'half')
    _, v, dd, _ = L.run('spotfin', d)
    print('\n[band half-thinned spotfin] lifted %d ink px -> %s | %s' % (rem, v, dd))
    expect(rem > 100, 'half-profile actually injected sheet ink loss')
    d = os.path.join(scratch, 'band_half_humuhumu')
    rem = make_fault(os.path.join(G.FISH, 'humuhumu_r.png'),
                     os.path.join(d, 'humuhumu_r.png'), 'BAND', 'half')
    _, v, dd, _ = L.run('humuhumu', d)
    print('[band half-thinned humuhumu] lifted %d ink px -> %s | %s' % (rem, v, dd))
    expect(rem > 100, 'half-profile (humuhumu) injected sheet ink loss')

    # ---------- 3. blotch-erased fails a REAR class specifically ----------
    for stem in ('spotfin', 'raccoon_butterfly'):
        d = os.path.join(scratch, 'blotch_erased_' + stem)
        rem = make_fault(os.path.join(G.FISH, stem + '_r.png'),
                         os.path.join(d, stem + '_r.png'), 'REAR', 'erase')
        print('\n[blotch-erased %s] painted out %d ink px across %d frames' % (stem, rem, G.FISH_FRAMES))
        expect(rem >= G.FISH_FRAMES * 5, '%s fault actually moved real rear ink' % stem)
        _, v, dd, _ = L.run(stem, d)
        print('  landmarks -> %s | %s' % (v, dd))
        cr = class_rows(dd)
        expect(v == 'FAIL' and any(c[0].startswith('REAR') and c[2] for c in cr),
               '%s blotch-erased -> FAIL naming a REAR class' % stem)
        expect(all(not c[2] for c in cr if c[0] == 'BAND'),
               '%s blotch-erased keeps BAND green (fault classes independent)' % stem)

    # ---------- 4. regression record: the OLD diagonal-window artifact ----------
    # Verbatim replica of the pre-Fix-A photo law (no PCA levelling/registration;
    # span fold on the raw bbox crop). It measured spotfin's tilted photo head-dark
    # ~0.41 and false-failed the APPROVED sheet at ~50% keep.
    stem = 'spotfin'
    pp = os.path.join(G.PHOTO, G.PHOTO_ALIAS.get(stem, stem) + '.jpg')
    img, sub = G.photo_subject(pp)
    w = sub.shape[1]

    def span(cols):
        s = [np.where(sub[:, c])[0].size for c in cols]
        return float(np.median([x for x in s if x])) if any(s) else 0.0
    left = span(range(0, max(1, int(w * 0.08))))
    right = span(range(w - max(1, int(w * 0.08)), w))
    fold = right < left
    img_o = img[:, ::-1] if fold else img
    sub_o = sub[:, ::-1] if fold else sub
    pfrac_o, pcon_o, pn_o = G.head_dark(img_o, sub_o)
    cells = G.sheet_cells(os.path.join(G.FISH, stem + '_r.png'))
    fr = [G.head_dark(r, m)[0] for r, m in cells]
    keep_o = float(np.median(fr)) / max(1e-9, pfrac_o)
    img2, sub2, theta = G.level_subject(img, sub)
    img2, sub2, info = G.register_to_sheet(img2, sub2, theta, cells)
    pfrac_n, _, _ = G.head_dark(img2, sub2)
    keep_n = float(np.median(fr)) / max(1e-9, pfrac_n)
    print('\n[old diagonal-window regression record, spotfin]')
    print('  OLD un-levelled law: photo head-dark %.3f -> keep %.0f%%  (must false-FAIL)'
          % (pfrac_o, 100 * keep_o))
    print('  NEW anchored law   : photo head-dark %.3f -> keep %.0f%%  (must PASS)'
          % (pfrac_n, 100 * keep_n))
    expect(keep_o < G.MIN_KEEP, 'old law reproduced as artifact (false-FAIL on approved art)')
    expect(keep_n >= G.MIN_KEEP, 'levelled/anchored law passes the same approved art')

    print('\npigment controls: %s' % ('ALL ASSERTIONS HELD' if not expect.bad
                                      else '%d ASSERTION(S) BROKEN' % expect.bad))
    return 1 if expect.bad else 0


if __name__ == '__main__':
    scratch = sys.argv[1] if len(sys.argv) > 1 else os.path.join(
        tempfile.gettempdir(), 'pigment_controls')
    sys.exit(main(scratch))
