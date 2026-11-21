#!/usr/bin/env python3
"""film.py - one entry point into the canonical sheet-film chain (BAKE-01 slice 2).

Contains NO capture, grading, or bake logic: every subcommand exec()s the
existing production script - the drivers and bakes stay the law, this is just
a pointer you can tab-complete. Chain prose: tools/webgl/README.md, section
"Filming & baking sheets".

usage:
  film.py swim       [bakeid ...]     film 24-frame swim negatives (needs serve.py
                                      + shot_server :8082; fleet_film_run.py)
  film.py turn2      [bakeid ...]     film B2-turn 5-pose negatives (same servers)
  film.py bake       <args...>        negatives -> candidate swim sheet; wraps
                                      pilot_bake.py (--shots/--prefix/--species;
                                      REPORT.json records the grade boost)
  film.py turn1      <args...>        legacy v1 turn cells (turn_bake.py)
  film.py turn2-bake <stems...>      5-cell turn sheets from B2-turn negatives
                                      (turn2_bake.py; merges turn2_report.json)
  film.py verify     <stem>=<sheet>   accept/reject a candidate BEFORE it replaces
                                      shipped art (rebake_verify.py)
  film.py registry                    rebuild film_registry.json - re-run after
                                      EVERY film round (v1 parity provenance law)
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
# shortcut: fleet_* need playwright (system python3); bakes need PIL/numpy
# (.venv). Upgrade when the tooling envs merge - tracked by BAKE-01.
VENV = os.path.join(ROOT, '.venv', 'bin', 'python')
PY3 = 'python3'

CMD = {
    'swim':       [PY3,  'tools/webgl/pilot/fleet_film_run.py'],
    'turn2':      [PY3,  'tools/webgl/pilot/fleet_turn2_film_run.py'],
    'bake':       [VENV, 'tools/webgl/pilot_bake.py'],
    'turn1':      [VENV, 'tools/webgl/pilot/turn_bake.py'],
    'turn2-bake': [VENV, 'tools/webgl/pilot/turn2_bake.py'],
    'verify':     [VENV, 'tools/webgl/pilot/rebake_verify.py'],
    'registry':   [VENV, 'tools/webgl/pilot/film_registry_build.py'],
}

if len(sys.argv) < 2 or sys.argv[1] not in CMD:
    sys.exit(__doc__)
exe, script = CMD[sys.argv[1]]
if not os.path.sep in exe:
    import shutil
    exe = shutil.which(exe) or exe
path = os.path.join(ROOT, script)
for missing in (exe if not os.path.exists(exe) else None,
                path if not os.path.exists(path) else None):
    if missing:
        sys.exit('film.py: missing %s' % missing)
os.execv(exe, [exe, path] + sys.argv[2:])
