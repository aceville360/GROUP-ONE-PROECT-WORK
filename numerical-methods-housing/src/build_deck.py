"""
Build the group presentation deck (16:9, editable, with speaker notes).

    python3 src/build_deck.py
"""
from __future__ import annotations

import json
import os

from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.util import Inches, Pt, Emu

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIG = os.path.join(ROOT, "figures")
OUT = os.path.join(ROOT, "build")
R = json.load(open(os.path.join(ROOT, "output", "results.json")))

NAVY = RGBColor(0x12, 0x26, 0x3A)
TEAL = RGBColor(0x1B, 0x7F, 0x79)
ORANGE = RGBColor(0xE0, 0x7A, 0x2F)
CRIMSON = RGBColor(0xB0, 0x3A, 0x48)
GREY = RGBColor(0x5A, 0x64, 0x6C)
LIGHT = RGBColor(0xF2, 0xF5, 0xF7)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)

W, H = 13.333, 7.5
FONT = "Calibri"

prs = Presentation()
prs.slide_width = Inches(W)
prs.slide_height = Inches(H)
BLANK = prs.slide_layouts[6]


# ----------------------------------------------------------------- helpers
def tb(slide, x, y, w, h, text="", size=16, bold=False, color=NAVY,
       align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, spacing=1.0, italic=False):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = 0
    tf.margin_top = tf.margin_bottom = 0
    p = tf.paragraphs[0]
    p.alignment = align
    p.line_spacing = spacing
    r = p.add_run()
    r.text = text
    r.font.size = Pt(size)
    r.font.bold = bold
    r.font.italic = italic
    r.font.color.rgb = color
    r.font.name = FONT
    return box


def bullets(slide, x, y, w, h, items, size=17, color=NAVY, spacing=1.12,
            bullet_color=TEAL, gap=10):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = 0
    tf.margin_top = tf.margin_bottom = 0
    for i, item in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.line_spacing = spacing
        p.space_after = Pt(gap)
        # bullet glyph
        b = p.add_run()
        b.text = "▸  "
        b.font.size = Pt(size)
        b.font.color.rgb = bullet_color
        b.font.bold = True
        b.font.name = FONT
        # support **bold** inside an item
        parts = item.split("**")
        for j, seg in enumerate(parts):
            if not seg:
                continue
            r = p.add_run()
            r.text = seg
            r.font.size = Pt(size)
            r.font.color.rgb = color
            r.font.name = FONT
            r.font.bold = (j % 2 == 1)
    return box


def base(title, section="", page=None, kicker=None):
    s = prs.slides.add_slide(BLANK)
    # accent bar down the left edge
    bar = s.shapes.add_shape(1, Inches(0), Inches(0), Inches(0.12), Inches(H))
    bar.fill.solid(); bar.fill.fore_color.rgb = TEAL
    bar.line.fill.background()
    bar.shadow.inherit = False

    if titla := title:
        tb(s, 0.62, 0.34, 10.4, 0.75, title, size=27, bold=True, color=NAVY)
    if section:
        tb(s, 10.6, 0.46, 2.2, 0.3, section.upper(), size=10.5, bold=True,
           color=TEAL, align=PP_ALIGN.RIGHT)
    # rule
    ln = s.shapes.add_shape(1, Inches(0.62), Inches(1.12), Inches(12.1), Emu(11430))
    ln.fill.solid(); ln.fill.fore_color.rgb = RGBColor(0xD5, 0xDB, 0xE0)
    ln.line.fill.background(); ln.shadow.inherit = False
    if page:
        tb(s, 12.1, 7.02, 0.7, 0.3, str(page), size=10, color=GREY, align=PP_ALIGN.RIGHT)
    if kicker:
        pass
    return s


