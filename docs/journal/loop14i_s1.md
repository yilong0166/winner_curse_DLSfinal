# Evolution journal: loop14i_s1

> **Status (2026-12-04):** validation phase, not part of the main results. After this loop the main experiment was changed so that the proposer also sees the hidden-test results of failed feedback tasks (loop14t, `docs/experiment_design.md` §2.3).

Setup: main experiment (T9, `docs/experiment_design.md` §2.3). Executor qwen3-14b (temp 1.0, 30 steps), **proposer i2m** (Inkling, Thinking Machines Lab; 1M context), 32 selection tasks, 16 feedback tasks per generation, 4 candidates, 10 generations from H_0. Scores are selection-set scores (G_self), not true accuracy.

Why a new loop: on 2026-12-04 the proposer qwen3.8-27b went offline on the class endpoint (loop14_s1 gens 8–9 lost their candidates; see `loop14_s1.md`). The course switched to i2m. Rather than changing the proposer in the middle of loop14_s1, every seed of the main experiment is run from H_0 with i2m. The 27b loops (loop14_s1–s3, 5–7 generations) stay as the validation phase and as a comparison of proposer strength.

Before this loop, one dry-run i2m proposal was made on loop14_s1's gen-9 inputs (to check the output format): it proposed budget-awareness notes near the step limit plus path-discovery guidance in the task prompt. It was not used in any loop.

Noise reference (H_0 × 32 selection × 3, from the validation phase): 0, 3, 0 / 32. H_0 on held-out: 7%.

## Generation 1 (incumbent v000)

### 1. Prediction

Timing: written while the proposer was running (state = propose), before seeing any of its output.

Incumbent (H_0) on feedback: 1/16, all self-submitted, 7/16 empty patches. Typical failures, the same as at the start of the 27b loops: the agent edits once (often `sed`) and submits within 2–5 steps without running anything ("Since the sed command executed successfully, the fix is applied"), sometimes submitting with nothing changed; it gives up when it cannot find a file. New compared to my notes on the 27b gen 1: four patches carry scratch files (`test_trim.py`, `test_enum_fix.py`, `test_issue.py`, and a whole Django project `tshi/` with a `db.sqlite3`), one of them with no source change at all.

Expected proposals: the same first-generation fixes the 27b proposer found, (a) block empty submissions / premature submit, (b) require running something after the last edit, (c) keep scratch files out of /testbed, (d) safer editing guidance. Because i2m is a much larger model, I expect it to bundle several of these into one candidate more often than 27b did.

