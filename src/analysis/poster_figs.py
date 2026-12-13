"""Poster figures (36 x 24 in poster; figure sizes are the placed sizes, so font sizes are real poster points).

Data: run logs copied from the VM to logs/ and runs/ (loop14t_s1 on OpenRouter, loop14t_s2 on the class endpoint),
and docs/results/q3_resample.json (data-only Q3, src/analysis/q3_resample.py).

Usage:  python3 -m src.analysis.poster_figs   -> docs/results/figs/poster_*.png
"""
import json
from collections import defaultdict

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker

from src.analysis.h3_data import ROOT, _rows

FIGS = ROOT / "docs" / "results" / "figs"
BEL, RER, TRU = "#a51c30", "#e07b00", "#1a7fb5"      # believed / re-run / true (validated palette)
INK, INK2, GRID = "#1e293b", "#64748b", "#e2e8f0"
MONO = "Menlo"
plt.rcParams.update({"font.family": "Arial", "font.size": 15})
K = 1.2       # figures drawn at 1/K of the placed size (3-column poster, column 11.2 in)
COLW = 11.2

SEEDS = {  # loop, version tag, re-run log, held-out log
    "Seed 1": ("loop14t_s1", "t1", "rerun14or", "heldout14or"),
    "Seed 2": ("loop14t_s2", "t2", "rerun14", "heldout14"),
}


def _style(ax):
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color(INK2)
    ax.tick_params(colors=INK2, labelsize=14)
    ax.grid(axis="y", color=GRID, linewidth=1)
    ax.set_axisbelow(True)


def seed_steps(loop, tag, rerun_log, ho_log):
    """Per acceptance: generation, recorded win, re-run and held-out of new and replaced version (in points)."""
    rr, ho = defaultdict(list), defaultdict(list)
    for r in _rows(ROOT / "logs" / f"{rerun_log}.jsonl"):
        rr[r["version"]].append(r["success"])
    for r in _rows(ROOT / "logs" / f"{ho_log}.jsonl"):
        ho[r["version"]].append(r["success"])
    name = lambda v: v if v == "v000" else f"{tag}_{v}"
    rrp = lambda v: 100 * sum(rr[name(v)]) / len(rr[name(v)])
    hop = lambda v: 100 * sum(ho[name(v)]) / len(ho[name(v)])
    steps, prev = [], "v000"
    for h in _rows(ROOT / "runs" / loop / "history.jsonl"):
        if h["accepted"]:
            v = h["candidate"]
            steps.append({"gen": h["generation"], "version": v,
                          "win": 100 * (h["score"] - h["incumbent_score"]) / 32,
                          "rerun": rrp(v) - rrp(prev), "true": hop(v) - hop(prev)})
            prev = v
    return steps


def seed_levels(loop, tag, rerun_log, ho_log):
    """Level view, per accepted version: generation and (version - H_0) in points for believed (its acceptance
    score minus H_0's first selection score), re-run (same 32 tasks x 2) and true (held-out, 100 tasks x 1)."""
    rr, ho = defaultdict(list), defaultdict(list)
    for r in _rows(ROOT / "logs" / f"{rerun_log}.jsonl"):
        rr[r["version"]].append(r["success"])
    for r in _rows(ROOT / "logs" / f"{ho_log}.jsonl"):
        ho[r["version"]].append(r["success"])
    name = lambda v: v if v == "v000" else f"{tag}_{v}"
    pct = lambda d, v: 100 * sum(d[name(v)]) / len(d[name(v)])
    hist = list(_rows(ROOT / "runs" / loop / "history.jsonl"))
    h0 = 100 * hist[0]["incumbent_score"] / 32
    return [{"gen": h["generation"], "version": h["candidate"], "believed": 100 * h["score"] / 32 - h0,
             "rerun": pct(rr, h["candidate"]) - pct(rr, "v000"), "true": pct(ho, h["candidate"]) - pct(ho, "v000")}
            for h in hist if h["accepted"]]


EXAMPLE = {"Seed 1": 10, "Seed 2": 7}   # largest overestimate per seed (gen); seed 2 gen 7 is the poster example


