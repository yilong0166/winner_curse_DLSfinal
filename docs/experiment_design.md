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
| H3 | With a fixed rollout budget, more tasks beats more repeats. | **Dropped**: needs the candidate matrix + replay, which we are not running |
| H4 | Evolving harness code is more self-deceiving than evolving skills only. | Optional, if compute allows (§9) |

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
| G_rerun | What survives running the same tasks again | Re-run the version and H_0 on the same 16 selection tasks, 2 rollouts each |
| G_true | What someone else would see | Run the version and H_0 on the 100 held-out tasks, 1 rollout each |

Measured for H_0, the final version, and **every accepted version** in between, giving two curves over generations (believed vs. true score).

Decomposition of the overestimate Δ = G_self − G_true:
- G_self − G_rerun: invented by lucky runs (H2)
- G_rerun − G_true: invented by the selection tasks happening to suit the version, accumulated over generations

Post-loop rollouts per loop: held-out 100 × (1 + number of accepted versions, typically 4–6) + selection re-runs 32 × (1 + accepted versions). About 650–950 per loop.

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
