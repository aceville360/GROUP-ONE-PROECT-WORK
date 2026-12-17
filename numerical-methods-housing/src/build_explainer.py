"""
Build a 9-slide "morph sequence" that walks through Part B in order.

Everything is native PowerPoint shapes and text (no images), and every shape
that should move between slides keeps the same name on consecutive slides.
That is what makes PowerPoint's Morph transition — or Keynote's Magic Move —
interpolate instead of cutting.

    python3 src/build_explainer.py

Then in PowerPoint: select all slides > Transitions > Morph.
In Keynote: select all > Animate > Magic Move.
"""
from __future__ import annotations

import os

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Emu, Inches, Pt

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "build")

NAVY = RGBColor(0x12, 0x26, 0x3A)
TEAL = RGBColor(0x1B, 0x7F, 0x79)
AMBER = RGBColor(0xE0, 0x7A, 0x2F)
CRIMSON = RGBColor(0xB0, 0x3A, 0x48)
GREY = RGBColor(0x5A, 0x64, 0x6C)
LIGHT = RGBColor(0xEC, 0xF1, 0xF3)
RULE = RGBColor(0xD5, 0xDB, 0xE0)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
FONT = "Calibri"

prs = Presentation()
prs.slide_width = Inches(13.333)
prs.slide_height = Inches(7.5)
BLANK = prs.slide_layouts[6]


# ------------------------------------------------------------------ helpers
def _flat(shape):
    """Drop the theme style (which carries a drop shadow) and any effect."""
    style = shape._element.find(qn("p:style"))
    if style is not None:
        shape._element.remove(style)
    shape.shadow.inherit = False
    return shape



def start(headline, tag, note):
    s = prs.slides.add_slide(BLANK)

    bar = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0),
                             Inches(0.12), Inches(7.5))
    bar.fill.solid(); bar.fill.fore_color.rgb = TEAL
    bar.line.fill.background(); _flat(bar)
    bar.name = "edgebar"

    box = s.shapes.add_textbox(Inches(0.62), Inches(0.34), Inches(10.3), Inches(0.8))
    tf = box.text_frame; tf.word_wrap = True
    tf.margin_left = tf.margin_right = 0
    p = tf.paragraphs[0]
    r = p.add_run(); r.text = headline
    r.font.size = Pt(27); r.font.bold = True; r.font.color.rgb = NAVY
    r.font.name = FONT
    box.name = "headline"

    tag_box = s.shapes.add_textbox(Inches(10.6), Inches(0.46), Inches(2.2), Inches(0.3))
    tf = tag_box.text_frame; p = tf.paragraphs[0]; p.alignment = PP_ALIGN.RIGHT
    r = p.add_run(); r.text = tag.upper()
    r.font.size = Pt(10.5); r.font.bold = True; r.font.color.rgb = TEAL
    r.font.name = FONT
    tag_box.name = "sectiontag"

    rule = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.62), Inches(1.12),
                              Inches(12.1), Emu(11430))
    rule.fill.solid(); rule.fill.fore_color.rgb = RULE
    rule.line.fill.background(); _flat(rule)
    rule.name = "rule"

    s.notes_slide.notes_text_frame.text = note
    return s


def box(slide, sid, x, y, w, h, fill=None, text="", size=18, color=WHITE,
        bold=False, shape=MSO_SHAPE.ROUNDED_RECTANGLE, line=None, radius=0.08):
    shp = slide.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    if fill is None:
        shp.fill.background()
    else:
        shp.fill.solid(); shp.fill.fore_color.rgb = fill
    if line is None:
        shp.line.fill.background()
    else:
        shp.line.color.rgb = line; shp.line.width = Pt(1.5)
    _flat(shp)
    if shape == MSO_SHAPE.ROUNDED_RECTANGLE:
        try:
            shp.adjustments[0] = radius
        except (IndexError, Exception):
            pass
    if text:
        tf = shp.text_frame
        tf.word_wrap = True
        tf.margin_left = tf.margin_right = Inches(0.05)
        tf.margin_top = tf.margin_bottom = 0
        tf.vertical_anchor = MSO_ANCHOR.MIDDLE
        for i, line_text in enumerate(text.split("\n")):
            p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
            p.alignment = PP_ALIGN.CENTER
            r = p.add_run(); r.text = line_text
            r.font.size = Pt(size); r.font.bold = bold
            r.font.color.rgb = color; r.font.name = FONT
    shp.name = sid
    return shp


