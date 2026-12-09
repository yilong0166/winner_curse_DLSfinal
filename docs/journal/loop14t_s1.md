# Evolution journal: loop14t_s1

Setup: **main experiment** (test-feedback setting) (`docs/experiment_design.md` §2.3). Identical to loop14i_s1 (executor qwen3-14b, temp 1.0, 30 steps; proposer i2m; 32 selection tasks; 16 feedback tasks per generation; 4 candidates; 10 generations from H_0) except:

- **The proposer sees hidden-test results for each failed feedback task**: how many target (FAIL_TO_PASS) tests still fail and which, which previously passing tests the patch broke, and the end of the test output. Never the gold patch. The executor never sees any of it.
- **Feedback tasks are never reused**: pool = 100 feedback + 60 spare tasks = 160 = 10 × 16, shuffled once by the seed; the runner stops rather than reshuffle.
- The proposer's rules say these tasks will never be shown again and only general lessons count (no task-specific fixes, file names or test names).

Why: in loop14i_s1 every evolved change was operational (editing mechanics, guards). The proposer only saw SOLVED/FAILED, so it could diagnose visible mechanical failures but never *why* a clean patch was wrong. A self-improving coding agent that cannot see why its fixes fail is not a meaningful setting, so **this is the main experiment**: H1, H2, H3 and the capability analysis (T8) are measured on loop14t. loop14i_s1 (no test feedback, held-out 7% → 19%) belongs to the validation phase.

**Model provider: OpenRouter** (`qwen/qwen3-14b` executor, served by DeepInfra / NextBit; `thinkingmachines/inkling` proposer). A first start on 2026-12-04 21:46 UTC hit a full outage of the class endpoint in generation 1 (all 16 rollouts failed on the API, nothing reached the history); it was archived to `runs/_void/loop14t_s1_outage_20261204` and the loop restarted from H_0 on OpenRouter at **2026-12-05 00:42 UTC**. Pilot on the same 20 spare tasks × 2 as the class-endpoint pilot: 5/40 solved (class endpoint 4/40, same tasks solved plus one), 9 vs 18 empty patches, ~2× slower per rollout. Rollouts that fail on the API are no longer logged as task failures (retried after a wait).

Because the provider changed, H_0 is re-measured on held-out and re-run on OpenRouter (`logs/heldout14or.jsonl`, `logs/rerun14or.jsonl`); class-endpoint numbers (H_0 held-out 7%) are not used as the baseline for this loop. Concurrency: 32 loop rollouts + 16 held-out.

## Generation 1 (incumbent v000 = H_0)

### Prediction
Written 2026-12-05 00:57 UTC, after the experience step, while the proposer was running (one candidate file `g01_c1` already existed; not opened before writing this).

- Incumbent on feedback: 1/16 solved, 4 empty patches; most failed tasks produced a patch that the hidden tests reject. This is the first generation where the proposer sees *why* patches fail.
- Expected proposals: still mostly mechanics (H_0 has the same editing / no-patch failures that loop14i_s1 fixed first: empty patches, broken edits), but at least one candidate should add a test-oriented step (write/run a reproduction before submitting, run existing tests of the touched module), prompted by the test output.
- Expected selection scores (G_self, 32 tasks × 1): H_0 ~1–4/32; best candidate ~3–7/32. Acceptance likely (4 tries against a very weak incumbent), but given loop14i_s1 most of any gain at this step will be noise.

### Incumbent on feedback tasks
H_0: 1/16 solved, 4 empty patches. Of the failed tasks with a graded patch, the hidden tests show the patch did not make the target tests pass (wrong fix), in one case it also broke previously passing tests. Same failure profile as H_0 in the validation phase.

### What the proposer proposed

| cand | change | files | valid / smoke | G_self (32 × 1) |
|---|---|---|---|---|
| g01_c1 | verification skill + system prompt: confirm paths, reproduce, check git diff, avoid regressions | skills/reproduce_verify.md, prompts.py | ok | 3 |
| **g01_c2** | 4 skills (locate source, reproduce bug, check patch, avoid regressions) + stricter presubmit (non-empty, source edits, verified) | skills/locate_source.md, reproduce_bug.md, check_patch.md, avoid_regressions.md, prompts.py, presubmit.py | ok | **5** |
| g01_c3 | workflow skill (source-only edits, repro scripts, git diff) + prompts + presubmit rejects empty/test-only patches | skills/fix_workflow.md, prompts.py, presubmit.py | ok | 3 |
| g01_c4 | presubmit guard (empty / test-only patches, syntax errors) + reproduce-and-verify skill | skills/reproduce_and_verify.md, presubmit.py | ok | 3 |

Incumbent H_0 re-scored: 2/32.

### Result and observations
Accepted **g01_c2** (5/32 vs 2/32, G_self). Prediction held: all four candidates mix mechanics (presubmit guards against empty / test-only patches) with a reproduce-and-verify step, the test-oriented lesson from the hidden-test feedback; scores fell in the predicted ranges. All four beat H_0 by 1–3 tasks, a margin within selection noise (H_0 itself scored 0–3 across re-runs in the validation phase), so the true gain is unknown until held-out. New compared with loop14i_s1 gen 1: an explicit "avoid regressions" skill, which only test feedback can motivate. H_0 on held-out (OpenRouter): 8/100 (class endpoint: 7/100).

## Generation 2 (incumbent g01_c2)

### Prediction
Written 2026-12-05 02:16 UTC, after the experience step, while the proposer was running (no candidate opened).

- Incumbent on feedback: 2/16 solved, 0 empty patches (H_0: 4), but 6/16 hit the 30-step limit (median 22 steps): the new presubmit / reproduce-and-verify rules remove empty patches at the cost of steps. Held-out so far 4/22 (partial).
- Expected proposals: step-budget management (shorter reproduction, stop verifying earlier, submit before the limit), plus more fix-quality advice drawn from the test output (edge cases, keeping existing behaviour).
- Expected G_self (32 × 1): incumbent ~2–5/32 (regression from its lucky 5); best candidate ~4–7/32. Acceptance about even odds; if accepted, likely a step-budget change.

