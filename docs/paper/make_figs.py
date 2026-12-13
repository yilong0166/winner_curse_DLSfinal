"""Paper figures: the poster's own figures, saved as vector PDF, so paper and poster always match.

Draws with src/analysis/poster_diagrams.py and poster_figs.py (needs logs/, runs/ and docs/results/q3_resample.json).
Usage (from the repo root):  python3 docs/paper/make_figs.py   -> docs/paper/figs/poster_*.pdf
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
import matplotlib
from matplotlib.figure import Figure

from src.analysis import poster_diagrams as diagrams, poster_figs as figs

OUT = HERE / "figs"
OUT.mkdir(exist_ok=True)
matplotlib.rcParams["pdf.fonttype"] = 42
_save = Figure.savefig
Figure.savefig = lambda self, path, **kw: _save(self, OUT / (Path(path).stem + ".pdf"), **kw)   # poster PNGs untouched

diagrams.loop_diagram()
diagrams.measures_diagram()
diagrams.evolved_diagram()
levels = {s: figs.seed_levels(*v) for s, v in figs.SEEDS.items()}
figs.fig_q1_level(levels)
figs.fig_q2_level(levels)
figs.fig_h3()
