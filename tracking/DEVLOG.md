# Dev Log

Append-only; do not modify past entries. Format: see `.claude/skills/task-tracking/SKILL.md`.

## 2026-11-21 · Set up task tracking and initial project tasks

**What was done**
- Set up a task tracking system: a task list, an append-only dev log, a script that renders both to HTML, and a skill describing the format and workflow.
- Added the first four tasks: base LLM and API, initial harness, what self-evolution modifies, and the benchmark.
- Translated all project docs (CLAUDE.md, papers index, task tracking files) to English.

**Purpose**

Keep a clear record of what is planned, what has been decided, and what was done each day, so every session can pick up where the last one left off.

**What it enables**
- Each session starts with a summary of last time's work and the open tasks.
- New and finished tasks go through an explicit confirm step before the list changes.
- TASKS.html and DEVLOG.html give a readable view of progress.

**Tasks:** Added T1, T2, T3, T4; completed none.

## 2026-12-01 · Settled the experiment design: harness evolution on SWE-bench Verified

**What was done**
- Tested the class LLM endpoint; it works and serves the Qwen3 models (0.6b–14b and qwen3.8-27b).
- Settled the experiment design and wrote it up as a spec: SWE-bench Verified (easier two difficulty buckets), a harness based on mini-swe-agent, evolving harness code + a skill library, a keep-if-better loop with 4 candidates × 10 generations × 3 seeds, and G_self / G_rerun / G_true measured after the loops on snapshots of every accepted version.
- Dropped the candidate matrix + offline replay from the proposal (and with it H3); the experiment is real loops only.
- Wrote a GCP setup guide for getting a Linux VM with Docker, with a cost estimate.
- Added the poster and presentation deadlines and the GCP setup as tasks; recorded the design decisions in T1–T4.

**Purpose**

With the poster due 2026-12-07, the design had to be fixed now so building and running can start. Moving from text tasks to SWE-bench and from prompt evolution to harness evolution makes the loop match how real self-improving coding agents work.

**What it enables**
- The team can build from one spec (`docs/experiment_design.md`) and set up the server from `docs/gcp_setup.md`.
- Next step: GCP server, initial harness, and the pilot on 2026-12-02; the core experiment (~5,300 rollouts, ~1 day of compute, ~$0 with GCP free credit) from 2026-12-03.

**Tasks:** Added T5, T6, T7; completed none.

## 2026-12-02 · Built the loop, ran the first evolution loops, and measured their true gains on held-out

**What was done**
- Set up the GCP VM with Docker and the SWE-bench images, and built the code: a mini-swe-agent-style harness (H_0), the rollout and evaluation runtime, the task pools, the proposer and the keep-if-better runner.
- Piloted with `qwen3.8-27b` as executor: one loop of 4 generations. On held-out, H_0 scored 61% and the best version 78%; the first accepted change was a real gain, a later +3 on the selection set was mostly luck.
- Because 27b starts too close to the ceiling, switched the executor to `qwen3-14b` and grew the selection set from 16 to 32 tasks (spec §2.2).
- Ran a validation phase with 14b: a noise check of H_0, then 3 loops × 5 generations, with an evolution journal for each loop.
- Evaluated H_0 and all 12 accepted versions on the 100 held-out tasks (1,300 rollouts).

**Purpose**

Check, before the full experiment, that (1) self-evolution produces real gains a held-out set can see and (2) the selection set is good enough to tell versions apart.

**What it enables**
- First answer to H1: all three loops improved held-out accuracy from 7% to 21–24% (+14 to +17 points, 95% CI clear of zero), and the three loops evolved the same capabilities on their own.
- The selection score at acceptance overstates held-out by about 5 points, while re-scoring the incumbent in the next generation matches held-out; later accepted "gains" (+1 or +2 on the selection set) were zero on held-out, and one was a regression. This is the winner's curse the project set out to measure.
- Next: a short test with more steps per rollout to find where 14b's ceiling is, then the full 10-generation loops.

**Tasks:** Added none; completed T2, T7.