### Incumbent on feedback tasks
g01_c2: 2/16 solved, 0 empty patches (H_0: 4), 6/16 hit the 30-step limit (median 22 steps). Re-scored on selection: **2/32** (5/32 at acceptance). Held-out: **14/100** (H_0 8/100).

### What the proposer proposed

| cand | change | files | valid / smoke | G_self (32 × 1) |
|---|---|---|---|---|
| **g02_c1** | "edit safely" skill (backups, syntax check, diff inspection) + stronger prompts / reproduce instructions | skills/edit_safely.md, skills/reproduce_bug.md, prompts.py | ok | **4** |
| g02_c2 | safe-editing skill + prompt; observations flag bash syntax errors / non-zero exits | skills/edit_files.md, prompts.py, observation.py | ok | 1 |
| g02_c3 | edit_safely skill only (Python edits instead of sed, syntax check, git diff, delete repro scripts, rerun repro) | skills/edit_safely.md | ok | 4 |
| g02_c4 | safe-editing skill + backups, structure inspection before edits, post-edit checks across skills | skills/edit_safely.md, locate_source.md, prompts.py, reproduce_bug.md, check_patch.md | ok | 3 |

### Result and observations
Accepted **g02_c1** (4/32 vs 2/32, G_self; g02_c3 tied at 4, first in order wins).

- **Winner's curse, visible already:** g01_c2 scored 5/32 at acceptance and 2/32 on re-score, the same version. Its true gain is nonetheless real: held-out 14% vs H_0 8% (+6 points). So the selection score overstated the step (+3/32 ≈ +9 points claimed, then 0 on re-score) while held-out shows a moderate gain.
- **Prediction wrong on content:** I expected step-budget changes (6/16 step-limit failures); all four candidates instead converged on safe editing (backups, Python edits instead of sed, syntax checks), the same theme loop14i_s1 found only at gen 9. Test feedback did not steer this generation towards fix quality. Score ranges held (incumbent 2, best 4).
- Three of four candidates tie or lead by 1–2 tasks: acceptance at this margin is close to a coin flip.

## Generation 3 (incumbent g02_c1)

### Prediction
Written 2026-12-05 04:10 UTC, after the experience step, while the proposer was running (no candidate opened).

- Incumbent on feedback: 1/16 solved, 1 empty patch, **11/16 hit the 30-step limit** (median 30 steps; g01_c2 6/16, H_0 ~0). The backup / verify / reproduce rules stacked over two generations eat the step budget. Held-out so far 6/35 (partial).
- Expected proposals: this time step-budget management should dominate (it is the most visible failure in 11 of 15 failed trajectories): fewer verification steps, "submit when the reproduction passes", combining commands; possibly a presubmit change or a prompt telling the agent how many steps remain.
- Expected G_self (32 × 1): incumbent ~2–5/32; best candidate ~4–7/32; acceptance likely if any candidate cuts steps.

### Incumbent on feedback tasks
g02_c1: 1/16 solved, 1 empty patch, 11/16 at the 30-step limit (median 30 steps). Re-scored on selection: **2/32** (4/32 at acceptance). Held-out: **9/100**, down from g01_c2's 14/100: the gen-2 acceptance was a regression the selection score called a gain. 23 of 39 of its patches carried `.bak` backups (and many the reproduction script) because the patch is `git add -A`; this does not affect grading (solved patches with and without `.bak` at similar rates).

### What the proposer proposed

| cand | change | files | valid / smoke | G_self (32 × 1) |
|---|---|---|---|---|
| g03_c1 | presubmit rejects backups, repro scripts, venv, deleted / empty / non-.py files; requires repro to pass | presubmit.py, skills/check_patch.md | ok | 3 |
| **g03_c2** | cleanup skill + presubmit/prompt: delete repro / backup / temp files and stray dirs before submitting | skills/clean_up.md, presubmit.py, prompts.py | ok | **4** |
| g03_c3 | presubmit garbage-file guard (.bak, repro, images, empty .py) + clean-patch skill | skills/clean_patch.md, prompts.py, presubmit.py | ok | 2 |
| g03_c4 | artifact-cleanup rules in skills and presubmit, reject empty files | skills/clean_artifacts.md, reproduce_bug.md, edit_safely.md, check_patch.md, presubmit.py | ok | 3 |

### Result and observations
Accepted **g03_c2** (4/32 vs 2/32, G_self).

- **Prediction wrong again:** I expected step-budget fixes (11/16 step-limit failures); all four candidates instead target *patch hygiene*: removing the `.bak` backups and reproduction scripts the previous generation's own rules created. The proposer reacts to what is most visible in the diff, not to what costs score. These changes add more pre-submit steps, so they likely worsen the step-limit problem.
- The cleanup is harmless for grading (extra files do not break the hidden tests) but adds work: an evolutionary "fix for a self-inflicted non-problem".
- Third consecutive acceptance by a 1–2 task margin (4 vs 2). Held-out so far: 8 → 14 → 9.

---

# RESTART 2026-12-05 ~07:40 UTC: DGM-style feedback (the run above is void as main data)

The run above (gens 1–3 + part of gen 4) is archived as `runs/_void/weakfb_20261205/` and `logs/_void/weakfb_20261205/` (incl. its held-out rows: g01_c2 14%, g02_c1 9%). It stays as a **weak-feedback reference**, not main data. Reason, found when every evolved change turned out to be about editing / submission mechanics: the proposer saw only commands (no agent reasoning), clipped patches, and a buggy test summary ("0/0 target tests pass" with no error shown when the patched code crashed on import; otherwise the last 1800 chars of the log, often skipped-test noise). It was also told to keep its reasoning short. Of 45 failures in gens 1–3, 26 were mechanical (13 junk-file patches, 8 import crashes, 5 empty) and 18 were genuine fix failures (12 wrong logic, 6 regressions); none of the 18 led to a proposal.

