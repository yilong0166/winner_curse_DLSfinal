# CLAUDE.md

## Working rules

1. Answer only what is asked; do not add extra information.
2. When consulting papers, read the `papers/README.md` index first and open only the PDFs in the relevant topic.
3. Confirm before acting: whatever the instruction, if it involves implementing a feature or writing files, ask me first and act only after I agree. Do not implement directly on a vague instruction. When asking, state:
   - Where the files will go.
   - What the files will contain.
   - What the concrete goal is.

## Task tracking

- Task list: `tracking/TASKS.md`
- Dev log: `tracking/DEVLOG.md` (append-only, never modify past entries)
- HTML rendering: `python3 tracking/render_logs.py` generates `tracking/TASKS.html` and `tracking/DEVLOG.html` (never edit by hand)
- Format and rules: `.claude/skills/task-tracking/SKILL.md`

Workflow:
1. **At the start:** read TASKS.md and the last entry of DEVLOG.md, and briefly tell me what was done last time and what is still open.
2. **A new task comes up:** first check the list for something similar, then ask me: add it, merge it into an existing task, or skip it. Edit only after I agree.
3. **A task looks finished:** ask me whether it counts as done; once confirmed, move it to "Done" and add the completion date.
4. **Before push:** update TASKS.md → append / update today's entry in DEVLOG.md → run render_logs.py to generate the HTML → show me all changes; commit and push only after I agree.

## Evolution journal

For every evolution loop, keep a journal at `docs/journal/<loop_id>.md` (e.g. `docs/journal/loop_s1.md`), one entry per generation, with four parts:

1. **Prediction**: written *before* the proposer's output is seen (i.e. right after the experience step, before or while the proposer runs): expected direction of the proposals and expected selection scores, with the reason (the incumbent's failure modes). If a prediction was not written in advance, say so explicitly; never back-fill a prediction after seeing results.
2. **Incumbent on feedback tasks**: score on the 16 feedback tasks and the main failure modes (from `logs/<loop_id>.jsonl` and trajectories).
3. **What the proposer proposed**: a table of candidates (change summary, files touched, static check / smoke result, selection score), from `runs/<loop_id>/versions/*.proposal.json` and `runs/<loop_id>/history.jsonl`.
4. **Result and observations**: which candidate was accepted (or none) and the score comparison; whether the prediction held, what was surprising; the key code changes of the accepted version.

Scores in the loop are selection-set scores (G_self), not true accuracy; label them as such. Held-out results are added after the loop. The journal feeds T8 (what capabilities the agent evolved) and the poster.

## Project background

### Big picture: AI recursive self-improvement (RSI)

Frontier model development is paying close attention to AI recursive self-improvement (RSI). Frontier models can already write code, run experiments, interpret results, and iterate end to end — "AI doing AI research." This shifts the bottleneck of AI progress from **training** to **evaluation**: once an AI has improved itself, how do we tell whether it has really gotten better?

This project approaches RSI from that angle and studies the evaluation bottleneck in self-improvement: first measure how severe it is, then propose ways to mitigate it.

### The concrete question: how much of an AI's "progress" is luck?

A self-improving agent typically loops like this: modify itself (prompt or code), run the old and new versions on a dozen or so problems, keep the higher scorer, and repeat.

The problem is that with so few problems, the score contains a lot of luck:
- **Lucky problem draw**: the sample happens to contain problems the new version is good at.
- **Lucky run**: each agent run is stochastic; a problem solved this time may be failed next time.

As a result, the AI believes it has improved, but on a fresh set of problems it may not have improved at all — the "winner's curse."

### What this project does

1. **Measure**: how much the AI's self-perceived improvement overestimates its true improvement.
2. **Decompose**: how much of the overestimation comes from the "lucky problem draw" versus the "lucky run."
3. **Recommend**: with a limited evaluation budget, is it better to use more new problems or to repeat the same problems more times?
4. **Compare**: which is more prone to self-deception — the AI modifying its own code, or only modifying its prompt?

In one sentence: **give AI self-evolution a health check — find out how inflated its report card is, and how to squeeze out the inflation.**
