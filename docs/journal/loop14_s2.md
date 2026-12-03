# Evolution journal: loop14_s2

Setup: executor qwen3-14b (temp 1.0, 30 steps), proposer qwen3.8-27b (64k output cap), 32 selection tasks, 16 feedback tasks per generation, 4 candidates, 5 generations (validation phase, see `docs/experiment_design.md` §2.2). Scores are selection-set scores (G_self), not true accuracy.

Noise check before the loop (H_0 × 32 selection tasks × 3 rollouts): **0, 3, 0** / 32. 29 tasks never solved, 3 tasks solved once, 0 always solved; 39/96 empty patches; median 8 steps.

## Generation 1 (incumbent v000)

### 1. Prediction

**Timing note:** written after this generation's proposals were generated (loop was already at the compete step when checked) but **before reading any of them**.

Incumbent on feedback: 1/16, all self-submitted, median ~9 steps, 5/16 empty patches, 2 huge patches (5 MB each: junk files in the diff). Typical failure: one edit, then "the fix is complete / environment is problematic, I'll submit" without a successful test run; when a test script fails to run (missing deps, Django settings), the agent blames the environment and submits anyway.

Expected proposals: (a) presubmit guard against an empty diff; (b) require a successful reproduction before submitting / a skill on running Django and other repo tests correctly; (c) warn about untracked junk files in the diff.

Expected selection scores: H_0 re-score 0–3/32; best candidate 2–6/32; acceptance likely since the incumbent is near 0 (noise band about ±2).

### 2. Incumbent on feedback tasks

v000: 1/16 on feedback (details in the prediction above). Selection re-score: **3/32**.

### 3. What the proposer proposed

All 4 proposals parsed on the first attempt and passed the static check and smoke run (the 64k output cap fixed the empty-reply problem).

| Candidate | Change summary | Files | Static / smoke | Selection (G_self) |
|---|---|---|---|---|
| g01_c1 | Block destructive bulk find/xargs edits + pre-submit validator (empty, scratch-only, test-only patches) + safe-editing skill | control.py, agent.py, presubmit.py, skills/safe_editing.md | ok / ok | 3/32 |
| g01_c2 | Live git status/shortstat after every command + gate on non-empty, syntactically valid patch | observation.py, agent.py, prompts.py, presubmit.py, skills/verify_edits.md | ok / ok | 2/32 |
| g01_c3 ✅ | Pre-submit validation gate (empty, syntax-broken, test-file changes, scratch files, oversized diffs) + prompt note to keep repro scripts in /tmp | presubmit.py, prompts.py | ok / ok | 4/32 |
| g01_c4 | git status --short after every command + syntax check at submit + reject untracked scratch files | agent.py, presubmit.py | ok / ok | 2/32 |

### 4. Result and observations

Accepted **g01_c3**: 4/32 vs incumbent 3/32 (+1). 

- Prediction held: all 4 candidates went for a pre-submit gate against empty / broken patches; the convergence is striking (12/12 across the 3 loops).
- The gain (+1) is inside the noise band of the H_0 noise check (0–4/32), so this acceptance by itself is not evidence of real improvement. Held-out will tell.

## Generation 2 (incumbent g01_c3)

### 1. Prediction

Timing: written while the proposer was running, before seeing any output.

Incumbent on feedback: 0/16. Behaviour changed sharply after the gen-1 gate: the agent no longer submits early; instead 8/16 hit the step limit (vs 0/16 in gen 1); 2 empty patches; 1 huge patch (2 MB) despite the oversized-diff check. Failing runs now loop on fragile `sed` / heredoc edits that break indentation or syntax, re-edit, and run out of steps; several still submit a fix they never verified.

Expected proposals: (a) a reliable editing helper or skill (Python-based exact string replacement with a check that the old text occurs once, instead of `sed`); (b) budget management (steps-left warnings, "stop exploring and finalize" near the limit); (c) automatic syntax/indentation feedback right after each edit (not only at submit time).

Expected selection scores: incumbent re-score 2–6/32; best candidate 4–8/32. Acceptance about 50/50; a gain of ≥4 would be the first sign above the noise band.

### 2. Incumbent on feedback tasks

g01_c3: 0/16 on feedback (failure modes in the prediction above). Selection re-score: **2/32** (it scored 4 when accepted in gen 1).

### 3. What the proposer proposed

| Candidate | Change summary | Files | Static / smoke | Selection (G_self) |
|---|---|---|---|---|
| g02_c1 | Replace sed guidance with a Python-heredoc exact-string-replacement pattern (unique-match assert) | skills/safe_editing.md, prompts.py | ok / ok | 5 |
| g02_c2 | Safe-editing skill with Python exact-match template + post-sed verification nudge | skills/safe_editing.md (+ prompts.py) | **syntax error in prompts.py** | — |
| g02_c3 | Python heredoc replacement (skill + prompt) + pre-submit diff-size guard | skills/editing.md, prompts.py, presubmit.py | ok / ok | 7 |
| g02_c4 | Ban `sed -i`; exact Python string-replace heredoc + verify step + focused skill | prompts.py, skills/edit_files.md | ok / ok | 8 ✅ |

