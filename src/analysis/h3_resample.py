"""SUPERSEDED 2026-12-09 for the split question by src/analysis/q3_resample.py: at 32 rollouts the real-gain pairs
saturate (P(correct) ~1.0, so splits cannot differ), and the runs the loop used for its own acceptance decisions were
included. Kept for the record; its numbers are still in docs/results/h3.md §1-§4.

H3 from data only: re-sample real rollout outcomes of loop14t_s1 and loop14t_s2 (no model, no simulated rollouts).

For a pair of versions, pretend the comparison had used only n tasks x r runs: draw n of the real tasks and, for
each, r of the real runs of each version (without replacement), add up the successes, and record who "wins"
(as keep-if-better would: strictly higher). Repeat many times.

Pairs, per seed:
- known-different: H_0 vs each evolved version (held-out 7-8% vs 13-22%, so the evolved version is truly better);
- no-real-difference: two evolved versions (all pairwise differences within noise on held-out and on re-runs),
  so any "winner" is a false win.
Seed 1 uses all 6 accepted versions (held-out 17-22%). Seed 2 uses the 6 versions from generation 2 on (held-out
13-21%, re-run means 6.8-7.6 of 32); its gen-1 version (12%) lies between H_0 and the others and is left out.
The JSON reports each seed and the average of the two ("pooled").

Sources: the 32 selection tasks (versions have 3-7 real runs each: loop selection runs + 2 re-runs) and the
100 held-out tasks (1 run each). Re-sampling cannot go beyond what was run: at most 32 tasks x the runs a version has
on the selection set, at most 100 tasks x 1 run on held-out.

Usage:  python3 -m src.analysis.h3_resample   -> docs/results/h3_resample.json
"""
import itertools
import json

import numpy as np

from src.analysis.h3_data import ROOT, history, outcomes

DRAWS = 5000


def compare(o, a, b, n, r, rng, draws=DRAWS):
    """P(a wins), P(tie), P(b wins) when each version gets n tasks x r runs drawn from its real outcomes."""
    tasks = sorted(set(o[a]) & set(o[b]))
    if n > len(tasks) or any(len(o[v][t]) < r for v in (a, b) for t in tasks):
        return None
    A = [np.array(o[a][t]) for t in tasks]
    B = [np.array(o[b][t]) for t in tasks]
    wa = tie = 0
    for _ in range(draws):
        idx = rng.choice(len(tasks), n, replace=False)
        sa = sum(rng.choice(A[i], r, replace=False).sum() for i in idx)
        sb = sum(rng.choice(B[i], r, replace=False).sum() for i in idx)
        wa += sa > sb; tie += sa == sb
    return wa / draws, tie / draws, 1 - (wa + tie) / draws


def summarize(o, pairs, n, r, rng, known):
    """Average over pairs. known=True: first version of each pair is truly worse (H_0) -> report P(correct)."""
    rows = [compare(o, a, b, n, r, rng) for a, b in pairs]
    rows = [x for x in rows if x is not None]
    if not rows:
        return None
    m = np.mean(rows, axis=0)
    if known:  # pair = (H_0, evolved): correct = evolved strictly higher
        return {"correct": float(m[2]), "tie": float(m[1]), "wrong": float(m[0]), "pairs": len(rows)}
    return {"false_win": float(m[0] + m[2]), "tie": float(m[1]), "pairs": len(rows)}


SEEDS = {  # loop, version tag, result tag, first accepted version counted as "evolved"
    "seed1": ("loop14t_s1", "t1", "14or", 0),
    "seed2": ("loop14t_s2", "t2", "14", 1),
}


def run_seed(loop, tag, result_tag, skip, rng):
    acc = [h["candidate"] for h in history(loop) if h["accepted"]]
    evolved = acc[skip:]
    sel = outcomes(loop, tag, result_tag)
    ho = outcomes(loop, tag, result_tag, heldout=True)
    known = [("v000", v) for v in evolved]
    equal = list(itertools.combinations(evolved, 2))
    runs = {v: min(len(x) for x in sel[v].values()) for v in ["v000"] + acc}
    res = {"accepted": acc, "evolved_used": evolved, "runs_per_task_on_selection": runs,
           "fixed_budget_32": {}, "budget": {}}

    # 1. fixed budget of 32 rollouts per version, different splits (selection set)
    for n, r in [(32, 1), (16, 2), (8, 4), (4, 8)]:
        res["fixed_budget_32"][f"{n}x{r}"] = {
            "known": summarize(sel, known, n, r, rng, True),
            "equal": summarize(sel, equal, n, r, rng, False)}

    # 2. total budget as the variable
    for src, o, plans in [
        ("heldout (new tasks, 1 run each)", ho, [(4, 1), (8, 1), (16, 1), (32, 1), (64, 1)]),
        ("selection (32 tasks, more runs)", sel, [(8, 1), (16, 1), (32, 1), (32, 2), (32, 3)]),
    ]:
        res["budget"][src] = {}
        for n, r in plans:
            res["budget"][src][f"{n}x{r}"] = {
                "budget": n * r,
                "known": summarize(o, known, n, r, rng, True),
                "equal": summarize(o, equal, n, r, rng, False)}

    # 3. the real loop's acceptances, re-checked with the two re-runs on the same 32 tasks
    rr = {v: sum(sum(x[-2:]) for x in sel[v].values()) / 2 for v in ["v000"] + acc}  # last two runs = re-runs
    steps, prev = [], "v000"
    for h in history(loop):
        if h["accepted"]:
            steps.append({"generation": h["generation"], "version": h["candidate"], "replaced": prev,
                          "recorded_win": h["score"] - h["incumbent_score"],
                          "rerun_difference": rr[h["candidate"]] - rr[prev]})
            prev = h["candidate"]
    res["recheck_with_reruns"] = steps
    return res


def _pool(a, b):
    """Average two nested result dicts leaf by leaf (None if either side is None)."""
    if a is None or b is None:
        return None
    if isinstance(a, dict):
        return {k: _pool(a[k], b[k]) for k in a if k in b}
    if isinstance(a, (int, float)) and not isinstance(a, bool):
        return (a + b) / 2
    return a


def run(seed=0):
    rng = np.random.default_rng(seed)
    res = {k: run_seed(*v, rng) for k, v in SEEDS.items()}
    res["pooled"] = {k: _pool(res["seed1"][k], res["seed2"][k]) for k in ("fixed_budget_32", "budget")}
    out = ROOT / "docs" / "results" / "h3_resample.json"
    out.write_text(json.dumps(res, indent=1))
    return res


if __name__ == "__main__":
    r = run()
    for k in ("seed1", "seed2", "pooled"):
        print(k)
        for name, d in [("fixed 32", r[k]["fixed_budget_32"])] + list(r[k]["budget"].items()):
            print("  ", name)
            for plan, x in d.items():
                kn, eq = x.get("known"), x.get("equal")
                print("     ", plan, "P(correct)", kn and round(kn["correct"], 2), "P(false win)", eq and round(eq["false_win"], 2))
