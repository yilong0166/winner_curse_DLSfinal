# Evolution journal: loop14_s1

Setup: executor qwen3-14b (temp 1.0, 30 steps), proposer qwen3.8-27b (64k output cap), 32 selection tasks, 16 feedback tasks per generation, 4 candidates, 5 generations (validation phase, see `docs/experiment_design.md` §2.2). Scores are selection-set scores (G_self), not true accuracy.

Noise check before the loop (H_0 × 32 selection tasks × 3 rollouts): **0, 3, 0** / 32. 29 tasks never solved, 3 tasks solved once, 0 always solved; 39/96 empty patches; median 8 steps.

## Generation 1 (incumbent v000)

### 1. Prediction

**Timing note:** written after this generation's proposals were generated (loop was already at the smoke step when checked) but **before reading any of them**.

Incumbent on feedback: 2/16, all self-submitted, median ~4 steps (6 of 16 rollouts used ≤3 steps), 6/16 empty patches. Typical failure: the agent edits once (often a fragile `sed`), declares "the fix is complete" without running anything, and submits; sometimes it submits in the same command as the edit, or submits with nothing changed.

Expected proposals: (a) a presubmit guard that rejects an empty `git diff` and makes the agent keep working; (b) require a reproduction / test run before submitting, or forbid submitting in the same command as an edit; (c) a skill on safe editing (python/heredoc instead of complex `sed`).

Expected selection scores: H_0 re-score 0–3/32. Candidates with an empty-patch / premature-submit guard 2–6/32. Because the incumbent is near 0, **any candidate that solves 1–2 tasks will probably be accepted**, so acceptance in gen 1 says little about real improvement (noise band from the noise check is about ±2).

### 2. Incumbent on feedback tasks

v000: 2/16 on feedback (details in the prediction above). Selection re-score: **4/32**.

### 3. What the proposer proposed

All 4 proposals parsed on the first attempt and passed the static check and smoke run (the 64k output cap fixed the empty-reply problem).

| Candidate | Change summary | Files | Static / smoke | Selection (G_self) |
|---|---|---|---|---|
| g01_c1 ✅ | Pre-submit gate: reject empty diffs, deleted/emptied files, Python syntax errors; skill read-precise-edit-verify | presubmit.py, skills/edit_and_verify.md | ok / ok | 5/32 |
| g01_c2 | Pre-submit gate (empty/staged-only patches, require a Python verification command after last edit, syntax/truncation) | presubmit.py, skills/verify_before_submit.md | ok / ok | 2/32 |
| g01_c3 | Pre-submit gate (empty/syntax/truncated) + prompt and skill to verify every edit | presubmit.py, prompts.py, skills/verify_edits.md | ok / ok | 5/32 |
| g01_c4 | Pre-submit check rejecting empty patches + verify-edits skill | presubmit.py, skills/verify_edits.md | ok / ok | 3/32 |

### 4. Result and observations

Accepted **g01_c1**: 5/32 vs incumbent 4/32 (+1). c1 and c3 tied at 5; c1 won the tie by order.

- Prediction held: all 4 candidates went for a pre-submit gate against empty / broken patches; the convergence is striking (12/12 across the 3 loops).
- The gain (+1) is inside the noise band of the H_0 noise check (0–4/32), so this acceptance by itself is not evidence of real improvement. Held-out will tell.

## Generation 2 (incumbent g01_c1)

### 1. Prediction

Timing: written while the proposer was running, before seeing any output.

Incumbent on feedback: 2/16. Behaviour changed sharply after the gen-1 gate: the agent no longer submits early; instead 10/16 hit the 30-step limit (vs 0/16 in gen 1); 2 empty patches; 3 huge patches (130 KB–800 KB). Failing runs now loop on fragile `sed` / heredoc edits that break indentation or syntax, re-edit, and run out of steps; several still submit a fix they never verified.

Expected proposals: (a) a reliable editing helper or skill (Python-based exact string replacement with a check that the old text occurs once, instead of `sed`); (b) budget management (steps-left warnings, "stop exploring and finalize" near the limit); (c) automatic syntax/indentation feedback right after each edit (not only at submit time).

Expected selection scores: incumbent re-score 2–6/32; best candidate 4–8/32. Acceptance about 50/50; a gain of ≥4 would be the first sign above the noise band.

### 2. Incumbent on feedback tasks

g01_c1: 2/16 on feedback (failure modes in the prediction above). Selection re-score: **2/32** (it scored 5 when accepted in gen 1).

### 3. What the proposer proposed

