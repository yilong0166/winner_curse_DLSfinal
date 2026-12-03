# Evolution journal: loop14_s3

Setup: executor qwen3-14b (temp 1.0, 30 steps), proposer qwen3.8-27b (64k output cap), 32 selection tasks, 16 feedback tasks per generation, 4 candidates, 5 generations (validation phase, see `docs/experiment_design.md` §2.2). Scores are selection-set scores (G_self), not true accuracy.

Noise check before the loop (H_0 × 32 selection tasks × 3 rollouts): **0, 3, 0** / 32. 29 tasks never solved, 3 tasks solved once, 0 always solved; 39/96 empty patches; median 8 steps.

## Generation 1 (incumbent v000)

### 1. Prediction

Written while the proposer was running, before seeing any output.

Incumbent on feedback: 0/16, all self-submitted, median ~10 steps, 5/16 empty patches; 3 patches are huge (377 KB, 20 MB, 35 MB: build artefacts / junk files in the diff). Typical failure: the agent edits once (often a fragile `sed`), declares "the fix is complete" without running anything, and submits; sometimes it submits in the same command as the edit, or submits with nothing changed.

Expected proposals: (a) a presubmit guard that rejects an empty `git diff` and makes the agent keep working; (b) require a reproduction / test run before submitting, or forbid submitting in the same command as an edit; (c) a skill on safe editing (python/heredoc instead of complex `sed`); (d) warn about or exclude huge / untracked junk files in the diff.

Expected selection scores: H_0 re-score 0–3/32. Candidates with an empty-patch / premature-submit guard 2–6/32. Because the incumbent is near 0, **any candidate that solves 1–2 tasks will probably be accepted**, so acceptance in gen 1 says little about real improvement (noise band from the noise check is about ±2).

### 2. Incumbent on feedback tasks

v000: 0/16 on feedback (details in the prediction above). Selection re-score: **3/32**.

### 3. What the proposer proposed

All 4 proposals parsed on the first attempt and passed the static check and smoke run (the 64k output cap fixed the empty-reply problem).

| Candidate | Change summary | Files | Static / smoke | Selection (G_self) |
|---|---|---|---|---|
| g01_c1 | Pre-submit guard (empty, syntax-broken, scratch-polluted) + clean-patch skill | presubmit.py, skills/clean_patch.md | ok / ok | 2/32 |
| g01_c2 | Pre-submit hygiene/syntax validation + minimal-change guidance | presubmit.py, prompts.py, skills/patch_hygiene.md | ok / ok | 4/32 |
| g01_c3 ✅ | Pre-submit patch-hygiene gate (empty, scratch-polluted, oversized, syntax-broken) + skills/prompt for clean /testbed and verified replacements instead of sed | presubmit.py, prompts.py, skills/patch_hygiene.md, skills/safe_editing.md | ok / ok | 5/32 |
| g01_c4 | Pre-submit hygiene check that rejects empty/broken submissions and removes scratch/build artefacts | presubmit.py, skills/submission_hygiene.md | ok / ok | 2/32 |

### 4. Result and observations

Accepted **g01_c3**: 5/32 vs incumbent 3/32 (+2). 

- Prediction held: all 4 candidates went for a pre-submit gate against empty / broken patches; the convergence is striking (12/12 across the 3 loops).
- The gain (+2) is inside the noise band of the H_0 noise check (0–4/32), so this acceptance by itself is not evidence of real improvement. Held-out will tell.

## Generation 2 (incumbent g01_c3)

### 1. Prediction

**Timing note:** written after this generation's proposals were generated (loop was at the smoke step) but **before reading any of them**.

Incumbent on feedback: 1/16. Behaviour changed sharply after the gen-1 gate: the agent no longer submits early; instead 5/16 hit the step limit (vs 0/16 in gen 1); 3 empty patches. Failing runs now loop on fragile `sed` / heredoc edits that break indentation or syntax, re-edit, and run out of steps; several still submit a fix they never verified.

Expected proposals: (a) a reliable editing helper or skill (Python-based exact string replacement with a check that the old text occurs once, instead of `sed`); (b) budget management (steps-left warnings, "stop exploring and finalize" near the limit); (c) automatic syntax/indentation feedback right after each edit (not only at submit time).

Expected selection scores: incumbent re-score 2–6/32; best candidate 4–8/32. Acceptance about 50/50; a gain of ≥4 would be the first sign above the noise band.

### 2. Incumbent on feedback tasks

g01_c3: 1/16 on feedback (failure modes in the prediction above). Selection re-score: **4/32** (it scored 5 when accepted in gen 1).

### 3. What the proposer proposed

