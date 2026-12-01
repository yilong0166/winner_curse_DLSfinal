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