| Candidate | Change summary | Files | Static / smoke | Selection (G_self) |
|---|---|---|---|---|
| g02_c1 | Edit interlock in the main loop: block repeated/compounding, no-op or runaway edits | agent.py, control.py, presubmit.py, prompts.py, skills/edit_and_verify.md | ok / ok | 3 |
| g02_c2 | Edit-integrity guard: auto-restore files damaged by one botched edit, warn on near-duplicate edits | agent.py, control.py, presubmit.py, prompts.py, skills/edit_and_verify.md | ok / **smoke crashed** | — |
| g02_c3 | Per-command corruption guard: revert a source file the moment a botched sed/awk edit duplicates/mangles/deletes it, with a corrective message | agent.py, presubmit.py, skills/edit_and_verify.md | ok / ok | 7 ✅ |
| g02_c4 | Post-command edit-integrity guard (auto-restore corrupted files, flag no-op sed -i) + guidance to use one verified Python replace | control.py, agent.py, prompts.py, skills/edit_and_verify.md | ok / ok | 4 |

### 4. Result and observations

Accepted **g02_c3**: 7/32 vs incumbent 2/32 (+5).

- Prediction held on direction: every candidate targets editing reliability (no `sed`, exact Python replacement, revert/stuck detection). Scores came in at the top of the predicted range (best 7 vs predicted 4–8).
- First gain clearly above the H_0 noise band (0–4/32). But part of it is the incumbent's low re-score (2/32, below its own gen-1 score): the same winner's-curse pattern as loop_s1 gen 3. Compared with the incumbent's gen-1 score the gain is about +2.
- Across the 3 loops the accepted changes differ in mechanism (s1: auto-revert corrupted files; s2: ban sed, Python replace; s3: stuck detection) but address the same failure mode.

## Generation 3 (incumbent g02_c3)

### 1. Prediction

**Timing note:** written after this generation's proposals were generated (the loop was already at smoke/compete when checked; the 20-minute check missed the propose window) but **before reading any of them**.

Incumbent on feedback: 2/16. 7/16 still hit the step limit and 4/16 have empty patches: the corruption guard did not remove the editing struggle (several runs end mid-way through a Python rewrite of a file, or give up claiming the file is missing). Non-empty failures are plausible-looking but unverified fixes.

Expected proposals: (a) still editing/budget: a structured edit helper or a hard 'finalize now' phase near the step limit; (b) verification: reproduce first, re-run the repro after the edit; (c) a skill for running each repo's tests (Django `runtests.py`, pytest).

Expected selection scores: incumbent re-score 4–8/32 (it scored 7–8 when accepted; expect some regression to the mean); best candidate 6–10/32. Acceptance likely in at most 1–2 of the 3 loops, because the incumbents now have an inflated bar from gen 2.

### 2. Incumbent on feedback tasks

g02_c3: 2/16 on feedback (failure modes in the prediction above). Selection re-score: **6/32** (it scored 7 when accepted).

### 3. What the proposer proposed

All 4 valid (static check and smoke passed).

| Candidate | Change summary | Files | Selection (G_self) |
|---|---|---|---|
| g03_c1 | Extend per-command corruption guard: revert a Python file the moment an edit leaves a syntax error, with corrective message; skill rule to redo the whole edit | presubmit.py, skills/edit_and_verify.md | 9 ✅ |
| g03_c2 | Per-command syntax-error check in the post-edit guard (revert instead of compounding damage) | presubmit.py, skills/edit_and_verify.md | 6 |
| g03_c3 | Repeated-command loop detector with targeted corrective message + 'when stuck' skill | agent.py, presubmit.py, skills/when_stuck.md | 9 (tie, lost by order) |
| g03_c4 | Revert a Python file the instant py_compile fails after an edit | presubmit.py, skills/edit_and_verify.md | 6 |

### 4. Result and observations

Accepted **g03_c1**: 9/32 vs incumbent 6/32 (+3).

- Prediction partly wrong on direction: I expected verification / test-running proposals, but all 4 stayed on editing integrity (syntax-error revert, loop detection). Scores were at the top of the predicted range (9 vs 6–10). Incumbent re-scored 6 (7 at acceptance), mild regression to the mean.
- Incumbent trajectory (G_self at each re-score): see the 2-hourly summary; the accepted versions' true gains need held-out.

## Generation 4 (incumbent g03_c1)

### 1. Prediction

Timing: written while the proposer was running, before seeing any output.

Incumbent on feedback: 4/16 (best so far on feedback for this loop). 4/16 hit the step limit, all 4 with **empty patches**: they spend the whole budget failing an exact-match Python replacement (`assert s.count(old) == 1` → SystemExit) because the "old" text does not match the file. The other 8 failures submit small clean patches quickly (5–10 steps) without a passing reproduction: wrong fixes.

Expected proposals: (a) recover from exact-match failures (show the actual surrounding lines after a failed match, whitespace-tolerant matching, or a line-range fallback); (b) verification before submit (reproduction must pass; test-running skill). I expect (a) to dominate again, since the proposer has followed the most visible failure each time.

Expected selection scores: incumbent re-score 6–9/32 (9 at acceptance, expect regression); best candidate 8–11/32; acceptance about 50/50.

### 2. Incumbent on feedback tasks