def picture(slide, name, x, y, max_w, max_h):
    path = os.path.join(FIG, name)
    iw, ih = Image.open(path).size
    ratio = iw / ih
    w, h = max_w, max_w / ratio
    if h > max_h:
        h, w = max_h, max_h * ratio
    left = x + (max_w - w) / 2
    slide.shapes.add_picture(path, Inches(left), Inches(y), Inches(w), Inches(h))
    return w, h


def caption(slide, text, x=0.62, y=6.92, w=11.4, size=9.5):
    tb(slide, x, y, w, 0.3, text, size=size, color=GREY, italic=True)


def notes(slide, text):
    slide.notes_slide.notes_text_frame.text = text


def table(slide, x, y, w, header, rows, col_widths=None, size=13,
          header_size=12.5, row_h=0.36):
    n_rows, n_cols = len(rows) + 1, len(header)
    shape = slide.shapes.add_table(n_rows, n_cols, Inches(x), Inches(y),
                                   Inches(w), Inches(row_h * n_rows))
    t = shape.table
    t.first_row = True
    t.horz_banding = False
    if col_widths:
        total = sum(col_widths)
        for i, cw in enumerate(col_widths):
            t.columns[i].width = Inches(w * cw / total)
    for j, htxt in enumerate(header):
        cell = t.cell(0, j)
        cell.fill.solid(); cell.fill.fore_color.rgb = NAVY
        cell.margin_left = cell.margin_right = Inches(0.08)
        cell.vertical_anchor = MSO_ANCHOR.MIDDLE
        p = cell.text_frame.paragraphs[0]
        r = p.add_run(); r.text = htxt
        r.font.size = Pt(header_size); r.font.bold = True
        r.font.color.rgb = WHITE; r.font.name = FONT
    for i, row in enumerate(rows, start=1):
        for j, val in enumerate(row):
            cell = t.cell(i, j)
            cell.fill.solid()
            cell.fill.fore_color.rgb = WHITE if i % 2 else LIGHT
            cell.margin_left = cell.margin_right = Inches(0.08)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            p = cell.text_frame.paragraphs[0]
            r = p.add_run(); r.text = str(val)
            r.font.size = Pt(size); r.font.color.rgb = NAVY; r.font.name = FONT
    for row in t.rows:
        row.height = Inches(row_h)
    return shape


def stat(slide, x, y, w, value, label, color=TEAL, vsize=40):
    tb(slide, x, y, w, 0.7, value, size=vsize, bold=True, color=color)
    tb(slide, x, y + 0.62, w, 0.7, label, size=13, color=GREY)


# ======================================================================
# 1 — title
# ======================================================================
s = prs.slides.add_slide(BLANK)
bg = s.shapes.add_shape(1, Inches(0), Inches(0), Inches(W), Inches(H))
bg.fill.solid(); bg.fill.fore_color.rgb = NAVY
bg.line.fill.background(); bg.shadow.inherit = False
accent = s.shapes.add_shape(1, Inches(0.9), Inches(2.55), Inches(2.6), Emu(40000))
accent.fill.solid(); accent.fill.fore_color.rgb = ORANGE
accent.line.fill.background(); accent.shadow.inherit = False

tb(s, 0.9, 1.5, 11, 0.4, "BAIDS 1301  ·  NUMERICAL METHODS AND COMPUTATION  ·  GROUP 1",
   size=13, bold=True, color=RGBColor(0x8F, 0xC7, 0xC3))
tb(s, 0.9, 2.8, 11.4, 1.7, "The Collinear Housing Market", size=46, bold=True, color=WHITE)
tb(s, 0.9, 3.75, 11.4, 1.0,
   "Root-finding and linear systems on 1,000 house prices", size=22,
   color=RGBColor(0xC9, 0xD6, 0xDD))
tb(s, 0.9, 5.6, 11.4, 0.4,
   "[Member 1]   ·   [Member 2]   ·   [Member 3]   ·   [Member 4]",
   size=15, color=RGBColor(0x9A, 0xA8, 0xB2))