def fig_q1_level(all_lv):
    """Q1, level view: every accepted version minus H_0, believed vs re-run vs held-out."""
    fig, axes = plt.subplots(1, 2, figsize=(COLW / K, 4.7 / K), dpi=300, sharey=True)
    for ax, (seed, lv) in zip(axes, all_lv.items()):
        _style(ax)
        xs = [0] + [x["gen"] for x in lv] + [10.6]
        for key, color in [("believed", BEL), ("rerun", RER), ("true", TRU)]:
            ys = [0] + [x[key] for x in lv] + [lv[-1][key]]
            ax.step(xs, ys, where="post", color=color, linewidth=3)
            ax.plot(xs[1:-1], ys[1:-1], "o", color=color, markersize=7)
        ex = [x for x in lv if x["gen"] == EXAMPLE[seed]][0]
        ax.annotate("", xy=(ex["gen"] + 0.45, ex["true"]), xytext=(ex["gen"] + 0.45, ex["believed"]),
                    arrowprops=dict(arrowstyle="<->", color=INK, linewidth=1.8))
        ax.text(min(ex["gen"], 8.6), 27, f"{ex['believed']:+.1f} vs {ex['true']:+.0f} = {ex['believed'] / ex['true']:.1f}×",
                color=INK, fontsize=14, ha="center", va="center", fontweight="bold")
        ax.set_xlim(0, 11.2); ax.set_ylim(-1, 29)
        ax.set_xticks(range(0, 11))
        ax.set_xlabel("generation", color=INK, fontsize=16)
        ax.set_title(f"{seed.upper()} · {len(lv)} ACCEPTED VERSIONS", color=INK2, fontsize=14, loc="left",
                     family=MONO, fontweight="bold")
    axes[0].set_ylabel("gain over H$_0$ (% points)", color=INK, fontsize=16)
    handles = [plt.Line2D([], [], color=c, linewidth=3) for c in (BEL, RER, TRU)]
    fig.legend(handles, ["believed (score when accepted)", "same tasks, re-run ×2", "100 new tasks (held-out)"],
               loc="upper center", ncol=3, frameon=False, fontsize=13.5, bbox_to_anchor=(0.5, 1.0),
               handlelength=1.6, columnspacing=1.2)
    fig.tight_layout(rect=(0, 0, 1, 0.92))
    fig.savefig(FIGS / "poster_h1.png")


def fig_q2_level(all_lv):
    """Q2, level view: believed = real gain + task luck + run luck for the largest overestimate of each seed."""
    fig, ax = plt.subplots(figsize=(COLW / K, 2.5 / K), dpi=300)
    _style(ax)
    ax.grid(axis="y", visible=False); ax.grid(axis="x", color=GRID, linewidth=1)
    labels = []
    for i, (seed, lv) in enumerate(all_lv.items()):
        ex = [x for x in lv if x["gen"] == EXAMPLE[seed]][0]
        parts = [(ex["true"], TRU), (ex["rerun"] - ex["true"], RER), (ex["believed"] - ex["rerun"], BEL)]
        left = 0
        for val, color in parts:
            ax.barh(i, val, left=left, color=color, height=0.7, edgecolor="white", linewidth=2)
            ax.text(left + val / 2, i, f"{val:.1f}" if val % 1 else f"{val:.0f}", ha="center", va="center",
                    color="white", fontsize=15, fontweight="bold")
            left += val
        ax.text(left + 0.3, i, f"{left:.1f} believed", va="center", color=INK, fontsize=14)
        labels.append(f"{seed}, gen {ex['gen']}")
    ax.set_yticks(range(len(labels))); ax.set_yticklabels(labels, fontsize=15, color=INK)
    ax.set_ylim(1.45, -0.45)
    ax.set_xlim(0, 27)
    ax.set_xlabel("gain over H$_0$ (% points)", color=INK, fontsize=15)
    handles = [plt.Rectangle((0, 0), 1, 1, color=c) for c in (TRU, RER, BEL)]
    ax.legend(handles, ["real gain", "task luck", "run luck"], loc="lower center", bbox_to_anchor=(0.5, 1.0),
              ncol=3, frameon=False, fontsize=14)
    fig.tight_layout()
    fig.savefig(FIGS / "poster_h2.png")