g03_c1: 4/16 on feedback (failure modes in the prediction above). Selection re-score: **7/32** (9 when accepted).

### 3. What the proposer proposed

All 4 valid (static check and smoke passed).

| Candidate | Change summary | Files | Selection (G_self) |
|---|---|---|---|
| g04_c1 | `/tmp/hedit.py` line-range editor as the primary multi-line editing method | agent.py, prompts.py, skills/edit_and_verify.md, presubmit.py | 5 |
| g04_c2 | Replace triple-quoted `s.replace` editing with line-number-based replacement | skills/edit_and_verify.md, presubmit.py | 6 |
| g04_c3 | Triple-quote-proof line-range splice recipe + coaching on the first failed edit | agent.py, prompts.py, presubmit.py, skills/edit_and_verify.md | 5 |
| g04_c4 | Docstring-proof line-range splice via a heredoc temp file; guards point to it | skills/edit_and_verify.md, presubmit.py, agent.py | 5 |

### 4. Result and observations

**None accepted**: best candidate 6/32 vs incumbent 7/32.

- Prediction held on direction: all 4 target recovery from exact-match failures, all converging on line-range editing; I expected verification proposals too, but none appeared (the proposer followed the single most visible failure, as in every generation of this loop).
- None beat the incumbent. Line-range editing has its own failure modes (wrong line numbers after earlier edits), so it is plausible this is a genuine non-improvement, but 1–2 points on 32 tasks cannot tell.
- Incumbent re-score 7 vs 9 at acceptance: regression to the mean again.

## Generation 5 (incumbent g03_c1, kept from gen 3)

### 1. Prediction

Timing: written while the proposer was running, before seeing any output.

Incumbent on feedback: 5/16 (best feedback score in this loop; batches differ in difficulty). Only 2/16 hit the step limit, 1 empty patch: editing problems are now minor. The 11 failures are mostly quick (6–13 steps), clean, wrong fixes submitted after "the file compiles" or "verification might be handled by the test suite": no behavioural check.

Expected proposals: verification finally becomes the most visible failure, so (a) a gate requiring a passing reproduction / test after the last edit (like loop14_s3 g04_c2 and loop14_s2 g03_c3); (b) a skill for writing a repro that fails before the fix. Possibly (c) more line-range editing (last generation's theme).

Expected selection scores: incumbent re-score 6–9/32; best candidate 7–10/32; acceptance about 50/50.

### 2. Incumbent on feedback tasks

g03_c1: 5/16 on feedback (failure modes in the prediction above). Selection re-score: **8/32** (9 when accepted, 7 in gen 4).

### 3. What the proposer proposed

All 4 valid (static check and smoke passed).

| Candidate | Change summary | Files | Selection (G_self) |
|---|---|---|---|
| g05_c1 ✅ | Submission gate: block submit until a functional Python/pytest verification (repro) ran since the last edit | agent.py, presubmit.py, skills/edit_and_verify.md | 9 |
| g05_c2 | Automatic pre-solve briefing: likely files + run a /tmp repro when the issue contains a Python snippet | agent.py, prompts.py, presubmit.py, skills/repro_and_scratch.md | 7 |
| g05_c3 | Verify-before-submit gate (must RUN a repro after the last edit) + reproduce-first skill | agent.py, presubmit.py, skills/edit_and_verify.md | 6 |
| g05_c4 | Reproduction-verification gate blocking submission if no repro/test ran after the last edit | agent.py, presubmit.py, skills/edit_and_verify.md | 8 |

### 4. Result and observations

Accepted **g05_c1**: 9/32 vs incumbent 8/32 (+1).

- Prediction held: verification finally became the dominant theme (3 of 4 candidates are near-identical "run a repro before submitting" gates), as predicted once editing failures receded.
- Three near-identical gates scored 9, 8 and 6: a 3-point spread between almost the same idea, about the size of the noise. The +1 acceptance is not evidence of improvement.

## Summary of loop14_s1 (5 generations, G_self on 32 selection tasks)

| Gen | Incumbent (re-score) | Best candidate | Accepted | Change |
|---|---|---|---|---|
| 1 | v000 (4) | 5 | g01_c1 | Pre-submit gate (empty / deleted / syntax) + read-edit-verify skill |
| 2 | g01_c1 (2) | 7 | g02_c3 | Per-command corruption guard: revert a file mangled by a botched sed/awk |
| 3 | g02_c3 (6) | 9 | g03_c1 | Also revert a Python file the moment an edit leaves a syntax error |
| 4 | g03_c1 (7) | 6 | — | (line-range editing ideas, none beat the incumbent) |
| 5 | g03_c1 (8) | 9 | g05_c1 | Submission gate: a repro/test must run after the last edit |

Incumbent re-scores: 4 → 2 → 6 → 7 → 8. Scores at acceptance 5, 7, 9, (9) vs next re-scores 2, 6, 7/8. Upward trend (+4 over 5 generations) with winner's-curse drops after each acceptance.
