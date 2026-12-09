"""DEPRECATED 2026-12-07: simulation-based H3, superseded by the data-only re-sampling in src/analysis/h3_resample.py
(decision: H3 must be answered from real outcomes only). Kept for the record; not used in any reported result.

H3: under a fixed rollout budget, more tasks or more repeats? (T10; method in docs/experiment_design.md §8.2)

Analysis + simulation only, no new rollouts.

1. Fit a logit-normal model to loop14t_s1's rollouts:
       success ~ Bernoulli(sigmoid(b_v + a_t + e_vt)),  a_t ~ N(0, s_task^2),  e_vt ~ N(0, s_int^2)
   b_v = version skill, a_t = task difficulty, e_vt = version x task interaction (what makes a task draw
   "suit" one version more than another). Run-to-run noise is the Bernoulli draw itself. Fitted by maximum
   likelihood (Gauss-Hermite quadrature over a_t and e_vt) on the selection set, where versions have repeats.
   s_task of the task population is also fitted on held-out (single runs, s_int fixed at 0).
2. Simulate keep-if-better with these parameters:
   A. one candidate vs the incumbent with a known true gain, under different splits of the same budget
      (n tasks x r repeats per version): P(accept).
   B. a loop like ours (10 generations, 4 candidates, a fixed selection subset, incumbent re-scored every
      generation, accept the best candidate if strictly above the incumbent's score), with candidate true
      gains drawn from a stated prior: believed vs true gain, acceptances, overestimate. The prior with every
      candidate equal to the incumbent is the null control (TA point 1).

Usage:  python3 -m src.analysis.h3_sim            (writes docs/results/h3_numbers.json and figures)
"""
import json
from pathlib import Path

import numpy as np
from scipy.optimize import minimize
from scipy.special import expit

from src.analysis.h3_data import ROOT, history, outcomes

OUT = ROOT / "docs" / "results"
GH_A = np.polynomial.hermite_e.hermegauss(40)
GH_E = np.polynomial.hermite_e.hermegauss(20)


# ---------------------------------------------------------------- 1. fit

def fit_glmm(o, versions, tasks, fix_int=None):
    """ML fit of b_v, s_task, s_int. Returns dict. fix_int: fix s_int (needed when cells have a single run)."""
    S = np.array([[sum(o[v][t]) for t in tasks] for v in versions], float)
    K = np.array([[len(o[v][t]) for t in tasks] for v in versions], float)
    xa, wa = GH_A[0], GH_A[1] / GH_A[1].sum()
    xe, we = GH_E[0], GH_E[1] / GH_E[1].sum()
    V = len(versions)

    def nll(th):
        b, st = th[:V], np.exp(th[V])
        si = fix_int if fix_int is not None else np.exp(th[V + 1])
        eta = b[:, None, None, None] + st * xa[None, None, :, None] + si * xe[None, None, None, :]
        p = np.clip(expit(eta), 1e-12, 1 - 1e-12)
        ll = S[:, :, None, None] * np.log(p) + (K - S)[:, :, None, None] * np.log(1 - p)
        inner = np.log(np.einsum("vtae,e->vta", np.exp(ll), we) + 1e-300)
        return -np.log(np.exp(inner.sum(0)) @ wa + 1e-300).sum()

    th0 = np.r_[np.full(V, -2.0), 0.5] if fix_int is not None else np.r_[np.full(V, -2.0), 0.5, -1.0]
    r = minimize(nll, th0, method="L-BFGS-B")
    return {"b": dict(zip(versions, np.round(r.x[:V], 3).tolist())), "s_task": float(np.exp(r.x[V])),
            "s_int": float(fix_int if fix_int is not None else np.exp(r.x[V + 1])), "nll": float(r.fun),
            "converged": bool(r.success)}


def agreement(o, versions, tasks):
    """P(two runs agree on a task): same version vs two different versions."""
    same = tot = 0
    for v in versions:
        for t in tasks:
            ys = o[v][t]; k, s = len(ys), sum(ys)
            same += s * (s - 1) + (k - s) * (k - s - 1); tot += k * (k - 1)
    diff = n = 0
    for i, a in enumerate(versions):
        for b in versions[i + 1:]:
            for t in tasks:
                for x in o[a][t]:
                    for y in o[b][t]:
                        diff += x == y; n += 1
    return same / tot, diff / n


