"""Build the 36 x 24 in poster (3-column layout) from the class template header and the figures.

Usage (needs python-pptx):
  python3 -m src.analysis.poster_figs && python3 -m src.analysis.poster_diagrams
  python3 scripts/build_poster.py docs/poster/template.pptx docs/poster/poster_draft.pptx docs/results/figs
Export the PDF from PowerPoint (File > Save As > PDF).
"""
import sys

from lxml import etree
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

SRC, OUT, FIG = sys.argv[1], sys.argv[2], sys.argv[3]
p = Presentation(SRC)
s = p.slides[0]
MAROON = RGBColor(0x80, 0x00, 0x00)
INK = RGBColor(0x1E, 0x29, 0x3B)
MUTED = RGBColor(0x64, 0x74, 0x8B)
PANEL = RGBColor(0xF1, 0xF5, 0xF9)
SHADE = RGBColor(0xF6, 0xE3, 0xE6)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
BODY = 20
COLS = [0.6, 12.4, 24.2]
W = 11.2

# ---- keep only the header bar and the logo from the template
keep = {"Rectangle 19", "Picture 2"}
for shp in list(s.shapes):
    if shp.name not in keep:
        shp._element.getparent().remove(shp._element)
hdr = [x for x in s.shapes if x.name == "Rectangle 19"][0]
hdr.fill.solid(); hdr.fill.fore_color.rgb = MAROON
hdr.line.fill.background()
paras = hdr.text_frame.paragraphs
texts = ["How Much of an AI's Self-Improvement Is Luck?",
         "Measuring the winner's curse in a self-evolving coding agent",
         "[Author names]  ·  Department of Computer Science, University of Chicago"]
for para, t, size, col in zip(paras, texts, [54, 32, 26], [WHITE, RGBColor(0xF3, 0xD6, 0xDA), WHITE]):
    para.runs[0].text = t
    for r in para.runs[1:]:
        r.text = ""
    para.runs[0].font.size = Pt(size)
    para.runs[0].font.color.rgb = col
    para.runs[0].font.bold = size == 54


def heading(x, y, text, w=W):
    tb = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(0.62))
    tf = tb.text_frame; tf.margin_left = tf.margin_right = 0; tf.margin_top = tf.margin_bottom = 0
    r = tf.paragraphs[0].add_run(); r.text = text
    r.font.size, r.font.bold, r.font.name = Pt(32), True, "Arial"; r.font.color.rgb = MAROON
    ln = s.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x), Inches(y + 0.62), Inches(x + w), Inches(y + 0.62))
    ln.line.color.rgb = MAROON; ln.line.width = Pt(2)
    return y + 0.8


def text(x, y, h, paras, size=BODY, w=W, inset=0.0):
    """paras: list of (kind, runs); kind 'p' plain, 'b' bullet, 'n' numbered; runs = str or [(text, bold, color?)]"""
    tb = s.shapes.add_textbox(Inches(x + inset), Inches(y), Inches(w - 2 * inset), Inches(h))
    tf = tb.text_frame; tf.word_wrap = True
    tf.margin_left = tf.margin_right = Inches(0.02); tf.margin_top = tf.margin_bottom = 0
    for i, (kind, runs) in enumerate(paras):
        para = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        para.space_after = Pt(size * 0.4)
        if isinstance(runs, str):
            runs = [(runs, False)]
        for item in runs:
            t, bold = item[0], item[1]
            col = item[2] if len(item) > 2 else INK
            r = para.add_run(); r.text = t
            r.font.size, r.font.name, r.font.bold = Pt(size), "Arial", bold
            r.font.color.rgb = col
        if kind in ("b", "n"):
            pPr = para._p.get_or_add_pPr()
            pPr.set("marL", str(Inches(0.32))); pPr.set("indent", str(-Inches(0.32)))
            if kind == "b":
                bc = etree.SubElement(pPr, qn("a:buClr")); c = etree.SubElement(bc, qn("a:srgbClr")); c.set("val", "800000")
                etree.SubElement(pPr, qn("a:buChar")).set("char", "■")
            else:
                bc = etree.SubElement(pPr, qn("a:buClr")); c = etree.SubElement(bc, qn("a:srgbClr")); c.set("val", "800000")
                etree.SubElement(pPr, qn("a:buFont")).set("typeface", "Arial")
                etree.SubElement(pPr, qn("a:buAutoNum")).set("type", "arabicPeriod")
    return tb


def panel(x, y, w, h):
    r = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    r.fill.solid(); r.fill.fore_color.rgb = PANEL; r.line.fill.background(); r.shadow.inherit = False
    return r


def pic(name, x, y, w=W):
    return s.shapes.add_picture(f"{FIG}/{name}", Inches(x), Inches(y), width=Inches(w))


