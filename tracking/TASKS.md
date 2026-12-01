# Tasks

Rules: see `.claude/skills/task-tracking/SKILL.md`. Task IDs only increase and are never reused.

## To Do

- [ ] T1 Set up the API and decide which LLM to use as the base model. This is the top priority (added 2026-11-20) (2026-12-01 update: class endpoint tested and working. Proposer is `qwen3.8-27b`; executor leaning toward `qwen3.8-27b` too, since `qwen3-8b`/`qwen3-14b` have only ~40k context, likely too short for SWE-bench trajectories; confirm in the pilot)
- [ ] T2 Build the initial harness, planning to use the open-source framework pi (added 2026-11-20) (2026-12-01 update: switched from pi to a harness based on mini-swe-agent, a minimal bash-only coding agent that is easy to modify and log)
- [ ] T3 Decide what self-evolution modifies. Not model weights (no compute); leaning toward the harness framework + skills (added 2026-11-20) (2026-12-01 update: evolve harness code + a skill library; the prompt is not the main arm)
- [ ] T4 Choose a benchmark to evaluate the agent. While solving tasks or interacting with the environment, the agent improves itself by summarizing experience or changing its own architecture (added 2026-11-20) (2026-12-01 update: SWE-bench Verified. Pools: feedback ~100, fixed selection set of 16, held-out ~200. Each generation samples 16 feedback tasks for experience, the proposer makes 4 candidates, keep-if-better on the selection set. Every accepted version is snapshotted and evaluated on held-out after the loop finishes) (2026-12-01 update: held-out reduced to 100 tasks; use only the "< 15 min" and "15 min – 1 hour" difficulty buckets of Verified, ~455 tasks; full design in `docs/experiment_design.md`)
- [ ] T5 Finish and submit the poster, due 2026-12-07 (added 2026-11-30)
- [ ] T6 Give the presentation on 2026-12-10; all experiments must be finished before then (added 2026-11-30)
- [ ] T7 Set up the GCP server: Docker, pull SWE-bench images, verify the class endpoint is reachable; steps in `docs/gcp_setup.md` (added 2026-12-01)

## Done
