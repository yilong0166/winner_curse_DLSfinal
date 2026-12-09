# Evolution journal: loop14t_s2

Main experiment (T9), seed 2, test-feedback setting with DGM-style feedback (same proposer prompt as loop14t_s1 after its restart: agent reasoning, full patch, hidden test code, failing-test excerpts, diagnose first, tools allowed).

**Provider:** class endpoint (qwen3-14b executor, i2m proposer), started 2026-12-06 18:07 UTC after class qwen3-14b came back. loop14t_s1 ran the same models on OpenRouter, so held-out / G_rerun of this seed go to `heldout14` / `rerun14` (class provider), and H_0's class-endpoint held-out (7/100) and re-run are shared with the validation loops. Seed-to-seed comparisons mix providers; this is noted in the analysis.

Scores in the loop are selection-set scores (G_self), not true accuracy.

## Generation 1 (incumbent H_0)

### Prediction
Written 2026-12-06 18:10 UTC, while the experience step was running (no proposal exists yet).

- H_0 on feedback: ~0–1/16 solved, many early submissions with empty or broken patches (H_0's sed edits), as in loop14t_s1 gen 1.
- Expected proposals (same prompt that produced g01_c4 in s1): structured edit / view tools in action.py, an empty-patch or syntax guard in presubmit.py.
- G_self (32 × 1): incumbent ~1–3/32; best candidate ~5–9/32; acceptance very likely (~85%).

### Incumbent on feedback tasks
H_0: 0/16 solved; quick early submissions (3–5 steps) with empty or broken patches. Re-scored on selection: **3/32**.

### What the proposer proposed

| cand | change | files | valid / smoke | G_self (32 × 1) |
|---|---|---|---|---|
| **g01_c1** | structured tools (edit / view / grep) replacing bash-only editing; presubmit gate (empty patch, untracked files, test-file changes, syntax); scratch files to /tmp; low-budget warning | action.py, agent.py, presubmit.py, prompts.py, control.py | ok | **5** |
| g01_c2 | — | — | **lost: proposer call timed out (600 s)** | — |
| g01_c3 | structured edit / view actions in a new module | edittool.py (not allowed) | invalid (file whitelist) | — |
| g01_c4 | — | — | **lost: proposer call timed out (600 s)** | — |

### Result and observations
Accepted **g01_c1** (5/32 vs 3/32, G_self). Held-out running.

- Prediction held on direction: the same family of change as s1's g01_c4 (structured editing tools + presubmit gate). G_self lower than predicted (5 vs ~5–9).
- **Deviation from s1:** two of four candidates were lost because the class endpoint's i2m needs more than the client's 600 s timeout for a 15–20k-token reply (OpenRouter never hit it). Fix 2026-12-06 21:20 UTC: proposer calls use a 1800 s timeout (`src/loop/proposer.py`, `src/runtime/llm.py`); the loop was stopped during gen 2's experience step and resumed from state.json (finished rollouts kept, unfinished containers removed). Gen 1 is kept as it is: one valid candidate instead of four.

## Generation 2 (incumbent g01_c1)

### Prediction
Written 2026-12-06 21:23 UTC, during the experience step (no gen-2 proposal exists yet).

- Incumbent on feedback: ~1–4/16 solved; failures shift from broken edits to wrong location / step limit, as after s1's g01_c4.
- Expected proposals: refinements of the new edit tools (error messages, line numbers), verification gates, step-budget pacing.
- G_self (32 × 1): incumbent ~3–7/32; best candidate ~4–8/32; acceptance ~40%.

(Gen-1 acceptance follow-up.) **g01_c1 held-out: 12/100** (s1's first acceptance g01_c4: 17/100).

### Incumbent on feedback tasks
g01_c1: 4/16 solved, 4 empty, 5/16 at the step limit, 11 submitted. Re-scored on selection: **3/32** (5 at acceptance).

### What the proposer proposed
All four proposer calls returned within the new 1800 s timeout.

| cand | change | files | valid / smoke | G_self (32 × 1) |
|---|---|---|---|---|
| g02_c1 | harden structured actions (unwrap tags inside bash fences, lenient JSON), post-edit compile check + changed-region display, test verification before submit | — | **invalid** (`import ast` not allowed) | — |
| g02_c2 | self-healing edit tool (candidate lines + line numbers on a failed match), unwrap bash-wrapped tags, verify-before-submit and call-site rules, earlier budget warning | agent, action, prompts, control, presubmit, skills/workflow.md | ok | 7 |
| g02_c3 | better edit failure hints, syntax check, reject unknown edit keys, catch edits done in bash; adapt-and-verify skill | action, agent, prompts, skills/adapt_and_verify.md | ok | 5 |
| **g02_c4** | structured tools made self-checking: unwrap actions wrapped in bash fences, syntax check + short diff after every edit, **anti-repeat hint** when the model repeats an action | action, agent, prompts, skills/workflow.md | ok | **8** |

### Result and observations
Accepted **g02_c4** (8/32 vs 3/32, G_self). Held-out pending.

- Prediction held on direction (refinements of the new edit tools); all three valid candidates beat an incumbent that re-scored low (3 vs 5 at acceptance), the same pattern as s1's gens 5–8: the bar was set by a weak re-score.
- New relative to s1: a mechanism against action loops (anti-repeat hint), and a fix for a parsing failure specific to the new tools (structured actions wrapped in bash fences).

## Generation 3 (incumbent g02_c4)

### Prediction
Written 2026-12-06 22:53 UTC, at the start of the experience step (no gen-3 proposal exists yet; the incumbent's feedback results are not known yet).

- Expected proposals: verification / wrong-location handling and step budget now that editing is more reliable; possibly a search or test-finding tool.
- G_self (32 × 1): incumbent ~4–8/32; best candidate ~5–9/32; acceptance ~45%.

**Provider change for the proposer (2026-12-07 07:52 UTC).** The class i2m fell to ~7–8 tokens/s (measured 00:50 and 06:50 UTC), so a 15–20k-token proposal needed 35–45 min, over the 1800 s timeout; gen 3's four proposer calls timed out and retried for ~8 hours without a result. From gen 3 on, the proposer runs on OpenRouter (`thinkingmachines/inkling`, the same model and provider as loop14t_s1's proposer; switch `PROPOSER_VIA_OPENROUTER=1` in `src/runtime/config.py`); the executor stays on the class qwen3-14b. The loop was stopped and resumed from state.json at gen 3's propose step (no gen-3 proposal had been produced, so the prediction above still stands as written before any proposal).

(Gen-2 acceptance follow-up.) **g02_c4 held-out: 18/100** (g01_c1: 12/100).

### Incumbent on feedback tasks
g02_c4: 2/16 solved, 7 empty, 8/16 at the step limit. Re-scored on selection: **5/32** (8 at acceptance).

### What the proposer proposed
Proposer on OpenRouter from this generation (see the provider note above); all four calls returned.

| cand | change | files | valid / smoke | G_self (32 × 1) |
|---|---|---|---|---|
| **g03_c1** | after a failed edit, block further edits to that file until it is viewed; block exact repetition (2 repeats) | agent.py | ok | **8** |
| g03_c2 | automatic file view on an edit failure; recovery rules in the workflow skill | agent.py, skills/workflow.md | ok | 5 |
| g03_c3 | edit failures show the first 60 lines of the file; anti-repeat warning after one repetition | agent.py | ok | 5 |
| g03_c4 | block repeated actions after 2 repeats; recovery skill (read the file after edit failures, syntax check before submit) | agent.py, skills/workflow.md | ok | 7 |

### Result and observations
Accepted **g03_c1** (8/32 vs 5/32, G_self). Held-out pending.

- Prediction wrong on content: instead of verification / location, all four candidates target **recovery from failed edits and action loops**, the incumbent's dominant failure (7 empty patches, 8 step-limit runs on feedback). The anti-repeat idea from g02_c4 is turned from a hint into a hard block.
- Again the incumbent re-scored 3 below its acceptance score (8 → 5); the winning margin (+3) equals that drop.

## Generation 4 (incumbent g03_c1)

### Prediction
Written 2026-12-07 08:50 UTC, at the start of the experience step (no gen-4 proposal exists; the incumbent's feedback results are not known yet).

- Expected proposals: further edit-recovery / loop-blocking refinements, or a shift to verification and step budget if the blocks reduce empty patches.
- G_self (32 × 1): incumbent ~5–9/32; best candidate ~5–9/32; acceptance ~40%.

(Gen-3 acceptance follow-up.) **g03_c1 held-out: 14/100** (g02_c4: 18/100): the gen-3 acceptance (+3 on selection) did not hold on held-out.

### Incumbent on feedback tasks
g03_c1: 2/16 solved, 7 empty, 9/16 at the step limit. Re-scored on selection: **9/32** (8 at acceptance).

### What the proposer proposed

| cand | change | files | valid / smoke | G_self (32 × 1) |
|---|---|---|---|---|
| g04_c1 | block a second edit to the same file unless a view or a non-submit bash happened in between | agent.py, skills/workflow.md | ok | 7 |
| g04_c2 | after a failed edit, automatically view the file (first 60 lines) and mark it inspected | agent.py | ok | 6 |
| g04_c3 | block bash commands that write to repo source files; empty-diff check after every edit | agent.py | ok | 6 |
| g04_c4 | **`<revert>` tool** (git checkout of a file) with parser, handler, prompt docs and a recovery skill | action.py, agent.py, prompts.py, skills/revert.md | ok | 7 |

### Result and observations
**No candidate accepted** (best 7 vs 9). Incumbent stays g03_c1 (held-out 14%).

- Prediction held on content (edit-recovery / loop-blocking refinements) and on the score range; acceptance did not happen because the incumbent re-scored high this time (9, above its own acceptance score of 8): the mirror image of gens 2–3.
- New tool idea: an undo (`<revert>`) action.

## Generation 5 (incumbent g03_c1, unchanged)

### Prediction
Written 2026-12-07 09:59 UTC, after the experience step, while the proposer was running (no candidate opened).

- Incumbent on feedback: 0/16 solved, 7 empty, 9/16 at the step limit (median 30). Same failure picture as gens 3–4: edit loops ending in empty patches.
- Expected: more edit-recovery work (the revert tool may return), possibly step-budget pacing given 9 step-limit runs.
- G_self (32 × 1): incumbent ~6–9/32 (re-scores 8, 9); best candidate ~6–9/32; acceptance ~35%.

### Incumbent on feedback tasks
g03_c1: 0/16 solved, 7 empty, 9/16 at the step limit. Re-scored on selection: **7/32** (runs: 8 at acceptance, 9, 7).

### What the proposer proposed

| cand | change | files | valid / smoke | G_self (32 × 1) |
|---|---|---|---|---|
| g05_c1 | on an edit failure, show the first 60 lines of the file and reset the inspection flag | — | **invalid** (syntax error in agent.py) | — |
| g05_c2 | file-based repetition detection (any second edit to a file triggers the block); a verification bash step required before submit | agent.py, skills/workflow.md | ok | 5 |
| g05_c3 | presubmit gate: reject a submit whose last action was an edit with no view / bash after it | presubmit.py, skills/workflow.md | ok | 2 |
| g05_c4 | syntax-error lock: no other file may be edited until the broken file is fixed or reverted | — | **invalid** (syntax error in agent.py) | — |

### Result and observations
**No candidate accepted** (best 5 vs 7). Incumbent stays g03_c1 (held-out 14%).

- Prediction held on content (edit recovery, verification); no step-budget change. Two of four candidates did not compile: the agent.py the proposer edits has grown into a stack of edit locks and flags, and both broken candidates tried to add one more.
- g05_c3's presubmit gate scored 2/32: an extra rule that blocks submission costs this executor its few successes.

## Generation 6 (incumbent g03_c1, unchanged)

### Prediction
Written 2026-12-07 10:32 UTC, at the start of the experience step (no gen-6 proposal exists; the incumbent's feedback results are not known yet).

- Expected: the proposer keeps adding edit-recovery rules to agent.py; some chance of a simplification or of the revert tool returning. One or more candidates may again fail the static check.
- G_self (32 × 1): incumbent ~6–9/32; best candidate ~5–9/32; acceptance ~30%.

### Incumbent on feedback tasks
g03_c1: 2/16 solved, 9 empty, 9/16 at the step limit. Re-scored on selection: **5/32** (runs: 8, 9, 7, 5).

### What the proposer proposed

| cand | change | files | valid / smoke | G_self (32 × 1) |
|---|---|---|---|---|
| **g06_c1** | edit failure messages show the file's first 60 lines with line numbers and the match locations; presubmit rejects a submit when edits exist but no verification bash was run | agent.py, presubmit.py, skills/workflow.md | ok | **7** |
| g06_c2 | force a view after any second edit to the same file; file-specific inspection flag | agent.py, skills/workflow.md | ok | 4 |
| g06_c3 | `<revert>` action; at most 2 consecutive edits without inspection | — | **invalid** (syntax error in prompts.py) | — |
| g06_c4 | per-file edit cap (3), then edits blocked until a bash command runs | — | **invalid** (syntax error in agent.py) | — |

### Result and observations
Accepted **g06_c1** (7/32 vs 5/32, G_self). Held-out pending.

- Prediction held: more edit-recovery rules, the revert tool returned, and two candidates again failed the static check.
- The incumbent g03_c1's four selection runs were 8, 9, 7, 5: it was accepted at 8, blocked gens 4–5 at 9 and 7, and was replaced at its lowest run (5) by a candidate scoring 7, i.e. below the incumbent's own mean (7.25). Note that g05_c3's similar presubmit gate scored 2/32 one generation earlier.

## Generation 7 (incumbent g06_c1)

### Prediction
Written 2026-12-07 11:11 UTC, at the start of the experience step (no gen-7 proposal exists; the incumbent's feedback results are not known yet).

- Expected: continued edit-recovery and verification rules; one or two candidates failing the static check again (agent.py keeps growing).
- G_self (32 × 1): incumbent ~4–8/32; best candidate ~5–8/32; acceptance ~45% (the incumbent was accepted with a modest 7).

(Gen-6 acceptance follow-up.) **g06_c1 held-out: 13/100** (g03_c1: 14/100; after 53 tasks it stood at 5/53, then caught up).

### Incumbent on feedback tasks
g06_c1: 3/16 solved, 9 empty, 11/16 at the step limit. Re-scored on selection: **8/32** (7 at acceptance).

### What the proposer proposed

| cand | change | files | valid / smoke | G_self (32 × 1) |
|---|---|---|---|---|
| **g07_c1** | block edits to the same file unless verified / inspected; hard-block any repeated action | agent.py, skills/workflow.md | ok | **9** |
| g07_c2 | block any further edit until a non-submit verification bash has run since the last edit | agent.py, skills/workflow.md | ok | 5 |
| g07_c3 | **`<test>` tool** (pytest runner) with parser, handler, prompt docs and a skill | — | **invalid** (syntax error in agent.py) | — |
| g07_c4 | auto-view on blocked edits, reset repetition counters after inspection, track verification exit codes, reject submit after a failed verification | agent.py, presubmit.py | ok | 8 |

### Result and observations
Accepted **g07_c1** (9/32 vs 8/32, G_self; a one-task margin). Held-out pending.

- Prediction held (edit-recovery rules, one invalid candidate). The only new tool idea (a test runner) was lost to a syntax error in the ever-growing agent.py.
- A +1 acceptance: well inside the incumbent's run-to-run spread on these tasks.

## Generation 8 (incumbent g07_c1)

### Prediction
Written 2026-12-07 12:25 UTC, at the start of the experience step (no gen-8 proposal exists; the incumbent's feedback results are not known yet).

- Expected: more edit-blocking variants; the test-runner idea may return; at least one invalid candidate.
- G_self (32 × 1): incumbent ~5–9/32; best candidate ~5–9/32; acceptance ~40%.

### Incumbent on feedback tasks
g07_c1: 5/16 solved, 7 empty, 8/16 at the step limit. Re-scored on selection: **9/32** (9 at acceptance).

### What the proposer proposed

| cand | change | files | valid / smoke | G_self (32 × 1) |
|---|---|---|---|---|
| g08_c1 | edit-failure message shows partial-word matches and up to 300 lines of the file; skill: copy exact text after a failed edit | agent.py, skills/workflow.md | ok | 5 |
| g08_c2 | scratch-file guard, richer edit-failure hints, edit-recovery protocol | — | **invalid** (U+2014 em dash in agent.py code) | — |
| g08_c3 | (no summary) | — | **invalid** (U+2014 em dash in agent.py code) | — |
| g08_c4 | nearby matching lines with line numbers on an edit failure; skill: copy exact text, check all call sites | — | **invalid** (U+2014 em dash in agent.py code) | — |

### Result and observations
**No candidate accepted** (5 vs 9). Incumbent stays g07_c1.

- Prediction held on content (edit-failure hints). Three of four candidates failed the static check for the same reason: an em dash typed into Python code (outside a string or comment) in agent.py. Over gens 5–8, 8 of 16 candidates were invalid, all for syntax errors in agent.py / prompts.py, the files that have been growing every generation.
- With one valid candidate the generation was effectively a single comparison, which lost to an incumbent that re-scored at its acceptance level (9).

## Generation 9 (incumbent g07_c1, unchanged)

### Prediction
Written 2026-12-07 13:10 UTC, at the start of the experience step (no gen-9 proposal exists; the incumbent's feedback results are not known yet).

- Expected: more edit-failure hints and blocks; 1–2 candidates invalid again.
- G_self (32 × 1): incumbent ~6–9/32; best candidate ~5–9/32; acceptance ~30%.

(Gen-7 acceptance follow-up.) **g07_c1 held-out: 14/100** (g06_c1: 13/100).

### Incumbent on feedback tasks
g07_c1: 3/16 solved, 6 empty, 9/16 at the step limit. Re-scored on selection: **8/32** (runs: 9 at acceptance, 9, 8).

### What the proposer proposed

| cand | change | files | valid / smoke | G_self (32 × 1) |
|---|---|---|---|---|
| **g09_c1** | after every successful edit, syntax check; on an error, revert the file automatically (git checkout) and say so | agent.py, skills/workflow.md | ok | **9** |
| g09_c2 | atomic edits: revert if the replacement introduces a syntax error | — | **invalid** (U+2014 em dash in agent.py code) | — |
| g09_c3 | automatic revert on syntax errors; stronger block messages | — | **invalid** (U+2014 em dash in agent.py code) | — |
| g09_c4 | reset the viewed-after-edit flag after each edit (force a view / bash before the next edit) | agent.py | ok | 8 |

### Result and observations
Accepted **g09_c1** (9/32 vs 8/32, G_self; a one-task margin). Held-out pending.

- Prediction held (edit hints / blocks, two invalid candidates). Three of four candidates converged on the same idea: auto-revert a file that an edit leaves syntactically broken (the `<revert>` idea of gens 4 and 6, now automatic).
- A +1 acceptance against an incumbent whose three runs were 9, 9, 8.

## Generation 10 (incumbent g09_c1)

### Prediction
Written 2026-12-07 13:57 UTC, at the start of the experience step (no gen-10 proposal exists; the incumbent's feedback results are not known yet).

- Expected: more edit-recovery rules; one or two invalid candidates.
- G_self (32 × 1): incumbent ~6–9/32; best candidate ~5–9/32; acceptance ~35%.

(Gen-9 acceptance follow-up.) **g09_c1 held-out: 21/100** (g07_c1: 14/100), the best held-out of this seed.

### Incumbent on feedback tasks
g09_c1: 0/16 solved, 7 empty, 9/16 at the step limit. Re-scored on selection: **7/32** (9 at acceptance).

### What the proposer proposed

| cand | change | files | valid / smoke | G_self (32 × 1) |
|---|---|---|---|---|
| g10_c1 | track the exit code of the last verification bash after edits; reject submission if it is non-zero | agent.py, presubmit.py, skills/workflow.md | ok | 7 |
| g10_c2 | reset the viewed-after-edit flag after each edit | — | **invalid** (U+2014 em dash in agent.py code) | — |
| **g10_c3** | block an edit to any file the agent has not viewed / grepped first | agent.py, skills/workflow.md | ok | **8** |
| g10_c4 | reproduction skill: write /tmp/repro.py, run it before and after editing | skills/reproduce.md, skills/workflow.md | ok | 8 |

### Result and observations
Accepted **g10_c3** (8/32 vs 7/32, G_self; a one-task margin; tied with g10_c4, the runner kept the first). Held-out pending (runs after the loop, then G_rerun).

- Prediction held (edit rules, one invalid candidate). The only reproduction-first change (g10_c4, skills only) tied for best.
- Loop finished 2026-12-07 15:09 UTC. Seed totals: 10 generations, 40 candidates, **15 not compared** (2 lost to proposer timeouts in gen 1, 1 file-whitelist violation, 1 disallowed import, 11 syntax errors), **7 acceptances** (gens 1, 2, 3, 6, 7, 9, 10), 3 generations without acceptance (4, 5, 8).

(Gen-10 acceptance follow-up.) **g10_c3 held-out: 20/100** (g09_c1: 21/100).

## Post-loop results (2026-12-07)

Seed pipeline finished 2026-12-07 17:57 UTC. Executor on the class endpoint throughout; H_0's held-out (7/100) and re-run (3 and 1 of 32) are the class-endpoint runs shared with the validation loops.

Scores in % (selection: 32 tasks; G_self = the selection score when accepted, 1 run; G_rerun = mean of 2 new runs on the same 32 tasks; held-out = 100 tasks × 1). Gains are against H_0 (selection 3/32 in gen 1, re-run 2/32 on average, held-out 7/100).

| version | gen | selection at acceptance | re-run (2 runs) | held-out | G_self | G_rerun | G_true | Δ = G_self − G_true | run luck (G_self − G_rerun) | task luck (G_rerun − G_true) |
|---|---|---|---|---|---|---|---|---|---|---|
| H_0 | 0 | 9.4 | 6.3 (3, 1) | 7 | — | — | — | — | — | — |
| g01_c1 | 1 | 15.6 | 15.6 (5, 5) | 12 | +6.3 | +9.4 | +5 | +1.3 | −3.1 | +4.4 |
| g02_c4 | 2 | 25.0 | 26.6 (8, 9) | 18 | +15.6 | +20.3 | +11 | +4.6 | −4.7 | +9.3 |
| g03_c1 | 3 | 25.0 | 20.3 (8, 5) | 14 | +15.6 | +14.1 | +7 | +8.6 | +1.6 | +7.1 |
| g06_c1 | 6 | 21.9 | 18.8 (7, 5) | 13 | +12.5 | +12.5 | +6 | +6.5 | 0.0 | +6.5 |
| g07_c1 | 7 | 28.1 | 18.8 (7, 5) | 14 | +18.8 | +12.5 | +7 | +11.8 | +6.3 | +5.5 |
| g09_c1 | 9 | 28.1 | 20.3 (6, 7) | 21 | +18.8 | +14.1 | +14 | +4.8 | +4.7 | +0.1 |
| **g10_c3 (final)** | 10 | 25.0 | 21.9 (8, 6) | 20 | **+15.6** | **+15.6** | **+13** | **+2.6** | **0.0** | **+2.6** |

Step view (each acceptance against the incumbent it replaced): the loop recorded seven wins summing to +15/32 (+47 pp); on re-runs the same seven steps sum to +5/32 (+16 pp), on held-out to +13 pp. Gens 1 and 2 are real gains on both re-run and held-out (+3 / +3.5 tasks re-run; +5 / +6 pp held-out); gen 3 reversed on both (−2 tasks, −4 pp); gens 6, 7, 10 are within ±1 pp held-out; gen 9 is +0.5 task on re-run but +7 pp on held-out.

Observations:
- **Step view: inflation as large as seed 1** (+47 pp recorded vs +13 true; seed 1: +50 vs +10). Five of seven acceptances won by 1–3 tasks against an incumbent re-score below that incumbent's own mean.
- **Level view (G_self of §8): small overestimate for the final version** (+15.6 vs +13, Δ +2.6 pp; seed 1: +21.9 vs +10). Two reasons: H_0's first selection score was high for H_0 (3/32 vs its re-run mean 2/32), which lowers every G_self, and the final acceptance score (8) was close to the final version's re-run mean (7). The level view depends on two single runs (H_0's first score and the final acceptance score), so it varies a lot between seeds; the step view and the per-acceptance re-checks are the more stable measures.
- The most over-believed version is g07_c1 (Δ +11.8 pp): accepted at 9 and re-run at 7 and 5.
- Run luck vs task luck: for the final version all of the (small) overestimate is task-side; across the accepted versions, run luck ranges from −4.7 to +6.3 pp and task luck from 0 to +9.3 pp.
- Candidate validity degraded over the seed: 15 of 40 candidates were never compared (11 syntax errors in the growing agent.py / prompts.py, 2 proposer timeouts, 1 whitelist, 1 import).

## H1 / H2 in the cumulative-win view (primary measure from 2026-12-07; `docs/experiment_design.md` §8)

| seed | acceptances | believed (sum of recorded wins) | G_rerun (same steps, re-runs) | G_true (same steps, held-out) | Δ = believed − true | run luck (believed − rerun) | task luck (rerun − true) |
|---|---|---|---|---|---|---|---|
| loop14t_s1 | 6 | +50.0 pp (+16/32) | +14.1 pp | +10 pp | **+40.0 pp** | +35.9 pp (90%) | +4.1 pp (10%) |
| loop14t_s2 | 7 | +46.9 pp (+15/32) | +15.6 pp | +13 pp | **+33.9 pp** | +31.3 pp (92%) | +2.6 pp (8%) |

In both seeds the loop believed it gained 4–5× its true gain, and about 90% of the overestimate disappears when the same tasks are simply run again (run luck).
