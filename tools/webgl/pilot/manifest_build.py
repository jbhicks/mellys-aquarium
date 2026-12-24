#!/usr/bin/env python3
"""manifest_build.py - FISH-ART-01 slice 1: the canonical asset manifest.

ONE join over the >=6 hand-maintained species tables (measured 2026-11-19,
DECISION-LOG): main.js FLEET/GLB/BAKE_GLB, source/fish_catalog.brs, fish_cfg.py,
swim.py FRAME/SPECIES, film_registry, bake_provenance, and the bytes in
images/fish. It adds NO new law: every field is read from a table that already
exists; the join itself is the new (curated, reviewable) fact. GLB live/bake
variants, hashes, and provenance state are recorded so a rename or a retired
stand-in (the e91f077 class) fails the checker instead of shipping.

Output: tools/fish-3d/fish_manifest.json. Rebuild after any art/asset change,
like film_registry. manifest_check.py enforces consistency; keep the two in
sync. Studio-id vs sheet-stem vs filmed-id naming is joined explicitly below.
"""
import glob
import hashlib
import json
import os
import re
from PIL import Image
import sys
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
sys.path.insert(0, HERE)                 # sibling pilot modules (frames_law)
from frames_law import runtime_frames    # V-38: the swim cell count IS fishFrames()

SWIM_FRAMES = runtime_frames()
OUT = os.path.join(ROOT, 'tools', 'fish-3d', 'fish_manifest.json')

# Curated join, the manifest's own table (film_registry IDS style): channel
# stem -> studio id. Stems absent here have no studio 3D body (photo route);
# studio ids listed with None are studio-only members. Reviewed 2026-11-19.
STEM2STUDIO = {
    'achilles_tang': 'achilles', 'anthias': 'anthias', 'cleaner_wrasse': 'cleaner',
    'convict_tang': 'convict', 'garibaldi_damselfish': 'garibaldi_damselfish',
    'green_chromis': 'green_chromis', 'hawaiian_sergeant': 'hawaiian_sergeant',
    'humuhumu': 'humuhumu', 'mandarin_fish': 'mandarin_fish',
    'moorish_idol': 'moorish', 'ornate_butterfly': 'ornate',
    'pacific_blue_tang': 'pacific_blue_tang', 'parrotfish': 'parrot',
    'queen_angelfish': 'queen_angelfish', 'raccoon_butterfly': 'raccoon',
    'saddle_wrasse': 'saddle', 'spotfin': 'spotfin',
    'stripebelly_puffer': 'puffer', 'yellow_tang': 'yellow',
}
STUDIO_ONLY = {'butterfly': 'copperband sculpt: studio-only species, no channel art'}
# BAKE-05: special-class entries carry their own `cell` (BAKE-05 half-1 dims
# law). cleaner_wrasse [100,31] equals the shipped-sheet-derived cell in
# fish; whitetip [350,120] has NO shipped sheet (rare visitor) so the
# manifest is its only source of truth - the value swim.FRAME always ran.
RUNTIME_SPECIAL = {'cleaner_wrasse': {
    'note': 'cleaning-station resident: sheet art loaded directly in '
            'fish_behavior.brs, not in the catalog array', 'cell': [100, 31]}}
# channel stems with no 3D studio body (direct-2D photo art from day one)
PHOTO_ROUTE = ['clown_wrasse', 'flame_angel', 'milletseed_butterfly', 'pyramid_butterfly']
VISITORS = {'whitetip': {'note': 'rare visitor (not a catalog species), '
                                 'swim.py FRAME table', 'cell': [350, 120]}}


def sha(p):
    return hashlib.sha256(open(p, 'rb').read()).hexdigest()


def read(p):
    return open(os.path.join(ROOT, p), encoding='utf-8', errors='replace').read()


def studio_tables():
    # SPECIES / GLB / BAKE_GLB moved verbatim into fish.js (2026-11-25).
    # Concatenate so a table that stays in main.js still parses.
    js = read('tools/webgl/main.js') + '\n' + read('tools/webgl/fish.js')
    fleet = {m[0]: {'glb_key': m[1], 'flip': 'flip: true' in m[2]}
             for m in re.findall(r"\{ id: '([a-z0-9_]+)',\s*glb: '([a-z0-9_]+)',(.*)", js)}
    glb = dict(re.findall(r"^\s{2}([a-z0-9_]+): '(/tools/[^']+)',", js, re.M))
    return fleet, glb