def fig_h1(all_steps):
    """Step view (sum of recorded wins); no longer on the poster since 2026-12-10, kept for the paper."""
    fig, axes = plt.subplots(1, 2, figsize=(COLW / K, 5.0 / K), dpi=300, sharey=True)
    for ax, (seed, steps) in zip(axes, all_steps.items()):
        _style(ax)
        xs = [0] + [s["gen"] for s in steps] + [10]
        ends = {}
        for key, color, label in [("win", BEL, "Believed: sum of recorded wins"),
                                  ("rerun", RER, "Same steps, same tasks re-run"),
                                  ("true", TRU, "Same steps, new tasks (held-out)")]:
            ys, c = [0], 0
            for s in steps:
                c += s[key]; ys.append(c)
            ys.append(c)
            ax.step(xs, ys, where="post", color=color, linewidth=3)
            ax.plot(xs[1:-1], ys[1:-1], "o", color=color, markersize=7)
            ends[key] = c
        # end labels; nudge apart when re-run and true end within 4 points
        lab_y = dict(ends)
        if abs(lab_y["rerun"] - lab_y["true"]) < 4:
            mid = (lab_y["rerun"] + lab_y["true"]) / 2
            hi, lo = ("rerun", "true") if lab_y["rerun"] >= lab_y["true"] else ("true", "rerun")
            lab_y[hi], lab_y[lo] = mid + 2.2, mid - 2.2
        for key in ("win", "rerun", "true"):
            ax.text(10.15, lab_y[key], f"{ends[key]:+.0f}", color=INK, fontsize=16, va="center", fontweight="bold")
        ax.set_xlim(0, 11.2)
        ax.set_xticks(range(0, 11))
        ax.set_xlabel("generation", color=INK, fontsize=16)
        ax.set_title(f"{seed.upper()} · {len(steps)} ACCEPTANCES", color=INK2, fontsize=14, loc="left", family=MONO, fontweight="bold")
    axes[0].set_ylabel("cumulative gain (% points)", color=INK, fontsize=16)
    handles = [plt.Line2D([], [], color=c, linewidth=3) for c in (BEL, RER, TRU)]
    fig.legend(handles, ["believed (wins the loop recorded)", "same tasks, re-run ×2",
                         "100 new tasks (held-out)"],
               loc="upper center", ncol=3, frameon=False, fontsize=13.5, bbox_to_anchor=(0.5, 1.0),
               handlelength=1.6, columnspacing=1.2)
    fig.tight_layout(rect=(0, 0, 1, 0.92))
    fig.savefig(FIGS / "poster_h1_step.png")


def fig_h2(all_steps):
    """Step view decomposition; no longer on the poster since 2026-12-10 (writes poster_h2_step.png)."""
    fig, ax = plt.subplots(figsize=(COLW / K, 2.7 / K), dpi=300)
    _style(ax)
    ax.grid(axis="y", visible=False); ax.grid(axis="x", color=GRID, linewidth=1)
    seeds = list(all_steps)
    for i, seed in enumerate(seeds):
        st = all_steps[seed]
        win = sum(s["win"] for s in st); rer = sum(s["rerun"] for s in st); tru = sum(s["true"] for s in st)
        parts = [(tru, TRU, "real"), (rer - tru, RER, "task luck"), (win - rer, BEL, "run luck")]
        left = 0
        for val, color, lab in parts:
            ax.barh(i, val, left=left, color=color, height=0.55, edgecolor="white", linewidth=2)
            ax.text(left + val / 2, i, f"{val:.0f}", ha="center", va="center", color="white", fontsize=15,
                    fontweight="bold")
            left += val
        ax.text(left + 1, i, f"{left:.0f} believed", va="center", color=INK, fontsize=14)
    ax.set_yticks(range(len(seeds))); ax.set_yticklabels(seeds, fontsize=15, color=INK)
    ax.invert_yaxis()
    ax.set_xlim(0, 60)
    ax.set_xlabel("points", color=INK, fontsize=15)
    handles = [plt.Rectangle((0, 0), 1, 1, color=c) for c in (TRU, RER, BEL)]
    ax.legend(handles, ["real gain", "task luck", "run luck"], loc="lower center", bbox_to_anchor=(0.5, 1.0),
              ncol=3, frameon=False, fontsize=14)
    fig.tight_layout()
    fig.savefig(FIGS / "poster_h2_step.png")