def label(slide, sid, x, y, w, h, text, size=15, color=NAVY, bold=False,
          align=PP_ALIGN.LEFT):
    box_ = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box_.text_frame; tf.word_wrap = True
    tf.margin_left = tf.margin_right = 0
    tf.margin_top = tf.margin_bottom = 0
    for i, line_text in enumerate(text.split("\n")):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        r = p.add_run(); r.text = line_text
        r.font.size = Pt(size); r.font.bold = bold
        r.font.color.rgb = color; r.font.name = FONT
    box_.name = sid
    return box_


def line(slide, sid, x1, y1, x2, y2, color=GREY, width=3.0, dash=False):
    ln = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1),
                                    Inches(x2), Inches(y2))
    ln.line.color.rgb = color
    ln.line.width = Pt(width)
    if dash:
        ln.line.dash_style = 4
    _flat(ln)
    ln.name = sid
    return ln


def polyline(slide, prefix, points, color, width=3.5):
    """A curve as a chain of segments; each segment keeps a stable name."""
    for i in range(len(points) - 1):
        (x1, y1), (x2, y2) = points[i], points[i + 1]
        line(slide, f"{prefix}{i+1}", x1, y1, x2, y2, color=color, width=width)


# ======================================================================
# 1 — the system
# ======================================================================
s = start("1,000 houses, 9 unknowns", "Part B · the system",
          "One thousand equations, nine unknowns. There is no exact answer — prices "
          "do not sit on a plane — so 'solve' means find the nine weights that "
          "minimise total squared error.")
box(s, "block", 1.55, 2.45, 10.2, 2.15, fill=NAVY,
    text="X   ·   1,000 rows × 9 columns", size=26, bold=True)
label(s, "cap", 1.55, 5.05, 10.2, 0.9,
      "price  ≈  intercept + w₁·sqft + w₂·rooms + … + w₈·garage",
      size=19, color=GREY, align=PP_ALIGN.CENTER)

# ======================================================================
# 2 — rectangle to square
# ======================================================================
s = start("You cannot invert a rectangle", "Part B · the system",
          "You cannot invert a thousand-by-nine matrix. X-transpose-X is nine by "
          "nine — square, and solvable. That is the whole reason we form it.")
box(s, "block", 0.95, 2.65, 5.9, 2.05, fill=NAVY,
    text="X   ·   1,000 × 9", size=21, bold=True)
box(s, "square", 7.65, 2.65, 2.45, 2.05, fill=TEAL,
    text="XᵀX\n9 × 9", size=21, bold=True)
label(s, "cap", 0.95, 5.0, 11.9, 0.9,
      "the normal equations:   (XᵀX) β = Xᵀy", size=22, color=NAVY,
      bold=True, align=PP_ALIGN.CENTER)
label(s, "sub", 0.95, 5.65, 11.9, 0.7,
      "square — and solvable", size=16, color=GREY, align=PP_ALIGN.CENTER)

# ======================================================================
# 3 — the condition number
# ======================================================================
s = start("The condition number is 2.10 × 10⁹", "Part B · conditioning",
          "Two point one billion. That is an error amplifier. Double precision "
          "carries sixteen digits, and this costs us about nine of them — so only "
          "six or seven are trustworthy.")
box(s, "block", 0.95, 1.55, 3.2, 1.15, fill=NAVY, text="X · 1,000 × 9", size=14)
box(s, "square", 4.35, 1.55, 1.45, 1.15, fill=TEAL, text="XᵀX", size=14, bold=True)
label(s, "kappa", 0.95, 3.15, 11.9, 1.5, "κ  =  2.10 × 10⁹",
      size=56, color=CRIMSON, bold=True)
label(s, "ksub", 0.95, 4.75, 11.9, 0.7,
      "log₁₀ κ ≈ 9.3      so about 9 of double precision's 16 digits are spent",
      size=19, color=NAVY)
label(s, "ksub2", 0.95, 5.45, 11.9, 0.7,
      "≈ 6–7 trustworthy digits in the coefficients", size=17, color=GREY)

# ======================================================================
# 4 — where the conditioning comes from
# ======================================================================
s = start("Most of it is units, not collinearity", "Part B · diagnosis",
          "The brief blames collinearity. We measured where it actually comes "
          "from. Just fixing the units removes five and a half orders of "
          "magnitude. Collinearity is worth 66.")
