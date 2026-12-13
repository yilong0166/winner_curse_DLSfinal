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

## 2026-12-07 · Finished both main-experiment seeds, measured the winner's curse, answered H3 from data, and built the poster

**What was done**
- Ran the main experiment loop14t (14b executor, Inkling proposer, test feedback, DGM-style diagnosis) for two seeds of 10 generations: seed 1 on OpenRouter while the class endpoint was down, seed 2 on the class endpoint once 14b came back (proposer moved to OpenRouter from gen 3 because the class i2m was too slow). Held-out evaluation and re-runs for every accepted version; one journal per seed.
- Switched H1 / H2 to the cumulative-win view (sum of the wins the loop recorded vs the same steps on re-runs and on held-out), because the final-vs-H_0 view depends on two single runs.
- Rebuilt H3 from real outcomes only (re-sampling logged rollouts of both seeds); the earlier simulation was dropped.
- Analyzed what the agent evolved (T8) from the journals and held-out logs.
- Built the poster draft from the class template (3-column layout modelled on a reference poster from the course): workflow and measures diagrams plus the result figures.
- Added T11 for the final paper (ACM format, 5–8 pages, due 2026-12-12).

**Purpose**

Turn the finished runs into the three answers the project promised (how inflated, why, and what to do about it) in a form that can be presented on 2026-12-10.

**What it enables**
- H1: both loops improved for real (held-out 8% → 18%, 7% → 20%), but believed they gained +50 / +47 points against a true +10 / +13.
- H2: about 90% of the overestimate is run luck; re-running the same tasks removes most of it.
- H3: at a fixed budget the split between tasks and repeats does not matter in our data; total budget decides whether real gains are found, and strict keep-if-better still crowns a winner among near-equal versions ~80% of the time. Re-running the winner before accepting it would have caught 7 of 13 acceptances.
- T8: the real gain came from reliable file editing, found first in both seeds; later accepted changes were mostly noise.
- Next: author names and acknowledgements on the poster; optionally the merged harness on held-out and the i2m-executor seed before 2026-12-10.

**Tasks:** Added T11; completed none.

## 2026-12-09 · Reframed the poster around Q1–Q3, redid Q3 from clean data, and added the code-level T8 analysis

**What was done**
- Replaced the hypotheses on the poster with three measurement questions (Q1 measure, Q2 decompose, Q3 recommend), each with its answer, because they are things we measure, not predictions.
- Made the main finding say which measure the headline uses: +50 / +47 is the sum of recorded wins (3.6–5× the true +10 / +13); final version vs. H_0 on the selection set is +21.9 / +15.6 (1.2–2.2×).
- Redid Q3 by re-sampling real outcomes with the loop's own acceptance runs removed, at budgets small enough not to saturate. The earlier "split does not matter" result was withdrawn.
- Compared the harness code of H_0 and the gen-10 versions of both seeds, and added a poster panel on what the agent evolved.
- Readability pass on the poster: a key-number row in the main finding, answers in bold, key numbers highlighted.

**Purpose**

Make the poster say exactly what was measured and fix a Q3 conclusion that came from a ceiling effect and biased runs, before the 2026-12-10 presentation.

**What it enables**
- Q3 now has a clear answer: at a fixed budget, more tasks beat repeats (up to ~8 points more often right at 10 rollouts, converging near 32), because half the tasks are never solved; 32 rollouts find a ~10-point gain 90–95% of the time, but a no-difference comparison still records a ~6-point win, the size of the loop's later wins.
- T8 can explain the behavior change from the code: the submission gate's empty-patch rejection is why the agent stopped giving up early.
- Next: present on 2026-12-10, then the paper (T11), with bootstrap intervals for the decomposition and the level view reported next to the step view.

**Tasks:** Added none; completed none.

## 2026-12-12 · Finished the paper and aligned it with the poster

**What was done**
- Reviewed the first paper draft, rebuilt it as a LaTeX source in the repo, and revised it: removed the withdrawn Q3 conclusion, and made the poster's measure (each accepted version vs. H_0) the only one in the text, tables and figures.
- The paper's figures are now exported from the poster's own plotting code, so the two always match.
- Added a paired comparison of the final versions with H_0 on held-out: +10 points (95% CI 1.9 to 18.1) and +13 points (5.3 to 20.7).
- Wrote the author contributions and the AI use statement.
- Prepared the repo for readers outside the team: main-experiment outcomes are now tracked in git, and the class endpoint address was removed from the current files (it remains in the git history).

**Purpose**

Submit a paper that says the same thing as the poster and that a reader can check from the repo.

**What it enables**
- The resampling and all paper figures can be reproduced from the repo without new model calls.
- The main result as now reported: both loops improved for real, all 13 accepted versions looked 1.1–2.7× better than they were, and both run luck and task luck contribute. This replaces the cumulative-win view (3.6–5×, about 90% run luck) of the 2026-12-07 entry.
- Next: make the code accessible to the course staff, fill in the link and commit in §9, and submit.

**Tasks:** Added none; completed none.
