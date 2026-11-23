"""film_registry_build.py - rebuild pilot/film_registry.json from the negatives
currently in tools/webgl/shots plus curated species/round attributions.

The registry is the source of truth for the PROVENANCE half of the v1 parity law
(pilot/v1_parity_check.py): every filmed id owns its negative set; a bake under
one id may not consume another id's files (the 2026-11-14 yellow v1 regression -
see v0.25.22 evidence). Re-run after every film round; committed alongside the
sheets it certifies.

Curated tables below map parsed id -> (species art stem, round note, status).
status: 'current' = latest round that produced the promoted sheet;
        'diagnostic' = probe film, must NEVER be consumed by a promotion bake;
        'superseded' = older round, kept for history.

CONTINUITY LAW (2026-11-23, incident HUMUHUMU-REFILM round): the registry is
an AUTHORITY, not a cache of shots/. A rebuild must NEVER silently drop ids
whose negatives were GC'd from shots/ - a naive rebuild 2026-11-22 dropped
35 of 40 ids (restored from HEAD by hand). Rebuilds now carry every
previously registered id forward unchanged; removal requires --prune, which
refuses to run blind (prints the list, needs the literal word).
"""
import glob
import hashlib
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
SHOTS = os.path.join(HERE, '..', 'shots')
OUT = os.path.join(HERE, 'film_registry.json')

# filmed id -> (species stem or None for diagnostics, note, status)
IDS = {
    # legacy 2026-11-09 production-era rig films (the fleet's current v1 sheets
    # predate the registry; their id is recorded here attested:false by the gate)
    'yellow': ('yellow_tang', '2026-11-09 prod-era legacy rig film; superseded by snoutv1', 'superseded'),
    'convict': ('convict_tang', '2026-11-09 prod-era legacy rig film', 'superseded'),
    'achilles': ('achilles_tang', '2026-11-09 prod-era legacy rig film', 'superseded'),
    'humuhumu': ('humuhumu', '2026-11-12 rebuild film', 'superseded'),
    'parrot': ('parrotfish', '2026-11-09 prod-era film', 'current'),
    'moorish': ('moorish_idol', '2026-11-09 prod-era film', 'current'),
    'raccoon': ('raccoon_butterfly', '2026-11-12 film', 'superseded'),
    'ornate': ('ornate_butterfly', '2026-11-09 prod-era film', 'current'),
    'saddle': ('saddle_wrasse', '2026-11-12 film', 'superseded'),
    'anthias': ('anthias', '2026-11-09 prod-era film; superseded by anthiasv29 '
                '(zoned-tone welded re-film)', 'superseded'),
    'anthiasv29': ('anthias', 'zoned+welded re-film round 2026-11-21 - THE v0.25.29 v1 turn film',
                   'current'),
    'moorishv3': ('moorish_idol', 'v3 face-skin re-film round 2026-11-21 (glb 2a47568c)',
                  'current'),
    'humuhumub1': ('humuhumu', 'HUMUHUMU-REFILM gait round 2026-11-22 (uBob 0.026->0.012, '
                   'APPROVALS 16): v1 turn film of the round - turn POSE is bob-independent '
                   '(driver uBob=0 law), cell follows the new swim bake geometry', 'current'),
    'puffer': ('stripebelly_puffer', '2026-11-09 prod-era film; superseded by puffv25 '
               '(v0.25.25 stage (a) larger-cell round)', 'superseded'),
    'puffv25': ('stripebelly_puffer', 'v0.25.25 stage (a) 120 px cell film - THE v0.25.25 sheets',
                'current'),
    'cleanerv26': ('cleaner_wrasse', 'v0.25.26 stage (b) 100 px cell film (swim + v1 turn) '
                   '- THE v0.25.26 cleaner sheets', 'current'),
    'cleaner': ('cleaner_wrasse', '2026-11-10 studio film; superseded by cleanerv26 '
                '(v0.25.26 stage (b) larger-cell round; the 60x19 era)', 'superseded'),
    'spotfin': ('spotfin', '2026-11-13 loft-rebuild film; superseded by spotfinv24b', 'superseded'),
    # v0.25.24 reference-swap re-cut (Jacobson-325 adopted ref; candidate #1's
    # band washed in the lit rig, candidate #2 carries the --dark-ink fix)
    'spotfinv24': ('spotfin', 'v0.25.24 candidate #1 film (washed band - not promoted)', 'superseded'),
    'spotfinv24b': ('spotfin', 'v0.25.24 candidate #2 film - THE v0.25.24 sheets', 'current'),
    # v0.25.24 PART A reproducibility proof: re-filmed via the WIRED BAKE_GLB
    # path (no route intercept); bakes match the promoted v23 sheets within GPU
    # render noise (masks byte-identical, <=0.035% px, max |delta| 5). Never a
    # promotion source - the promoted bytes stay the v23-round sheets.
    'convictv24': ('convict_tang', 'v0.25.24 PART A repro film (proves wired GLB = promoted art)', 'diagnostic'),
    'achillesv24': ('achilles_tang', 'v0.25.24 PART A repro film (proves wired GLB = promoted art)', 'diagnostic'),
    'yellowv24': ('yellow_tang', 'v0.25.24 PART A repro film (proves wired GLB = promoted art)', 'diagnostic'),
    # yellow snout round (v0.25.21/22)
    'ytsnoutv1': ('yellow_tang', 'snoutv1 morph, legacy rig, 2026-11-14 - THE v0.25.22 film', 'current'),
    'ytpremorph': (None, 'diagnosis-only legacy-rig film of the unmorphed sculpt', 'diagnostic'),
    # v0.25.23 per-species tang morphs (each fitted to its own photo; new unique ids)
    'convictm1': ('convict_tang', 'convict m1 morph film, 2026-11-14', 'current'),
    'achillesm1': ('achilles_tang', 'achilles m1 morph film, 2026-11-14', 'current'),
    # canyon/iteration probes from earlier rounds (never consumable)
    'yellow-can': (None, 'head-on canyon diagnostic', 'diagnostic'),
    'convict-can': (None, 'head-on canyon diagnostic', 'diagnostic'),
    'achilles-can': (None, 'head-on canyon diagnostic', 'diagnostic'),
    'puffer-can': (None, 'head-on canyon diagnostic', 'diagnostic'),
    'spotfin-can': (None, 'head-on canyon diagnostic', 'diagnostic'),
    'spotfin-can2': (None, 'head-on canyon diagnostic', 'diagnostic'),
    'spotfin-can3': (None, 'head-on canyon diagnostic', 'diagnostic'),
    'anthias-i5': (None, 'tone-sweep iteration film', 'diagnostic'),
    'anthias-i9': (None, 'tone-sweep iteration film', 'diagnostic'),
    'anthias-i10b': (None, 'tone-sweep iteration film', 'diagnostic'),
    'humuhumu-i5': (None, 'tone-sweep iteration film', 'diagnostic'),
    'moorish-i5': (None, 'tone-sweep iteration film', 'diagnostic'),
    'ornate-i5': (None, 'tone-sweep iteration film', 'diagnostic'),
    'parrot-i5': (None, 'tone-sweep iteration film', 'diagnostic'),
    'raccoon-i5': (None, 'tone-sweep iteration film', 'diagnostic'),
    'saddle-i5': (None, 'tone-sweep iteration film', 'diagnostic'),
}