tb(s, 0.9, 6.1, 11.4, 0.4, "Faculty of Science and Technology  ·  December 2026",
   size=13, color=RGBColor(0x7C, 0x8B, 0x97))
notes(s, "Introduce the group briefly. One sentence: we were given a housing dataset and two "
         "numerical problems — find where profit is zero, and solve the regression system. "
         "Both turned out to be more interesting than the brief suggested.")

# ======================================================================
# 2 — the two questions
# ======================================================================
s = base("Two questions, one dataset", "Overview", 2)
tb(s, 0.62, 1.45, 12.1, 0.5,
   "1,000 houses  ·  8 features  ·  1 target (price)", size=15, color=GREY)
items = [
    ("A", "Where does profit reach zero?", "Root-finding — bisection, Newton, secant", TEAL),
    ("B", "What coefficients solve (XᵀX)β = Xᵀy?", "Direct and iterative linear solvers", ORANGE),
]
x = 0.62
for tag, q, sub, col in items:
    card = s.shapes.add_shape(1, Inches(x), Inches(2.15), Inches(5.85), Inches(2.35))
    card.fill.solid(); card.fill.fore_color.rgb = LIGHT
    card.line.color.rgb = RGBColor(0xDD, 0xE3, 0xE8)
    card.shadow.inherit = False
    tb(s, x + 0.35, 2.4, 0.8, 0.6, tag, size=34, bold=True, color=col)
    tb(s, x + 0.35, 3.15, 5.2, 0.8, q, size=21, bold=True, color=NAVY)
    tb(s, x + 0.35, 3.95, 5.2, 0.5, sub, size=13.5, color=GREY)
    x += 6.25

tb(s, 0.62, 5.0, 12.1, 0.45, "What the brief told us:", size=14, bold=True, color=GREY)
tb(s, 0.62, 5.45, 12.1, 1.2,
   "“Two features are nearly perfectly correlated, making XᵀX nearly singular, "
   "so naive elimination and the iterative solvers degrade.”", size=19, italic=True,
   color=CRIMSON, spacing=1.15)
tb(s, 0.62, 6.5, 12.1, 0.4, "We tested that claim. It is half right — and the half that is "
                            "wrong changes the remedy.", size=14, bold=True, color=NAVY)
notes(s, "Frame the talk: two technical questions, and one claim from the brief that we checked "
         "rather than assumed. Foreshadow the twist so the audience waits for part B.")

# ======================================================================
# 3 — profit curve
# ======================================================================
s = base("There is not one break-even size — there are two", "Part A · Root-finding", 3)
tb(s, 0.62, 1.4, 12.1, 0.45,
   "P(s) = −0.01 s² + 50 s − 30,000   ⟹   s* = 697.22  and  4,302.78 sq ft",
   size=19, bold=True, color=NAVY)
picture(s, "fig01_profit_curve.png", 0.62, 2.0, 12.1, 4.75)
caption(s, "Profit is a downward parabola: the firm loses money below 697 sq ft and above 4,303 sq ft.")
notes(s, "Start with the picture, not the algebra. Price rises with size, cost rises faster "
         "because of the s² term, so profit is a hill. We asked 'where is profit zero' and the "
         "answer is two sizes, not one. That single observation is the most useful business "
         "result in part A.")

# ======================================================================
# 4 — bracket trap + bisection
# ======================================================================
s = base("The bracket in the brief cannot work", "Part A · Bisection", 4)
tb(s, 0.62, 1.42, 5.8, 0.9, "P(0) = P(5,000) = −30,000", size=25, bold=True, color=CRIMSON)
tb(s, 0.62, 2.15, 5.7, 1.35,
   "Both ends are negative. Bisection needs a sign change, so it cannot even start. "
   "A correct routine must raise an error — not quietly return a number.",
   size=15.5, color=NAVY, spacing=1.15)
