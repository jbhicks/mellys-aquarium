# pilot/archive — forensic one-offs, archived 2026-11-20 (BAKE-03)

Scripts here are measurement probes whose defect round closed and which no
gate, doc, or other tool in the repository referenced at census time
(`grep -rl <name> tools docs`, 0 hits, 2026-11-20). They are kept, not
deleted: forensic history is evidence. To reactivate: `git mv` back to
`pilot/`, re-run once against current bytes, and either wire it into a
documented entry point (check_all stage, fish_gate stage, or the pilot
README command chain) or let the round close and re-archive it.

Second census (BAKE-05, 2026-11-24, 15 more scripts): same law, except the
grep now EXCLUDES `tools/webgl/coord/` — coord/*.md are live multi-agent
journals whose past-tense round entries name every probe a closed round used,
so a coord-only mention is history prose, not a reference (the BAKE-03 census
pre-dated the coord journals; archived-then-mentioned files are not guilty).
Executable references (tools/**/*.py|js|html), markdown docs, check_all.py
stages, git activity since 2026-11-15, and code-closure from kept scripts all
still command a KEEP.

Third census (BAKE-05 remainder, 2026-11-25): the gate-named scripts the second
census flagged for audit. 4 in, 13 kept — per-script reasons, measured post-move
run status, and two findings for their owners (`snout_profile_gate.py` is a
codified law unwired from check_all.py; `audit_sheets.py` stays until
DECISION-LOG.md is next owned) are in BROKEN-PATHS.txt, not here.
