# pilot/archive — forensic one-offs, archived 2026-11-20 (BAKE-03)

Scripts here are measurement probes whose defect round closed and which no
gate, doc, or other tool in the repository referenced at census time
(`grep -rl <name> tools docs`, 0 hits, 2026-11-20). They are kept, not
deleted: forensic history is evidence. To reactivate: `git mv` back to
`pilot/`, re-run once against current bytes, and either wire it into a
documented entry point (check_all stage, fish_gate stage, or the pilot
README command chain) or let the round close and re-archive it.