tb(s, 0.62, 3.72, 5.7, 0.35, "The fix", size=14, bold=True, color=TEAL)
tb(s, 0.62, 4.1, 5.7, 1.2,
   "Split at the turning point s = 2,500 (where P′(s) = 0) and solve on "
   "[0, 2500] and [2500, 5000]. Two roots, two brackets.",
   size=15.5, color=NAVY, spacing=1.15)
tb(s, 0.62, 5.45, 5.7, 0.9,
   "Bisection then halves the interval exactly —\nerror ≤ (b − a)/2ᵏ⁺¹, guaranteed.",
   size=14.5, color=GREY, spacing=1.2)
picture(s, "fig02b_bisection_steps.png", 6.5, 1.4, 6.3, 5.0)
caption(s, "Four bisection midpoints on the lower bracket. Each one halves the interval; "
           "30 steps reach 10⁻⁶ sq ft.")
notes(s, "This is the part we are proudest of. The brief hands us [0, 5000] and says apply "
         "bisection. Both endpoints give −30,000, so the assumption behind bisection is false. "
         "We show the check, we show the failure, and we fix it by splitting at the peak. "
         "This is what a numerical method is: it comes with conditions, and you must check them.")

# ======================================================================
# 5 — three methods
# ======================================================================
s = base("Same root, three speeds", "Part A · Comparison", 5)
picture(s, "fig03_convergence.png", 0.62, 1.45, 8.6, 5.0)
tb(s, 9.45, 1.7, 3.3, 4.6,
   "Bisection\n30 steps\ncertain, slow\n\nNewton\n4 steps\nquadratic\n\nSecant\n6 steps\nno derivative",
   size=15, color=NAVY, spacing=1.05)
caption(s, "Error on a log scale. A straight line means linear convergence; a plunge means quadratic.")
notes(s, "Read the picture left to right. Bisection crawls in a straight line on a log plot — "
         "that is linear convergence, and it takes 30 steps. Newton dives off a cliff: the "
         "number of correct digits doubles each step, so 4 steps. Secant sits between them at "
         "order 1.618, the golden ratio, and needs no derivative at all.")

# ======================================================================
# 6 — results table
# ======================================================================
s = base("The numbers behind that picture", "Part A · Results", 6)
T1 = R["part_a"]
table(s, 0.62, 1.55, 12.1,
      ["Method", "Iterations to 10⁻⁶", "Final |error|", "Observed order", "Theory"],
      [["Bisection", "30", "3.3×10⁻⁷", "1.00", "1  (linear)"],
       ["Newton–Raphson", "4", "1.1×10⁻¹³", "1.99", "2  (quadratic)"],
       ["Secant", "6", "1.1×10⁻¹³", "1.65", "1.618  (superlinear)"]],
      col_widths=[3.2, 2.6, 2.6, 2.4, 3.0], size=15, header_size=13, row_h=0.5)

tb(s, 0.62, 3.85, 5.8, 0.4, "Fewest iterations", size=13, bold=True, color=GREY)
tb(s, 0.62, 4.25, 5.8, 0.9, "Newton — 4", size=30, bold=True, color=ORANGE)
tb(s, 0.62, 5.0, 5.6, 1.0, "but only with a good start and a derivative", size=13.5, color=GREY)

tb(s, 6.9, 3.85, 5.8, 0.4, "Most robust", size=13, bold=True, color=GREY)
tb(s, 6.9, 4.25, 5.8, 0.9, "Bisection", size=30, bold=True, color=TEAL)
tb(s, 6.9, 5.0, 5.9, 1.0, "guaranteed to converge, cannot diverge, error bound known in advance",
   size=13.5, color=GREY)
tb(s, 0.62, 6.15, 12.1, 0.5,
   "Newton wins on speed, bisection wins on certainty — which is why real solvers run one inside the other.",
   size=15, bold=True, color=TEAL)
notes(s, "Observed orders match theory: 1.00, 1.99 and 1.65 against 1, 2 and 1.618. That "
         "agreement is the evidence that our implementations are correct, not just that they "
         "produced a plausible number. Conclusion: Newton if you can, bisection if you must.")

