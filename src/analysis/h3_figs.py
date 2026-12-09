"""DEPRECATED 2026-12-07: simulation-based H3, superseded by the data-only re-sampling in src/analysis/h3_resample.py
(decision: H3 must be answered from real outcomes only). Kept for the record; not used in any reported result.

Figures for H3 from docs/results/h3_numbers.json (written by h3_sim.py).

Usage:  python3 -m src.analysis.h3_figs   -> docs/results/figs/h3_accept.png, h3_loop.png
"""
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from src.analysis.h3_data import ROOT

RES = ROOT / "docs" / "results"
FIGS = RES / "figs"
BLUE, ORANGE = "#257de0", "#f47230"          # categorical slots 1-2 (reference palette, light mode)
INK, INK2, GRID = "#191919", "#666666", "#e6e6e6"


def _style(ax):
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color(INK2)
    ax.tick_params(colors=INK2, labelsize=9)
    ax.grid(axis="y", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)


def fig_accept(r):
    d = r["pair"]["main"]
    pts = r["points"]
    fig, ax = plt.subplots(figsize=(6.4, 4.0), dpi=200)
    _style(ax)
    styles = {"32x1": (BLUE, "o"), "16x2": (BLUE, "s"), "8x4": (BLUE, "^"),
              "64x1": (ORANGE, "o"), "32x2": (ORANGE, "s")}
    for lab, (c, m) in styles.items():
        y = [d[lab][str(p)] for p in pts]
        ax.plot(pts, y, color=c, marker=m, markersize=6, linewidth=2, label=lab.replace("x", " tasks × ") + (" run" if lab.endswith("x1") else " runs"))
    ax.axvline(0, color=INK2, linewidth=0.8, linestyle=":")
    ax.set_xlabel("candidate's true gain over the incumbent (points)", color=INK, fontsize=10)
    ax.set_ylabel("P(candidate accepted)", color=INK, fontsize=10)
    ax.set_ylim(0, 1)
    ax.text(-5, 0.93, "budget 32 rollouts per version", color=BLUE, fontsize=9)
    ax.text(-5, 0.86, "budget 64 rollouts per version", color=ORANGE, fontsize=9)
    ax.legend(frameon=False, fontsize=8, loc="lower right", labelcolor=INK)
    ax.set_title("Same budget, any split: the same chance of being fooled", color=INK, fontsize=11, loc="left")
    fig.tight_layout()
    fig.savefig(FIGS / "h3_accept.png")


def fig_loop(r):
    pols = ["32x1", "16x2", "8x4", "32x1 fresh", "64x1", "32x2"]
    fig, axes = plt.subplots(1, 2, figsize=(9.6, 3.8), dpi=200, sharey=True)
    for ax, prior in zip(axes, ["null: every candidate equal to the incumbent", "realistic: true gain ~ N(-1, 3) points"]):
        _style(ax)
        d = r["loop"][prior]
        x = range(len(pols))
        bel = [d[p]["believed"] for p in pols]
        tru = [d[p]["true"] for p in pols]
        ax.bar([i - 0.2 for i in x], bel, width=0.38, color=BLUE, label="believed (sum of recorded wins)")
        ax.bar([i + 0.2 for i in x], tru, width=0.38, color=ORANGE, label="true (new tasks)")
        for i, (b, t) in enumerate(zip(bel, tru)):
            ax.text(i - 0.2, b + 1, f"{b:.0f}", ha="center", fontsize=8, color=INK)
            ax.text(i + 0.2, max(t, 0) + 1, f"{abs(t) if round(t) == 0 else t:.0f}", ha="center", fontsize=8, color=INK)
        ax.set_xticks(list(x))
        ax.set_xticklabels([p.replace("x", "×") for p in pols], fontsize=8, color=INK2)
        ax.axvline(3.5, color=GRID, linewidth=1)
        ax.text(1.5, -12, "budget 32", ha="center", fontsize=8, color=INK2)
        ax.text(4.5, -12, "budget 64", ha="center", fontsize=8, color=INK2)
        ax.set_title(prior.split(":")[0] + " prior", color=INK, fontsize=10, loc="left")
    axes[0].set_ylabel("gain over 10 generations (points)", color=INK, fontsize=10)
    axes[0].set_ylim(0, 70)
    fig.legend(*axes[0].get_legend_handles_labels(), frameon=False, fontsize=8, loc="upper right", ncol=2, labelcolor=INK)
    fig.suptitle("Simulated 10-generation loops (4 candidates per generation)", color=INK, fontsize=11, x=0.01, ha="left")
    fig.tight_layout()
    fig.savefig(FIGS / "h3_loop.png")


if __name__ == "__main__":
    FIGS.mkdir(parents=True, exist_ok=True)
    r = json.loads((RES / "h3_numbers.json").read_text())
    fig_accept(r)
    fig_loop(r)
