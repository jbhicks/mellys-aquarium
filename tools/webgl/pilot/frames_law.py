"""frames_law.py - ONE copy of the swim cell-count law (V-38 promotion contract).

The runtime decides how many swim poses exist: `function fishFrames()` in
source/fish_catalog.brs. Every on-disk consumer that slices *_r/_l swim sheets
must DERIVE that number, never hard-code it. A literal 24 silently sliced a
12-cell sheet into 24 half-cells (1320 % 24 == 0, so no arithmetic error
survives to complain) - the class of silent failure the F12 diet exposed in
eight files, see docs/DECISION-LOG.md 2026-11-30.

Usage:  from frames_law import FISH_FRAMES   (import-time read, raises if absent)
        from frames_law import runtime_frames()  (re-read, e.g. after edits)
"""
import os
import re

PILOT = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(PILOT)))
CATALOG = os.path.join(ROOT, 'source', 'fish_catalog.brs')

_PATTERN = re.compile(r'function fishFrames\(\) as integer.*?return (\d+)', re.S)


def runtime_frames(path=None):
    """The shipped runtime's swim cell count, straight from the BrightScript."""
    text = open(path or CATALOG, encoding='utf-8').read()
    m = _PATTERN.search(text)
    if not m:
        raise SystemExit('fishFrames() not found in %s' % (path or CATALOG))
    return int(m.group(1))


# Turn the art law into a constant for importers that slice sheets in a loop.
# Overridable per-process (tests/probes may set it) but the default IS the runtime.
FISH_FRAMES = runtime_frames()