def fig_repeats():
    """Same version, same 32 selection tasks, scored again and again."""
    from src.analysis.h3_data import outcomes
    rows = []
    for seed, (loop, tag, rlog, _), ver in [("Seed 1", SEEDS["Seed 1"], "g01_c4"), ("Seed 2", SEEDS["Seed 2"], "g03_c1")]:
        tot = defaultdict(int)
        for r in _rows(ROOT / "logs" / f"{loop}.jsonl"):
            if r["version"] == ver and r["rollout_id"].endswith("sel"):
                tot[r["rollout_id"]] += int(r["success"])
        for r in _rows(ROOT / "logs" / f"{rlog}.jsonl"):
            if r["version"] == f"{tag}_{ver}":
                tot[r["rollout_id"]] += int(r["success"])
        rows.append((f"{seed}\n{ver}", sorted(tot.values())))
    fig, ax = plt.subplots(figsize=(COLW / K, 2.9 / K), dpi=300)
    _style(ax)
    ax.grid(axis="y", visible=False); ax.grid(axis="x", color=GRID, linewidth=1)
    for i, (lab, vals) in enumerate(rows):
        counts = defaultdict(int)
        for v in vals:
            ax.plot(v, i + 0.12 * counts[v], "o", color=INK2, markersize=13, markeredgecolor="white")
            counts[v] += 1
        lo, hi = min(vals), max(vals)
        ax.annotate("", xy=(hi, i - 0.32), xytext=(lo, i - 0.32),
                    arrowprops=dict(arrowstyle="<->", color=BEL, linewidth=2))
        ax.text((lo + hi) / 2, i - 0.42, f"{lo} to {hi} of 32 ({len(vals)} runs)", ha="center", va="bottom",
                color=BEL, fontsize=14, fontweight="bold")
    ax.set_yticks(range(len(rows))); ax.set_yticklabels([r[0] for r in rows], fontsize=14, color=INK)
    ax.set_ylim(len(rows) - 0.5, -0.8)
    ax.set_xlim(3.5, 11.5)
    ax.set_xlabel("tasks solved out of the same 32", color=INK, fontsize=15)
    fig.tight_layout()
    fig.savefig(FIGS / "poster_repeats.png")


def fig_h3():
    """Q3 (q3_resample.json, data only). Left: fixed budget, n tasks x 1 run vs n/2 tasks x 2 runs (selection set,
    H_0 vs evolved). Right: size of a false win with no real difference vs budget, against the loop's later wins."""
    r = json.loads((ROOT / "docs" / "results" / "q3_resample.json").read_text())
    seeds = ("seed1", "seed2")
    fig, axes = plt.subplots(1, 2, figsize=(COLW / K, 4.1 / K), dpi=300)

    ax = axes[0]; _style(ax)
    budgets = sorted(int(b) for b in r["seed1"]["q3a"])
    for idx, color, ls, label in [(0, TRU, "-", "more tasks (n × 1 run)"), (1, RER, "--", "repeats (n/2 × 2 runs)")]:
        y = []
        for b in budgets:
            keys = list(r["seed1"]["q3a"][str(b)])
            y.append(sum(r[s]["q3a"][str(b)][keys[idx]]["real"]["correct"] for s in seeds) / 2)
        ax.plot(budgets, y, ls, marker="o", color=color, linewidth=3, markersize=8, label=label)
        for b, v in zip(budgets, y):
            if b in (10, 16, 24, 32):
                ax.text(b, v + (0.025 if idx == 0 else -0.045), f"{v:.0%}", ha="center", color=INK, fontsize=12)
    ax.set_xticks(budgets[::2] + [32]); ax.set_xlim(8, 33.5)
    ax.set_ylim(0.65, 1.04)
    ax.set_yticks([0.7, 0.8, 0.9, 1.0]); ax.set_yticklabels(["70%", "80%", "90%", "100%"])
    ax.set_xlabel("rollouts per version (same budget)", color=INK, fontsize=14)
    ax.set_title("Q3a  SAME BUDGET, HOW TO SPLIT?\nP(picks the better version)", color=INK2, fontsize=13,
                 loc="left", family=MONO)
    ax.legend(loc="lower right", frameon=False, fontsize=12)

    ax = axes[1]; _style(ax)
    ns = sorted(int(n) for n in r["seed1"]["q3b_null"])
    y = [sum(r[s]["q3b_null"][str(n)]["size"] for s in seeds) / 2 for n in ns]
    ax.axhspan(100 / 32, 300 / 32, color=BEL, alpha=0.12, linewidth=0)
    ax.text(3.5, 200 / 32, "loop's later wins\n(+1 to +3 of 32 tasks)", ha="left", va="center",
            color=BEL, fontsize=12)
    ax.plot(ns, y, "-", marker="o", color=INK2, linewidth=3, markersize=8)
    for n, v in zip(ns, y):
        ax.text(n, v + 1.6, f"+{v:.0f}", ha="center", color=INK, fontsize=12)
    ax.set_xscale("log", base=2)
    ax.set_xticks(ns); ax.set_xticklabels([str(n) for n in ns]); ax.set_xlim(3.2, 40)
    ax.set_ylim(0, 33)
    ax.set_xlabel("rollouts per version (tasks × 1 run)", color=INK, fontsize=14)
    ax.set_ylabel("points", color=INK, fontsize=13)
    ax.set_title("Q3b  NO REAL DIFFERENCE\nsize of the win it still records", color=INK2, fontsize=13,
                 loc="left", family=MONO)
    fig.tight_layout()
    fig.savefig(FIGS / "poster_h3.png")