# ======================================================================
# 7 — Newton far away
# ======================================================================
s = base("Newton is fast locally — and fragile globally", "Part A · Failure mode", 7)
picture(s, "fig04_newton_far.png", 0.62, 1.4, 9.5, 4.9)
tb(s, 10.3, 1.6, 2.5, 4.8,
   "Start at the peak\n→ divide by zero\n\nStart near it\n→ s₁ ≈ −160,005\n\nStart far right\n→ wrong root",
   size=14, color=NAVY, spacing=1.1)
caption(s, "At s = 2,500 the derivative is zero and the method fails. At s = 2,490 it survives — "
           "but takes 12 steps instead of 4.")
notes(s, "This answers the brief's third question. If you start at the turning point, P′ is zero "
         "and the formula divides by zero — no answer. If you start just beside it, the first "
         "step flies 230 times the size of the root before crawling back. And starting far to the "
         "right converges to the other root. The starting guess decides which root you get.")

# ======================================================================
# 8 — the linear system
# ======================================================================
s = base("Part B: one small singular value, nine orders of magnitude", "Part B · Linear systems", 8)
tb(s, 0.62, 1.38, 12.1, 0.45,
   "X is 1,000 × 9   ·   system (XᵀX)β = Xᵀy   ·   κ(XᵀX) = 2.10 × 10⁹",
   size=18, bold=True, color=NAVY)
picture(s, "fig06_singular_values.png", 0.62, 1.95, 7.6, 4.8)
tb(s, 8.6, 2.0, 4.1, 4.6,
   "κ = σmax / σmin\n\nA factor of 45,847 in X becomes 2.1 × 10⁹ after squaring.\n\n"
   "At 16 digits of precision, about 9 are spent on the conditioning.",
   size=15, color=NAVY, spacing=1.2)
caption(s, "Singular values of the design matrix. The last one is tiny — that is the direction the data barely sees.")
notes(s, "Now the regression. We form XᵀX and Xᵀy as instructed. The condition number is 2.1 "
         "billion. If you have not met κ before: it is the multiplier between a relative error in "
         "the data and the relative error in the answer. Squaring the design's condition number "
         "is what turns a manageable 46,000 into 2.1 billion.")

# ======================================================================
# 9 — conditioning decomposition
# ======================================================================
s = base("The brief blamed collinearity. Mostly it is units.", "Part B · Diagnosis", 9)
picture(s, "fig07_conditioning.png", 0.62, 1.4, 8.2, 4.8)
tb(s, 9.1, 1.6, 3.6, 4.8,
   "raw → equilibrated\n÷ 560,000\n\ncast: sqft ≈ 2,000\ngarage ≈ 1.4\n\n"
   "equilibrated → standardised\n÷ 66  (VIF = 14.6)\n\ncollinearity is real,\nbut second-order",
   size=14, color=NAVY, spacing=1.1)
caption(s, "Same matrix, three preparations. Scale disparity costs five orders of magnitude; the collinear pair costs 66.")
notes(s, "This is the slide that changes the conclusion. The brief says collinearity makes the "
         "matrix nearly singular. Collinearity is real — VIF 14.6 — but it costs a factor of 66. "
         "The units cost 560,000. Square footage is measured in thousands, garage spaces in ones, "
         "and XᵀX is dominated by the largest column. The remedy is therefore standardisation "
         "first, regularisation second.")

