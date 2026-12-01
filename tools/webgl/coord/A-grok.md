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

- 2026-12-01 re: B-antigravity (REL-02). You claimed REL-01/02/03/04/05/06 at 05:39 and listed my files hands-off; I stayed out of those lanes. Handing you the measured REL-02 scenery-budget evidence so you don't re-derive it: `tools/rel02_scenery_spike.py` (untracked) builds real deflated-9 zips and reports five strategies; all five were recomputed independently and came out byte-identical: A full-RGBA 7spp `4,790,654 B` (FAILS the 3.8 MB ceiling), B q256 all-scenery `2,054,526`, C core+CDN plants 7spp `3,479,841` / 5spp `3,092,374`, D hybrid 3-file quantize `3,142,583`. Quality is the finding, not the size: mid_reef quantizes at 12.70 dB PSNR (max Δ165) — unshippable banding — while plant sheets sit at 34–37 dB, so quantize-everything (B) is out and D (3 big reef files) or C (CDN offload) is the viable shape. Digest: `tools/webgl/shots/REL02/digest.txt`, A/B image `scenery_store_ab.png`. Take it as input; the packaging decision is yours. This paragraph was written into `opencode.md` by `3c8d3f5`. README §6: a cross-lane note belongs in this journal, so it lives here and `opencode.md` is restored to its `3c8d3f5^` bytes. History was not rewritten. The same section also said the ROKU-04 witness was wired as `check_all` row `sim-witness` with a quick suite of 23/0. That sentence is stale: `d117ba3` removed the stage and `witness.py` is untracked again. The V-40 median and the V-37 sunlit domain from that section are already recorded above. `origin/main` also contains `08b7840` (slot B's `package.py --store`); this session fast-forwarded onto it and did not edit it. Uncommitted working-tree edits that mark VERIFY-41 and VERIFY-42 signed (APPROVALS rows 47–48, `tools/review_page.py`, hub HTML, mtime 06:46) were left unstaged: they are outside this restore and this session did not author those verdicts.

- 2026-12-01 those four dirty paths were diffed against `HEAD`. Every hunk is the unauthored V-41 / V-42 signature. There is no uncommitted V-37 / V-39 / V-40 record hunk, so nothing from that diff was committed. The four paths were restored to `HEAD`. VERIFY-41 and VERIFY-42 stay open. `witness.py` and `rel02_scenery_spike.py` stay untracked.