def fit_all():
    hist = history()
    accepted = [h["candidate"] for h in hist if h["accepted"]]
    sel = outcomes()
    tasks = sorted(sel["v000"])
    ho = outcomes(heldout=True)
    ho_tasks = sorted(ho["v000"])
    a_same, a_diff = agreement(sel, accepted, tasks)
    res = {
        "accepted": accepted,
        "agreement_same_version": a_same, "agreement_different_versions": a_diff,
        "sel_accepted": fit_glmm(sel, accepted, tasks),
        "sel_all_versions": fit_glmm(sel, sorted(sel), tasks),
        "heldout_accepted": fit_glmm(ho, accepted, ho_tasks, fix_int=0.0),
    }
    # observed repeat scores of the longest-serving incumbent (same version, same 32 tasks)
    inc = max(accepted, key=lambda v: max(len(x) for x in sel[v].values()))
    res["repeat_scores"] = {"version": inc, "per_run_totals": _run_totals(inc)}
    return res


def _run_totals(version):
    """Selection score (of 32) of each separate run of a version: loop generations + the two re-runs."""
    from src.analysis.h3_data import _rows
    tot = {}
    for r in _rows(ROOT / "logs" / "loop14t_s1.jsonl"):
        if r["version"] == version and r["rollout_id"].endswith("sel"):
            tot[r["rollout_id"]] = tot.get(r["rollout_id"], 0) + int(r["success"])
    for r in _rows(ROOT / "logs" / "rerun14or.jsonl"):
        if r["version"] == "t1_" + version:
            tot[r["rollout_id"]] = tot.get(r["rollout_id"], 0) + int(r["success"])
    return tot


# ---------------------------------------------------------------- 2. simulate

POLICIES = [  # (label, tasks per comparison n, repeats r, fresh task subset every generation?)
    ("32x1", 32, 1, False), ("16x2", 16, 2, False), ("8x4", 8, 4, False),
    ("64x1", 64, 1, False), ("32x2", 32, 2, False), ("32x1 fresh", 32, 1, True),
]
UNIVERSE = 600  # tasks per simulated loop; the true score of a version is its mean success over this universe


def _score(rng, logit, idx, r):
    """Total successes of a version on tasks idx, r runs each."""
    return rng.binomial(r, expit(logit[idx])).sum()


def sim_pair(rng, mu, s_task, s_int, delta, n, r, reps):
    """A: P(accept) of one candidate with logit shift delta vs the incumbent; also its true gain in points."""
    acc = 0; gains = []
    for _ in range(reps):
        a = mu + s_task * rng.standard_normal(UNIVERSE)
        c = a + delta + s_int * rng.standard_normal(UNIVERSE)
        idx = rng.choice(UNIVERSE, n, replace=False)
        acc += _score(rng, c, idx, r) > _score(rng, a, idx, r)
        gains.append(expit(c).mean() - expit(a).mean())
    return acc / reps, 100 * float(np.mean(gains))