def yaw_laws():
    """Turn pose angles PARSED from the bake tools (never hand-copied - if the
    law text moves, the build aborts instead of recording a dead contract)."""
    m = re.search(r'3 yaw poses ([\d./]+)deg',
                  read(os.path.join('tools', 'webgl', 'pilot', 'turn_bake.py')))
    if not m:
        sys.exit('turn_bake.py yaw law moved - re-derive before recording it')
    v1 = [float(x) for x in m.group(1).split('/')]
    m = re.search(r'\[([\d., ]+)\]\[k\]',
                  read(os.path.join('tools', 'webgl', 'pilot', 'turn2_bake.py')))
    if not m:
        sys.exit('turn2_bake.py yaw law moved - re-derive before recording it')
    v2 = [float(x) for x in m.group(1).split(',')]
    return v1, v2


def build():
    fleet, glb = studio_tables()
    brs = read('source/fish_catalog.brs')
    stems = re.findall(r'file: "([a-z0-9_]+)"', brs)
    sheet_stems = [os.path.basename(p)[:-len('_r.png')] for p in
                   glob.glob(os.path.join(ROOT, 'images', 'fish', '*_r.png'))]
    # FM02-RT6 bank-class law: images/fish/bank_<stem>_{r,l}.png are 2-cell
    # posture stills (dive, climb) loaded by NAME CONVENTION in source/main.brs
    # bankArtFor (fw = int(GetWidth()/2)) - not swim sheets, the same exclusion
    # class turn_/turn2_ sheets already enjoy. Excluded from sheet_stems here
    # (no fish_manifest.json registration yet - package-time debt, APPROVALS row
    # 102) and held to their OWN class rule below: width a whole number of 2
    # cells, height > 0. The swim 12-cell law does NOT apply to them.
    for p in sorted(glob.glob(os.path.join(ROOT, 'images', 'fish', 'bank_*_r.png'))):
        w, h = Image.open(p).size
        if w % 2 or h <= 0:
            raise SystemExit('manifest: %s bank sheet %dx%d violates the 2-cell '
                             'still law (bankArtFor fw = int(GetWidth()/2))'
                             % (os.path.basename(p), w, h))
    sheet_stems = [s for s in sheet_stems
                   if not s.startswith(('turn_', 'turn2_', 'bank_'))]
    fish_stems = sorted((set(stems) | set(sheet_stems)) - {'garden_eel'})
    prov = json.load(open(os.path.join(HERE, 'bake_provenance.json')))
    photo_recs = [r for r in prov if r.get('tool')]   # photo-route records only
    reg = json.load(open(os.path.join(HERE, 'film_registry.json')))['films']
    t2rep = json.load(open(os.path.join(HERE, 'turn2_report.json'))).get('species', {})
    out = {'generated': datetime.now(timezone.utc).isoformat(timespec='seconds'),
           'tool': 'tools/webgl/pilot/manifest_build.py',
           'note': 'FISH-ART-01 canonical asset manifest. Rebuild after any '
                   'asset/art change; manifest_check.py gates it.',
           'fish': {}, 'studio_only': STUDIO_ONLY,
           'runtime_special': RUNTIME_SPECIAL, 'visitors': VISITORS}
    for stem in fish_stems:
        sid = STEM2STUDIO.get(stem)
        row = {'class': None}
        # sheets (product truth)
        sheets = {}
        for pre in ('', 'turn_', 'turn2_'):
            for suf in ('r', 'l'):
                name = '%s%s_%s.png' % (pre, stem, suf)
                p = os.path.join(ROOT, 'images', 'fish', name)
                if os.path.exists(p):
                    sheets[pre + suf] = {'file': 'images/fish/' + name, 'sha256': sha(p)}
        row['sheets'] = sheets
        # studio 3D body + GLB variants
        if sid:
            key = fleet[sid]['glb_key']
            live = glb.get(key) or glb.get(key + '_v2')
            row['studio'] = {'id': sid, 'flip': fleet[sid]['flip'],
                             'glb_live': live}
            if live:
                p = os.path.join(ROOT, live.lstrip('/'))
                row['studio']['glb_live_sha256'] = sha(p) if os.path.exists(p) \
                    else 'FILE-MISSING'
            # v2/flat species resolve through the loader's _v2 rule; record it
            if key + '_v2' in glb:
                row['studio']['glb_v2_rule'] = glb[key + '_v2']
        # provenance: photo-route record wins, else registry current round, else legacy
        photo = [r for r in photo_recs if r.get('species') == stem]
        ids = sorted(k for k, v in reg.items() if v.get('species') == stem)
        row['filmed_ids'] = {k: reg[k]['status'] for k in ids}
        # class + provenance ladder: an emitted photo-route record (strongest) >
        # flat-render class (AI_FLAT_SOURCE classification, DECISION-LOG 11-19) >
        # 3D-film (has studio body + registry rounds) > photo-cutout (real-photo
        # 2D species baked before today's emitter). Pre-emitter states are
        # explicit, never silent.
        if photo:
            row['class'] = '2d-photo-route'
            row['provenance'] = {'tool': photo[-1]['tool'], 'card': photo[-1].get('card'),
                                 'params': photo[-1].get('params'), 'state': 'attested'}
        elif stem in load_ai_flat():
            row['class'] = 'flat-render-2d'
            row['provenance'] = {'state': 'pre-emitter bake from AI flat render source; '
                                  'art provenance in tools/fish-3d/CREDITS.md'}
        elif sid:
            row['class'] = '3d-film'
            cur = [k for k, v in row['filmed_ids'].items() if v == 'current']
            row['provenance'] = {'state': 'registry rounds' if cur else 'legacy/unattested',
                                  'current_ids': cur}
        else:
            row['class'] = 'photo-cutout-2d'
            row['provenance'] = {'state': 'pre-emitter direct-2D bake; v1-parity law P '
                                  'owns byte certification'}
        rp = os.path.join(ROOT, 'images', 'fish', stem + '_r.png')
        if os.path.exists(rp):
            w, h = Image.open(rp).size
            # The cell is the sheet width divided by the RUNTIME frame count. The old
            # literal ("24 if w % 24 == 0 else 12") could not see the F12 diet: a
            # 12-cell sheet is still divisible by 24, so it recorded a half-size cell
            # and every consumer that multiplies cell x frames (RAM law, studio TARGET_W)
            # silently desynced from the bytes.
            if w % SWIM_FRAMES:
                raise SystemExit('manifest: %s swim width %d is not a whole number of '
                                 'fishFrames() (=%d) cells' % (stem, w, SWIM_FRAMES))
            row['cell'] = [w // SWIM_FRAMES, h]
        # FISH-MOVE-01 clause 3: the turn/bake contract, recorded not implicit.
        # frames+cell measured from shipped bytes, yaw laws parsed from the bake
        # tools, and the v2 anatomical pivot joined from the bake report.
        if 'cell' in row:
            y1, y2 = yaw_laws()
            rep = t2rep.get(stem)
            turn = {}
            for kind, yaws, f in (('v1', y1, 'turn_%s_r.png'),
                                  ('v2', y2, 'turn2_%s_r.png')):
                p = os.path.join(ROOT, 'images', 'fish', f % stem)
                if not os.path.exists(p):
                    continue
                tw = Image.open(p).size[0]
                d = {'frames': tw // row['cell'][0], 'cell': row['cell'],
                     'yaw_deg': yaws}
                if kind == 'v2' and rep:
                    d['pivot_in_cell'] = rep['pivot_in_cell']
                turn[kind] = d
            if turn:
                row['turn'] = turn
        # C9 law: a rebuild must never DROP the curated `behavior` block (BAKE-05
        # half-2 owns the region, the builder only joins derived facts). Carry the
        # curated fields forward verbatim unless a future builder authors them itself.
        if os.path.exists(OUT):
            try:
                prev = json.load(open(OUT, encoding='utf-8')).get('fish', {}).get(stem, {})
            except (ValueError, OSError):
                prev = {}
            for k in ('behavior',):
                if k in prev and k not in row:
                    row[k] = prev[k]
        out['fish'][stem] = row
    out['creatures'] = {'garden_eel': 'runtime creatureCatalog sprite class; no film '
                        'driver yet (BAKE-01 clause activates here)',
                        'moray': 'LIFE-02: horizontal crevice-emergence creature, NO runtime '
                        'row yet (sheet candidate pending human verdict; crevice substrate '
                        'anchor is a REEF-07-class pending clause)'}
    return out


def main():
    out = build()
    json.dump(out, open(OUT, 'w', encoding='utf-8', newline='\n'), indent=1, sort_keys=True)
    print('manifest: %d fish, %d studio-only, %d visitors -> %s'
          % (len(out['fish']), len(out['studio_only']), len(out['visitors']),
             os.path.relpath(OUT, ROOT)))


def load_ai_flat():
    sys.path.insert(0, HERE)
    import pigment_landmarks
    return sorted(pigment_landmarks.AI_FLAT_SOURCE)


if __name__ == '__main__':
    main()
