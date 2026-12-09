# Evolution journal: loop14i_s2

Setup: main experiment (T9, `docs/experiment_design.md` §2.3), identical to loop14i_s1 except the seed (feedback order). Executor qwen3-14b (temp 1.0, 30 steps), proposer i2m, 32 selection tasks, 16 feedback tasks per generation, 4 candidates, 10 generations from H_0. Scores are selection-set scores (G_self), not true accuracy.

Started 2026-12-04 21:18 UTC, right after loop14i_s1 finished (its final version g09_c1 reached 19% on held-out; the gain came from a safe-editing skill file in gens 8–9).

Noise reference (H_0 × 32 selection × 3, from the validation phase): 0, 3, 0 / 32; H_0 re-run in loop14i_s1's G_rerun: 3, 1. H_0 on held-out: 7%.