NEG_RE = 'B-turn-'


def md5(path):
    return hashlib.md5(open(path, 'rb').read()).hexdigest()


films = {}
for p in sorted(glob.glob(os.path.join(SHOTS, NEG_RE + '*.png'))):
    name = os.path.basename(p)
    base = name[len(NEG_RE):-4]
    k = base.rsplit('-f', 1)
    fid = k[0] if len(k) == 2 and k[1].isdigit() else base
    rec = films.setdefault(fid, {'negatives': []})
    st = os.stat(p)
    rec['negatives'].append({'file': name, 'md5': md5(p), 'bytes': st.st_size,
                             'mtime': time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(st.st_mtime))})

for fid in films:
    if fid not in IDS:
        raise SystemExit('unattributed filmed id %r - add it to IDS first' % fid)
    stem, note, status = IDS[fid]
    films[fid].update(species=stem, note=note, status=status)
    films[fid]['negatives'].sort(key=lambda n: n['file'])

# CONTINUITY LAW (see docstring): carry previously registered ids whose
# negatives are gone from shots/ forward UNCHANGED; never drop silently.
# Top-level curated sections (archival_unavailable/archival_note) are part of
# the same authority: they declare GC'd negatives as INTENTIONALLY absent, and
# v1_parity_check's registry-integrity law counts them instead of flagging
# "missing". A rebuild that drops them turns 108 lawful absences into false
# violations (caught by the fleet gate 2026-11-23, same hour as the guard).
dropped = []
PRIOR = {}
if os.path.exists(OUT):
    PRIOR = json.load(open(OUT))
    prior = PRIOR.get('films', {})
    carried = [f for f in prior if f not in films]
    for fid in carried:
        films[fid] = prior[fid]
    if carried:
        print('carried %d id(s) with GC-d negatives (unchanged): %s'
              % (len(carried), ', '.join(sorted(carried))))
    if '--prune' in sys.argv:
        if '--confirm-drop' not in sys.argv:
            raise SystemExit('--prune refuses to run blind: re-run with '
                             '--confirm-drop after reviewing the ids above')
        print('PRUNE: dropping %d id(s): %s' % (len(carried), ', '.join(sorted(carried))))
        films = {f: films[f] for f in films if f not in carried}
    elif carried:
        print('(use --prune --confirm-drop to drop them for real)')

reg = {'generated': time.strftime('%Y-%m-%d %H:%M:%S'), 'tool': 'film_registry_build.py',
       'note': 'provenance registry for the v1 parity law (v1_parity_check.py); '
               're-run after every film round',
       'films': films}
for k, v in PRIOR.items():          # curated top-level sections survive rebuilds
    if k not in reg:
        reg[k] = v
json.dump(reg, open(OUT, 'w', encoding='utf-8', newline='\n'), indent=1)
print('registry written:', OUT, len(films), 'ids,',
      sum(len(f['negatives']) for f in films.values()), 'negatives')