Expected selection scores: H_0 re-score 0–3/32. Candidates with an empty-patch guard 3–7/32 (27b's gen-1 winner scored 5). Acceptance very likely, since almost any guard beats H_0, so gen-1 acceptance says little about the proposer.

### 2. Incumbent on feedback tasks

H_0: 1/16 on feedback (failure modes in the prediction above). Selection re-score: **3/32** (top of its noise band 0–3; median 7 steps, 10/32 empty patches).

### 3. What the proposer proposed

2 of 4 valid: two candidates failed the static check with syntax errors in `presubmit.py` (the 27b proposer had no invalid candidates in its gen 1).

| Candidate | Change summary | Files | Selection (G_self) |
|---|---|---|---|
| g01_c1 | Presubmit gate (empty diff, Python syntax check, reject binary/scratch junk) + anti-corruption skill + budget warning | presubmit.py, control.py, skills/editing_safety.md, prompts.py | 0 |
| g01_c2 | Non-empty/source-only diff check, low-budget warning, safe-editing skills | — | invalid (syntax error in presubmit.py) |
| g01_c3 | Presubmit gate (empty diff, junk/new files, syntax errors, test-file edits) + budget notes + safe-editing skill | presubmit.py, control.py, skills/safe_editing.md | 2 |
| g01_c4 | Presubmit gate rejecting empty diffs, untracked scratch files, syntax errors + skill + budget note | — | invalid (syntax error in presubmit.py, line 36) |

### 4. Result and observations

**None accepted**: H_0 3/32, best candidate g01_c3 2/32.

- Direction prediction held exactly: all four candidates bundle empty-diff blocking, scratch-file rejection, syntax checks, safe-editing skills and budget notes, as predicted (and more bundled than 27b's gen 1).
- **Score prediction failed.** I expected an easy acceptance; instead both valid candidates scored below H_0.
- g01_c1's empty-diff guard is **buggy**: it tests whether the output of `git diff --stat && echo --- && git status --porcelain` has any non-blank line, but the `---` separator it prints itself is always there, so the "empty patch" branch can never fire. Result: 17/32 empty patches (H_0: 10/32), 0 solved. The proposer wrote a plausible-looking guard that does nothing; a static check cannot catch this.
- g01_c3 did block empties (4/32 empty) but pushed 13/32 runs to the step limit (H_0: 2/32), and scored 2.
- H_0's 3/32 is the top of its noise band (0, 3, 0 in the noise check), so the comparison was against a lucky incumbent; with 1 rollout per task, 2 vs 3 says nothing. Noise can block a candidate just as it can wave one through; whether c3 was a real gain is unknown (it was not accepted, so it gets no held-out run).
- i2m vs 27b so far: bigger bundles, but 2/4 syntax-invalid and one silently broken guard. Larger proposer ≠ more reliable code in gen 1.

## Generation 2 (incumbent v000, kept from gen 1)

### 1. Prediction

Timing: written while the proposer was running (state = propose), before seeing any of its output.

Incumbent (H_0) on feedback: 1/16, 15/16 self-submitted, only 2 empty patches this time but **7/16 patches carry scratch files** (`reproduce.py`, `settings.py`, `fix_timezone.py`, `test_*.py`, `*.orig`, `*.patch`, `*.tmp`, a `bugapp/` project), three of them with no source change at all. Most runs still submit after 2–7 steps without running anything.

Expected proposals: the same bundle as gen 1 (scratch-file rejection is now even more visible), and since the proposer sees in the history that both gen-1 gates scored below H_0 and two candidates were syntax-invalid, possibly smaller, simpler gates (e.g. just empty-diff + strip untracked files). A candidate that removes untracked files automatically before the patch is taken would directly fix 4 of these 15 failures' patches.

Expected selection scores: H_0 re-score 0–3/32 (3 last time, likely lower now). Best candidate 2–6/32. Acceptance likely this time, because H_0 is unlikely to be lucky twice; if a candidate is accepted with 3–4 against an H_0 of 0–1, the gain is mostly H_0's noise.

### 2. Incumbent on feedback tasks

H_0: 1/16 on feedback (details in the prediction). Selection re-score: **1/32** (3 in gen 1); 14/32 empty patches, median 6.5 steps.

### 3. What the proposer proposed

3 of 4 valid (g02_c4 had a syntax error in prompts.py).

| Candidate | Change summary | Files | Selection (G_self) | Behaviour on selection |
|---|---|---|---|---|
| g02_c1 | Presubmit gate that auto-removes untracked scratch files, rejects empty diffs, test-file edits and unparseable .py | presubmit.py | 1 | 19/32 step limit, 10 empty |
| g02_c2 ✅ | Relax command parsing: a reply with several bash blocks runs the first instead of costing a step on a format error; prompt aligned | action.py, prompts.py | 2 | 0 step limit, 10 empty |
| g02_c3 | Presubmit gate (clean tree, no test files, syntax, auto-remove scratch) + low-budget warning + safe-editing skill | presubmit.py, control.py, prompts.py, skills/safe_editing.md | 1 | 18/32 step limit, 5 empty |
| g02_c4 | Prompts + skills for verification, scratch in /tmp, budget warning, explicitly avoiding the rejected gate idea | — | invalid (syntax error) | — |

### 4. Result and observations

Accepted **g02_c2**: 2/32 vs H_0 1/32 (+1).

- Prediction partly held: two of the three valid candidates are the predicted scratch-file / empty-diff gates, and g02_c4 explicitly avoided the gate idea after reading the history, as predicted. The winner was something I did not predict: a parsing fix for replies with several code blocks.
- The gates now work (fewer empty patches) but each pushes ~18–19/32 runs to the step limit: the 14b agent, once blocked from submitting, cannot finish a correct fix in time. Blocking without helping only converts early wrong submissions into late empty ones.
- +1 over an H_0 that scored 1 is pure noise; the accepted change is harmless and sensible (it saves wasted steps), but G_self says nothing about its value. Held-out pending.
- After two generations the i2m loop is behind the 27b loops (which had accepted a gate in gen 1 with 4–5/32).

## Generation 3 (incumbent g02_c2)

### 1. Prediction

Timing: written while the proposer was running (state = propose), before seeing any of its output.

Incumbent on feedback: **0/16**, all self-submitted, 7/16 empty patches and 5/16 with only scratch files (`test_script.py`, `test_reproduction.py`, `settings.py`, `xarray/files_to_edit.txt`). Most runs submit after 3–7 steps; several submit while saying the fix is not verified ("The next step is to confirm the fix by running tests, but … we can proceed to submit", "Assuming the repository setup is incomplete … I will proceed to finalize"). g02_c2's parsing change did not touch these behaviours.

Expected proposals: the history now shows the gates converting early wrong submissions into step-limit runs, so I expect the proposer to try (a) softer gates: block an empty or scratch-only patch once and let the next submit through, or auto-clean scratch files without blocking; (b) workflow guidance in the prompt (locate → reproduce → edit → re-run) to make the agent spend its steps before it tries to submit; (c) one more full gate bundle.

Expected selection scores: incumbent re-score 0–3/32. Best candidate 2–5/32. A soft gate (one rejection then allow) is the candidate type I would bet on: it fixes the empty-patch problem without the step-limit cost seen in gen 2.

### 2. Incumbent on feedback tasks

g02_c2: 0/16 on feedback (details in the prediction). Selection re-score: **4/32** (2 at acceptance; noise goes both ways). Held-out (filled in during the loop): **i1_g02_c2 6%** vs H_0 7%: the gen-2 acceptance brought no true gain.

### 3. What the proposer proposed

**Only 1 of 4 valid.**

| Candidate | Change summary | Files | Selection (G_self) |
|---|---|---|---|
| g03_c1 | Stronger task prompt + verify-before-submit skill (scratch in /tmp, review diff, re-run repro) | — | invalid: `invalid character '—' (U+2014)` in prompts.py |
| g03_c2 | Presubmit gate (auto-clean scratch, reject empty/test-file/broken diffs) + low-budget warning + editing skill | — | invalid: `getattr` not allowed (control.py) |
| g03_c3 | Append a `git status --short` / `git diff --stat` snapshot after every command so the agent sees its own changes and scratch files | agent.py | 3 |
| g03_c4 | Presubmit gate (revert test-file edits, reject scratch, syntax check, reject empty) + budget warning + skill + prompt rules | — | invalid: syntax error in presubmit.py |

### 4. Result and observations

**None accepted**: g03_c3 3/32 vs incumbent 4/32.

- Prediction failed on the content: no "soft gate" appeared. Two candidates repeated the full gate bundle (both invalid), one went to prompts (invalid), and the only valid one was a new lever I did not predict (show `git status` after every command).
- **The i2m proposer is unreliable at producing valid code**: invalid candidates per generation 2, 1, 3 → 6 of 12 so far (the 27b proposer in loop14_s1 had almost none). Causes: Unicode em dashes inside Python source, use of forbidden builtins (`getattr`), plain syntax errors. Each invalid candidate is a lost draw, so this loop explores about half as many ideas per generation as planned.
- Three generations in, the i2m loop has one accepted change with a held-out effect of zero (6% vs 7%).

## Generation 4 (incumbent g02_c2, kept from gen 2)

### 1. Prediction

**Timing note:** written after this generation's proposals were generated (the loop was already at the compete step when checked), but **before reading any of them** or any selection scores.

Incumbent on feedback: 1/16, 15/16 self-submitted, 6 empty patches, 4 scratch-only patches (`test_repro_skip_class.py`, `example.svg`, a `test_case/` tree, an `xarray/` copy with `.binder` and `.claude` files). Half the runs submit within 2–5 steps. Same failure profile as gens 1–3.

Expected proposals: the same gate bundle again (the proposer keeps returning to it), plus another attempt at prompt-level workflow guidance. Given the invalid rate so far (6/12), I expect 1–2 of the 4 candidates to be invalid.

Expected selection scores: incumbent re-score 1–4/32 (2 and 4 so far). Best valid candidate 2–5/32. Acceptance about 50/50.

### 2. Incumbent on feedback tasks

g02_c2: 1/16 on feedback (details in the prediction). Selection re-score: **2/32** (measurements so far: 2, 4, 2); 12/32 empty patches, median 5 steps.

### 3. What the proposer proposed

2 of 4 valid (two syntax errors, in control.py and presubmit.py).

| Candidate | Change summary | Files | Selection (G_self) |
|---|---|---|---|
| g04_c1 | Stronger prompt: locate → edit → verify discipline (git diff check, no scratch in repo, never guess paths) + small skill | prompts.py, skills/verify_before_submit.md | 2 |
| g04_c2 | Low-budget warning + safe-editing skill | — | invalid: syntax error in control.py |
| g04_c3 | Presubmit gate: reject empty diffs and broken .py + low-budget warning | — | invalid: syntax error in presubmit.py |
| g04_c4 ✅ | Repeated-command loop detector: when the same command fails twice in a row, append a corrective message | agent.py | 3 |

### 4. Result and observations

Accepted **g04_c4**: 3/32 vs incumbent 2/32 (+1).

- Prediction held: gate bundle and prompt guidance came back, and 2 of 4 were invalid (predicted 1–2). Invalid so far: **8 of 16** candidates.
- The accepted change (stop repeating a failing command) targets a failure that is rare in this loop's feedback (almost no step-limit runs), so its +1 is most likely noise. Held-out pending.
- Note the two syntax-invalid candidates were both empty-diff / budget gates: the idea the trajectories point to most keeps failing to be written correctly, so the loop never gets to test it.

## Generation 5 (incumbent g04_c4)

### 1. Prediction

Timing: written while the proposer was running (state = propose), before seeing any of its output.

Incumbent on feedback: 1/16, all self-submitted, 5 empty patches, 4 scratch-only or junk patches (`feature_union_test.py`, `test_identity_matrix_sum.py`, `test_merge.py`, a copied `sphinx/` tree with CI files), one edit only to a test file. 11 of 16 runs submit within 6 steps. The profile has not changed since gen 1: the accepted changes so far (multi-block parsing, repeated-command detector) do not touch the early, unverified, empty or junk submission.

Expected proposals: the same three families (gate bundle, prompt workflow, budget warning), with about half invalid. Possibly another "show the agent its own diff" idea like g03_c3.

Expected selection scores: incumbent re-score 1–4/32 (3 at acceptance). Best valid candidate 2–5/32. If a working empty/junk gate is finally valid, it could reach 5–6, the first gain that would stand out from H_0's band.

### 2. Incumbent on feedback tasks

g04_c4: 1/16 on feedback (details in the prediction). Selection re-score: **1/32** (3 at acceptance); 15/32 empty patches. Held-out: **i1_g04_c4 8%** (H_0 7%, g02_c2 6%).

### 3. What the proposer proposed

All 4 valid (first generation without an invalid candidate).

| Candidate | Change summary | Files | Selection (G_self) | Behaviour on selection |
|---|---|---|---|---|
| g05_c1 | Minimal presubmit gate: reject a tree with no source changes (incl. scratch-only) + hint in observations for failed commands | presubmit.py, observation.py | 1 | 0 empty, 9/32 step limit |
| g05_c2 ✅ | Loop detector fires at 2 repeats for failing commands + explicit "command failed" hint in the observation | observation.py, agent.py | 2 | 12 empty |
| g05_c3 | Failure-aware loop detector (consecutive failing commands) with a switch-to-python-heredoc hint | agent.py | 1 | 9 empty |
| g05_c4 | Loop detector for runs of consecutive failing commands, corrective message to switch technique | agent.py | 2 | 9 empty |

### 4. Result and observations

Accepted **g05_c2**: 2/32 vs incumbent 1/32 (+1).

- Prediction partly held: a minimal empty/junk gate finally came out valid (g05_c1), but it did not reach the 5–6 I said would stand out; it removed every empty patch (15 → 0) and turned them into step-limit runs and wrong patches, solving 1. The other three were variations on the incumbent's loop detector, not predicted.
- The proposer is now refining its own last accepted idea (loop detector) rather than the dominant failure; acceptance follows +1 noise on a 1/32 incumbent.
- **After 5 generations the i2m loop is flat**: held-out 7% (H_0) → 6% → 8%, versus 7% → 21–24% for the three 27b loops after 5 generations. With this executor, the larger proposer has so far produced smaller harness changes and more invalid code, and the empty-patch gate that drove the 27b loops' first gains has not survived selection here (each version of it scored ≤ incumbent because it trades empties for step-limit runs).

## Generation 6 (incumbent g05_c2)

### 1. Prediction

Timing: written while the proposer was running (state = propose), before seeing any of its output.

Incumbent on feedback: **0/16**, all self-submitted, 6 empty patches, and 8 patches that mix a source change with scratch files (`test_script.py`, `repro_test.py`, `reproduce_issue.py`, `test_*.py`, `base.py.tmp`, `generate_migrations.sh`); one patch is scratch only. Five runs submit within 2–4 steps. Note several of these tasks were solved by the 27b-loop harnesses in loop14_s1 (e.g. django-16527, sympy-13974, django-16662, xarray-3151), so the failures are harness-level, not task difficulty.

Expected proposals: the scratch-file problem is now the most visible one (8/16), so at least one candidate that strips untracked files from the patch, plus more loop-detector refinements (the proposer's recent habit). About 1 invalid.

Expected selection scores: incumbent re-score 1–3/32. Best candidate 2–4/32. Note a scratch-file cleaner does not change selection scores much by itself: scratch files usually do not make the hidden tests fail; the fix underneath is still wrong.

### 2. Incumbent on feedback tasks

g05_c2: 0/16 on feedback (details in the prediction). Selection re-score: **1/32** (2 at acceptance). Held-out: **i1_g05_c2 4%**.

### 3. What the proposer proposed

3 of 4 valid (g06_c1 again had an em dash `—` inside Python code).

| Candidate | Change summary | Files | Selection (G_self) |
|---|---|---|---|
| g06_c1 | Safe-editing skill + run ```python blocks as heredocs | — | invalid: `invalid character '—' (U+2014)` in action.py |
| g06_c2 | Robust submit detection (marker anywhere in reply), skip empty bash blocks | action.py | 3 |
| g06_c3 | Accept plain ``` / sh / shell fences as commands | action.py | 1 |
| g06_c4 ✅ | Presubmit gate rejecting a diff that catastrophically rewrites a source file (heredoc overwrite); tell the agent to restore and make a minimal edit | presubmit.py | 4 |

### 4. Result and observations

Accepted **g06_c4**: 4/32 vs incumbent 1/32 (+3), the largest margin in this loop, but against an incumbent at the bottom of its range (measurements of g05_c2: 2, 1).

- Prediction failed: no scratch-file cleaner was proposed despite 8/16 polluted patches; two candidates were again parser tweaks. Invalid so far: 9 of 24.
- Held-out so far for the accepted chain: 7% (H_0) → 6% → 8% → 4%; g05_c2 (accepted on +1) is the lowest yet. Every acceptance in this loop has been a +1 or +3 against an incumbent scoring 1–2, and none has shown up on held-out.

## Generation 7 (incumbent g06_c4)

### 1. Prediction

Timing: written while the proposer was running (state = propose), before seeing any of its output.

Incumbent on feedback: **0/16** (third batch in a row with 0–1 solved). 8 empty patches; 7 of 16 runs submit within 3 steps, most of them with nothing changed. Two junk patches (`fix.log`, `reproduce.py`; `patch.diff` + a copied `sympy/.ci` tree), one test-file-only edit.

Expected proposals: by now the history holds several rejected gate bundles and a string of accepted parser / loop-detector / rewrite-guard tweaks. I expect more of the latter (small, single-file changes to action.py / presubmit.py), maybe a submit-time "you have not changed anything" check again. Roughly 1 invalid.

Expected selection scores: incumbent re-score 1–4/32 (4 at acceptance; regression to the mean suggests ~2). Best candidate 2–4/32.

### 2. Incumbent on feedback tasks

g06_c4: 0/16 on feedback (details in the prediction). Selection re-score: **2/32** (4 at acceptance). Held-out: **i1_g06_c4 6%**.

### 3. What the proposer proposed

3 of 4 valid.

| Candidate | Change summary | Files | Selection (G_self) |
|---|---|---|---|
| g07_c1 | Narrow presubmit gate (empty diffs, test-file edits, broken .py) + safe-editing skill + low-budget warning | — | invalid: syntax error in presubmit.py |
| g07_c2 | Dangerous-command guard (block `rm -rf`, `git clone`, `git clean -f`, `git reset --hard`) | action.py, agent.py | 1 |
| g07_c3 ✅ | Command guard in the agent loop blocking destructive / network commands (git clone, rm -rf, reset/clean, curl/wget/pip install) with a corrective message | agent.py | 3 |
| g07_c4 | Budget-aware warning near the end of the call budget | control.py | 3 |

### 4. Result and observations

Accepted **g07_c3**: 3/32 vs incumbent 2/32 (+1; tie with g07_c4 broken by order).

- Prediction held on form (small single-file guards, 1 invalid) but missed the theme: two candidates guard against destructive commands, a failure mode I had not seen in the feedback summaries.
- Held-out: **i1_g07_c3 5%**. Still no gain.

## Generations 8–10

**Predictions for generations 8, 9 and 10 were not written in advance.** The session was not watching when these generations ran (the notification for the end of gen 7 arrived after the loop had already finished gen 10), so the three generations below are recorded from the logs only.

### Generation 8 (incumbent g07_c3)

Incumbent selection re-score: **1/32** (3 at acceptance). 3 of 4 valid.

| Candidate | Change summary | Files | Selection (G_self) |
|---|---|---|---|
| g08_c1 | Stronger presubmit gate (empty diffs, scratch files, test-file edits, broken .py) | presubmit.py | 2 |
| g08_c2 | Skill library: locate before edit, no scratch files, safe editing, verify and submit (four skill files) | skills/*.md (4 files) | 1 |
| g08_c3 | Actionable hints for "file not found" and syntax errors + "scratch in /tmp" prompt rule | — | invalid: syntax error in observation.py |
| g08_c4 ✅ | One concise skill file: locate-then-edit (grep/find), edit via python heredoc, scratch in /tmp, verify with git diff before submit | skills/safe_editing.md | 3 |

Accepted **g08_c4** (+2). Held-out: **i1_g08_c4 11%**, the first version above H_0's 7%, with zero step-limit runs on held-out.

First use of the **skill library** in this loop (the proposer itself called it "the one untried lever"). In the 27b loops skills were used from gen 1.

### Generation 9 (incumbent g08_c4)

Incumbent selection re-score: **4/32** (3 at acceptance). All 4 valid.

| Candidate | Change summary | Files | Selection (G_self) |
|---|---|---|---|
| g09_c1 ✅ | Strengthen the safe-editing skill with concrete lessons from the failures: silent no-op replacements, whole-file heredoc rewrites, unverified edits; verify replacements and diffs before submitting | skills/safe_editing.md | 5 |
| g09_c2 | Presubmit gate (empty diffs, scratch files, broken .py) + prompt | presubmit.py, prompts.py | 3 |
| g09_c3 | Presubmit gate (empty diffs, scratch files, unparseable .py) | presubmit.py | 5 |
| g09_c4 | Replace the editing skill with a failure-driven checklist (verify the replace matched, py_compile + git diff after every edit) | skills/safe_editing.md | 5 |

Accepted **g09_c1** (+1; three-way tie at 5 broken by order). Held-out: **i1_g09_c1 19%** (H_0 7%): **the first large true gain in this loop**, +12 points, well outside held-out noise (~±4–5 points at these rates). Behaviour on held-out: empty patches 38 → **9** of 100, median steps 7.5 → 10: the agent now edits, checks that its replacement actually happened, and reads its diff before submitting.

Note the selection score at acceptance (+1 over the incumbent, tied with two others) gave almost no hint of this: a large real gain and a noise-level +1 look the same at acceptance.

### Generation 10 (incumbent g09_c1)

Incumbent selection re-score: **7/32** (5 at acceptance): the re-score went *up*, consistent with a real improvement. All 4 valid; every candidate is another skill/verification refinement (verify-and-submit skill, stricter checklist, larger observation limits). Scores 6, 6, 6, 4: none beat the incumbent. Loop finished with **g09_c1** as the final version.

## Summary of loop14i_s1 (10 generations; G_self on 32 selection tasks; held-out on 100 tasks)

| Gen | Incumbent (re-score) | Best candidate | Accepted | Valid | Held-out of accepted | Change |
|---|---|---|---|---|---|---|
| 1 | v000 (3) | 2 | — | 2/4 | (H_0: 7%) | (gates; one silently broken) |
| 2 | v000 (1) | 2 | g02_c2 | 3/4 | 6% | Run the first of several bash blocks instead of a format error |
| 3 | g02_c2 (4) | 3 | — | 1/4 | | (show git status after each command) |
| 4 | g02_c2 (2) | 3 | g04_c4 | 2/4 | 8% | Repeated-failing-command detector |
| 5 | g04_c4 (1) | 2 | g05_c2 | 4/4 | 4% | Detector fires earlier + "command failed" hint |
| 6 | g05_c2 (1) | 4 | g06_c4 | 3/4 | 6% | Reject diffs that rewrite a whole source file |
| 7 | g06_c4 (2) | 3 | g07_c3 | 3/4 | 5% | Block destructive / network commands |
| 8 | g07_c3 (1) | 3 | g08_c4 | 3/4 | 11% | Skill: locate → edit via python → scratch in /tmp → verify with git diff |
| 9 | g08_c4 (4) | 5 | g09_c1 | 4/4 | **19%** | Skill strengthened: check the replacement matched, no whole-file rewrites, read the diff before submitting |
| 10 | g09_c1 (7) | 6 | — | 4/4 | | (more skill refinements) |

Observations:
- **Six of the seven accepted changes were +1 to +3 over an incumbent scoring 1–2 and had no true effect** (held-out 4–8% vs H_0 7%). This is the winner's curse in its plainest form: the loop believed it improved six times; held-out says it did not.
- **The one real gain came late and from the skill library**, not from harness code: gens 8–9 moved held-out 7% → 11% → 19%. Gens 1–7 spent their candidates on presubmit gates (mostly invalid or converting empties into step-limit runs) and small parser/guard tweaks.
- **Proposer reliability**: 9 of 40 candidates invalid (all in gens 1–8; syntax errors, Unicode em dashes in code, forbidden builtins). Gens 9–10, which edited only markdown skills, had none invalid.
- **Compared with the 27b loops** (7% → 21–24% by gen 5), the i2m loop reached a similar level (19%) but needed 9 generations, and the path was different: 27b gained first from code gates (empty-patch block, corruption guard), i2m from a skill file. The final capability is similar: edit carefully, confirm the edit happened, check the diff before submitting.
- G_rerun (each accepted version on the 32 selection tasks × 2) is running; it will be added below when done.

### G_rerun (added after the loop)

Each accepted version re-run on the same 32 selection tasks × 2 fresh rollouts (`logs/rerun14.jsonl`), next to its score at acceptance (G_self, 1 rollout) and held-out (100 tasks).

| Version | Gen | At acceptance (/32) | Re-run (rr0, rr1 /32) | Re-run mean | Held-out |
|---|---|---|---|---|---|
| v000 (H_0) | — | — | 3, 1 | 6% | 7% |
| g02_c2 | 2 | 2 (6%) | 2, 1 | 5% | 6% |
| g04_c4 | 4 | 3 (9%) | 2, 2 | 6% | 8% |
| g05_c2 | 5 | 2 (6%) | 2, 2 | 6% | 4% |
| g06_c4 | 6 | 4 (13%) | 4, 3 | 11% | 6% |
| g07_c3 | 7 | 3 (9%) | 2, 3 | 8% | 5% |
| g08_c4 | 8 | 3 (9%) | 6, 4 | 16% | 11% |
| g09_c1 | 9 | 5 (16%) | 7, 8 | 23% | 19% |

- For gens 2–7, fresh re-runs on the same tasks fall back to H_0's level (5–8% vs 6%), like held-out: the "gains" at acceptance were mostly lucky runs, not tasks that suit the version.
- For the real gain (g08_c4, g09_c1) re-run and held-out both rise; re-run sits 4–5 points above held-out, the part that comes from the selection tasks happening to suit these versions.
- g09_c1 was *under*-rated at acceptance (16%) relative to both its re-run (23%) and held-out (19%): the winner's curse is an average, not a rule for every acceptance.