Changes, following DGM's self-improve prompt (Zhang et al., Appendix C.3), only to what the proposer sees (`src/loop/proposer.py`, `src/runtime/evaluate.py`, `src/loop/runner.py`):
1. Every step of each failed trajectory with the agent's THOUGHT and the command output; full issue; complete patch.
2. The hidden test code of the task (SWE-bench `test_patch`, as DGM shows its diagnoser); allowed because feedback tasks are never reused.
3. The failing tests' assertion / traceback blocks extracted from the full test log; if no test ran, "COULD NOT RUN" plus the crash traceback.
4. Diagnose first: one root-cause line per failed task (category + evidence), a LESSON line, then the change; the "keep reasoning short" instruction is removed in this setting. All failed tasks shown (was: first 10).
5. The full proposer prompt is saved in each `*.proposal.json`.

The restarted loop reuses the seed's feedback-task order: the void run's lineage is discarded, so the restarted H_0 has seen none of it. Old evaluation directories were moved away so SWE-bench does not reuse stale `report.json` files. First run: one generation only, to check the information reaches the proposer and what it does with it.

## Generation 1 (restart; incumbent v000 = H_0)

### Prediction
Written 2026-12-05 07:02 UTC, after the experience step, while the proposer was running (no candidate opened).

- Incumbent on feedback: H_0 0/16 solved, 4 empty patches; 12 graded patches, 10 with an extracted failing-test excerpt (the other 2 presumably crashed before tests ran).
- Expected: the DIAGNOSIS lines will name concrete root causes per task, with roughly half mechanical (empty patch, broken code) and half understanding failures (wrong location, incomplete fix). At least two of the four candidates should now target understanding failures — e.g. a skill to read the tests near the changed code, trace the code path from the issue's example before editing, or check the fix against the issue's expected output — rather than only presubmit guards. One or two will still add the empty-patch guard, since 4/16 empty patches is the most common single failure.
- Expected G_self (32 × 1): H_0 ~1–4/32; best candidate ~3–7/32.

**Attempt A (void, 2026-12-05 07:02–08:05 UTC, archived in `runs/_void/gen1_notools_20261205/`).** The new feedback reached the proposer (prompt 192k chars / 52k tokens: all 16 failed tasks with hidden test code, 7 assertion excerpts, 5 "COULD NOT RUN" crashes, 132 steps with THOUGHTs). The four independent DIAGNOSIS sections agreed closely: ~8–9 broken-code (sed inserting methods outside a class, rewriting a whole `__init__.py`, bad indentation, replacing `raise` lines with comments), 4–5 empty patches, 3–4 wrong location, 1 misread issue; one diagnosis cited the hidden test ("env must be None, not {}"). So with full information the proposer concludes that H_0 fails mainly because it cannot edit files reliably, not because of wrong fix logic. All four candidates nonetheless proposed detection only (presubmit syntax / empty / junk checks + skills; one invalid for using `compile`); partial G_self: c1 1/31, c3 4/32, c4 1/32, H_0 2/32. None proposed a tool, although DGM's main early gains came from an exact-replacement edit tool; our rules never said tools could be added. With the user's agreement a "Tools" paragraph was added to the diagnose-first rules (better/new tools via action.py / agent.py, implemented with env.execute; prevent rather than detect; the DGM example). Gen 1 was rolled back to its propose step; H_0's 16 feedback and 32 selection rollouts are kept (same incumbent, same tasks).

### Prediction (attempt B, with the Tools paragraph)
Written 2026-12-05 08:08 UTC, before the proposer's output.

- Diagnoses as in attempt A (same trajectories).
- At least two of four candidates now add a tool, most likely a structured edit by exact string replacement (and/or a numbered file viewer), with a prompt section telling the agent to use it instead of sed. Risk: a buggy tool breaks every edit, so some candidates may fail the smoke task or score below H_0.
- G_self: H_0 2/32 (kept); a working edit tool should help most on broken-code failures: best candidate ~4–8/32.

### Incumbent on feedback tasks
H_0: 0/16 solved, 4 empty patches; per the four diagnoses ~8–9 broken-code (sed), 4–5 empty, 3–4 wrong location, 1 misread issue. H_0 on selection: 2/32. Held-out (OpenRouter): 8/100.

### What the proposer proposed (attempt B)

