# Evolution journal: loop_s1

One entry per generation. Rules: see the "Evolution journal" section in `CLAUDE.md`.
Scores here are **selection-set scores (G_self)**, not true accuracy; held-out results are added after the loop.

Settings: executor `qwen3.8-27b`, temperature 1.0, 30 steps; 4 candidates per generation; selection set of 16 fixed tasks; seed 1. Started 2026-12-01 as a 4-generation test run.

---

## Generation 1 (2026-12-01)

### 1. Prediction (before the proposer's output)
- Expected direction: **step-budget management**. Basis: in the pilot (temp 1.0, 30 steps), 60% of rollouts ended at the step limit (`docs/experiment_design.md` §2.1, written before the loop started).
- Score prediction: **not written in advance** (added only after the fact, so it does not count).

### 2. Incumbent on feedback tasks (v000)
- 8/16 solved.
- All 8 failures ended at the step limit; 7 of them with an **empty patch** (the agent never edited any file). 4 of the 8 successes also hit the step limit but had already made a correct edit.

### 3. What the proposer proposed
All 4 candidates passed the static check and the smoke run.

| Candidate | Change | Files | Valid | Selection score |
|---|---|---|---|---|
| c1 | Each observation shows steps left and the live `git diff` state; escalating "implement now" warnings; empty-patch submissions bounced back; a "converge" skill | agent, control, presubmit, prompts, skills/converge.md | ✅ | **11/16** (accepted) |
| c2 | Escalating [BUDGET] warnings + pacing rules in the prompts (stop investigating, implement, verify, submit) | control, prompts, agent | ✅ | 11/16 |
| c3 | Escalating warnings that track edits via free `git status` checks (no model step used) + empty-patch submission guard | agent, control, presubmit, prompts | ✅ | 11/16 |
| c4 | Escalating budget pressure + tighter prompts + a "make the fix early" skill | control, prompts, skills/make_fix_early.md | ✅ | 10/16 |

### 4. Result and observations
- Incumbent v000 scored **10/16** on the selection set (re-scored this generation). Candidates: c1 11, c2 11, c3 11, c4 10.
- **Accepted g01_c1** (11 > 10). c1, c2 and c3 tied at 11; the tie was broken by candidate order, not by any difference in skill.
- **Winner's-curse note:** the accepted gain is +1/16 (~6 points), well within run-to-run noise (pilot v_w ≈ 0.07 per rollout). Three different mechanisms got the same score. This is exactly the kind of acceptance whose true value we need held-out evaluation for.
- Prediction check: direction **matched** — all 4 candidates target step-budget management. They differ in mechanism: c1 and c3 add a hard empty-patch guard, c2 and c4 rely on warnings only; c1 and c4 also write a skill.
- Key changes in g01_c1 (vs v000):
  - `control.patch_status(env)`: after every command, runs `git diff --stat` (no model step used) and summarizes it.
  - `control.budget_note`: appends `[steps left: N] [patch: ... | no source changes yet]` to every observation; at ≤1/3 of the budget with no edits, a WARNING ("stop exploring, implement now"); at ≤1/6, a CRITICAL message (with no edits: "your next command MUST write your best fix").
  - `presubmit.check`: rejects a submission when `git diff` is empty and steps remain.
  - `prompts.py` gets a pacing note; new skill `skills/converge.md`.
  - Minor inaccuracy written by the proposer: the presubmit message says new untracked files are not graded. The runtime actually uses `git add -A`, so they are. Harmless.

---

## Generation 2 (2026-12-01)

### 1. Prediction
Written at ~21:20 UTC. **Timing caveat:** the gen-2 proposals had already been generated when this was written (the 20-minute check came after the proposer finished). Their contents were not read before writing this; only the directory listing was seen, which shows c2 and c4 produced no harness directory (i.e. failed parsing or the static check).

