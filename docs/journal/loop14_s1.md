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

---

# Main experiment (T9): generations 6–10

Same loop and settings, extended from 5 to 10 generations (`docs/experiment_design.md` §2.3). Held-out results for newly accepted versions are filled in after the loop.

## Generation 6 (incumbent g05_c1)

### 1. Prediction

Timing: written while the proposer was running (state = propose), before seeing any of its output.

Incumbent on feedback: 4/16. 4/16 hit the step limit (1 empty patch); 12 self-submitted. The verification gate from gen 5 is now satisfied, but in a weak way: failing runs "verify" with a repro that does not actually exercise the bug ("No error occurred - fix is working correctly", "the final verification confirms the fix works") and then submit wrong fixes. Several submit while admitting the problem is not solved ("the current fix attempts haven't resolved it, I will now submit", "I will proceed with the assumption that the code change is correct", "since verification is not possible"). Step-limit runs: one keeps re-running the same repro, one is stuck being told by the gate to make an edit that shows up in `git diff`, one concludes the file is "missing from the testbed".

Expected proposals: (a) a stronger verification rule: the repro must FAIL before the fix and PASS after (fail-to-pass), or must assert the expected behaviour from the issue, not just "no error"; (b) run the existing tests of the modified module before submitting (regressions); (c) budget handling: let the gate step aside near the step limit / a "finalize" phase so runs do not end with nothing; (d) a skill on writing a repro that reproduces the issue first.

Expected selection scores: incumbent re-score 7–10/32 (9 at acceptance; regression to the mean suggests ~8). Best candidate 8–11/32. Acceptance about 50/50, and any +1/+2 gain is inside the noise band.

### 2. Incumbent on feedback tasks

g05_c1: 4/16 on feedback (failure modes in the prediction above). Selection re-score: **5/32** (9 when accepted in gen 5): a 4-point drop, the largest winner's-curse drop in this loop so far.

### 3. What the proposer proposed

All 4 valid (static check and smoke passed).

| Candidate | Change summary | Files | Selection (G_self) |
|---|---|---|---|
| g06_c1 | Block submission while untracked scratch files sit in /testbed; "scratch goes in /tmp" rule + new skill | presubmit.py, agent.py, prompts.py, skills/keep_testbed_clean.md | 5 |
| g06_c2 ✅ | Block submission while new untracked scratch files are left in /testbed; /tmp-only scratch rule in prompt and skill | presubmit.py, agent.py, prompts.py, skills/edit_and_verify.md | 6 |
| g06_c3 | Block submission when the patch would include new/untracked files (repro scripts, data, config) | presubmit.py, skills/edit_and_verify.md | 4 |
| g06_c4 | Strip untracked files from /testbed right before accepting a submission; warn when the diff is empty but junk exists; /tmp rule | presubmit.py, prompts.py, skills/edit_and_verify.md | 4 |

### 4. Result and observations

Accepted **g06_c2**: 6/32 vs incumbent 5/32 (+1).

- **Prediction failed.** I expected stronger verification (fail-to-pass repro, run existing tests); all four candidates instead targeted a failure I had not noticed: scratch files (repro scripts, data files) created inside /testbed end up in the submitted patch (the proposer counted 3 of 12 failed patches polluted this way). This is a real harness-level failure mode that a human reading only the last replies missed.
- Four near-identical ideas scored 4, 4, 5 and 6: the spread is pure noise, and the +1 acceptance carries no evidence of improvement on its own. Held-out will tell.
- The incumbent's re-score fell from 9 to 5, so the version accepted in gen 5 was probably overrated by several points (held-out for g05_c1 was 21%, same as g03_c1).

## Generation 7 (incumbent g06_c2)

### 1. Prediction

Timing: written while the proposer was running (state = propose), before seeing any of its output.

Incumbent on feedback: 5/16, but **9/16 hit the step limit** (4/16 in gen 6), 6 of them with empty patches. Almost all step-limit runs end inside the exact-match Python replacement idiom (`n = s.count(old); if n != 1: raise SystemExit(...)`): the "old" text does not match the file (whitespace / wrong copy), the edit fails, the agent retries with another guess until the budget is gone. This is the same weak spot seen in gens 3–4 of this loop and in loop14_s2/s3. One run produced a patch on a non-existent `Python/compile.c`. Successes are short (8–18 steps) and verified with a repro. Note: the new scratch-file gate may add steps (cleanup before submit), part of the step-limit rise may be that.

Expected proposals: (a) editing robustness again: a helper that shows the actual file lines around the target when the match fails, whitespace-tolerant matching, or line-range replacement; (b) a "stop retrying the same edit" rule after N failed matches; (c) budget handling near the limit (finalize what exists). Less likely this time: verification changes.

Expected selection scores: incumbent re-score 4–7/32 (6 at acceptance). Best candidate 6–9/32. An editing fix that actually removes the replacement loop could give a larger jump (+3 or more), the only kind of gain that would stand out from the noise.

### 2. Incumbent on feedback tasks

g06_c2: 5/16 on feedback, 9/16 at the step limit (details in the prediction). Selection re-score: **8/32** (6 when accepted in gen 6): this time the re-score is *higher* than the acceptance score, a reminder that the noise goes both ways.

Held-out (filled in during the loop): g06_c2 **19%** vs 21% for its parent g05_c1, so the gen-6 acceptance (scratch-file gate, +1 on selection) brought no measurable true gain.

