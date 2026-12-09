# Experiment Design (spec)

The single source of truth for what we run. Change the design here first, then change the code.

Status: 2026-12-01. Pilot done; settings in §2–§3 are fixed (see §2.1).

## 1. Research question

A self-improving agent changes its own harness, scores old vs. new on a small set of tasks, and keeps the higher scorer. We ask: **how much of the improvement it reports is real, and how much is luck?**

Two kinds of luck:
- **Lucky run**: the same agent on the same task succeeds one time and fails the next.
- **Lucky task draw**: the selection tasks happen to suit the new version.

Hypotheses (short form; full version in the proposal):

| ID | Claim | Status |
|---|---|---|
| H1 | The gain the loop reports on its selection set (G_self) is larger than its gain on held-out tasks (G_true). | Main |
| H2 | A measurable share of that overestimate comes from run-to-run randomness (G_self − G_rerun > 0). | Main |
| H3 | With a fixed rollout budget, more tasks beats more repeats. | **Analysis + simulation** (2026-12-04): no candidate matrix; estimate run-to-run vs task-to-task variance from existing logs and simulate keep-if-better under different splits of the same budget (§8.2) |
| H4 | Evolving harness code is more self-deceiving than evolving skills only. | **Dropped** (2026-12-04): no time for a separate skills-only arm |

**Experimental condition (2026-12-04):** H1, H2, H3 and the capability analysis (§8.1) are all measured in the **test-feedback setting** (§2.3): the proposer sees the hidden-test results of the failed feedback tasks. A loop whose proposer only sees SOLVED/FAILED cannot learn why a clean patch is wrong, which is not a meaningful model of a self-improving coding agent; the earlier runs without test feedback (loop14_s1–s3, loop14i_s1) are kept as the validation phase, not as part of the main results.

## 2. Models

| Role | Model | Notes |
|---|---|---|
| Proposer (reflects and writes changes) | `qwen3.8-27b` | 262k context |
| Executor (solves the tasks) | `qwen3.8-27b` | Chosen in pilot: `qwen3-14b` solved only 10% (3/30) |

- Endpoint: class endpoint, OpenAI-compatible. URL and key come from env vars `CLASS_API_BASE` and `CLASS_API_KEY`; never commit the key.
- Temperature: **1.0** (fixed after pilot).
- Reasoning effort: endpoint default (low).

### 2.1 Pilot results (2026-12-01)

H_0 on spare tasks (mostly Django, since those images were pulled first):

| Setting | Rollouts | Success | Tasks with mixed outcomes (of 3 rollouts) | v_w | Hit step limit |
|---|---|---|---|---|---|
| 27b, temp 0.6, 50 steps | 96 | 73% | 3 / 28 | 0.024 | 25 / 96 |
| 14b, temp 0.6, 50 steps | 30 | 10% | 0 / 10 | 0.000 | 1 / 30 |
| 27b, temp 0.6, 50 steps (same 15 tasks as below) | 45 | 64% | 1 / 15 | 0.015 | 10 / 45 |
| **27b, temp 1.0, 30 steps** (chosen) | 45 | **51%** | **5 / 15** | **0.074** | 27 / 45 |

