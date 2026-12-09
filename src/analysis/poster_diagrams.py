"""Poster diagrams: the evolution loop (workflow) and the three measures (believed -> re-run -> true).

Coordinates are in placed poster inches (3-column layout, column width 11.2 in); figures are drawn at 1/K of the
placed size, so font sizes appear K x larger on the poster.
Usage:  python3 -m src.analysis.poster_diagrams   -> docs/results/figs/poster_loop.png, poster_measures.png
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

from src.analysis.h3_data import ROOT

FIGS = ROOT / "docs" / "results" / "figs"
DARK, DARK2 = "#1e293b", "#334155"
LIGHT, EDGE = "#f1f5f9", "#94a3b8"
MAROON, ORANGE, BLUE = "#a51c30", "#e07b00", "#1a7fb5"
MUTED = "#64748b"
MONO = "Menlo"
K = 1.25
COLW = 11.2
plt.rcParams.update({"font.family": "Arial", "mathtext.fontset": "custom", "mathtext.it": "Arial:italic",
                     "mathtext.rm": "Arial", "mathtext.bf": "Arial:bold"})


def canvas(W, H):
    fig = plt.figure(figsize=(W / K, H / K), dpi=400)
    ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, W); ax.set_ylim(0, H); ax.axis("off")
    return fig, ax


def box(ax, x, y, w, h, fc, ec=None, lw=0, r=0.1):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle=f"round,pad=0,rounding_size={r}",
                                fc=fc, ec=ec or fc, lw=lw, zorder=2))


def arrow(ax, x1, y1, x2, y2, color=DARK2, lw=2.0):
    ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle="-|>", mutation_scale=16, color=color, lw=lw,
                                 zorder=1))


def tag(ax, x, y, text, color, size=10.5):
    ax.text(x, y, text, ha="left", va="center", fontsize=size, family=MONO, color=color, fontweight="bold", zorder=3)


def loop_diagram():
    W, H = COLW, 3.25
    fig, ax = canvas(W, H)
    y0, bh = 0.85, 2.0
    bw, gap = 1.62, 0.29
    xs = [i * (bw + gap) for i in range(6)]
    box(ax, xs[0], y0, bw, bh, DARK)
    ax.text(xs[0] + bw / 2, y0 + 1.32, r"$\mathbf{H_n}$", color="white", fontsize=24, ha="center", va="center",
            zorder=3)
    ax.text(xs[0] + bw / 2, y0 + 0.55, "incumbent\nharness\n(code + skills)", color="white", fontsize=11,
            ha="center", va="center", zorder=3, linespacing=1.15)
    steps = [("01", "EXPERIENCE", "Run 16 new\nfeedback tasks", "+ hidden-test\nresults"),
             ("02", "PROPOSE", "LLM writes\n4 candidates", ""),
             ("03", "CHECK", "Static check\n+ smoke task", "broken ones\ndropped"),
             ("04", "SELECT", "32 tasks\n× 1 run each", r"$H_n$ re-scored" + "\ntoo")]
    for (num, name, l1, l2), x in zip(steps, xs[1:5]):
        box(ax, x, y0, bw, bh, LIGHT, EDGE, 1.1)
        tag(ax, x + 0.12, y0 + bh - 0.22, num, MAROON)
        tag(ax, x + 0.42, y0 + bh - 0.22, name, MUTED, 9.5)
        ax.text(x + 0.12, y0 + 1.1, l1, fontsize=12, color=DARK, va="center", zorder=3, linespacing=1.15)
        ax.text(x + 0.12, y0 + 0.38, l2, fontsize=10.5, color=MUTED, va="center", zorder=3, linespacing=1.1)
    for i in range(4):
        cx = xs[2] + 0.12 + i * 0.36
        box(ax, cx, y0 + 0.2, 0.3, 0.26, DARK2, r=0.04)
        ax.text(cx + 0.15, y0 + 0.33, f"c{i + 1}", color="white", fontsize=8.5, ha="center", va="center",
                family=MONO, zorder=3)
    x = xs[5]
    box(ax, x, y0, bw, bh, MAROON)
    tag(ax, x + 0.12, y0 + bh - 0.22, "05", "white")
    tag(ax, x + 0.42, y0 + bh - 0.22, "KEEP", "#f3c6cd", 9.5)
    ax.text(x + bw / 2, y0 + 1.0, "best\ncandidate\n" + r"$>\ H_n$ ?", color="white", fontsize=13.5, ha="center",
            va="center", zorder=3, linespacing=1.2)
    ax.text(x + bw / 2, y0 + 0.2, "strictly higher", color="#f3c6cd", fontsize=8.5, ha="center", va="center",
            family=MONO, zorder=3)
    for a, b in zip(xs[:-1], xs[1:]):
        arrow(ax, a + bw + 0.02, y0 + bh / 2, b - 0.02, y0 + bh / 2)
    yl = 0.32
    ax.plot([xs[5] + bw / 2, xs[5] + bw / 2, xs[0] + bw / 2], [y0, yl, yl], color=MAROON, lw=2.4, zorder=1)
    arrow(ax, xs[0] + bw / 2, yl, xs[0] + bw / 2, y0 - 0.02, color=MAROON, lw=2.4)
    ax.text((xs[0] + xs[5] + bw) / 2, yl, r"yes $\rightarrow$ new $H_{n+1}$   ·   no / tie $\rightarrow$ keep $H_n$"
            "   ·   ×10 generations, 2 seeds", fontsize=11.5, color=MAROON, ha="center", va="center", zorder=3,
            bbox=dict(fc="white", ec="none", pad=3))
    fig.savefig(FIGS / "poster_loop.png", facecolor="white")


def measures_diagram():
    W, H = COLW, 1.85
    fig, ax = canvas(W, H)
    items = [(MAROON, "BELIEVED", "the loop's own record", "32 tasks × 1 run"),
             (ORANGE, "RE-RUN", "same tasks, fresh runs", "32 tasks × 2 runs"),
             (BLUE, "TRUE", "tasks never seen", "100 tasks × 1 run")]
    cw, gap = 2.9, 1.25
    for i, (c, name, desc, n) in enumerate(items):
        x = i * (cw + gap)
        box(ax, x, 0.05, cw, 1.25, LIGHT, EDGE, 1.1)
        ax.add_patch(plt.Circle((x + 0.24, 1.0), 0.075, color=c, zorder=3))
        tag(ax, x + 0.42, 1.0, name, c, 11.5)
        ax.text(x + 0.16, 0.62, desc, fontsize=12.5, color=DARK, va="center", zorder=3)
        ax.text(x + 0.16, 0.27, n, fontsize=10.5, color=MUTED, va="center", family=MONO, zorder=3)
    for i, lab in enumerate(["run luck", "task luck"]):
        xa = (i + 1) * cw + i * gap
        arrow(ax, xa + 0.08, 0.68, xa + gap - 0.08, 0.68)
        ax.text(xa + gap / 2, 0.98, f"− {lab}", fontsize=12, color=DARK, ha="center", va="center",
                fontweight="bold")
    ax.text(0, 1.6, "At each acceptance:  Δ = new version − replaced version,  summed over all acceptances",
            fontsize=11.5, color=MUTED, va="center", family=MONO)
    fig.savefig(FIGS / "poster_measures.png", facecolor="white")


if __name__ == "__main__":
    FIGS.mkdir(parents=True, exist_ok=True)
    loop_diagram(); measures_diagram()