### 4. Result and observations

Accepted **g02_c4**: 8/32 vs incumbent 2/32 (+6).

- Prediction held on direction: every candidate targets editing reliability (no `sed`, exact Python replacement, revert/stuck detection). Scores came in at the top of the predicted range (best 8 vs predicted 4–8).
- First gain clearly above the H_0 noise band (0–4/32). But part of it is the incumbent's low re-score (2/32, below its own gen-1 score): the same winner's-curse pattern as loop_s1 gen 3. Compared with the incumbent's gen-1 score the gain is about +4.
- Across the 3 loops the accepted changes differ in mechanism (s1: auto-revert corrupted files; s2: ban sed, Python replace; s3: stuck detection) but address the same failure mode.

## Generation 3 (incumbent g02_c4)

### 1. Prediction

**Timing note:** written after this generation's proposals were generated (the loop was already at smoke/compete when checked; the 20-minute check missed the propose window) but **before reading any of them**.

Incumbent on feedback: 6/16 (up from 0–1/16 in earlier generations). only 1/16 hit the step limit and 1/16 empty patch: banning `sed` largely fixed editing. The 10 failures now submit small, clean patches (500–900 chars) that are simply wrong, often after a test run that failed for 'environment reasons' and was ignored.

Expected proposals: (a) verification: write a reproduction script before editing and require it to pass after; (b) a skill for running the repo's own tests correctly (so 'environment' failures stop being an excuse); (c) root-cause analysis guidance (search for all call sites).

Expected selection scores: incumbent re-score 4–8/32 (it scored 7–8 when accepted; expect some regression to the mean); best candidate 6–10/32. Acceptance likely in at most 1–2 of the 3 loops, because the incumbents now have an inflated bar from gen 2.

### 2. Incumbent on feedback tasks

g02_c4: 6/16 on feedback (failure modes in the prediction above). Selection re-score: **7/32** (8 when accepted).

### 3. What the proposer proposed

All 4 valid (static check and smoke passed).

| Candidate | Change summary | Files | Selection (G_self) |
|---|---|---|---|
| g03_c1 | Pre-submit LLM code-review step: critically evaluate the patch against the issue (root cause, logic, completeness, right file) | agent.py, presubmit.py, skills/verify_fix.md | 7 |
| g03_c2 | Line-range editor helper (/tmp/hline.py) as the primary editing method | agent.py, prompts.py, skills/edit_files.md | 7 |
| g03_c3 | Pre-submit gate: reject submission unless a passing test/repro ran after the last edit (capped, fail-open) | presubmit.py, prompts.py | 7 |
| g03_c4 | Automatic edit-failure diagnostics + line-number replacement fallback | agent.py, observation.py, skills/edit_files.md | 4 |

### 4. Result and observations

**None accepted**: three candidates tied with the incumbent at 7/32 (strict keep-if-better). First rejection in the 14b loops.

- Prediction held on direction this time: once editing was fixed (gen 2 banned `sed`), the proposer moved to verification (c1 self-review, c3 require a passing repro), as predicted. Scores (7) were at the low end of the predicted 6–10.
- The incumbent's re-score (7) is close to its acceptance score (8), so no winner's-curse inflation this generation; the candidates simply did not beat it on this set.
- Whether the verification ideas (c1, c3) are truly neutral cannot be told from a 0-point difference on 32 tasks.

## Generation 4 (incumbent g02_c4, kept from gen 2)

### 1. Prediction

**Timing note:** written after this generation's proposals were generated (loop at smoke when checked) but **before reading any of them**.

Incumbent on feedback: 2/16 on a new batch (it scored 6/16 on the gen-3 batch: the feedback batches differ in difficulty, so feedback scores are not comparable across generations). 4/16 hit the step limit, all failing the exact-match Python replacement (`assert n == 1`) repeatedly; 1 huge patch (12 MB, junk files). The rest are clean but wrong fixes, often submitted with "I'll verify" but no passing test.

Expected proposals: (a) exact-match failure recovery (show the actual lines, line-range editing; g03_c2/c4 tried this last generation); (b) verification gates again (g03_c1/c3 tried and tied). The proposer sees that these tied, so it may refine them rather than repeat.

Expected selection scores: incumbent re-score 6–8/32; best candidate 7–10/32; acceptance about 50/50.

### 2. Incumbent on feedback tasks