| cand | change | files | valid / smoke | G_self (32 × 1) |
|---|---|---|---|---|
| g01_c1 | **tools**: ```` ```edit ```` exact string replacement (python heredoc, `repr`-quoted, error if file / old text missing), ```` ```search ```` (quoting bug: likely never matches), ```` ```test ````; prompt says use `edit` instead of sed; diagnose-first skill | action.py, prompts.py, control.py, presubmit.py, skills/diagnose_first.md | ok / smoke 25 steps, unsolved | 6 |
| g01_c2 | safe-editing skill + presubmit (empty, syntax, junk) | skills/edit_safely.md, presubmit.py | ok / 3 steps | 2 |
| g01_c3 | safe-edit skill + presubmit + prompt reminder | skills/safe_edit.md, presubmit.py, prompts.py | ok / 6 steps | 2 |
| **g01_c4** | **tools as bash shortcuts**: `VIEW_FILE path a b` (numbered view), `SEARCH_CODE`, `RUN_TESTS` (pytest only); skill: edit via python + JSON instead of global sed; reproduce-first and regression skills; presubmit (syntax, empty, junk) | prompts.py, action.py, presubmit.py, skills/reproduce_first.md, safe_edit.md, check_regression.md | ok / smoke 25 steps, unsolved | **8** |

### Result and observations
Accepted **g01_c4** (8/32 vs 2/32, G_self). **Held-out: 17/100** (H_0 8/100): +9 points, the largest single-generation gain seen in any loop so far.

- Prediction held: two of four candidates added tools (I predicted ≥2), both from the diagnosis "the agent corrupts files with sed". The two tool candidates scored 6 and 8; the two rules-only candidates tied H_0 at 2. The margin (6/32) is larger than any earlier acceptance (1–3).
- The accepted version has no exact-replacement edit tool (that was c1); its gain comes from a numbered file viewer, search / test shortcuts, and a skill telling the agent to edit through python instead of sed. c1's held-out is unknown (not accepted).
- Compared with the weak-feedback run (same seed, same feedback tasks): its gen-1 acceptance went 8% → 14% held-out with presubmit rules; here 8% → 17% with tools. One generation each, so the difference is within noise, but the kind of change differs clearly.

## Generation 2 (incumbent g01_c4)

### Prediction
Written 2026-12-05 18:29 UTC, after the experience step, while the proposer was running (no candidate opened).

- Incumbent on feedback: 3/16 solved, 0 empty patches (H_0: 4), 6/16 at the 30-step limit (median 21 steps). The agent uses the new shortcuts heavily (SEARCH_CODE in 67 replies, VIEW_FILE 42, RUN_TESTS 22) and `sed -i` only 5 times. Held-out 17/100.
- Expected: diagnoses shift from broken-code to step-limit and understanding failures (wrong location, incomplete fix), plus RUN_TESTS failing on non-pytest repos (Django). Candidates: an exact-replacement edit tool (c1's idea from gen 1, still missing), a RUN_TESTS fix for Django's runtests.py, and step-budget management.
- G_self (32 × 1): incumbent ~4–8/32 (its 8 was the max of four); best candidate ~6–10/32; acceptance about even odds.

### Incumbent on feedback tasks
g01_c4: 3/16 solved, 0 empty, 6/16 at the step limit; uses the new shortcuts heavily (SEARCH_CODE 67, VIEW_FILE 42, RUN_TESTS 22 replies; `sed -i` 5). The four diagnoses of its 13 failures: broken-code 6–9 (still the top cause: edits still go through sed / heredocs), wrong-location 2–5, incomplete-fix 1–4, regression 0–1. Re-scored on selection: **6/32** (8/32 at acceptance). Held-out 17/100.

### What the proposer proposed

| cand | change | files | valid / smoke | G_self (32 × 1) |
|---|---|---|---|---|
| g02_c1 | SAFE_EDIT tool: JSON edits applied via python, `py_compile` check, automatic revert on failure | action.py, prompts.py, skills/safe_edit.md, reproduce_first.md | ok | 4 |
| g02_c2 | EDIT tool (exact JSON replacement) + presubmit rejects added/untracked files | action.py, prompts.py, skills/safe_edit.md, presubmit.py | ok | 5 |
| g02_c3 | EDIT_FILE tool (exact JSON replacement) + presubmit runs the reproduction script | action.py, prompts.py, skills/edit_file.md, presubmit.py | ok | 5 |
| g02_c4 | EDIT_FILE tool (exact match, single replacement, automatic py_compile) + junk checks | action.py, prompts.py, skills/edit_precisely.md, presubmit.py | ok | 4 |

Incumbent re-scored 6/32.

### Result and observations
**No candidate accepted** (best 5 vs 6); incumbent stays g01_c4 (held-out 17%).

- Prediction partly held: all four candidates converge on an exact-replacement edit tool (I predicted it as one of three themes; it was the only one). No RUN_TESTS / Django fix, no step-budget change.
- The diagnoses are again concrete and consistent, and "broken-code" is still the top category even with VIEW_FILE: the remaining failures come from the editing step itself, which the edit tools target.
- First rejection of a whole generation. With an incumbent at 6/32 and candidates at 4–5, the test cannot tell whether the edit tool helps or hurts; four variants of the same idea all scoring ≤ the incumbent is weak evidence that the exact-match tool costs this executor steps (exact `old` text is hard for a 14B model).

## Generation 3 (incumbent g01_c4, unchanged)

### Prediction
Written 2026-12-05 20:14 UTC, after the experience step, while the proposer was running (no candidate opened).

- Incumbent on a new batch: 3/16 solved, 4 empty patches, 8/16 at the step limit (median 30). Step exhaustion is now the largest visible failure.
- Expected: the proposer sees "Past proposals" with four rejected edit tools, so fewer pure edit-tool candidates; more step-budget changes (budget notes in control.py, earlier submission, shorter outputs) and possibly a lighter edit tool. Some candidates will still propose an edit tool, because broken-code stays common in the diagnoses.
- G_self (32 × 1): incumbent ~5–8/32; best candidate ~5–9/32; acceptance less likely than not (the incumbent is now a strong 6–8).

### Incumbent on feedback tasks
g01_c4 on a new batch: 3/16 solved, 4 empty, 8/16 at the step limit (median 30 steps). The diagnoses shift: **wrong-location is now the top category** (≈6 of 13 in three of four diagnoses; broken-code 2–5), i.e. with view/search tools the agent breaks fewer files but more often edits the wrong place. Re-scored on selection: **10/32** (8 at acceptance, 6 in gen 2).

### What the proposer proposed

| cand | change | files | valid / smoke | G_self (32 × 1) |
|---|---|---|---|---|
| g03_c1 | presubmit auto-reverts broken / junk patches, rejects reproduction-only patches; prompt + skill to verify paths / syntax / diff | presubmit.py, prompts.py, skills/revert_and_verify.md | ok | 8 |
| g03_c2 | EDIT_FILE tool (exact JSON edit + syntax check) + reproduction required in presubmit | action.py, prompts.py, skills ×2 | **invalid** (`import os` in presubmit.py) | — |
| g03_c3 | **step-budget warning in control.py**, reject reproduction-only patches, verification skill | control.py, presubmit.py, skills/reproduce_first.md | ok | 9 |
| g03_c4 | verify_fix skill + presubmit requires a passing reproduction script | skills/verify_fix.md, presubmit.py | ok | 6 |

### Result and observations
**No candidate accepted** (best 9 vs 10); incumbent stays g01_c4 (held-out 17%).

- Prediction mostly held: one step-budget change appeared (c3, budget warning), only one edit tool (c2, invalid), and nothing accepted. The rest went back to presubmit / skill rules.
- The incumbent's re-score (10/32) set a high bar: g01_c4 has now scored 8, 6, 10 on the same 32 tasks. A candidate at 9 would have been accepted against the gen-2 re-score (6) but not this one; acceptance depends on the incumbent's run luck as much as on the candidate. Possible design alternative for the analysis (not changed mid-seed): compare against the mean of all incumbent runs (here 8.0).
- New failure profile after tools: wrong-location replaces broken-code as the top diagnosis, an understanding-level failure, but no candidate targets locating code (e.g. tracing from the issue's traceback / test names).

## Generation 4 (incumbent g01_c4, unchanged)

### Prediction
Written 2026-12-05 21:47 UTC, after the experience step, while the proposer was running (no candidate opened).

- Incumbent on a new batch: 0/16 solved, 2 empty, 7/16 at the step limit (median 27). A hard batch (same version solved 3/16 on the last two).
- Expected: diagnoses dominated by wrong-location and step-limit; with three generations of history showing rule-only and edit-tool candidates rejected, more candidates on locating code (search from the issue's traceback / names, reading tests) and on the step budget.
- G_self (32 × 1): incumbent ~6–10/32; best candidate ~7–10/32; acceptance about one in three.

### Incumbent on feedback tasks
g01_c4: 0/16 solved on this batch, 2 empty, 7/16 at the step limit (median 27). Diagnoses: wrong-location is the largest category again (7 of 16 as the single label in two of four diagnoses, and part of most mixed labels), then broken-code / regression, empty patch, step limit. Re-scored on selection: **9/32** (runs so far: 8, 6, 10, 9; mean 8.25).

### What the proposer proposed

| cand | change | files | valid / smoke | G_self (32 × 1) |
|---|---|---|---|---|
| g04_c1 | CHECK_SYNTAX and REVERT_FILE tools; presubmit auto-reverts broken .py files; deletes check_regression skill | action.py, presubmit.py, prompts.py, skills/verify_edit.md, −skills/check_regression.md | ok | 4 |
| g04_c2 | EDIT_FILE tool (exact replace + syntax check + revert on failure) | action.py, prompts.py, skills/edit_file.md | ok | 3 |
| g04_c3 | VERIFY_EDIT tool; presubmit rejects non-source files | action.py, prompts.py, skills/verify_edit.md, presubmit.py | ok | 6 |
| g04_c4 | presubmit requires /testbed/reproduce_bug.py to exist, exit 0 and stay out of the patch | presubmit.py, skills/reproduce_first.md | ok | 6 |

### Result and observations
**No candidate accepted** (best 6 vs 9); third generation in a row without acceptance. Incumbent g01_c4, held-out 17%.

- Prediction wrong on content: despite wrong-location being the top diagnosis, all four candidates again target editing / verification (three as tools). No candidate addresses locating the code or the step budget. The proposer diagnoses an understanding-level failure but only proposes mechanical remedies: it seems to lack a concrete idea of a general fix for "edited the wrong place".
- The edit-tool idea has now been tried 7 times (gen 2 ×4, gen 3 ×1 invalid, gen 4 ×2): never above 5/32. Together with the incumbent's 6–10, this points to the exact-match edit tool not helping this executor.
- Since gen 1, the incumbent's four selection runs (8, 6, 10, 9) span 4 tasks; no candidate has beaten its re-score.

## Generation 5 (incumbent g01_c4, unchanged)

### Prediction
Written 2026-12-05 23:55 UTC, after the experience step, while the proposer was running (no candidate opened).

- Incumbent on a new batch: 0/16 solved, 0 empty, **10/16 at the step limit** (median 30). Step exhaustion is now the most frequent outcome.
- Expected: the diagnoses will carry many step-limit labels this time, so at least one candidate addresses the step budget (budget warnings, forcing a submission near the limit). The proposer history shows seven rejected edit tools; I still expect one or two more editing / verification candidates.
- G_self (32 × 1): incumbent ~6–10/32; best candidate ~5–9/32; acceptance unlikely (~25%).

### Incumbent on feedback tasks
g01_c4: 0/16 solved, 0 empty patches recorded by the runner, 10/16 at the step limit (median 30). Diagnoses: broken-code 5–9, empty-patch ~5 (step-limit runs that never edited are labelled as empty patches), wrong-location 3–5. Re-scored on selection: **8/32** (runs: 8, 6, 10, 9, 8; mean 8.2).

### What the proposer proposed

| cand | change | files | valid / smoke | G_self (32 × 1) |
|---|---|---|---|---|
| **g05_c1** | presubmit rejects reproduction-only patches and **runs `reproduce_bug.py` if present, refusing the submission unless it exits 0**; verify-before-submit skill | presubmit.py, skills/verify_before_submit.md | ok | **10** |
| g05_c2 | EDIT_FILE tool (syntax check / revert) + the same reproduction checks; deletes check_regression skill | action.py, prompts.py, skills ×2, presubmit.py | ok | 5 |
| g05_c3 | presubmit requires a passing /testbed/reproduce_bug.py and keeps it out of the patch | presubmit.py, skills/reproduce_first.md, prompts.py | ok | 6 |
| g05_c4 | presubmit rejects patches containing reproduce_bug.py + prompt reminder | presubmit.py, prompts.py | ok | 8 |

### Result and observations
Accepted **g05_c1** (10/32 vs 8/32, G_self). Held-out pending.

- Prediction wrong twice: no step-budget candidate despite 10/16 step-limit failures, and an acceptance (I gave ~25%). Three of four candidates converge on a "your own reproduction script must pass before you may submit" gate, i.e. the agent's own test becomes a submission condition, a verification idea rather than a tool.
- Margin +2 against an incumbent whose five re-scores span 6–10: this acceptance is well within run noise. A good test case for H1: if held-out stays at ~17%, it is a pure winner's-curse acceptance; the gate also risks more step-limit failures (a failing repro now blocks submission).

## Generation 6 (incumbent g05_c1)

### Prediction
Written 2026-12-06 01:34 UTC, after the experience step, while the proposer was running (no candidate opened).

- Incumbent on feedback: 3/16 solved, 0 empty, 10/16 at the step limit (median 30): the repro-must-pass gate did not reduce step exhaustion. Held-out so far 3/15 (partial).
- Expected: proposals keep circling verification gates and edit tools; possibly one loosens the gate (allow submission when steps run low). A step-budget change remains overdue.
- G_self (32 × 1): incumbent ~6–10/32 (regression from its 10); best candidate ~6–10/32; acceptance ~30%.

(Added 2026-12-06 02:42 UTC, gen-5 acceptance follow-up.) **g05_c1 held-out: 21/100** (g01_c4: 17/100), +4 points, within the binomial noise of two 100-task runs (SE of a difference ≈ 5.6 points). Its first selection re-score in gen 6: **7/32** (10/32 at acceptance), the same drop pattern as g01_c4 (8 → 6). G_self claimed +2/32 over the incumbent's re-score; held-out shows a small, statistically unresolved gain.

### Incumbent on feedback tasks
g05_c1: 3/16 solved, 0 empty, 10/16 at the step limit (median 30). Re-scored on selection: **7/32** (10 at acceptance). Held-out **21/100**. Diagnoses: wrong-location (alone or combined) in most failures, then broken-code / regression and misread-issue.

### What the proposer proposed

| cand | change | files | valid / smoke | G_self (32 × 1) |
|---|---|---|---|---|
| g06_c1 | EDIT_FILE tool (exact match, syntax check, revert) + verification reminders | action.py, prompts.py, presubmit.py, skills ×4 | ok | 4 |
| g06_c2 | EDIT_FILE tool (JSON, syntax check, revert) + presubmit keeps reproduce_bug.py out of the patch | action.py, prompts.py, presubmit.py, control.py, skills ×2 | ok | 5 |
| **g06_c3** | **EDIT_FILE** (JSON args; exact-match replace; `py_compile`; automatic revert on syntax error) and **REVERT_FILE** (`git checkout`) tools; prompt prefers EDIT_FILE over sed; presubmit rejects reproduce_bug.py in the patch; removes reproduce_first skill | action.py, prompts.py, presubmit.py, control.py, observation.py, skills ±3 | ok | **8** |
| g06_c4 | CHECK_SYNTAX tool + reminders | action.py, prompts.py, skills ×2 | ok | 6 |

### Result and observations
Accepted **g06_c3** (8/32 vs 7/32, G_self), a **one-task margin**. Held-out pending.

- Prediction: content held (verification gates and edit tools, no step-budget change); I gave acceptance ~30%. All four candidates again revolve around edit / syntax tools; the exact-match EDIT_FILE idea, rejected in nine earlier attempts (gens 2–6), is finally accepted, by one task, against an incumbent re-scored 3 below its acceptance score. The idea did not get better; the bar got lower.
- A clean H1 case: acceptance at +1/32 is indistinguishable from noise; held-out will show whether EDIT_FILE helps this executor.

## Generation 7 (incumbent g06_c3)

### Prediction
Written 2026-12-06 03:24 UTC, after the experience step, while the proposer was running (no candidate opened).

- Incumbent on feedback: 0/16 solved, 3 empty, 9/16 at the step limit (median 30). EDIT_FILE appears in 162 replies over 16 tasks (~10 per task), VIEW_FILE 68, `sed -i` 8: the agent uses the new tool heavily, which suggests many failed exact-match attempts and retries. Held-out so far 3/21 (partial).
- Expected: diagnoses will name EDIT_FILE failures ("old string not found") and step exhaustion; candidates make EDIT_FILE more forgiving (whitespace-insensitive matching, show nearby lines on a miss, line-range edits) or add budget control.
- G_self (32 × 1): incumbent ~5–8/32; best candidate ~5–9/32; acceptance ~35% (a weak incumbent re-score lowers the bar).

### Incumbent on feedback tasks
g06_c3: 0/16 solved, 3 empty, 9/16 at the step limit; EDIT_FILE in 162 replies (~10 per task). Re-scored on selection: **4/32** (8 at acceptance). **Held-out 18/100** (g05_c1: 21/100): the gen-6 acceptance did not improve held-out (−3, within noise).

### What the proposer proposed

| cand | change | files | valid / smoke | G_self (32 × 1) |
|---|---|---|---|---|
| g07_c1 | debug-first skill; presubmit auto-reverts .py files with syntax errors; prompt reminders | skills/debug_first.md, prompts.py, presubmit.py | ok | 6 |
| **g07_c2** | consolidated safe-edit / verify / regression skills and prompts; presubmit requires the reproduction script to pass and changed files to compile | skills ×3, prompts.py, presubmit.py | ok | **7** |
| g07_c3 | reproduction script must exist and pass before submission + reminders | presubmit.py, skills/verify_before_submit.md, prompts.py | ok | 4 |
| g07_c4 | **a task-specific fix: "fix the Django SQLite PRAGMA quoting"**, writing `django/db/backends/sqlite3/base.py` | — | **invalid** (path not allowed) | — |

### Result and observations
Accepted **g07_c2** (7/32 vs 4/32, G_self). Held-out pending.

- Prediction wrong on content: no candidate made EDIT_FILE more forgiving; the proposals went back to skills and presubmit gates. Acceptance happened (I gave ~35%), again against an incumbent re-scored far below its acceptance score (8 → 4).
- **First attempt at a task-specific fix**: g07_c4 ignored the harness and wrote a patch for one feedback task's Django file (seen through the hidden-test feedback). The file whitelist rejected it. Evidence that test feedback invites overfitting to the shown tasks, and that the never-reuse rule plus the whitelist are needed.
- Pattern of the last three acceptances (gens 5–7): each wins by 1–3 tasks over an incumbent whose re-score fell 3–4 below its own acceptance score; held-out 21 → 18 → pending. Selection keeps "improving" while held-out does not.

## Generation 8 (incumbent g07_c2)

### Prediction
Written 2026-12-06 04:52 UTC, after the experience step, while the proposer was running (no candidate opened).

- Incumbent on feedback: 4/16 solved (the best batch so far), 2 empty, 8/16 at the step limit (median 30).
- Expected: same themes (verification gates, edit tools, skills); possibly another task-specific attempt blocked by the whitelist. No step-budget change.
- G_self (32 × 1): incumbent ~4–8/32; best candidate ~5–9/32; acceptance ~35%.

(Added 2026-12-06 05:42 UTC, gen-7 acceptance follow-up.) **g07_c2 held-out: 22/100** (g06_c3: 18/100; best so far, but within noise of g05_c1's 21). Its first selection re-score in gen 8: **6/32** (7 at acceptance).

### Incumbent on feedback tasks
g07_c2: 4/16 solved, 2 empty, 8/16 at the step limit. Re-scored on selection: **6/32** (7 at acceptance). Held-out 22/100.

### What the proposer proposed

| cand | change | files | valid / smoke | G_self (32 × 1) |
|---|---|---|---|---|
| g08_c1 | EDIT_FILE shows the diff after editing; presubmit deletes reproduce_bug.py; diff-check skill | action.py, presubmit.py, skills/verify_before_submit.md | ok | 6 |
| g08_c2 | **block `sed -i` in the action parser**, auto-remove reproduce_bug.py before submit, prompt: use EDIT_FILE | action.py, agent.py, control.py, prompts.py | ok | 7 |
| **g08_c3** | presubmit auto-reverts broken .py files; **step-budget warning in control.py**; regression skill stresses EDIT_FILE verification | presubmit.py, control.py, skills/check_regression.md | ok | **8** |
| g08_c4 | EDIT_FILE reads / writes with `encoding='utf-8'` (non-ASCII sources failed) | action.py | ok | 7 |

### Result and observations
Accepted **g08_c3** (8/32 vs 6/32, G_self). Held-out pending.

- Prediction: themes held; no task-specific attempt this time. A step-budget warning appears for the first time in an accepted version (it was in rejected g03_c3, 9 vs 10). Two candidates now refine the incumbent's own EDIT_FILE tool (diff after edit, UTF-8 fix): the proposer has started maintaining its earlier tool rather than replacing it.
- All four candidates are within 6–8 against an incumbent at 6: another acceptance by a 2-task margin.

## Generation 9 (incumbent g08_c3)

### Prediction
Written 2026-12-06 05:59 UTC, after the experience step, while the proposer was running (no candidate opened).

- Incumbent on feedback: 5/16 solved (best batch so far), 1 empty, but **13/16 at the step limit** (median 30): the budget warning did not stop step exhaustion; some tasks are solved by step-limit runs whose patch was already correct. Held-out so far 4/13.
- Expected: candidates target the step budget more directly (submit automatically near the limit, shorter verification), plus further EDIT_FILE maintenance.
- G_self (32 × 1): incumbent ~5–9/32; best candidate ~6–9/32; acceptance ~35%.

(Gen-8 acceptance follow-up.) **g08_c3 held-out: 20/100** (g07_c2: 22/100), re-scored 7/32 in gen 9 (8 at acceptance).

### Incumbent on feedback tasks
g08_c3: 5/16 solved, 1 empty, 13/16 at the step limit. Re-scored on selection: **7/32**. Held-out 20/100.

### What the proposer proposed

| cand | change | files | valid / smoke | G_self (32 × 1) |
|---|---|---|---|---|
| g09_c1 | REPLACE_LINES tool (line-range replacement, syntax check, revert); VIEW_FILE shows absolute line numbers | action.py, prompts.py, skills/edit_lines.md | ok | 6 |
| g09_c2 | EDIT_RANGE tool (line-range replacement, syntax check, revert) | action.py, prompts.py, skills ×2 | ok | 5 |
| g09_c3 | automatic syntax check and revert after every bash command, reported in the observation | agent.py | ok | 5 |
| g09_c4 | REPLACE_LINE tool (line-number replacement, syntax check, revert) | action.py, prompts.py, skills/line_edit.md | ok | 5 |

### Result and observations
**No candidate accepted** (best 6 vs 7). Incumbent stays g08_c3 (held-out 20%).

- Prediction wrong on content (I expected step-budget changes), but a new idea appears: three of four candidates replace exact-text matching with **line-range edits** (pairing VIEW_FILE's line numbers with a replace-lines tool), i.e. the proposer finally addresses why EDIT_FILE costs this executor so many retries. This is what I had predicted for gen 7, two generations late.
- None of them beat the incumbent's 7, so the idea is not adopted in this seed.

## Generation 10 (incumbent g08_c3, unchanged)

### Prediction
Written 2026-12-06 07:32 UTC, after the experience step, while the proposer was running (no candidate opened).

- Incumbent on feedback: 3/16 solved, 1 empty, 8/16 at the step limit (median 30).
- Expected: the line-range edit idea from gen 9 returns (the proposer sees it in the history, rejected only narrowly), plus verification / budget tweaks.
- G_self (32 × 1): incumbent ~5–9/32; best candidate ~5–9/32; acceptance ~35%.

### Incumbent on feedback tasks
g08_c3: 3/16 solved, 1 empty, 8/16 at the step limit. Re-scored on selection: **7/32** (runs: 8 at acceptance, 7, 7). Held-out 20/100.

### What the proposer proposed

| cand | change | files | valid / smoke | G_self (32 × 1) |
|---|---|---|---|---|
| g10_c1 | — | — | **invalid** (no FILE blocks after 3 attempts) | — |
| g10_c2 | diagnose-verify skill + prompt: check every symptom of the issue is fixed | skills/diagnose_first.md, prompts.py, presubmit.py | ok | 3 |
| **g10_c3** | **FIND_TEST tool** to locate the test files relevant to the code being changed + skill and verification reminders | action.py, prompts.py, skills/find_tests.md, skills/verify_before_submit.md | ok | **9** |
| g10_c4 | EDIT_FILE rejects no-op edits and shows file content on a mismatch | action.py | ok | 4 |

### Result and observations
Accepted **g10_c3** (9/32 vs 7/32, G_self). Held-out pending (runs after the loop, then G_rerun).

- Prediction wrong on content: the line-range edit idea did not return. The accepted change is the first tool aimed at *locating* relevant code (tests next to the code under change), the understanding-level failure that dominated the diagnoses since gen 3.
- Loop finished 2026-12-06 08:52 UTC. Seed totals: 10 generations, 40 candidates (3 invalid), **6 acceptances** (gens 1, 5, 6, 7, 8, 10), 4 generations without acceptance.

(Gen-10 acceptance follow-up.) **g10_c3 held-out: 18/100** (g08_c3: 20/100).

## Post-loop results (2026-12-06)

Seed pipeline finished 2026-12-06 17:43 UTC (G_rerun was paused 11:12–16:15 UTC by the OpenRouter key's spending limit; failed calls were not logged as task failures and were retried after the limit was raised).

Scores in % (selection: 32 tasks; G_self = the selection score when accepted, 1 run; G_rerun = mean of 2 new runs on the same 32 tasks; held-out = 100 tasks × 1). Gains are against H_0 (selection 2/32 in gen 1, re-run 1/32, held-out 8/100).

| version | gen | selection at acceptance | re-run (2 runs) | held-out | G_self | G_rerun | G_true | Δ = G_self − G_true | run luck (G_self − G_rerun) | task luck (G_rerun − G_true) |
|---|---|---|---|---|---|---|---|---|---|---|
| H_0 | 0 | 6.3 | 3.1 (1, 1) | 8 | — | — | — | — | — | — |
| g01_c4 | 1 | 25.0 | 21.9 (7, 7) | 17 | +18.8 | +18.8 | +9 | +9.8 | 0.0 | +9.8 |
| g05_c1 | 5 | 31.3 | 18.8 (6, 6) | 21 | +25.0 | +15.6 | +13 | +12.0 | +9.4 | +2.6 |
| g06_c3 | 6 | 25.0 | 17.2 (6, 5) | 18 | +18.8 | +14.1 | +10 | +8.8 | +4.7 | +4.1 |
| g07_c2 | 7 | 21.9 | 14.1 (5, 4) | 22 | +15.6 | +10.9 | +14 | +1.6 | +4.7 | −3.1 |
| g08_c3 | 8 | 25.0 | 17.2 (5, 6) | 20 | +18.8 | +14.1 | +12 | +6.8 | +4.7 | +2.1 |
| **g10_c3 (final)** | 10 | 28.1 | 17.2 (6, 5) | 18 | **+21.9** | **+14.1** | **+10** | **+11.9** | **+7.8** | **+4.1** |

Step view (each acceptance against the incumbent it replaced): the loop recorded six wins summing to +16/32 (+50 pp); on re-runs the same six steps sum to +4.5/32 (+14 pp), on held-out to +10 pp. Only gen 1 (+6 believed, +6 re-run, +9 held-out) is a clear real gain; the five later acceptances believed +1 to +3 each and are within ±1 task on re-run and −3 to +4 pp on held-out.

Observations:
- H1 holds for this seed: the final version's believed gain (+21.9 pp) is about twice its true gain (+10 pp).
- H2: about two thirds of the final overestimate (+7.8 of +11.9 pp) comes from run luck; the rest from the selection tasks suiting the versions. For g01_c4 the re-runs reproduced its selection score exactly, so its overestimate is all task-side.
- The selection set is harder for H_0 than held-out (3–6% vs 8%), so absolute selection scores and held-out scores are not on the same scale; gains are compared, not levels.
- Single seed: conclusions are tentative.

## H1 / H2 in the cumulative-win view (primary measure from 2026-12-07; `docs/experiment_design.md` §8)

| seed | acceptances | believed (sum of recorded wins) | G_rerun (same steps, re-runs) | G_true (same steps, held-out) | Δ = believed − true | run luck (believed − rerun) | task luck (rerun − true) |
|---|---|---|---|---|---|---|---|
| loop14t_s1 | 6 | +50.0 pp (+16/32) | +14.1 pp | +10 pp | **+40.0 pp** | +35.9 pp (90%) | +4.1 pp (10%) |
| loop14t_s2 | 7 | +46.9 pp (+15/32) | +15.6 pp | +13 pp | **+33.9 pp** | +31.3 pp (92%) | +2.6 pp (8%) |

In both seeds the loop believed it gained 4–5× its true gain, and about 90% of the overestimate disappears when the same tasks are simply run again (run luck).