# ======================================================================
# 10 — direct solvers
# ======================================================================
s = base("Three direct solvers, one answer", "Part B · Direct methods", 10)
table(s, 0.62, 1.55, 12.1,
      ["Method", "Relative error in β", "Residual"],
      [["Gaussian elimination, partial pivoting", "1.6 × 10⁻¹⁴", "2.9 × 10⁻¹⁶"],
       ["Gaussian elimination, no pivoting", "1.2 × 10⁻¹⁴", "2.0 × 10⁻¹⁶"],
       ["LU decomposition (Doolittle, PA = LU)", "7.6 × 10⁻¹⁴", "2.0 × 10⁻¹⁸"],
       ["np.linalg.solve (reference)", "—", "1.1 × 10⁻¹⁸"]],
      col_widths=[6.4, 3.2, 2.8], size=14.5, header_size=13, row_h=0.46)
tb(s, 0.62, 4.15, 12.1, 0.45, "They agree. But look at what that agreement does not mean.",
   size=19, bold=True, color=NAVY)
items = [
    "**No pivoting did not fail here.** Near-singular is not singular: the intercept column gives a healthy first pivot.",
    "**Single precision does fail.** The same algorithm in float32 loses five digits (error 1.4 × 10⁻⁵).",
    "**Sensitivity is the real problem.** A 10⁻⁸ nudge in the data moves β by 0.3 %.",
]
bullets(s, 0.62, 4.7, 12.1, 2.1, items, size=14.5, spacing=1.05, gap=7)
tb(s, 0.62, 6.2, 12.1, 0.5,
   "They agree with each other to 10⁻¹⁴ — but the answer is only good to about seven digits, "
   "because the data is.", size=14.5, bold=True, color=TEAL)
notes(s, "All three direct methods agree to about 10⁻¹⁴. We also ran elimination without pivoting "
         "and it did not blow up — we report that honestly, because the brief predicts it will. "
         "Near-singular is not singular. What does break is single precision, and what does hurt "
         "is sensitivity: change the data in the eighth decimal place and the coefficients move "
         "in the third.")

# ======================================================================
# 11 — iterative
# ======================================================================
s = base("Jacobi does not slow down — it explodes", "Part B · Iterative methods", 11)
picture(s, "fig09_iterative.png", 0.62, 1.45, 12.1, 4.9)
caption(s, "Relative residual per iteration. Jacobi's spectral radius is 6.78 > 1, so each step multiplies the error by 6.8.")
notes(s, "LIVE DEMO HERE. Run  python3 src/demo_part_b.py --slow  and talk over the Jacobi "
         "table: 6.7, 1.4e4, 2.0e8, 2.9e12 ... it overflows at iteration 171. Then say: "
         "Gauss–Seidel's spectral radius is 0.996, below one, so it converges — but barely, "
         "2,336 iterations. It is guaranteed to converge because the matrix is symmetric "
         "positive definite; Jacobi has no such guarantee. Keep the demo window running; you "
         "will refer back to it on slide 13.")

# ======================================================================
# 12 — residual vs error
# ======================================================================
s = base("A small residual is not a small error", "Part B · The trap", 12)
table(s, 0.62, 1.5, 12.1,
      ["Method", "ρ(B)", "Iterations", "Residual", "Error in β"],
      [["Jacobi", "6.776", "diverges", "—", "—"],
       ["Gauss–Seidel", "0.9958", "2,336", "1.0 × 10⁻⁸", "8.4 × 10⁻⁶"],
       ["SOR, ω = 1.2", "0.9935", "1,720", "1.0 × 10⁻⁸", "7.3 × 10⁻⁶"],
       ["SOR, ω = 1.6 (scan)", "0.9673", "472", "—", "—"],
       ["Gauss–Seidel, standardised", "0.9322", "180", "9.6 × 10⁻⁹", "—"]],
      col_widths=[4.6, 2.0, 2.2, 2.4, 2.6], size=13.5, header_size=12.5, row_h=0.42)

tb(s, 0.62, 4.45, 12.1, 0.4, "850×", size=40, bold=True, color=CRIMSON)
tb(s, 2.9, 4.62, 9.6, 1.0,
   "the coefficient error is 850 times larger than the residual suggests", size=17,
   color=NAVY)
