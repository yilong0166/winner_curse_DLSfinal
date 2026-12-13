"""Q3 from data only (2026-12-09; supersedes the split analysis in h3_resample.py).

Re-sample real rollout outcomes of loop14t_s1 and loop14t_s2; no model, no simulated rollouts.

Clean runs: for every acceptance in generation g, the loop's g<NN>sel runs of the accepted candidate (selected for
winning) and of the replaced incumbent (selected for losing) are dropped. What is left on the 32 selection tasks is
the incumbent re-scores of other generations plus the two re-runs; H_0 keeps 2 runs per task, so splits are
compared at 1 vs 2 runs per task only.

Q3a (fixed budget, how to split): H_0 vs each evolved version on the selection set, n tasks x 1 run vs n/2 tasks x
2 runs, budgets 10, 12, ..., 32 (2026-12-09 update: was 6, 8, 12, 16; at 6-8 one split gets only 3-4 tasks and
ties dominate). Near 32, n x 1 uses almost the whole 32-task pool, so task luck shrinks there (finite pool). Reported: P(evolved strictly higher) = correct,
P(tie), P(H_0 strictly higher) = wrong. Null: one version's runs split into two disjoint groups (the version with
the most clean runs per seed): P(winner declared) and the mean size of that false win.

Q3b (how much budget): real gain = H_0 vs evolved on held-out (new tasks, 1 run each), budgets 4-64; null = every
accepted version with >= 2 clean runs split into two groups on the selection set, n tasks x 1 run, budgets 4-32:
mean size of a false win in points.

Usage:  python3 -m src.analysis.q3_resample   -> docs/results/q3_resample.json  (~10 min)
"""
import json
from collections import defaultdict

import numpy as np

from src.analysis.h3_data import ROOT, _rows