box(s, "block", 0.62, 0.55, 0.0, 0.0, fill=NAVY)          # exits, morph shrinks it
box(s, "square", 0.62, 0.55, 0.0, 0.0, fill=TEAL)
box(s, "b1", 1.5, 2.55, 1.55, 3.85, fill=CRIMSON)
box(s, "b2", 5.15, 4.35, 1.55, 2.05, fill=AMBER)
box(s, "b3", 8.8, 5.45, 1.55, 0.95, fill=TEAL)
label(s, "l1", 1.5, 1.95, 2.6, 0.5, "2.10 × 10⁹", size=20, color=CRIMSON, bold=True)
label(s, "l2", 5.15, 3.75, 2.6, 0.5, "3,750", size=20, color=AMBER, bold=True)
label(s, "l3", 8.8, 4.85, 2.6, 0.5, "57", size=20, color=TEAL, bold=True)
label(s, "n1", 3.35, 3.2, 2.4, 1.2, "raw", size=15, color=GREY)
label(s, "n2", 6.95, 4.3, 2.6, 1.2, "units fixed", size=15, color=GREY)
label(s, "n3", 10.6, 5.3, 2.6, 1.2, "collinearity\nalso fixed", size=15, color=GREY)
label(s, "d1", 1.5, 6.65, 12.0, 0.5,
      "÷ 560,000 from the units        ÷ 66 from the collinear pair",
      size=16, color=GREY)

# ======================================================================
# 5 — three solvers, one answer
# ======================================================================
s = start("Three direct solvers, one answer", "Part B · tasks 2 & 3",
          "Gaussian elimination with partial pivoting, LU, and LAPACK all land "
          "to about one part in ten to the thirteen. But agreement is not the same "
          "as accuracy.")
box(s, "c1", 1.3, 1.85, 3.2, 1.0, fill=LIGHT, line=RULE,
    text="Gauss + pivoting", size=15, color=NAVY, bold=True)
box(s, "c2", 1.3, 3.25, 3.2, 1.0, fill=LIGHT, line=RULE,
    text="LU (P A = L U)", size=15, color=NAVY, bold=True)
box(s, "c3", 1.3, 4.65, 3.2, 1.0, fill=LIGHT, line=RULE,
    text="np.linalg.solve", size=15, color=NAVY, bold=True)
for i, (y1, y2) in enumerate([(2.35, 3.5), (3.75, 3.5), (5.15, 3.5)], start=1):
    line(s, f"a{i}", 4.55, y1, 7.15, y2, color=GREY, width=2.5)
box(s, "target", 7.2, 2.95, 2.1, 1.15, fill=TEAL, text="same\nanswer", size=17,
    bold=True)
label(s, "agree", 9.6, 2.85, 3.4, 0.6, "10⁻¹³", size=30, color=TEAL, bold=True)
label(s, "agree2", 9.6, 3.5, 3.4, 1.2, "relative difference\nbetween methods", size=14,
      color=GREY)
label(s, "warn", 9.6, 4.9, 3.4, 1.2, "but only 7 digits\nare trustworthy", size=17,
      color=CRIMSON, bold=True)

# ======================================================================
# 6 — Jacobi diverges
# ======================================================================
s = start("Jacobi explodes. Gauss–Seidel limps.", "Part B · task 4",
          "Jacobi's spectral radius is 6.78, so each step multiplies the error by "
          "nearly seven: 6.7, then 1.4e4, then 2.0e8, then 2.9e12 — overflow at "
          "iteration 171. Gauss–Seidel converges, but needs 2,336 iterations.")
line(s, "axisx", 0.95, 5.9, 12.4, 5.9, color=RULE, width=2)
line(s, "axisy", 0.95, 1.85, 0.95, 5.9, color=RULE, width=2)
polyline(s, "js", [(1.3, 5.62), (2.4, 5.3), (3.3, 4.85), (4.1, 4.15),
                   (4.8, 3.25), (5.4, 2.4), (5.95, 1.9)], CRIMSON, width=4)
polyline(s, "gs", [(6.6, 5.62), (7.8, 4.4), (9.0, 3.7), (10.2, 3.25),
                   (11.4, 3.0), (12.2, 2.85)], TEAL, width=4)
label(s, "jl", 1.5, 1.35, 4.2, 0.5, "Jacobi   ρ = 6.78", size=19, color=CRIMSON,
      bold=True)
label(s, "gl", 8.3, 2.1, 4.2, 0.5, "Gauss–Seidel   ρ = 0.996", size=19, color=TEAL,
      bold=True)
label(s, "xlabel", 0.95, 6.15, 5.0, 0.5, "iteration  →", size=14, color=GREY)
label(s, "verdict", 6.6, 6.15, 5.9, 0.5, "diverges  vs  2,336 iterations", size=16,
      color=NAVY, bold=True)

# ======================================================================
# 7 — SOR
# ======================================================================
s = start("SOR at ω = 1.2 saves 26 %", "Part B · task 5",
          "SOR over-corrects the Gauss-Seidel step. At omega one point two we need "
          "1,720 iterations instead of 2,336. A scan shows 1.6 would need 472 — "
          "omega is a tuning parameter, not a constant.")