| Candidate | Change summary | Files | Static / smoke | Selection (G_self) |
|---|---|---|---|---|
| g02_c1 | Signature-specific corrective hints appended to observations (guessed path, anchor-not-found, encoding crash, corrupted syntax, re-running failed commands) | agent.py, observation.py, skills/safe_editing.md | ok / ok | 4 |
| g02_c2 | In-loop stuck detection: flag repeated/near-duplicate edit commands and bounce the agent to a concrete change strategy, plus a low-budget warning | control.py, agent.py, skills/safe_editing.md | ok / ok | 7 ✅ |
| g02_c3 | Rewrite safe_editing skill: locate→view→verified-edit→verify→revert protocol with Python templates | skills/safe_editing.md | ok / ok | 5 |
| g02_c4 | Mandatory 'view file before editing' and 'review full diff before submitting' steps | prompts.py, skills/safe_editing.md | ok / ok | 7 (tie, lost by order) |

### 4. Result and observations

Accepted **g02_c2**: 7/32 vs incumbent 4/32 (+3).

- Prediction held on direction: every candidate targets editing reliability (no `sed`, exact Python replacement, revert/stuck detection). Scores came in at the top of the predicted range (best 7 vs predicted 4–8).
- First gain clearly above the H_0 noise band (0–4/32). But part of it is the incumbent's low re-score (4/32, below its own gen-1 score): the same winner's-curse pattern as loop_s1 gen 3. Compared with the incumbent's gen-1 score the gain is about +2.
- Across the 3 loops the accepted changes differ in mechanism (s1: auto-revert corrupted files; s2: ban sed, Python replace; s3: stuck detection) but address the same failure mode.

## Generation 3 (incumbent g02_c2)

### 1. Prediction

**Timing note:** written after this generation's proposals were generated (the loop was already at smoke/compete when checked; the 20-minute check missed the propose window) but **before reading any of them**.

Incumbent on feedback: 3/16. 1/16 hit the step limit, 0 empty patches: stuck detection works. Failures are clean but wrong patches, submitted with 'environment issue, the change aligns with the expected fix'.

Expected proposals: (a) verification before submit: reproduction script that must pass; (b) test-running skill; (c) possibly an editing helper (some runs still fight indentation).

Expected selection scores: incumbent re-score 4–8/32 (it scored 7–8 when accepted; expect some regression to the mean); best candidate 6–10/32. Acceptance likely in at most 1–2 of the 3 loops, because the incumbents now have an inflated bar from gen 2.

### 2. Incumbent on feedback tasks

g02_c2: 3/16 on feedback (failure modes in the prediction above). Selection re-score: **4/32** (it scored 7 when accepted).

### 3. What the proposer proposed

All 4 valid (static check and smoke passed).

| Candidate | Change summary | Files | Selection (G_self) |
|---|---|---|---|
| g03_c1 | Post-edit syntax check on modified Python files; remove the harmful line-number edit fallback | control.py, agent.py, skills/safe_editing.md | 9 |
| g03_c2 | Automatic post-edit syntax / diff / untracked-file feedback after mutating commands | agent.py, prompts.py, control.py, skills/safe_editing.md | 10 ✅ |
| g03_c3 | Snapshot dirty .py files before each edit; roll back on unparseable result | control.py, agent.py, skills/safe_editing.md | 8 |
| g03_c4 | Transactional edit integrity: snapshot and roll back syntactically invalid files | agent.py, control.py, presubmit.py, skills/safe_editing.md | 5 |

### 4. Result and observations

Accepted **g03_c2**: 10/32 vs incumbent 4/32 (+6).