M = MAROON
x = COLS[0]
# ================= column 1
y = heading(x, 3.65, "Background")
text(x, y, 3.0, [
    ("b", [("Self-improving AI edits its own code, tests the new version and keeps what works [4–6]. The bottleneck "
            "moves from training to ", False), ("evaluation", True), (": how does it know it really got better?", False)]),
    ("b", [("Keep-if-better", True), (" scores the old and new version on a few dozen tasks and keeps the higher scorer. "
            "With so few tasks the winner is often just the luckiest: the ", False), ("winner's curse", True), (" [1].", False)]),
    ("b", [("Two kinds of luck: ", False), ("run luck", True), (" (the agent is random, so the same task can pass once and "
            "fail next time [2]) and ", False), ("task luck", True), (" (the sampled tasks happen to suit the new version).", False)]),
])
text(x, 7.55, 0.4, [("p", [("Example: one version, the same 32 SWE-bench tasks [9], scored again and again", True, MUTED)])], size=17)
pic("poster_repeats.png", x, 7.95)

y = heading(x, 11.05, "Hypotheses")
text(x, y, 3.1, [
    ("n", [("Measure: ", True), ("the gain the loop believes is much larger than its true gain on unseen tasks. ", False),
           ("Supported: ", True, M), ("4–5× in both seeds.", False)]),
    ("n", [("Decompose: ", True), ("most of the excess is run luck rather than task luck. ", False),
           ("Supported: ", True, M), ("~90% run luck.", False)]),
    ("n", [("Recommend: ", True), ("with a fixed budget, more tasks beat more repeats. ", False),
           ("Not supported: ", True, M), ("the split made no difference; the total budget and the acceptance rule did.", False)]),
])

y = heading(x, 14.45, "Methods")
text(x, y, 0.45, [("p", [("SWE-bench Verified [9] · executor qwen3-14b, bash only, 30 steps [8] · proposer LLM Inkling · "
                          "10 generations × 2 seeds", False, MUTED)])], size=16)
pic("poster_loop.png", x, y + 0.5)
pic("poster_measures.png", x, y + 0.5 + 3.25 + 0.2)
text(x, y + 0.5 + 3.25 + 0.2 + 1.85 + 0.15, 1.9, [
    ("b", [("Held-out: ", True), ("100 tasks never shown to the loop; every accepted version and H₀ run once each.", False)]),
    ("b", [("H3 uses real outcomes only: ", True), ("re-sample n tasks × r runs from the logged rollouts (5,000 draws per pair) "
            "and apply the loop's rule.", False)]),
], size=18)

# ================= column 2
x = COLS[1]
y = heading(x, 3.65, "Main finding")
panel(x, y, W, 1.85)
text(x, y + 0.2, 1.6, [
    ("p", [("Both loops really improved", True), (" (held-out 8% → 18% and 7% → 20%), ", False),
           ("but believed they gained 4–5× more", True), (" (+50 / +47 points vs. +10 / +13). About ", False),
           ("90% of the illusion is run luck", True), (": simply re-running the same tasks removes most of it.", False)]),
], size=21, inset=0.25)

y = heading(x, 6.55, "H1  Believed vs. true gain, step by step")
pic("poster_h1.png", x, y)
text(x, y + 5.0 + 0.05, 0.8, [
    ("p", [("Each step adds the win the loop recorded at an acceptance (red), the same comparison re-run on the same tasks "
            "(orange) and on 100 unseen tasks (blue).", False, MUTED)])], size=16)

y = heading(x, 13.4, "H2  Where the excess comes from")
pic("poster_h2.png", x, y)
text(x, y + 2.7 + 0.05, 0.5, [("p", [("Believed = real gain + task luck + run luck, summed over all acceptances.", False, MUTED)])],
     size=16)
text(x, 17.55, 0.45, [("p", [("Every acceptance, re-checked on the same 32 tasks (tasks won, of 32)", True)])], size=19)

seed1 = [("1", "+6", "+6"), ("5", "+2", "−1"), ("6", "+1", "−0.5"), ("7", "+3", "−1"), ("8", "+2", "+1"), ("10", "+2", "0")]
seed2 = [("1", "+2", "+3"), ("2", "+5", "+3.5"), ("3", "+3", "−2"), ("6", "+2", "−0.5"), ("7", "+1", "0"),
         ("9", "+1", "+0.5"), ("10", "+1", "+0.5")]
rows = []
for name, sd in [("Seed 1", seed1), ("Seed 2", seed2)]:
    rows += [(f"{name}  generation", [g for g, _, _ in sd]), ("recorded win", [w for _, w, _ in sd]),
             ("re-run", [r for _, _, r in sd])]