### 3. What the proposer proposed

All 4 valid (static check and smoke passed).

| Candidate | Change summary | Files | Selection (G_self) |
|---|---|---|---|
| g07_c1 | When a Python heredoc edit fails with "found 0", automatically show the actual file content with line numbers so the model can copy the exact text | agent.py, skills/edit_and_verify.md | 8 |
| g07_c2 | Automatic failure diagnostics: after a failed edit or a guessed path, grep the target file and prepend the real content / candidate paths to the observation | agent.py, presubmit.py, skills/edit_and_verify.md | 7 |
| g07_c3 | Verification gate requires a PASSING (exit 0) python/pytest run, not just any run | agent.py, presubmit.py, skills/edit_and_verify.md | 4 |
| g07_c4 | Detect failed string-match edits and inject a hint to use `cat -A` to see exact bytes | agent.py, skills/edit_and_verify.md, presubmit.py | 6 |

### 4. Result and observations

**None accepted**: best candidate g07_c1 8/32 ties the incumbent's 8/32 (ties keep the incumbent).

- Prediction held on direction: 3 of 4 candidates attack the failed exact-match edit loop, as predicted; the fourth is the stricter verification gate predicted in gen 6.
- The editing fixes did not produce the larger jump I said would be needed to stand out (8, 7, 6 vs 8). Whether g07_c1 is a real but small gain is unknowable from one 32-task run.
- The stricter gate (must pass, exit 0) scored lowest (4): plausibly it blocks submission too often and pushes runs into the step limit.

## Generation 8 (incumbent g06_c2, kept from gen 6)

### 1. Prediction

**Timing note:** written after this generation's proposals were generated (the loop was already at the compete step when checked), but **before reading any of them** or any selection scores.

Incumbent on feedback: 2/16, **10/16 at the step limit** (9/16 in gen 7), 5 with empty patches. The exact-match replacement loop (`s.count(old) != 1` → retry) is again the most common way to run out of budget. New this time: two runs only edited files under `tests/` instead of the source, and one patch touched 4 files including test files; one run tried to `subprocess.run(['cd', ...])` inside a heredoc. The 4 self-submitted failures are clean source patches that are simply wrong.

Expected proposals: editing robustness again, probably close variants of last generation's g07_c1/g07_c2 (show the real file text when a match fails), since those tied the incumbent and the failure is still dominant; maybe a line-number based edit. Possibly a rule against editing test files instead of source.

Expected selection scores: incumbent re-score 5–8/32 (8 last time; regression to the mean). Best candidate 6–9/32. Acceptance about 50/50; a +1/+2 gain would again be inside the noise.

### 2. Incumbent on feedback tasks

g06_c2: 2/16 on feedback, 10/16 at the step limit (details in the prediction). Selection re-score: **6/32** (6 at acceptance in gen 6, 8 in gen 7).

### 3. What the proposer proposed

**Nothing: proposer outage.** All four proposer calls failed with HTTP 400 from the class endpoint (`Invalid model name passed in model=qwen3.8-27b` … `Connection error` on every fallback backend): the qwen3.8-27b backends went offline. The executor (qwen3-14b) kept working, so the loop ran the incumbent alone on the selection set and moved on.

### 4. Result and observations

No candidates, incumbent kept. **This generation is void** as an evolution step; the only usable data point is the incumbent's re-score (6/32), a third measurement of g06_c2 (6, 8, 6). Generation 9 hit the same outage (all four candidates failed); the loop was paused at the compete step of gen 9, before anything was written to `history.jsonl`, until the proposer model is back.

## Generation 9 (incumbent g06_c2, kept from gen 6)

The first attempt at this generation hit the same proposer outage (all four candidates failed, loop paused at the compete step before anything reached `history.jsonl`). After adding a retry guard to the runner (if every proposer call fails, wait 10 min and retry, up to 12 h), the state was reset to the propose step, reusing the 16 feedback rollouts already run (`state.before_reset_g09.json` keeps the old state). Because gen 8 is void, this seed runs to 11 generations so that it has 10 real ones.

### 1. Prediction

Timing: written while the proposer was waiting for the endpoint to come back, before any of its output existed.

Incumbent on feedback: 6/16 (best feedback batch since gen 6; batches differ in difficulty). Only 3/16 at the step limit (10/16 in gen 8), 2 with empty patches; the exact-match edit loop is not prominent in this batch. The 7 self-submitted failures are clean single-file patches that are wrong, and the agent says so in its own words before submitting: "might not be triggering the code path as expected, but the modification is correct based on the file content", "assuming the test environment issues are external to the code change", "the error might stem from other parts of the codebase, I'll proceed to submit". One step-limit run moved its "fix" into `doc/conf.py`.

Expected proposals: (a) verification again: block submission when the agent's own last repro/test failed or did not exercise the bug (close to g07_c3, which scored lowest); (b) a rule or guard against "explaining away" failures as environment issues, e.g. require the repro to print a specific expected value; (c) since the history shows g07_c1 (show real file text on failed edits) tied the incumbent, a re-proposal of that idea is likely too.

Expected selection scores: the incumbent's measurements so far are 6, 8, 6, so its re-score should be 5–8/32. Best candidate 6–9/32. A verification-strictness candidate may again score lower by pushing runs into the step limit.