SEEDS = {  # loop, version tag, result-log tag, accepted versions skipped as "not yet evolved"
    "seed1": ("loop14t_s1", "t1", "14or", 0),
    "seed2": ("loop14t_s2", "t2", "14", 1),
}
DRAWS = 5000
SPLITS = {b: [(b, 1), (b // 2, 2)] for b in range(10, 33, 2)}
HELDOUT_N = [4, 8, 16, 32, 64]
NULL_N = [4, 8, 16, 32]


def load(loop, tag, rt):
    """Accepted versions, clean selection outcomes and held-out outcomes: {version: {task: [0/1, ...]}}."""
    hist = _rows(ROOT / "runs" / loop / "history.jsonl")
    drop, prev = set(), "v000"
    for h in hist:
        if h["accepted"]:
            g = f"g{h['generation']:02d}sel"
            drop |= {(h["candidate"], g), (prev, g)}
            prev = h["candidate"]
    acc = [h["candidate"] for h in hist if h["accepted"]]
    strip = lambda v: v[len(tag) + 1:] if v.startswith(tag + "_") else v
    mine = lambda v: v == "v000" or v.startswith(tag + "_")
    sel, ho = defaultdict(lambda: defaultdict(list)), defaultdict(lambda: defaultdict(list))
    for r in _rows(ROOT / "logs" / f"{loop}.jsonl"):
        if r["rollout_id"].endswith("sel") and (r["version"], r["rollout_id"]) not in drop:
            sel[r["version"]][r["instance_id"]].append(int(r["success"]))
    for r in _rows(ROOT / "logs" / f"rerun{rt}.jsonl"):
        if mine(r["version"]):
            sel[strip(r["version"])][r["instance_id"]].append(int(r["success"]))
    for r in _rows(ROOT / "logs" / f"heldout{rt}.jsonl"):
        if mine(r["version"]):
            ho[strip(r["version"])][r["instance_id"]].append(int(r["success"]))
    return acc, sel, ho


def runs(o, v):
    return min(len(x) for x in o[v].values())


def pair(o, a, b, n, r, rng):
    """a = H_0, b = evolved: (P(b strictly higher), P(tie), P(a strictly higher))."""
    T = sorted(set(o[a]) & set(o[b]))
    A = [np.array(o[a][t]) for t in T]
    B = [np.array(o[b][t]) for t in T]
    win = tie = 0
    for _ in range(DRAWS):
        idx = rng.choice(len(T), n, replace=False)
        sa = sum(rng.choice(A[i], r, replace=False).sum() for i in idx)
        sb = sum(rng.choice(B[i], r, replace=False).sum() for i in idx)
        win += sb > sa
        tie += sb == sa
    return win / DRAWS, tie / DRAWS, 1 - (win + tie) / DRAWS


def null(o, v, n, r, rng):
    """One version, runs split into two disjoint groups: (P(winner declared), mean false-win size in points)."""
    T = sorted(o[v])
    X = [np.array(o[v][t]) for t in T]
    sizes = []
    for _ in range(DRAWS):
        idx = rng.choice(len(T), n, replace=False)
        d = sum(int(np.subtract(*rng.choice(X[i], 2 * r, replace=False).reshape(2, r).sum(1))) for i in idx)
        if d:
            sizes.append(100 * abs(d) / (n * r))
    return len(sizes) / DRAWS, float(np.mean(sizes)) if sizes else 0.0


def mean(rows):
    return [float(x) for x in np.mean(rows, axis=0)]


def run_seed(loop, tag, rt, skip, rng):
    acc, sel, ho = load(loop, tag, rt)
    evolved = acc[skip:]
    nr = {v: runs(sel, v) for v in ["v000"] + acc}
    nv = max(acc, key=lambda v: nr[v])
    res = {"accepted": acc, "evolved_used": evolved, "clean_runs_per_task": nr, "q3a_null_version": nv,
           "q3a": {}, "q3b_real_heldout": {}, "q3b_null": {}}
    for B, splits in SPLITS.items():
        res["q3a"][B] = {}
        for n, r in splits:
            res["q3a"][B][f"{n}x{r}"] = {
                "real": dict(zip(("correct", "tie", "wrong"), mean([pair(sel, "v000", v, n, r, rng) for v in evolved]))),
                "null": dict(zip(("declared", "size"), null(sel, nv, n, r, rng)))}
    for n in HELDOUT_N:
        res["q3b_real_heldout"][n] = dict(zip(("correct", "tie", "wrong"),
                                              mean([pair(ho, "v000", v, n, 1, rng) for v in evolved])))
    nulls = [v for v in acc if nr[v] >= 2]
    res["q3b_null_versions"] = nulls
    for n in NULL_N:
        res["q3b_null"][n] = dict(zip(("declared", "size"), mean([null(sel, v, n, 1, rng) for v in nulls])))
    # counts behind the explanation: tasks no version ever solved
    allv = ["v000"] + acc
    res["never_solved"] = {"selection": sum(all(sum(sel[v][t]) == 0 for v in allv) for t in sel["v000"]),
                           "selection_total": len(sel["v000"]),
                           "heldout": sum(all(sum(ho[v][t]) == 0 for v in allv) for t in ho["v000"]),
                           "heldout_total": len(ho["v000"])}
    return res


def run(seed=0):
    rng = np.random.default_rng(seed)
    res = {s: run_seed(*v, rng) for s, v in SEEDS.items()}
    out = ROOT / "docs" / "results" / "q3_resample.json"
    out.write_text(json.dumps(res, indent=1))
    return res


if __name__ == "__main__":
    r = run()
    for s in SEEDS:
        print(s, "never solved", r[s]["never_solved"])
        for B, d in r[s]["q3a"].items():
            print(" ", B, {k: (round(v["real"]["correct"], 2), round(v["real"]["wrong"], 2),
                              round(v["null"]["size"], 1)) for k, v in d.items()})
        print("  heldout", {n: round(v["correct"], 2) for n, v in r[s]["q3b_real_heldout"].items()})
        print("  null size", {n: round(v["size"], 1) for n, v in r[s]["q3b_null"].items()})
