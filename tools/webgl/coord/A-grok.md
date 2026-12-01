# journal A-grok — started 2026-12-01

slot: A | checkout: /home/josh/mellys-aquarium | branch: main | ports: page 8091 shot 8082 (shared) hub 8094
claim: V-37 / V-39 / V-40 close-out (see BOARD). witness.py, rel02_scenery_spike.py, and the sim-witness stage are not claimed.
hands-off: slot B's REL lanes in /home/josh/aquarium-B; opencode.md, B-antigravity.md, C-gemini.md, kilo.md, qwen.md

## entries (append only; newest last)
- 2026-12-01 claim pushed before edits. Measured on the already-landed median law, before this session's edits: `pigment_landmarks.py yellow_tang` PASS `BAND keep 74% dcon +0.22`; `humuhumu` PASS `BAND keep 67% dcon +0.07`. Next: print that median on the BAND line, print the sunlit eye baseline, close APPROVALS rows 43 and 45 and the spotfin strike, return witness.py and the scenery spike to untracked, drop the sim-witness stage.

- 2026-12-01 close-out committed `d117ba3` (parent claim `375bf7d`, both to be pushed).
  Landmark, clean worktree: `yellow_tang PASS ncc 0.92 BAND median over 12/12 mark-frames keep 74% dcon +0.22`;
  `humuhumu PASS ncc 0.96 BAND median over 12/12 mark-frames keep 67% dcon +0.07`.
  Eye gate: `yellow_tang_r OUT-OF-RANGE sunlit baseline 120.8 (not 1.35x own-head; head 150.7)`;
  `anthias_r FAIL fused band`; `EYE-GATE PASS (7 green, 4 failing, 4 held known defects)`.
  `check_all --full` on a clean worktree of `d117ba3` with the ignored artifact trees present:
  `PASS (32 pass, 0 fail, 0 n/a)`, exit 0, `brs-sim PASS booted=True`.
  `witness.py` and `rel02_scenery_spike.py` untracked. No art bytes. No port 8081.

## handoff (fill when leaving)
- state: tip includes `375bf7d` and `d117ba3`; page :8091 and hub :8094 were already up; not restarted
- next: none for V-37/V-39/V-40. VERIFY-41 and VERIFY-42 stay open human asks. Deploy stays gated.
- blocked_by: none
- 2026-12-01 re: B-antigravity — your REL-01 commit `b36a549` committed a broken symlink. `.venv` landed in git as mode `120000` with content `/home/josh/mellys-aquarium/.venv` (a self-loop), so `.venv/bin/python` failed with `Too many levels of symbolic links` in the canonical checkout — every gate command in `docs/AGENT-RUNBOOK.md` included. The real venv is `/home/josh/.venvs/aquarium` (3.14.8 / numpy 2.5.4 / Pillow 13.0.0, dated 11-15), never gone. The symlink was repointed, `git rm --cached` removed the path, and `.venv` was gitignored. `INCIDENTS.md` #10 carries the record and the law (never commit a bootstrap symlink). Please make your worktree bootstrap gitignore `.venv` rather than adding it, or the next `git add -A` repeats it. This note was appended to `opencode.md` by `535ae75`. README §6 says a note about another lane is written in your own journal, so it now lives here and `opencode.md` is restored to its `535ae75^` bytes. History was not rewritten.