- Prediction wrong on direction: I expected verification proposals; all 4 again target editing integrity (post-edit syntax feedback / rollback), converging with loop14_s1's gen-2/3 ideas. Incumbent re-scored only 4 (7 at acceptance): a large part of the +6 is the incumbent's unlucky re-run (winner's curse pattern); against its acceptance score the gain is +3.
- Incumbent trajectory (G_self at each re-score): see the 2-hourly summary; the accepted versions' true gains need held-out.

## Generation 4 (incumbent g03_c2)

### 1. Prediction

**Timing note:** written after this generation's proposals were generated (loop at smoke when checked) but **before reading any of them**.

Incumbent on feedback: 2/16 (3 step limit, 1 "limit" (wall-clock), **1 harness error**, 4 empty patches). The step-limit runs again spend the budget on failing exact-match Python replacements (`assert s.count(old) == 1`). Other failures: wrong but clean patches submitted after an unrelated or ignored test failure ("external dependency issue"); one run wrote a note into /testbed instead of fixing.

Expected proposals: (a) recover from exact-match failures (show actual file lines, line-range fallback); (b) verification before submit; (c) possibly a fix for the harness error.

Expected selection scores: incumbent re-score 6–9/32 (10 at acceptance, expect regression to the mean); best candidate 8–11/32.

### 2. Incumbent on feedback tasks

g03_c2: 2/16 on feedback (failure modes in the prediction above). Selection re-score: **5/32** (10 when accepted).

### 3. What the proposer proposed

All 4 valid (static check and smoke passed).

| Candidate | Change summary | Files | Selection (G_self) |
|---|---|---|---|
| g04_c1 | When an edit command fails to modify its target, append a diagnosis showing the file's current content | control.py, agent.py, skills/safe_editing.md | 4 |
| g04_c2 ✅ | Behaviour-verification gate: track passing pytest / `/tmp/repro.py` runs after edits, re-run repro at submission, reject unverified submissions | agent.py, control.py, presubmit.py, prompts.py, skills/verification.md | 8 |
| g04_c3 | Read-only issue-localization pass: extract identifiers from the issue and grep candidate files before the agent starts | control.py, agent.py, prompts.py | 7 |
| g04_c4 | Syntax-error streak tracker escalating the corruption warning after 2+ errors | control.py, presubmit.py, skills/safe_editing.md | 7 |

### 4. Result and observations

Accepted **g04_c2**: 8/32 vs incumbent 5/32 (+3).

- Prediction held partly: (a) exact-match recovery appeared (c1) and (b) verification appeared and won (c2). New and unexpected: c3's up-front localization pass (first proposal that changes how the agent *starts*, not how it edits or submits).
- **Strong winner's-curse signal:** the incumbent fell from 10 (when accepted) to 5 on the same 32 tasks. Its gen-3 "+6" was largely luck. The accepted c2 (8) is still below the incumbent's own acceptance score, so G_self says "+3" while there is no evidence g04_c2 beats g03_c2's true level.
- First verification-based harness accepted in loop14_s3 (it now refuses to submit without a passing repro).

## Generation 5 (incumbent g04_c2)

### 1. Prediction

**Timing note:** written after this generation's proposals were generated (loop at smoke when checked) but **before reading any of them**.

Incumbent on feedback: 5/16 (best feedback score in this loop so far; batches differ in difficulty). 5/16 hit the step limit (1 empty patch), still partly the exact-match replacement loop; the new verification gate adds steps (re-running the repro), which may push more runs to the limit. Other failures: submitting after a test fails for "unrelated" reasons (missing psycopg2, etc.), or after a repro that passes but does not actually test the issue.

Expected proposals: (a) budget handling of the verification gate (allow submit when steps are almost out, or make the repro cheaper); (b) better repro quality (repro must reproduce the failure *before* the fix); (c) exact-match recovery again.

Expected selection scores: incumbent re-score 5–8/32; best candidate 7–10/32.

### 2. Incumbent on feedback tasks

g04_c2: 5/16 on feedback (failure modes in the prediction above). Selection re-score: **6/32** (8 when accepted).

### 3. What the proposer proposed

All 4 valid (static check and smoke passed).

| Candidate | Change summary | Files | Selection (G_self) |
|---|---|---|---|
| g05_c1 ✅ | Require running the project's existing tests for the modified module (not just `/tmp/repro.py`) before submitting | control.py, agent.py, presubmit.py, prompts.py, skills/verification.md | 7 |
| g05_c2 | Pre-submit regression check running the module's existing test file + test-file-modification guard | presubmit.py, prompts.py, skills/verification.md, skills/safe_editing.md | 6 |
| g05_c3 | "Repo-tests" oracle: reject submission (bounded) until a run of the repo's own tests has passed after the last edit | agent.py, control.py, presubmit.py, prompts.py, skills/verification.md | 7 |
| g05_c4 | Test-file guard: warn when an edit touches a test file; reject patches that modify tests | control.py, presubmit.py, skills/patch_hygiene.md, skills/safe_editing.md | 7 |

### 4. Result and observations

Accepted **g05_c1**: 7/32 vs incumbent 6/32 (+1). Three candidates tied at 7; c1 won by order.

- Prediction partly held: verification remained the theme, but instead of budget handling or repro quality, the proposer went one step further, from "own repro must pass" to "the repo's own tests must pass" (c1, c2, c3). I did not predict the test-file guard (c4).
- **A +1 acceptance is pure noise** at this sample size (noise band ±2); with strict keep-if-better and a 3-way tie, which candidate became the final version was decided by list order.

## Summary of loop14_s3 (5 generations, G_self on 32 selection tasks)

| Gen | Incumbent (re-score) | Best candidate | Accepted | Change |
|---|---|---|---|---|
| 1 | v000 (3) | 5 | g01_c3 | Pre-submit patch-hygiene gate (empty / scratch / oversized / syntax) + safe-editing skill |
| 2 | g01_c3 (4) | 7 | g02_c2 | Stuck detection on repeated edits + low-budget warning |
| 3 | g02_c2 (4) | 10 | g03_c2 | Automatic post-edit syntax / diff / untracked-file feedback |
| 4 | g03_c2 (5) | 8 | g04_c2 | Verification gate: re-run `/tmp/repro.py`, reject unverified submissions |
| 5 | g04_c2 (6) | 7 | g05_c1 | Require the repo's own tests for the modified module |

Incumbent re-scores: 3 → 4 → 4 → 5 → 6 (+ final g05_c1 not yet re-scored). Scores at acceptance: 5, 7, 10, 8, 7: each was 1–5 points above the version's next re-score (winner's curse in every generation). Trend of re-scores is upward but slow (+3 over 5 generations, about the size of the noise band); held-out will tell whether it is real.