g02_c4: 2/16 on feedback (failure modes in the prediction above). Selection re-score: **5/32** (8 at acceptance in gen 2, 7 in gen 3).

### 3. What the proposer proposed

| Candidate | Change summary | Files | Static / smoke | Selection (G_self) |
|---|---|---|---|---|
| g04_c1 | Refuse to re-run a command identical to the one that just failed (recovery nudge instead); harden the edit heredoc (utf-8 read, parse-before-write) | agent.py, control.py, prompts.py, skills/edit_files.md | ok / ok | 8 |
| g04_c2 | Mandatory before/after repro-output comparison in the verification workflow | prompts.py, skills/verify_fix.md | ok / ok | 7 |
| g04_c3 | Edit-failure breaker deriving a `grep -n` from the failed `old` string | agent.py | **syntax error in agent.py** | — |
| g04_c4 ✅ | Make the pre-submit gate authoritative (uncapped) for guaranteed-fail patches: empty diff, non-parsing Python; escalating `git checkout` recovery | presubmit.py, prompts.py, skills/edit_files.md | ok / ok | 9 |

### 4. Result and observations

Accepted **g04_c4**: 9/32 vs incumbent 5/32 (+4).

- Prediction held: proposals split between exact-match / failed-edit recovery (c1, c3) and verification (c2), refining last generation's tied ideas. The winner (c4) is a stricter version of the gen-1 idea (pre-submit gate), now uncapped.
- The incumbent's re-score dropped to 5 (was 8, then 7): part of the +4 is the incumbent's unlucky draw. Against its average re-score (~6.7) the gain is about +2, within noise.

## Generation 5 (incumbent g04_c4)

### 1. Prediction

**Timing note:** written after this generation's proposals were generated (loop at smoke when checked) but **before reading any of them**.

Incumbent on feedback: 2/16. 6/16 hit the step limit (4 empty patches), most again stuck on the exact-match Python replacement (`assert n == 1`), the recurring weak spot of this loop's "ban sed" design. The rest submit wrong fixes after partial or no verification ("submit the patch as it fixes the main issue").

Expected proposals: (a) exact-match failure recovery once more (line-range editing / show actual lines; c1's "don't re-run the same failed command" idea may return); (b) verification (before/after repro comparison, as g04_c2 tried).

Expected selection scores: incumbent re-score 5–8/32 (9 at acceptance, expect regression); best candidate 7–10/32.

### 2. Incumbent on feedback tasks

g04_c4: 2/16 on feedback (failure modes in the prediction above). Selection re-score: **7/32** (9 when accepted).

### 3. What the proposer proposed

All 4 valid (static check and smoke passed).

| Candidate | Change summary | Files | Selection (G_self) |
|---|---|---|---|
| g05_c1 | Uncapped pre-submit "gutted file" check (line count vs HEAD) | presubmit.py, prompts.py, skills/edit_files.md | 7 |
| g05_c2 | Pre-submit guard against emptied / heavily truncated source files + `git checkout` recovery | presubmit.py, skills/edit_files.md | 4 |
| g05_c3 | Same "gutted / truncated file" check, uncapped | presubmit.py, prompts.py, skills/edit_files.md | 7 |
| g05_c4 | "Locate by content before you edit" skill + FileNotFoundError recovery nudge | skills/locate_files.md, observation.py, prompts.py | 5 |

### 4. Result and observations

**None accepted**: best 7/32 tied with the incumbent (7/32).

- Prediction wrong: I expected exact-match recovery and verification; instead 3 of 4 proposals targeted a rarer failure (a source file gutted by a bad edit) that the proposer spotted in the trajectories, and one targeted path guessing. This loop never produced a verification change that won.
- c2 and c1/c3 are nearly the same idea yet scored 4 vs 7: again a 3-point spread for near-identical harnesses.

## Summary of loop14_s2 (5 generations, G_self on 32 selection tasks)

| Gen | Incumbent (re-score) | Best candidate | Accepted | Change |
|---|---|---|---|---|
| 1 | v000 (3) | 4 | g01_c3 | Pre-submit validation (empty / syntax / test-file / scratch / oversized) + keep repros in /tmp |
| 2 | g01_c3 (2) | 8 | g02_c4 | Ban `sed -i`; exact Python string replacement + verify step |
| 3 | g02_c4 (7) | 7 | — | (self-review, line-range editor, verification gate: all tied) |
| 4 | g02_c4 (5) | 9 | g04_c4 | Authoritative (uncapped) pre-submit gate for empty / non-parsing patches |
| 5 | g04_c4 (7) | 7 | — | ("gutted file" checks, tied) |

Incumbent re-scores: 3 → 2 → 7 → 5 → 7. Gen 2 (ban `sed`) looks like the one large real step (feedback jumped from 0–1/16 to 6/16 right after it); later generations hover around 5–7.