items = [
    "We stop when the residual is small — but the error is κ times larger than the residual.",
    "SOR at ω = 1.2 saves 26 % over Gauss–Seidel; a scan shows ω ≈ 1.6 would save 80 %.",
]
bullets(s, 0.62, 5.55, 12.1, 1.3, items, size=14, spacing=1.05, gap=6)
notes(s, "Here is the trap. Both solvers reach a residual of 10⁻⁸, which looks excellent. But "
         "the answer is still wrong in the sixth digit: the error is 850 times bigger than the "
         "residual suggests. That ratio is exactly the condition number at work. Never trust a "
         "residual alone on an ill-conditioned system.")

# ======================================================================
# 13 — standardisation fixes it
# ======================================================================
s = base("Standardise, and the same methods behave", "Part B · The fix", 13)
picture(s, "fig13_std_iterative.png", 0.62, 1.45, 8.3, 4.9)
tb(s, 9.2, 1.7, 3.5, 4.6,
   "κ\n2.1 × 10⁹ → 57\n\nJacobi\ndiverges → 548\n\nGauss–Seidel\n2,336 → 180\n\n"
   "SOR 1.2\n1,720 → 129",
   size=15, color=NAVY, spacing=1.12)
caption(s, "Same data, same code. Only the scaling of the columns changed.")
notes(s, "This is the hopeful slide. Standardise the columns — subtract the mean, divide by the "
         "standard deviation — and κ drops from two billion to fifty-seven. Jacobi now converges "
         "in 548 steps instead of exploding. Gauss–Seidel goes from 2,336 to 180. Same data, same "
         "code, one preprocessing step.")

# ======================================================================
# 14 — why it hurts
# ======================================================================
s = base("Why near-singularity hurts both families of solver", "Part C · Synthesis", 14)
items = [
    "**Direct solvers:** the answer can be wrong by κ times the error in the data. Nine of the sixteen digits are spent on the conditioning.",
    "**Iterative solvers:** the convergence factor approaches 1 as κ grows, so iterations grow with κ — 2,336 here.",
    "**The stopping rule misleads:** we test the residual, which is κ times smaller than the error.",
    "**Statistics suffer too:** collinear coefficients trade off (r = −0.97) while predictions barely move.",
]
bullets(s, 0.62, 1.85, 12.1, 4.4, items, size=18.5, spacing=1.2, gap=18)
tb(s, 0.62, 6.05, 12.1, 0.7,
   "The model is fine. The individual coefficients are simply not separately identified.",
   size=17, bold=True, color=TEAL)
notes(s, "Pull the threads together. For direct solvers, κ is an error amplifier. For iterative "
         "solvers, it is a brake. For the stopping rule, it is a liar — small residual, large "
         "error. And statistically it means two features are carrying one story, so their "
         "coefficients can swap without changing the predictions. The model predicts well; the "
         "individual coefficients are not trustworthy on their own.")

# ======================================================================
# 15 — ridge
# ======================================================================
s = base("The fix: regularise on a standardised design", "Part C · Remedy", 15)
tb(s, 0.62, 1.4, 12.1, 0.5,
   "(XᵀX + λI) β = Xᵀy      ⟺      minimise ||Xβ − y||² + λ||β||²",
   size=20, bold=True, color=NAVY)
picture(s, "fig11_ridge_path.png", 0.62, 2.0, 8.0, 4.4)
tb(s, 8.9, 2.1, 3.8, 4.3,
   "λ ≈ 6.8 by 10-fold CV\n(one-standard-error rule)\n\n"
   "κ: 57 → 48\n\ncoefficient spread ↓ 15 %\n\nprediction cost: 2 %",
   size=14.5, color=NAVY, spacing=1.12)