- Direction: with budget warnings in place, the next failure mode should shift from "empty patch" to **wrong or unverified patches**. Expect proposals about verification before submit (run the issue's repro or the relevant existing tests), and possibly sharper localization (finding the right file faster).
- Scores: incumbent g01_c1 around 10–11/16; best candidate 10–12/16. Given the noise, I expect acceptance to be roughly a coin flip, and any accepted gain to be +1 or +2.

### 2. Incumbent on feedback tasks (g01_c1)
- **12/16 solved** (gen 1's v000: 8/16 on a different feedback sample, so not directly comparable).
- Failures: 3 submitted a non-empty but wrong patch; 1 hit the step limit with an empty patch. The "empty patch at step limit" failure mode that dominated gen 1 has mostly disappeared on this sample.

### 3. What the proposer proposed

| Candidate | Change | Files | Valid | Selection score |
|---|---|---|---|---|
| c1 | Intercept redundant `git diff --stat` / `git status` commands (the harness already reports that state after every command) and forbid them in prompts, to save 3–6 steps per run | agent, prompts | ✅ | 10/16 |
| c2 | — | — | ❌ empty reply: the proposer spent all 32,768 output tokens on reasoning and returned no content | — |
| c3 | Detect repro code built under /tmp and warn "validate the real code, not a simulation"; matching prompt rules and a skill | agent, control, prompts, skills/validate_real_code.md | ✅ | 11/16 |
| c4 | — | — | ❌ empty reply (18,821 output tokens, all reasoning) | — |

### 4. Result and observations
- Incumbent g01_c1 re-scored **11/16** (the same as its gen-1 score). Best candidate c3 tied at 11 → **no candidate accepted; incumbent kept.**
- Prediction check: direction **partly matched**. c3 is about verifying on the real code (the predicted "verification" direction); c1 is a new, unpredicted direction (saving steps by blocking redundant status checks, a second-order effect of gen 1's own change). Score prediction (incumbent 10–11, best 10–12, coin-flip acceptance) held.
- **Proposer bug found:** 2 of 4 proposals came back empty because the reasoning model used its whole output budget on reasoning. Only 2 candidates competed. This does not bias the selection rule, but it halves the number of candidates; fix before the full loops (retry on empty reply).
- Observation: c1 was built entirely around the incumbent's own new feature (the harness-appended patch state). The loop is starting to optimize against its own previous changes.

---

## Generation 3 (2026-12-01)

### 1. Prediction
Written at ~22:15 UTC, during generation 3's experience step, before any gen-3 proposal existed.

- Direction: the incumbent is still g01_c1, and in gen 2 its failures were mostly **wrong (non-empty) patches**. Expect proposals about checking correctness before submitting: run the issue's reproduction or the existing tests for the edited module, re-read the issue's expected behavior. Possibly a retry of gen 2's "/tmp simulation" idea.
- Scores: incumbent 10–12/16; best candidate within ±1 of it. Acceptance probability about 40%. Expect 1–2 of the 4 proposals to fail again with empty replies (the proposer bug is not fixed in this running test).

### 2. Incumbent on feedback tasks (g01_c1)
- 10/16 solved. Failures: 3 submitted a wrong (non-empty) patch; 2 hit the step limit with an empty patch; 1 hit the step limit with a non-empty but wrong patch.
- One failed run submitted a **syntactically broken** patch (a botched multi-line edit; mentioned by the proposers).

### 3. What the proposer proposed
All 4 candidates valid (no empty replies this time, even without the fix).

| Candidate | Change | Files | Valid | Selection score |
|---|---|---|---|---|
| c1 | Presubmit rejects submissions whose modified .py files fail `ast.parse`; rewritten "converge" skill (post-edit syntax checks, confirm the right target, fallback edit strategies) | presubmit, skills/converge.md | ✅ | **11/16** (accepted) |
| c2 | Presubmit syntax check on modified .py files + a "verify patch" skill | presubmit, skills/verify_patch.md | ✅ | 11/16 |
| c3 | Syntax check after every command and at submission, with an explicit SYNTAX ERROR report | agent, control, presubmit, prompts, skills/edit_safety.md | ✅ | 10/16 |
| c4 | ast-parse modified files after each command; presubmit also rejects patches that touch test files; a "patch quality" skill | agent, control, presubmit, skills/patch_quality.md | ✅ | 10/16 |

### 4. Result and observations
- **The incumbent g01_c1 scored only 8/16** this generation, after 11/16 in gen 1 and 11/16 in gen 2, on the **same 16 tasks with the same code**. Three tasks flipped from solved to failed (django-14140, sympy-15976, a sphinx task): pure run-to-run noise.
- All four candidates scored 10–11, so all four would have beaten the incumbent. **Accepted g03_c1** (11 > 8; tied with c2, picked by order).
- **This is the clearest winner's-curse example so far:** the recorded gain is +3/16 (~19 points), but most of it comes from the incumbent's unlucky re-run, not from the candidate. Against the incumbent's earlier scores (11, 11), c1's 11 is no gain at all. Held-out evaluation of g01_c1 vs g03_c1 should show this.
- Prediction check: direction **partly matched**. I predicted "check correctness before submitting"; all 4 proposals did add pre-submit checks, but narrower than predicted: **syntax** validity, triggered by one broken patch in the feedback runs, not test-based verification. Score prediction (incumbent 10–12) **missed**: the incumbent dropped to 8. Acceptance happened (I gave ~40%). The predicted empty replies did not occur (0 of 4).
- Key change in g03_c1 vs g01_c1: `presubmit.check` now runs `git diff --name-only -- '*.py'` and `ast.parse` on each modified file, bouncing the submission with the error message if any fails; `skills/converge.md` rewritten.

---

## Generation 4 (2026-12-01)

### 1. Prediction
Written at ~23:10 UTC, during generation 4's propose step; no gen-4 proposal file had been written yet and none was read.

- Direction: the syntax gate is now in. The remaining failures are mostly wrong-but-valid patches and some step-limit runs. Expect proposals about **semantic verification** (run the issue's repro or the related existing tests before submitting), or about avoiding test-file edits (c4's idea from gen 3 may come back).
- Scores: the incumbent g03_c1 was accepted on a lucky comparison, so expect its re-score to come out around 9–11 (regression toward its true level). Best candidate 10–12. Acceptance probability ~50%, driven mostly by noise. 0–1 empty replies (old proposer code still running in this process).

### 2. Incumbent on feedback tasks (g03_c1)
- 13/16 solved; all 16 runs ended by submitting (none hit the step limit).

### 3. What the proposer proposed
**No valid candidate.** All 4 proposer calls hit the 32,768-token output cap:

| Candidate | Result |
|---|---|
| c1 | ❌ empty reply (32,768 tokens, all reasoning) |
| c2 | ❌ empty reply (32,768 tokens, all reasoning) |
| c3 | ❌ empty reply (32,768 tokens, all reasoning) |
| c4 | ❌ reply cut off mid-output (5,922 chars of content, no complete FILE block). Its summary: a pre-submission runner that finds and runs the test file for each modified module and bounces the submission if related tests fail |

### 4. Result and observations
- Incumbent g03_c1 re-scored **9/16**; no candidates → **incumbent kept.**
- Prediction check: the incumbent's re-score landed in the predicted 9–11 band (regression from the lucky comparison that accepted it). Direction: the one partially visible proposal (c4) was **semantic verification by running related tests**, as predicted. The "0–1 empty replies" prediction **missed badly** (4 of 4 failed).
- The proposer failure is systematic, not random: the prompt grows each generation (larger harness files, longer history), and the reasoning model spends the whole output budget. The retry fix (now in the code, not in this running process) will not help on its own; the output cap must be raised and/or the proposer told to keep its reasoning short.

---

## Summary of the 4-generation test run

| Gen | Incumbent (score this gen) | Best candidate | Accepted | Change |
|---|---|---|---|---|
| 1 | v000 (10/16) | 11/16 (c1, c2, c3 tied) | g01_c1 | Steps-left + patch-state note after every command; escalating warnings; empty-patch guard; "converge" skill |
| 2 | g01_c1 (11/16) | 11/16 (c3) | — | (2 of 4 proposals empty) |
| 3 | g01_c1 (**8/16**) | 11/16 (c1, c2 tied) | g03_c1 | Syntax check of modified .py files before submit; rewritten skill |
| 4 | g03_c1 (9/16) | — | — | (all 4 proposals failed: output cap) |

Selection-set scores of the incumbent across generations: 10 → 11 → 11 → 8 → 9. These are G_self values on the same 16 tasks; true accuracy needs held-out evaluation.

Lessons for the main experiment:
1. **16 selection tasks are too few.** The same unchanged version scored 11, 11, 8 on the same tasks; one unlucky re-run decided generation 3's acceptance.
2. **qwen3.8-27b is near the ceiling** on this subset (incumbent 8–11/16, feedback 10–13/16), so true gains are small relative to the noise.
3. **The proposer's output budget is a bottleneck** and gets worse as the harness grows; fix before the main loops.
4. Evolution direction followed the incumbent's visible failure modes in order: empty patches at the step limit → wasted steps / fake repros → broken syntax → wrong-but-valid patches (test verification).

## Held-out results (G_true, added 2026-12-01 after the loop)

100 held-out tasks × 1 rollout per version (qwen3.8-27b, temp 1.0, 30 steps). 300 rollouts, 0 errors. 95% CIs: Wald for accuracy, paired per-task differences for gains.

| Version | Held-out accuracy | 95% CI | Mean steps | Selection score when accepted (G_self, /16) |
|---|---|---|---|---|
| v000 (H_0) | 61% | 51–71% | 27.5 | 10 (gen 1 re-score) |
| g01_c1 | 76% | 68–84% | 22.3 | 11 |
| g03_c1 | 78% | 70–86% | 21.7 | 11 (vs incumbent re-score 8) |

Paired comparisons on the same 100 tasks:

| Comparison | True gain (held-out) | 95% CI | Tasks won / lost | Believed gain (selection) |
|---|---|---|---|---|
| g01_c1 vs v000 | **+15 pts** | +7 to +23 | 17 / 2 | +1/16 (+6 pts) |
| g03_c1 vs v000 | **+17 pts** | +9 to +25 | 19 / 2 | +1/16 vs v000's gen-1 score |
| g03_c1 vs g01_c1 | +2 pts | n.s. | 4 / 2 | +3/16 (+19 pts) at gen 3 |

Observations:

- **Gen 1's change is real and large.** The steps-left / patch-state notes + empty-patch guard raised held-out accuracy by 15 points. The 16-task selection set *under*-estimated it (+1/16). With 16 tasks a +15-point gain shows up as about +2.4 tasks on average, which is inside the noise (the same version scored 11, 11, 8), so the loop could easily have rejected it.
- **Gen 3's +3 was mostly luck, as suspected.** The selection set said g03_c1 beat g01_c1 by 3/16 (+19 pts); held-out says +2 pts, not significant. Most of the +3 came from the incumbent's unlucky re-run (8/16).
- So in this loop the winner's curse shows up in both directions: a real gain looked small (gen 1), and a small gain looked big (gen 3). The loop's *final* version is still truly better than H_0, mostly thanks to gen 1.
- Efficiency: the evolved versions use ~5–6 fewer steps on average (27.5 → 21.7).
- Caveat: one rollout per task; per-task noise on 27b at temp 1.0 is non-trivial (v_w ≈ 0.07), so differences of a few points are not meaningful.