def sim_loop(rng, mu, s_task, s_int, prior, policy, reps, gens=10, n_cand=4):
    """B: loop-like keep-if-better. prior = (mean, sd) of a candidate's logit shift relative to its parent."""
    _, n, r, fresh = policy
    B = n * r
    # believed = sum of the recorded wins (candidate score - incumbent's re-score at each acceptance), the step view;
    # believed_level = final version's score when accepted - the starting version's first score, the G_self of §8
    out = {"believed": [], "believed_level": [], "true": [], "acc": [], "acc_better": [], "acc_worse": []}
    for _ in range(reps):
        inc = mu + s_task * rng.standard_normal(UNIVERSE)
        true0 = expit(inc).mean()
        idx = rng.choice(UNIVERSE, n, replace=False)
        believed = 0.0; n_acc = n_better = n_worse = 0
        first = last = None
        for g in range(gens):
            if fresh:
                idx = rng.choice(UNIVERSE, n, replace=False)
            s_inc = _score(rng, inc, idx, r)
            if first is None:
                first = last = s_inc / B
            cands = [inc + rng.normal(*prior) + s_int * rng.standard_normal(UNIVERSE) for _ in range(n_cand)]
            sc = [_score(rng, c, idx, r) for c in cands]
            best = int(np.argmax(sc))
            if sc[best] > s_inc:
                believed += (sc[best] - s_inc) / B
                d = expit(cands[best]).mean() - expit(inc).mean()
                n_acc += 1; n_better += d > 0.005; n_worse += d < -0.005
                inc = cands[best]; last = sc[best] / B
        out["believed"].append(100 * believed)
        out["believed_level"].append(100 * (last - first))
        out["true"].append(100 * (expit(inc).mean() - true0))
        out["acc"].append(n_acc); out["acc_better"].append(n_better); out["acc_worse"].append(n_worse)
    m = {k: float(np.mean(v)) for k, v in out.items()}
    m["overestimate"] = m["believed"] - m["true"]
    m["overestimate_level"] = m["believed_level"] - m["true"]
    m["overestimate_sd"] = float(np.std(np.array(out["believed"]) - np.array(out["true"])))
    return m


def logit_for_points(mu, s_task, points):
    """Logit shift that changes the population mean success by `points` (no interaction)."""
    a = mu + s_task * GH_A[0]; w = GH_A[1] / GH_A[1].sum()
    base = expit(a) @ w
    lo, hi = -5.0, 5.0
    for _ in range(60):
        mid = (lo + hi) / 2
        if 100 * (expit(a + mid) @ w - base) < points:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def run(seed=0, reps_pair=4000, reps_loop=1500):
    rng = np.random.default_rng(seed)
    fits = fit_all()
    ho = fits["heldout_accepted"]
    mu = float(np.mean(list(ho["b"].values())))
    s_task_main = ho["s_task"]
    s_int_main = fits["sel_all_versions"]["s_int"]
    settings = {
        "main": (mu, s_task_main, s_int_main),
        "selection-set task spread": (mu, fits["sel_accepted"]["s_task"], s_int_main),
        "no interaction": (mu, s_task_main, 0.0),
        "strong interaction (s_int=1)": (mu, s_task_main, 1.0),
    }
    pts = [-5, -3, 0, 3, 5, 10]
    A = {}
    for sname, (m, st, si) in settings.items():
        A[sname] = {}
        for lab, n, r, fresh in POLICIES:
            if fresh:
                continue
            A[sname][lab] = {p: sim_pair(rng, m, st, si, logit_for_points(m, st, p), n, r, reps_pair)[0] for p in pts}
        print("A", sname, {k: round(v[5], 3) for k, v in A[sname].items()}, flush=True)
    sd1 = logit_for_points(mu, s_task_main, 3.0)
    priors = {
        "null: every candidate equal to the incumbent": (0.0, 1e-9, 0.0),
        "realistic: true gain ~ N(-1, 3) points": (logit_for_points(mu, s_task_main, -1.0), sd1, s_int_main),
        "optimistic: true gain ~ N(+1, 3) points": (logit_for_points(mu, s_task_main, 1.0), sd1, s_int_main),
    }
    Bres = {}
    for pname, (pm, psd, si) in priors.items():
        Bres[pname] = {}
        for pol in POLICIES:
            Bres[pname][pol[0]] = sim_loop(rng, mu, s_task_main, si, (pm, psd), pol, reps_loop)
        print("B", pname, {k: round(v["overestimate"], 1) for k, v in Bres[pname].items()}, flush=True)
    # model check: run-to-run spread of one version's score on a fixed set of 32 tasks
    a = mu + s_task_main * rng.standard_normal((20000, 32))
    p = expit(a)
    model_run_sd = float(np.sqrt((p * (1 - p)).sum(1)).mean())
    res = {"fits": fits, "params": {"mu": mu, "s_task": s_task_main, "s_int": s_int_main},
           "model_run_sd_32": model_run_sd, "pair": A, "loop": Bres,
           "points": pts, "policies": [p[0] for p in POLICIES]}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "h3_numbers.json").write_text(json.dumps(res, indent=1))
    return res


if __name__ == "__main__":
    run()
