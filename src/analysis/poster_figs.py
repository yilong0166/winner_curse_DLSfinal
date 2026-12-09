"""Poster figures (36 x 24 in poster; figure sizes are the placed sizes, so font sizes are real poster points).

Data: run logs copied from the VM to logs/ and runs/ (loop14t_s1 on OpenRouter, loop14t_s2 on the class endpoint),
and docs/results/h3_resample.json (data-only H3, src/analysis/h3_resample.py).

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


def fig_h1(all_steps):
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
    axes[0].set_ylabel("cumulative gain (points)", color=INK, fontsize=16)
    handles = [plt.Line2D([], [], color=c, linewidth=3) for c in (BEL, RER, TRU)]
    fig.legend(handles, ["believed (wins the loop recorded)", "same tasks, re-run ×2",
                         "100 new tasks (held-out)"],
               loc="upper center", ncol=3, frameon=False, fontsize=13.5, bbox_to_anchor=(0.5, 1.0),
               handlelength=1.6, columnspacing=1.2)
    fig.tight_layout(rect=(0, 0, 1, 0.92))
    fig.savefig(FIGS / "poster_h1.png")


def fig_h2(all_steps):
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
    fig.savefig(FIGS / "poster_h2.png")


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
    """Data-only re-sampling (h3_resample.json), new tasks with 1 run each; one line per seed."""
    r = json.loads((ROOT / "docs" / "results" / "h3_resample.json").read_text())
    src = "heldout (new tasks, 1 run each)"
    fig, axes = plt.subplots(1, 2, figsize=(COLW / K, 4.1 / K), dpi=300)
    for ax, key, sub, color, title in [
        (axes[0], "known", "correct", TRU, "REAL GAIN  (H$_0$ vs evolved)\nP(picks the better version)"),
        (axes[1], "equal", "false_win", BEL, "NO CLEAR GAIN  (evolved vs evolved)\nP(still declares a winner)")]:
        _style(ax)
        for seed, ls, alpha in [("seed1", "-", 1.0), ("seed2", "--", 0.6)]:
            d = r[seed]["budget"][src]
            B = [d[k]["budget"] for k in d]
            y = [d[k][key][sub] for k in d]
            ax.plot(B, y, ls, marker="o", color=color, linewidth=3, markersize=8, alpha=alpha,
                    label=seed.replace("seed", "seed "))
            if seed == "seed1":
                for b, v in zip(B, y):
                    ax.text(b, v + 0.07, f"{v:.0%}", ha="center", color=INK, fontsize=13)
        ax.set_xscale("log", base=2)
        ax.set_xticks(B); ax.set_xticklabels([str(b) for b in B])
        ax.set_xlim(3.2, 80)
        ax.legend(loc="lower right", frameon=False, fontsize=13)
        ax.set_ylim(0, 1.15)
        ax.set_yticks([0, 0.25, 0.5, 0.75, 1.0]); ax.set_yticklabels(["0", "25%", "50%", "75%", "100%"])
        ax.set_xlabel("rollouts per version (new tasks)", color=INK, fontsize=14)
        ax.set_title(title, color=INK2, fontsize=13, loc="left", family=MONO)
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
    fig_h1(steps); fig_h2(steps); fig_repeats(); fig_h3(); fig_t8()