tbl = s.shapes.add_table(len(rows), 8, Inches(x), Inches(18.05), Inches(W), Inches(0.34 * len(rows))).table
tbl.columns[0].width = Inches(2.8)
for j in range(1, 8):
    tbl.columns[j].width = Inches((W - 2.8) / 7)
for i, (lab, vals) in enumerate(rows):
    tbl.rows[i].height = Inches(0.34)
    cells = [lab] + vals + [""] * (7 - len(vals))
    for j, v in enumerate(cells):
        c = tbl.cell(i, j); c.text = v
        c.margin_top = c.margin_bottom = Inches(0.01); c.margin_left = Inches(0.08)
        bad = j > 0 and lab == "re-run" and v and not v.startswith("+")
        c.fill.solid(); c.fill.fore_color.rgb = SHADE if bad else (PANEL if i % 3 == 0 else WHITE)
        c.vertical_anchor = 3
        for para in c.text_frame.paragraphs:
            para.alignment = 1 if j == 0 else 2
            para.space_before = para.space_after = Pt(0); para.line_spacing = 1.0
            para.font.size = Pt(16)
            end = para._p.find(qn("a:endParaRPr"))
            if end is None:
                end = etree.SubElement(para._p, qn("a:endParaRPr"))
            end.set("sz", "1600")
            for r in para.runs:
                r.font.size, r.font.name = Pt(16), "Arial"
                r.font.bold = i % 3 == 0 or bad
                r.font.color.rgb = MAROON if bad else INK
tp = tbl._tbl.tblPr; tp.set("firstRow", "0"); tp.set("bandRow", "0")
text(x, 18.05 + 0.34 * 6 + 0.1, 0.5, [("p", [("Shaded: the recorded win disappears on re-run (7 of 13 acceptances).",
                                             False, MUTED)])], size=16)

y = heading(x, 21.0, "Limitations")
text(x, y, 1.2, [
    ("b", "Two seeds, one executor model, one benchmark; held-out is 100 tasks × 1 run (about ±4 points)."),
    ("b", "Seed 2's proposer moved provider at generation 3 (same model)."),
], size=17)

# ================= column 3
x = COLS[2]
y = heading(x, 3.65, "H3  What an evaluation budget can buy")
pic("poster_h3.png", x, y)
text(x, y + 4.1 + 0.1, 2.6, [
    ("b", [("Same budget, different split: ", True), ("at 32 rollouts, 32×1, 16×2 and 8×4 give the same answers "
            "(both seeds).", False)]),
    ("b", [("Budget finds real gains: ", True), ("a ~10-point gain is found 90–95% of the time at 32 rollouts, "
            "60% at 8.", False)]),
    ("b", [("But the rule still crowns a winner: ", True), ("between versions with no clear difference, \"strictly higher\" "
            "declares one ~80% of the time, more often as the budget grows.", False)]),
], size=19)

y = heading(x, 11.25, "What the agent evolved")
pic("poster_t8.png", x, y)
text(x, y + 3.9 + 0.05, 1.2, [
    ("p", [("The real gain came from one capability that both seeds found first: ", False), ("reliable file editing", True),
           (" (broken patches 12–15% → 1–3%). The agent also stopped giving up early. Later accepted changes were mostly "
            "noise.", False)]),
], size=18)

y = heading(x, 17.35, "Conclusions")
text(x, y, 3.0, [
    ("b", [("A self-improving loop's own scores overstate its progress 4–5×", True), (", even when it does improve.", False)]),
    ("b", [("Run luck, not task luck, ", True), ("is the main source here: re-running the same tasks is a cheap check.", False)]),
    ("b", [("Re-run the winner before accepting it", True), (" (or require a margin): it would have caught 7 of 13 "
            "acceptances.", False)]),
], size=19)

y = heading(x, 21.0, "References")
text(x, y, 2.0, [("p", [(
    "[1] Hu & Tang. The winner's curse in LLM self-improvement loops. arXiv:2610.09239, 2026. "
    "[2] Bjarnason et al. On randomness in agentic evals. arXiv:2602.07150, 2026. "
    "[3] Miller. Adding error bars to evals. arXiv:2411.00640, 2024. "
    "[4] Zhang et al. Darwin Gödel Machine. ICLR 2026. "
    "[5] Lin et al. Agentic harness engineering. arXiv:2604.25850, 2026. "
    "[6] Li et al. Object-oriented harness. arXiv:2610.28380, 2026. "
    "[7] Nguyen et al. Recursive self-evolving agents via held-out selection. arXiv:2606.28374, 2026. "
    "[8] Yao et al. ReAct. ICLR 2023. "
    "[9] Jimenez et al. SWE-bench. ICLR 2024. "
    "Acknowledgements: CMSC 35200 course staff for the class model endpoint.", False, MUTED)])], size=14)

p.save(OUT)
print("saved", OUT)