box(s, "h1", 1.6, 2.60, 2.0, 3.20, fill=CRIMSON)
box(s, "h2", 5.2, 3.44, 2.0, 2.36, fill=AMBER)
box(s, "h3", 8.8, 5.15, 2.0, 0.65, fill=TEAL)
label(s, "v1", 1.6, 2.00, 2.0, 0.5, "2,336", size=22, color=CRIMSON, bold=True,
      align=PP_ALIGN.CENTER)
label(s, "v2", 5.2, 2.84, 2.0, 0.5, "1,720", size=22, color=AMBER, bold=True,
      align=PP_ALIGN.CENTER)
label(s, "v3", 8.8, 4.55, 2.0, 0.5, "472", size=22, color=TEAL, bold=True,
      align=PP_ALIGN.CENTER)
label(s, "n1", 1.6, 5.95, 2.0, 0.6, "Gauss–Seidel", size=14, color=GREY,
      align=PP_ALIGN.CENTER)
label(s, "n2", 5.2, 5.95, 2.0, 0.6, "SOR ω = 1.2", size=14, color=GREY,
      align=PP_ALIGN.CENTER)
label(s, "n3", 8.8, 5.95, 2.0, 0.6, "SOR ω = 1.6", size=14, color=GREY,
      align=PP_ALIGN.CENTER)
label(s, "foot", 1.6, 6.55, 10.5, 0.6,
      "ω = 1.2 is the value the brief specifies;  ω = 1.6 is the value that works best",
      size=15, color=GREY)

# ======================================================================
# 8 — the trap
# ======================================================================
s = start("A small residual is not a small error", "Part B · the trap",
          "Gauss-Seidel reaches a residual of ten to the minus eight. Looks solved. "
          "But the coefficients are still wrong by eight times ten to the minus "
          "six — eight hundred and forty-six times larger.")
line(s, "track", 1.2, 4.1, 11.9, 4.1, color=RULE, width=3)
box(s, "dotA", 2.5, 3.75, 0.7, 0.7, fill=TEAL, shape=MSO_SHAPE.OVAL)
box(s, "dotB", 9.2, 3.75, 0.7, 0.7, fill=CRIMSON, shape=MSO_SHAPE.OVAL)
label(s, "la", 1.6, 2.55, 3.2, 0.9, "residual\n10⁻⁸", size=20, color=TEAL, bold=True)
label(s, "lb", 8.4, 2.55, 3.4, 0.9, "error\n8.4 × 10⁻⁶", size=20, color=CRIMSON,
      bold=True)
label(s, "ratio", 4.6, 4.75, 4.4, 0.9, "846 ×", size=44, color=NAVY, bold=True,
      align=PP_ALIGN.CENTER)
label(s, "ratio2", 4.1, 5.65, 5.4, 0.6, "the gap between them", size=15, color=GREY,
      align=PP_ALIGN.CENTER)

# ======================================================================
# 9 — the fix
# ======================================================================
s = start("Standardise, and everything settles", "Part B · the fix",
          "Standardise the columns and run the identical code. Kappa falls from two "
          "billion to fifty-seven. Jacobi converges in 548 iterations, "
          "Gauss-Seidel in 180, SOR in 129.")
box(s, "f1", 1.6, 2.60, 2.0, 3.20, fill=TEAL)
box(s, "f2", 5.2, 4.75, 2.0, 1.05, fill=TEAL)
box(s, "f3", 8.8, 5.05, 2.0, 0.75, fill=TEAL)
label(s, "v1", 1.6, 2.00, 2.0, 0.5, "548", size=22, color=TEAL, bold=True,
      align=PP_ALIGN.CENTER)
label(s, "v2", 5.2, 4.15, 2.0, 0.5, "180", size=22, color=TEAL, bold=True,
      align=PP_ALIGN.CENTER)
label(s, "v3", 8.8, 4.45, 2.0, 0.5, "129", size=22, color=TEAL, bold=True,
      align=PP_ALIGN.CENTER)
label(s, "n1", 1.6, 5.95, 2.0, 0.6, "Jacobi", size=14, color=GREY,
      align=PP_ALIGN.CENTER)
label(s, "n2", 5.2, 5.95, 2.0, 0.6, "Gauss–Seidel", size=14, color=GREY,
      align=PP_ALIGN.CENTER)
label(s, "n3", 8.8, 5.95, 2.0, 0.6, "SOR ω = 1.2", size=14, color=GREY,
      align=PP_ALIGN.CENTER)
label(s, "foot", 1.6, 6.55, 10.5, 0.6,
      "κ falls from 2.1 × 10⁹ to 57 — nothing about the algorithms changed, only the units",
      size=15, color=GREY)

out = os.path.join(OUT, "Group1_PartB_Explainer.pptx")
prs.save(out)
print("wrote", out, "with", len(prs.slides._sldIdLst), "slides")