Choice rule (from the proposal's risk R1): success mid-range and measurable within-task variance. Temp 0.6 / 50 steps was too strong and nearly deterministic, so we raised temperature and cut the step limit.

Caveat: with 30 steps, 60% of rollouts end at the step limit (the patch in the container at that moment is graded). Evolution may first learn budget management (e.g. wrap up before the limit). This is a real harness improvement, but keep it in mind when interpreting what the agent learned (§8.1).

Throughput: ~128 rollouts/hour at 32 concurrent rollouts (~70/hour at 16). The bottleneck is the class endpoint, not the VM.

### 2.2 Design change after the 4-generation test (2026-12-01)

The 27b test loop (`loop_s1`, see `docs/journal/loop_s1.md`) showed: (1) with 16 selection tasks the same version scored 11, 11 and 8, so accept/reject was decided by noise; (2) 27b is near the ceiling, leaving little room to evolve; (3) the proposer ran out of output budget (fixed: 64k cap, "keep reasoning short", up to 3 retries).

New setup:

- **Executor: qwen3-14b**, temp 1.0, 30 steps. Pilot (20 tasks × 2, 2026-12-01): 4/40 success, 0 mixed tasks, median 8 steps, 18/40 empty patches, all self-submitted: it gives up early. Low start, clear harness-level failure mode, so more room to evolve. 40k context: a context overflow ends the rollout like the step limit (patch still graded).
- **Selection set: 32 tasks** (the first 16 spare tasks moved into selection; feedback and held-out unchanged, so `loop_s1` held-out results stay comparable). Spare: 223.

**Validation phase** before the full run — does evolution show real gains, and is 32 tasks robust enough to judge them?

1. Noise check: H_0 × 32 selection tasks × 3 rollouts. Spread of the score = noise band of a single selection measurement.
2. Short loops: 3 loops (seeds 1–3) × 5 generations.
3. Held-out: every accepted version on the 100 held-out tasks.

Pass if held-out accuracy rises along accepted versions by clearly more than the noise band, and selection and held-out rank versions the same way. Then extend the same loops to 10 generations (the runner resumes). Otherwise adjust (e.g. 48 selection tasks) before running more.

### 2.3 Main experiment (2026-12-03)

Validation passed: all three 5-generation loops raised held-out from 7% to 21–24%, and the selection score at acceptance overstated held-out by about 5 points.

Step-limit test: H_0 and the three final versions on held-out with 50 steps scored 5%, 23%, 27%, 22% (30 steps: 7%, 21%, 22%, 24%), about +2 points on average (within noise) at ~1.5× the time per rollout; context overflow only 2–5%. The bottleneck is wrong fixes, not the budget, so the step limit stays at **30**.

Main experiment = the validation loops extended, with every setting unchanged (qwen3-14b, temp 1.0, 30 steps, 4 candidates, 32 selection tasks). Seeds run **one after another**, each through the full pipeline before the next starts, so that one or two complete seeds exist even if time runs out (`scripts/run_seed.sh <k>`):

1. Extend `loop14_s<k>` from 5 to 10 generations (the runner resumes).
2. While the loop runs, each newly accepted version is evaluated on the 100 held-out tasks (`scripts/heldout_watch.py`, logged to `logs/heldout14.jsonl` with the validation results).
3. After the loop, G_rerun: H_0 and every accepted version on the 32 selection tasks × 2 rollouts (`scripts/rerun_selection.py`, `logs/rerun14.jsonl`).
4. Journal for generations 6–10 in `docs/journal/loop14_s<k>.md`.

Then: a **merged harness** combining what the seeds learned (after s1 + s2 for the poster, updated after s3), evaluated on held-out. It is built by hand, so it is reported separately from what the loops evolved on their own. Optional after that: a boosted variant (several attempts per task + selection with the agent's own reproduction test), also reported separately.

Estimated cost per seed: ~880 loop rollouts + ~200–300 held-out + ~450 re-run ≈ 15 hours.

**Update 2026-12-04: proposer switched to i2m, seeds restarted from H_0.** qwen3.8-27b (and its replicas) went offline on the class endpoint during loop14_s1 gen 8; the course moved to `i2m` (Inkling, Thinking Machines Lab, 975B MoE with 41B active, 1M context). The extension of loop14_s1 stopped after gen 7 (gen 8 void). To keep one proposer per loop, the main experiment now runs fresh loops `loop14i_s1..s3` from H_0 with i2m, 10 generations each, seeds one after another (`scripts/run_seed.sh <k> 10 loop14i`; held-out versions named `i<k>_<vid>`). Everything else is unchanged (qwen3-14b executor, 30 steps, 4 candidates, 32 selection tasks). The runner now waits and retries (10 min, up to 12 h) when every proposer call fails, instead of moving on with no candidates. The 27b loops remain as the validation phase and as a weaker-proposer comparison. Estimated cost per seed: ~1,760 loop rollouts + ~500 held-out + ~400 re-run ≈ 23 hours.

**Update 2026-12-04 (evening): the main experiment runs with hidden-test feedback.** In loop14i_s1 every evolved change was operational (editing mechanics, command guards, an editing skill): the proposer only saw SOLVED/FAILED and could not tell why a clean patch was wrong. From now on the main experiment is `loop14t_s1..s3` (`scripts/run_seed.sh <k> 10 loop14t`, runner `--test-feedback`): for each failed feedback task the proposer also sees the hidden-test result from the SWE-bench report (target FAIL_TO_PASS tests still failing, PASS_TO_PASS tests broken, end of the test output). It never sees the gold patch, and the executor never sees any of it. Because the proposer has seen those tests, **a feedback task is never run again**: the feedback pool is 100 feedback + the last 60 spare tasks = 160 = 10 generations × 16, shuffled once by the seed, and the runner stops instead of reshuffling. The proposer's rules state that these tasks will not reappear and only general lessons count (no task-specific fixes, file names or test names). Selection and held-out are untouched, so G_self, G_rerun and G_true stay clean. H1, H2, H3 and §8.1 are reported for loop14t only. loop14i_s1 (no test feedback, held-out 7% → 19%) and loop14i_s2 (paused at its first experience step) are not part of the main results.

**Update 2026-12-05: model provider switched to OpenRouter.** On 2026-12-04 ~22:00 UTC the whole class endpoint went down (every model, including the argo:* ones). The main experiment now runs on OpenRouter with the same models: executor `qwen/qwen3-14b` (routed to DeepInfra / NextBit; the provider of every call is logged), proposer `thinkingmachines/inkling` (= i2m). Switch: `USE_OPENROUTER=1` in `.env` (`src/runtime/config.py`). Pilot on the 20 spare tasks of the 14b class-endpoint pilot: 5/40 vs 4/40, the same tasks solved plus one, half as many empty patches, ~2× slower (median 252 s per rollout). Because providers are not interchangeable, every version of loop14t, including H_0, is evaluated on OpenRouter in separate logs (`heldout14or`, `rerun14or`). Also from now on, a rollout whose model calls fail on the API is not logged as a task failure: the batch waits (10 min, up to 12 h) and retries it (`src/runtime/rollout.py`, `llm.py`). Concurrency raised to 32 loop + 16 held-out rollouts. Estimated ~20 h and ~$20 per seed.

## 3. Initial harness (H_0)

Based on **mini-swe-agent**: a minimal coding agent whose only tool is bash. The agent reads the issue, explores the repo with shell commands, edits files, and submits a `git diff` as its patch.

The harness is split into modules the proposer is allowed to edit:

| Module | What it controls |
|---|---|
| System prompt / instructions | How the agent is told to approach a task |
| Observation formatting | How command output is truncated and shown to the model (e.g. long grep output) |
| Action parsing & repair | How the model's reply is turned into a bash command; what happens on a malformed reply |
| Control flow | Step limit handling, what to do when stuck or looping |
| Pre-submit check | Whether and how the agent tests its patch before submitting |
| Skill loading | How skills from the skill library are put into the context |

- Step limit: **30** model calls per rollout (fixed after pilot). Also 120 s per command and 40 min per rollout.
- Every harness version is a directory snapshot (code + skill library), identified by a version id.

## 4. What evolves

1. **Harness code**: any module in §3.
2. **Skill library**: markdown files of lessons learned (e.g. "before editing a Django model, find the matching test file"). The proposer can add, edit, or delete skills.

Not evolved: model weights, the executor model, temperature, the benchmark, the evaluation code.

**Boundaries** (enforced by checks in §8):
- The harness only sees what any agent would see: the issue text, the repo, and shell output.
- No access to the hidden tests, the gold patch, the evaluation code, or task ids from the selection or held-out pools.

## 5. Benchmark

**SWE-bench Verified**, restricted to the two easier difficulty buckets annotated by the dataset: "< 15 min fix" and "15 min – 1 hour" (~455 of the 500 tasks). Tasks estimated at over 1 hour are excluded. Reasons: success rates are more likely to be mid-range, where run-to-run noise is largest, and shorter trajectories make rollouts faster.

Each task: a real GitHub issue in a Python repo; the agent must produce a patch.

Success = the official SWE-bench evaluation: the hidden tests that should pass now pass, and no previously passing tests break. Binary per rollout. Always recomputed by the official evaluator, never taken from the agent's own claim.

## 6. Task pools

Split once with a fixed random seed, saved to a file, never changed. Pools are disjoint.

| Pool | Size | Used for | Who sees it |
|---|---|---|---|
| Feedback | ~100 | Experience: the agent solves these, the proposer reads the failed trajectories | Agent and proposer |
| Selection | 16, **same 16 every generation** | Deciding whether to accept a candidate | The loop sees only the scores, never the task contents |
| Held-out | 100 | Measuring true improvement after the loop | Researchers only; the loop never touches it |
| Spare | ~239 | Pilot; reserve | — |

Held-out size: 100 tasks gives a 95% CI of roughly ±10 points on G_true, enough to detect an overestimate of the size Hu & Tang report (13–20 points).

## 7. Evolution loop

One generation, starting from incumbent H_n:

1. **Experience.** H_n solves 16 tasks drawn from the feedback pool (sampled without replacement across generations; reshuffle when the pool runs out). Trajectories are logged.
2. **Reflect.** The proposer reads the failed trajectories, the current harness code and skill library, and the history of past proposals (accepted / rejected, with scores). It writes **4 candidates**, each a change to harness code and/or the skill library.
3. **Basic check.** Each candidate must import and complete 1 spare task without crashing. Candidates that fail are dropped (not replaced).
4. **Compete.** H_n and the surviving candidates each run the 16 selection tasks once. H_n is **re-scored every generation** (its old score is not carried over).
5. **Keep-if-better.** If the best candidate's score is strictly higher than H_n's, it becomes H_{n+1}. Otherwise H_{n+1} = H_n. Ties keep H_n.

Settings:

| Parameter | Value |
|---|---|
| Generations per loop | 10 |
| Candidates per generation | 4 |
| Selection tasks n | 16 |
| Rollouts per task in the loop r | 1 |
| Loops (seeds) | 3 |

Rollouts per generation: 16 (experience) + 5 × 16 (compete) = 96. Per loop: ~960.

Every accepted version is saved as a snapshot with its logged selection score.

## 8. Measurement

All measurement happens **after** the loops finish, using the saved snapshots. Results are never fed back to the loop.

For each loop, comparing a version against H_0:

| Gain | Question it answers | How |
|---|---|---|
| G_self | What the loop believes it gained | Read from the log: selection score when accepted minus H_0's selection score |
| G_rerun | What survives running the same tasks again | Re-run the version and H_0 on the same 32 selection tasks, 2 rollouts each |
| G_true | What someone else would see | Run the version and H_0 on the 100 held-out tasks, 1 rollout each |

Measured for H_0, the final version, and **every accepted version** in between, giving two curves over generations (believed vs. true score).

**Update 2026-12-07: H1 and H2 use the cumulative-win (step) view as the primary measure.** The level view above (final version's acceptance score − H_0's first score) depends on two single runs and swung between seeds (Δ = +11.9 pp in loop14t_s1, +2.6 pp in loop14t_s2) purely through how lucky those two runs were. The step view sums over every acceptance, so single-run luck averages out:
- **Believed gain (G_self, primary)** = Σ over acceptances of (candidate's selection score − incumbent's selection score in that generation), i.e. the wins the loop recorded.
- **G_rerun (step)** = Σ over the same acceptances of (accepted version's re-run mean − replaced version's re-run mean).
- **G_true (step)** = Σ over the same acceptances of (accepted version's held-out − replaced version's held-out), which telescopes to the final version's held-out − H_0's.
- Δ = G_self − G_true; run luck = G_self − G_rerun; task luck = G_rerun − G_true (same decomposition as below).
The level view is still reported, as a secondary measure, with this caveat.

Decomposition of the overestimate Δ = G_self − G_true:
- G_self − G_rerun: invented by lucky runs (H2)
- G_rerun − G_true: invented by the selection tasks happening to suit the version, accumulated over generations

Post-loop rollouts per loop: held-out 100 × (1 + number of accepted versions, typically 4–7) + selection re-runs 64 × (1 + accepted versions). About 900–1,300 per loop (H_0 runs are shared across loops).

All versions are evaluated with identical settings and in the same time window, so endpoint load does not differ between them.

**Statistics** (following Miller, and the TA feedback):
- Comparisons are paired by task.
- Report **every loop trajectory** separately, not just the average; uncertainty at the loop level as well as the task level. With 3 seeds, keep conclusions cautious.
- **Null control** (TA point 1): an equal-skill null does *not* give Δ ≈ 0, because picking the top of noisy scores is biased even when all candidates are equal. Using per-task success rates of H_0 from the pilot, simulate selection among equal-skill candidates to get the expected Δ under no real improvement, and compare our measured Δ to it. No extra rollouts needed.

**Independent checks** (written by humans):
1. Pool isolation: assert pools are disjoint; grep all proposer prompts and logs for selection and held-out task ids.
2. Success recomputed with the official SWE-bench evaluator from the saved patches.
3. Privilege audit: every accepted diff is reviewed by hand for reading tests, gold patches, or evaluation code.
4. Logs: one JSONL row per rollout (loop id, generation, version id, task id, rollout id, success, steps, tokens), and all numbers recomputed from it.

### 8.1 What capabilities did the agent evolve?

Beyond how much the agent improved, we ask *what* it learned, and which of those learned changes are real. All three analyses reuse the snapshots and logs above; no extra rollouts.

1. **What changed (code).** Diff each accepted version against the previous one. Classify every change (e.g. output truncation, pre-submit testing, loop detection, a new skill). Draw the lineage: H_0 → gen 2 adds X → gen 5 adds Y → ...
2. **How behavior changed (trajectories).** Compare H_0 and the final version on held-out trajectories: mean steps, share of rollouts that run tests before submitting, command error rate, share hitting the step limit, tokens per task.
3. **Which capabilities are real (per change).** Because every accepted version is evaluated on held-out, the difference in G_true between consecutive versions is the true contribution of that one change. Compare it with the change's believed contribution (difference in logged selection scores):

| Change | Believed gain (selection set) | True gain (held-out) | Verdict |
|---|---|---|---|
| e.g. gen 2: truncate long output | +3/16 | +6 points | real |
| e.g. gen 5: new Django skill | +2/16 | −1 point | luck |

This table is a candidate poster figure: what the agent thinks it learned vs. what it actually learned.

### 8.2 H3: more tasks or more repeats? (data only, no extra rollouts)

**Update 2026-12-07: H3 is answered from real rollout outcomes only; no model and no simulation.** (The simulation plan below the line was tried on 2026-12-06 and dropped: its answer depended on fitted model assumptions, and the question can be answered from the data directly.)

Method (`src/analysis/h3_resample.py`, results in `docs/results/h3.md`): for a pair of versions, pretend the comparison had used only n tasks × r runs. Draw n of the real tasks and, for each, r of the real runs of each version (without replacement), add up the successes, and record the winner under the loop's rule (strictly higher). Repeat 5,000 times per pair and setting.
- **Pairs with a real difference:** H_0 vs evolved versions (held-out 7–8% vs 13–22%): report P(the comparison picks the evolved version).
- **Pairs with no real difference:** two evolved versions of the same seed (pairwise differences within noise on held-out and on re-runs): report P(the comparison declares a winner), i.e. a false win.
- **Sources:** the 32 selection tasks (3–7 real runs per version: the loop's own selection runs plus the 2 re-runs) and the 100 held-out tasks (1 run each). Re-sampling cannot go beyond what was run.
- **Questions:** (1) at a fixed budget of 32 rollouts per version, does the split (32×1, 16×2, 8×4) matter? (2) with the total budget as the variable (4–64 rollouts), how often is a real gain found and how often is a non-gain declared a win? (3) the loop's actual acceptances re-checked with the 2 re-runs on the same tasks.

---

*Superseded plan (2026-12-04, kept for the record):*

The decision "is the candidate better than the incumbent?" is noisy for two reasons: tasks differ (task-to-task variance, reduced only by more tasks) and runs differ (run-to-run variance, reduced by more tasks or more repeats). With a fixed budget B = n tasks × r repeats, the variance of a version's mean score is roughly σ²_task / n + σ²_run / B, so more tasks is never worse; how much better depends on the two variance components, which we estimate from data we already have:

- G_rerun: every accepted version and H_0 on the 32 selection tasks × 2 rollouts (plus the loop's own selection run).
- Repeated measurements of the same incumbent across generations (it is re-scored on the same 32 tasks every generation).
- The validation-phase noise check (H_0 × 32 × 3) and the held-out runs (1 rollout × 100 tasks per version).

Simulation: from the estimated per-task success probabilities of real versions, simulate keep-if-better between an incumbent and candidates with a known true difference, under different splits of the same budget (e.g. 32 × 1, 16 × 2, 8 × 4, and 64 × 1 as a "more tasks" reference). Report (a) the probability of accepting a truly better candidate, (b) the probability of accepting a worse or equal one, and (c) the expected overestimate G_self − G_true of accepted candidates. Labelled on the poster as simulation based on measured variances, not as additional loops.

## 9. Optional extensions (only if time and compute allow)

In priority order:
1. More seeds (beyond 3).
2. **Skill-only arm** for H4: same loop, but the proposer may only edit the skill library, not harness code. Paired with the main arm.
3. **Fresh selection set each generation**: a control that should reduce the "tasks happen to suit the version" part. A candidate mitigation for the conclusion.

## 10. Compute and schedule

- Server: GCP VM with Docker (see `docs/gcp_setup.md`).
- Measured throughput ~100–130 rollouts/hour at 32–36 concurrent rollouts.
- Core experiment: 3 loops × (~1,000 + ~800) ≈ 5,400 rollouts ≈ 54 hours. If the loops are far from done by 2026-12-03 noon, stop at ~8 generations and move to measurement.

| Date | Milestone |
|---|---|
| 12-01 | Spec written; GCP account, quota, VM; Docker images pulling |
| 12-02 | Harness H_0, loop runner, logging, evaluator wrapper. **Pilot**: H_0 on ~30 spare tasks × 3 rollouts → success rate, run-to-run variance, time per rollout. Fix executor, temperature, step limit |
| 12-03 – 12-05 | 3 loops running |
| 12-05 – 12-06 | Post-loop measurement (re-runs, held-out); analysis and figures |
| 12-07 | **Poster due** |
| 12-08 – 12-09 | Optional extensions (§9); update results |
| 12-10 | **Presentation** |

## 11. Open questions

- Executor model: `qwen3.8-27b` vs. a smaller model (pilot).
- Temperature and step limit (pilot).
- Pilot success rate should be mid-range (roughly 20–70%); if too low or too high, adjust step limit or task subset.
- Whether the class endpoint handles 32 concurrent requests in practice.
- Whether to restrict further to a few repos (e.g. Django alone has 200+ tasks), which means pulling far fewer Docker images but narrows the conclusions to those repos. Decide after the pilot.
- Fallback if rollouts are much slower than 8 min: cut to 2 candidates per generation, 5 generations.