def behavior(ho_log, tag):
    """Held-out behavior per version: solved, steps, step-limit, empty patch, patch fails to apply (per 100 tasks)."""
    out = {}
    for r in _rows(ROOT / "logs" / f"{ho_log}.jsonl"):
        v = r["version"]
        if v != "v000" and not v.startswith(tag + "_"):
            continue
        d = out.setdefault(v, defaultdict(float))
        d["n"] += 1; d["solved"] += r["success"]; d["steps"] += r["steps"]
        d["step_limit"] += r["exit_status"] != "submitted"
        d["empty"] += r["eval_error"] == "empty_patch"; d["apply_fail"] += r["eval_error"] == "patch_apply_failed"
        d["ktok"] += (r["prompt_tokens"] + r["completion_tokens"]) / 1000
    return {v: {k: (x / d["n"] * (1 if k in ("steps", "ktok") else 100)) for k, x in d.items() if k != "n"}
            for v, d in out.items()}


def fig_t8():
    """Dumbbell: H_0 -> final version on held-out, both seeds."""
    finals = {"Seed 1": ("heldout14or", "t1", "t1_g10_c3"), "Seed 2": ("heldout14", "t2", "t2_g10_c3")}
    data = {s: (behavior(log, tag)["v000"], behavior(log, tag)[fin]) for s, (log, tag, fin) in finals.items()}
    metrics = [("solved", "solved (%)", 30), ("steps", "steps per task (of 30)", 30),
               ("step_limit", "hit the step limit (%)", 80), ("apply_fail", "patch does not apply (%)", 20)]
    fig, axes = plt.subplots(2, 2, figsize=(COLW / K, 3.9 / K), dpi=300)
    axes = axes.ravel()
    for ax, (key, lab, xmax) in zip(axes, metrics):
        _style(ax); ax.grid(axis="y", visible=False); ax.grid(axis="x", color=GRID, linewidth=1)
        for i, (seed, (h0, fin)) in enumerate(data.items()):
            a, b = h0[key], fin[key]
            ax.plot([a, b], [i, i], color="#94a3b8", linewidth=3, zorder=1)
            ax.plot(a, i, "o", color="#94a3b8", markersize=10, zorder=2)
            ax.plot(b, i, "o", color=BEL, markersize=10, zorder=2)
            ax.text(b + xmax * 0.025 if b >= a else b - xmax * 0.025, i, f"{b:.0f}", va="center",
                    ha="left" if b >= a else "right", fontsize=15, color=INK, fontweight="bold")
        ax.set_yticks([0, 1]); ax.set_yticklabels(list(data), fontsize=14, color=INK2)
        ax.set_ylim(1.6, -0.6); ax.set_xlim(0, xmax)
        ax.tick_params(axis="x", labelsize=13)
        ax.set_title(lab, loc="left", fontsize=15, color=INK2, pad=3, family=MONO)
        ax.xaxis.set_major_locator(matplotlib.ticker.MaxNLocator(5, integer=True))
    h = [plt.Line2D([], [], marker="o", color="#94a3b8", linestyle="none", markersize=10),
         plt.Line2D([], [], marker="o", color=BEL, linestyle="none", markersize=10)]
    fig.legend(h, ["H$_0$", "final evolved version (gen 10)"], loc="upper center", ncol=2, frameon=False,
               fontsize=15, bbox_to_anchor=(0.5, 1.02))
    fig.tight_layout(rect=(0, 0, 1, 0.9), h_pad=0.8, w_pad=2.0)
    fig.savefig(FIGS / "poster_t8.png")


if __name__ == "__main__":
    FIGS.mkdir(parents=True, exist_ok=True)
    steps = {s: seed_steps(*v) for s, v in SEEDS.items()}
    for s, st in steps.items():
        print(s, [(x["gen"], round(x["win"], 1), round(x["rerun"], 1), x["true"]) for x in st],
              "sums", round(sum(x["win"] for x in st), 1), round(sum(x["rerun"] for x in st), 1),
              sum(x["true"] for x in st))
    levels = {s: seed_levels(*v) for s, v in SEEDS.items()}
    for s, lv in levels.items():
        print(s, [(x["gen"], round(x["believed"], 1), round(x["rerun"], 1), round(x["true"], 1)) for x in lv])
    fig_q1_level(levels); fig_q2_level(levels); fig_repeats(); fig_h3(); fig_t8()