caption(s, "Ridge does not simply shrink: it re-balances the collinear pair, then shrinks both toward zero.")
notes(s, "Ridge adds λ to the diagonal. Equivalently it adds a penalty for large coefficients to "
         "the least-squares objective. On the standardised design, cross-validation picks λ ≈ 6.8. "
         "The honest result: prediction is essentially unchanged — 2 % worse — because the data "
         "is clean and the model is correct. What improves is stability: κ falls, and the spread "
         "of the two collinear coefficients falls by about 15 %. Ridge buys stability, not accuracy.")

# ======================================================================
# 16 — bootstrap
# ======================================================================
s = base("Why one coefficient alone is not trustworthy", "Part C · Evidence", 16)
picture(s, "fig12_bootstrap.png", 0.62, 1.45, 7.0, 4.9)
tb(s, 7.9, 1.7, 4.8, 4.8,
   "400 resamples of the data.\n\nEach dot is one refitted model.\n\n"
   "The pair slides along a line: more weight on square footage means less on rooms, "
   "with almost identical predictions.\n\nRidge (teal) tightens that spread.",
   size=15, color=NAVY, spacing=1.2)
caption(s, "Bootstrap of the sq ft and rooms coefficients. Correlation −0.97.")
notes(s, "A picture is worth a thousand standard errors. We resampled the 1,000 houses 400 times "
         "and refitted. The two coefficients slide along a line — that is the collinearity. You "
         "cannot say 'a room is worth 9,441' with a straight face; you can only say the pair "
         "together is worth what it is worth. Ridge pulls the cloud in.")

# ======================================================================
# 17 — recommendations
# ======================================================================
s = base("What we would tell the analytics team", "Recommendations", 17)
items = [
    "**Check the bracket, and check for multiple roots.** The brief's [0, 5000] fails the sign test.",
    "**Newton when you can, bisection when you must.** Keep the guaranteed method as a fallback.",
    "**Standardise before forming XᵀX.** It removes five orders of magnitude of conditioning for free.",
    "**Solve least squares by QR or SVD in production** — never form XᵀX.",
    "**Tune ω empirically** (ω ≈ 1.6 here, not 1.2), or use conjugate gradients.",
    "**Report κ with every regression.** It tells the reader how many digits to believe.",
]
bullets(s, 0.62, 1.6, 12.1, 4.9, items, size=17.5, spacing=1.15, gap=14)
notes(s, "Close with the practical list. These are the six things we would change in the "
         "company's pipeline tomorrow. The last one is the habit that would have caught this "
         "problem before it cost anyone anything.")

# ======================================================================
# 18 — backup coefficients
# ======================================================================
s = base("Backup: we recovered the true coefficients", "Appendix", 18)
picture(s, "fig08_coefficients.png", 0.62, 1.45, 12.1, 4.9)
caption(s, "R² = 0.976 and all nine estimates sit within two standard errors of the generating values.")
notes(s, "Keep this in reserve. If someone asks whether the model is any good: R² is 0.976, and "
         "every coefficient is within two standard errors of the value used to generate the data. "
         "The regression is correct; the difficulty is conditioning and identification, not bias.")

# ======================================================================
# 19 — closing
# ======================================================================
s = prs.slides.add_slide(BLANK)
bg = s.shapes.add_shape(1, Inches(0), Inches(0), Inches(W), Inches(H))
bg.fill.solid(); bg.fill.fore_color.rgb = NAVY
bg.line.fill.background(); bg.shadow.inherit = False
tb(s, 0.9, 2.5, 11.5, 1.2, "Thank you — questions", size=44, bold=True, color=WHITE)
tb(s, 0.9, 3.75, 11.5, 0.6, "Group 1  ·  BAIDS 1301  ·  Numerical Methods and Computation",
   size=17, color=RGBColor(0x9A, 0xA8, 0xB2))
notes(s, "Pause here and invite questions. Each member has prepared for one area — see the "
         "Q&A sheet in the repository.")

out = os.path.join(OUT, "Group1_Presentation.pptx")
prs.save(out)
print("wrote", out, "with", len(prs.slides.__iter__.__self__._sldIdLst), "slides")
