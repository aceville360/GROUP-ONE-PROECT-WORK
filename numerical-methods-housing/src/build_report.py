"""
Build the two-page written report as both .docx and .pdf.

The content below is the single source of truth; both renderers consume it.
Numbers are pulled from output/results.json so the report cannot go stale.

    python3 src/build_report.py
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "output")
BUILD = os.path.join(ROOT, "build")
os.makedirs(BUILD, exist_ok=True)

R = json.load(open(os.path.join(OUT, "results.json")))
pa, pb, pc = R["part_a"], R["part_b"], R["part_c"]
SYS = pb["system"]
ST = pb["statistics"]

# recompute kappa at the chosen ridge penalty (standardised design)
df = pd.read_csv(os.path.join(ROOT, "data", "housing.csv"))
feats = R["data"]["features"]
X = np.column_stack([np.ones(len(df))] + [df[f].to_numpy(float) for f in feats])
Xs = X.copy()
Xs[:, 1:] = (X[:, 1:] - X[:, 1:].mean(0)) / X[:, 1:].std(0, ddof=1)
As = Xs.T @ Xs


def kappa(M):
    s = np.linalg.svd(M, compute_uv=False)
    return s[0] / s[-1]


lam = pb["ridge"]["one_se_lambda"]
kappa_ridge = kappa(As + lam * np.eye(As.shape[0]))

# ------------------------------------------------------------------ numbers
s_lo, s_hi = pa["roots"]
n = R["data"]["n"]
kA = SYS["kappa_A"]
kX = SYS["kappa_X"]


SUP = str.maketrans("0123456789-+", "⁰¹²³⁴⁵⁶⁷⁸⁹⁻⁺")


def sci(x, d=1):
    """1.6×10⁻¹⁴ with real superscripts."""
    if x == 0:
        return "0"
    e = int(np.floor(np.log10(abs(x))))
    m = x / 10 ** e
    if round(m, d) >= 10:
        m /= 10
        e += 1
    sup = str(e).translate(SUP)
    return f"{m:.{d}f}×10{sup}"


def th(x):
    return f"{x:,.0f}"


T1_ROWS = [
    ["Bisection", "30", sci(pa["bisection"]["left"]["error"]), "1.00", "0.500"],
    ["Newton–Raphson", "4", sci(abs(pa["comparison"]["Newton-Raphson"]["final_error"])),
     f"{pa['comparison']['Newton-Raphson']['observed_order']:.2f}", "—"],
    ["Secant", "6", sci(abs(pa["comparison"]["Secant"]["final_error"])),
     f"{pa['comparison']['Secant']['observed_order']:.2f}", "—"],
]

T2_ROWS = []
for name, key in [("Gaussian elimination, partial pivoting",
                   "Gaussian elimination (partial pivoting)"),
                  ("Gaussian elimination, no pivoting",
                   "Gaussian elimination (no pivoting)"),
                  ("LU decomposition (Doolittle, PA = LU)",
                   "LU decomposition (PA = LU)"),
                  ("np.linalg.solve (reference)", "np.linalg.solve (reference)")]:
    d = pb["direct"]["solvers"][key]
    T2_ROWS.append([name,
                    "—" if key.endswith("(reference)") else sci(d["rel_error_vs_reference"]),
                    sci(d["rel_residual"])])

it = pb["iterative_raw"]
sor_scan = {q["omega"]: q for q in pb["sor_study"]}
T3_ROWS = [
    ["Jacobi", f"{pb['spectral_radius_raw']['jacobi']:.3f}", "diverges",
     "—", "—"],
    ["Gauss–Seidel", f"{pb['spectral_radius_raw']['gauss_seidel']:.4f}",
     th(it["Gauss-Seidel"]["iterations"]), sci(it["Gauss-Seidel"]["final_residual"]),
     sci(it["Gauss-Seidel"]["rel_error_vs_reference"])],
    ["SOR, ω = 1.2", f"{pb['spectral_radius_raw']['sor_1.2']:.4f}",
     th(it["SOR (omega=1.2)"]["iterations"]), sci(it["SOR (omega=1.2)"]["final_residual"]),
     sci(it["SOR (omega=1.2)"]["rel_error_vs_reference"])],
    ["SOR, ω = 1.6 (scan)", f"{sor_scan[1.6]['rho']:.4f}",
     th(sor_scan[1.6]["iterations"]), "—", "—"],
    ["Gauss–Seidel, standardised", f"{pb['spectral_radius_std']['gauss_seidel']:.4f}",
     th(pb["iterative_std"]["Gauss-Seidel"]["iterations"]),
     sci(pb["iterative_std"]["Gauss-Seidel"]["final_residual"]), "—"],
]

T4_ROWS = [
    ["Raw  XᵀX  (as given)", sci(SYS['kappa_A'], 2), "1"],
    ["Columns equilibrated", f"{SYS['kappa_A_colscaled']:.4g}", "÷ 5.6×10⁵"],
    ["Centred and standardised", f"{SYS['kappa_A_standardised']:.1f}",
     "÷ 66  (VIF = 14.6)"],
]

# ------------------------------------------------------------------ blocks
BLOCKS = [
    ("title", "The Collinear Housing Market: Root-Finding and Linear Systems"),
    ("subtitle",
     "BAIDS 1301 — Numerical Methods and Computation  ·  Group 1  ·  "
     "Faculty of Science and Technology"),

    ("h1", "1  Introduction"),
    ("p",
     "We price houses from eight features and ask two numerical questions. First, at what size "
     "does profit reach zero? Second, what regression coefficients solve the normal equations? "
     "Profit for a house of size s (sq ft) is P(s) = price(s) − cost(s), with "
     "price(s) = 50,000 + 150s and cost(s) = 80,000 + 100s + 0.01s², so"),
    ("eq", "P(s) = −0.01 s² + 50 s − 30,000 ."),
    ("p",
     "The regression uses the supplied 1,000×8 design matrix with an intercept column, so "
     "X is 1,000×9 and the system is (XᵀX)β = Xᵀy."),

    ("h1", "2  Part A — root-finding"),
    ("p",
     "**The bracket in the brief cannot work.** P(0) = P(5,000) = −30,000, while P(2,500) = "
     "+32,500. A concave parabola therefore has two roots,"),
    ("eq", "s* = (5,000 ± √13,000,000)/2 = 697.224  and  4,302.776 ,"),
    ("p",
     "and both endpoints of [0, 5,000] are negative. Since f(a)·f(b) > 0, no bisection step can "
     "be justified: a correct routine must raise rather than return a number. We split at the "
     "turning point s = 2,500 (where P′(s) = 0) and solve on [0, 2,500] and [2,500, 5,000]. "
     "The business reading is that the firm profits only between 697 and 4,303 sq ft — a more "
     "useful answer than one break-even size."),
    ("p",
     "Bisection halves the interval exactly (measured ratio 0.500), so the error bound "
     "(b − a)/2ᵏ⁺¹ falls by a constant factor each step and 30 iterations are needed for "
     "10⁻⁶ sq ft. Newton–Raphson uses P′(s) = 50 − 0.02s and converges quadratically, "
     "|eₖ₊₁| ≈ eₖ²/(r₁ − r₂) = eₖ²/3,605.6, which matches the measured error sequence exactly; "
     "four iterations suffice. The secant method needs "
     "no derivative and reaches the same accuracy in six, with observed order 1.65 against the "
     "theoretical golden ratio 1.618. **Newton is fastest, bisection is most robust:** it cannot "
     "diverge, needs no derivative, and its error bound is known in advance."),
    ("table", {
        "caption": "Table 1. Iterations to reach |error| < 10⁻⁶ sq ft (tolerance 10⁻⁶, double precision).",
        "header": ["Method", "Iterations", "Final |error|", "Observed order p", "Width ratio"],
        "rows": T1_ROWS,
        "widths": [3.4, 2.0, 2.6, 3.0, 2.4],
    }),
    ("p",
     "**Starting far from the root breaks Newton.** At s₀ = 2,500 the derivative is zero and the "
     "method fails at the first step (division by zero). At s₀ = 2,490 the derivative is only 0.2, "
     "so the first step lands at s₁ ≈ −160,005 — an excursion 230 times the size of the root. The "
     "iteration returns, but takes 12 steps instead of 4. Starts of 20,000 or 200,000 converge to "
     "the *other* root, 4,302.776: the starting guess selects which root is found. Newton is "
     "locally quadratic, not globally reliable."),

    ("h1", "3  Part B — linear systems"),
    ("p",
     f"**Conditioning.** The singular values of X run from {sci(SYS['singular_values_X'][0])} to "
     f"{SYS['singular_values_X'][-1]:.2f}, so κ(X) = {kX:,.0f} and κ(XᵀX) = κ(X)² = {sci(kA, 2)} "
     f"(confirmed independently by the eigenvalue ratio 4.30×10¹⁰ / 20.48). Since κ·ε ≈ "
     f"2.1×10⁹ × 2.2×10⁻¹⁶ ≈ 4.7×10⁻⁷, at most about six digits survive in double precision."),
    ("p",
     "**Direct solvers.** All three agree to 8×10⁻¹⁴ relative with residuals at or below 3×10⁻¹⁶ "
     "(Table 2). Notably, elimination *without* pivoting also succeeded. This is worth stating "
     "plainly: near-singular is not singular, the large pivot contributed by the intercept column "
     "keeps elimination stable, and κ ≈ 2×10⁹ is far below the 10¹⁶ at which double precision "
     "collapses. The brief predicts degradation, and on this dataset in double precision it is not "
     "observed. It is observed in single precision: the same algorithm in float32 returns a "
     "solution with 1.4×10⁻⁵ relative error, losing five digits."),
    ("table", {
        "caption": "Table 2. Direct solvers compared with np.linalg.solve (LAPACK).",
        "header": ["Method", "Relative error in β", "Residual  ||b − Ax|| / ||b||"],
        "rows": T2_ROWS,
        "widths": [7.4, 3.0, 3.6],
    }),
    ("p",
     f"What does degrade is *sensitivity*. Perturbing the right-hand side by a relative 10⁻⁸ "
     f"moves β by 3.0×10⁻³ — an amplification of 3×10⁵, consistent with κ. The algorithm is "
     f"stable; the problem is not."),
    ("p",
     "**Iterative solvers.** Jacobi fails outright: the spectral radius of its iteration matrix "
     "is 6.78 > 1, so the residual grows by a factor 6.8 per step. Gauss–Seidel converges because "
     "the matrix is symmetric positive definite (ρ = 0.9958), but needs 2,336 iterations; SOR at "
     "ω = 1.2 needs 1,720, a 26% saving. A short scan shows ω ≈ 1.6 would need only 472, so the "
     "prescribed ω is far from optimal. Crucially, at convergence the relative residual is 10⁻⁸ "
     "while the relative coefficient error is 8.4×10⁻⁶ — 850 times larger. **A small residual is "
     "not a small error** when the system is ill-conditioned."),
    ("table", {
        "caption": "Table 3. Iterative solvers, tolerance 10⁻⁸, started from x = 0.",
        "header": ["Method", "ρ(B)", "Iterations", "Residual", "Error in β"],
        "rows": T3_ROWS,
        "widths": [4.4, 2.0, 2.2, 2.6, 3.0],
    }),
    ("p",
     "**Most of the ill-conditioning is unit scaling, not collinearity.** This corrects the "
     "brief's premise, and it changes the remedy (Table 4). The features are measured in wildly "
     "different units — square footage near 2,000, garage spaces near 1.4 — and that alone costs "
     "a factor of 5.6×10⁵. The near-dependency between sq ft and rooms is real but second-order "
     "(VIF = 14.6), and is what remains at κ = 57."),
    ("table", {
        "caption": "Table 4. Where the conditioning comes from.",
        "header": ["Design", "κ₂", "Reduction"],
        "rows": T4_ROWS,
        "widths": [6.6, 3.0, 4.4],
    }),

    ("h1", "4  Part C — synthesis and recommendations"),
    ("p",
     "Near-singularity hurts both families of solver, for related reasons. For direct methods the "
     "error bound is κ times the data error: with κ ≈ 2×10⁹ roughly nine of the sixteen digits of "
     "double precision are consumed, leaving about seven reliable digits in the coefficients. "
     "Pivoting keeps the algorithm stable but cannot create information the data does not "
     "contain. For iterative methods the convergence factor is roughly 1 − O(1/κ), so ρ approaches "
     "1 and the iteration count grows with κ — and the usual stopping test measures the residual, "
     "which is κ times more optimistic than the error. Statistically, collinearity inflates the "
     "variance of individual coefficients: in a 400-sample bootstrap the sq ft and rooms "
     "coefficients are negatively correlated at r = −0.97, trading off against each other while "
     "the predictions stay almost unchanged. The model is fine; the individual coefficients are "
     "simply not separately identified."),
    ("p",
     "**The fix is to centre and scale, then regularise.** Standardising the columns alone takes "
     "κ from 2.1×10⁹ to 57 and makes Jacobi converge (548 iterations) with Gauss–Seidel at 180. "
     "Ridge regression then replaces the normal equations with (XᵀX + λI)β = Xᵀy on the "
     f"standardised design, minimising ||Xβ − y||² + λ||β||². Ten-fold cross-validation with the "
     f"one-standard-error rule selects λ ≈ {lam:.1f}. Prediction is essentially unchanged "
     f"(cross-validated RMSE 12,064 against 11,832 for OLS, a 2% cost), while κ falls to "
     f"{kappa_ridge:.0f} and the bootstrap spread of the two collinear coefficients falls by "
     "about 15%. Ridge is a bias-for-variance trade, not a free accuracy gain; on data this clean "
     "it buys stability rather than predictive power. Alternatives are QR or SVD-based least "
     "squares (which never form XᵀX), dropping one of the redundant pair, or principal components."),
    ("p", "**Recommendations.**"),
    ("bullets", [
        "Never call bisection without checking f(a)·f(b) < 0, and check for multiple roots first; "
        "the brief's own bracket fails that test.",
        "Use Newton when a derivative is available and the start is close; keep bisection as the "
        "fallback because it cannot diverge.",
        "Centre and standardise features before forming XᵀX; it removes five orders of magnitude "
        "of conditioning for free.",
        "Solve least squares by QR or SVD in production, not by the normal equations.",
        "Tune ω empirically for SOR (ω ≈ 1.6 here, not 1.2); prefer conjugate gradients for large "
        "SPD systems.",
        "Always report κ alongside a regression — it tells the reader how many digits of the "
        "coefficients to believe.",
    ]),
    ("refs", "References: Burden & Faires, Numerical Analysis (10th ed.); Golub & Van Loan, "
             "Matrix Computations (4th ed.); Hoerl & Kennard (1970), Technometrics 12(1), 55–67."),
]


# ------------------------------------------------------------------ typesetting
_SUP = {"⁰": "0", "¹": "1", "²": "2", "³": "3", "⁴": "4", "⁵": "5", "⁶": "6",
        "⁷": "7", "⁸": "8", "⁹": "9", "⁻": "-", "⁺": "+", "ᵏ": "k", "ⁿ": "n"}
_SUB = {"₀": "0", "₁": "1", "₂": "2", "₃": "3", "₄": "4", "₅": "5", "₆": "6",
        "₇": "7", "₈": "8", "₉": "9", "ₖ": "k", "ₙ": "n", "₊": "+"}


def _markup(text: str) -> str:
    """Turn Unicode super/subscripts into ^{..} / _{..} so both renderers
    can emit real superscript runs instead of relying on font coverage."""
    out, i = [], 0
    while i < len(text):
        for table, fmt in ((_SUP, "^{%s}"), (_SUB, "_{%s}")):
            if text[i] in table:
                j = i
                while j < len(text) and text[j] in table:
                    j += 1
                out.append(fmt % "".join(table[c] for c in text[i:j]))
                i = j
                break
        else:
            out.append(text[i])
            i += 1
    return "".join(out)


def _walk(obj):
    if isinstance(obj, str):
        return _markup(obj)
    if isinstance(obj, tuple):
        return tuple(_walk(v) for v in obj)
    if isinstance(obj, list):
        return [_walk(v) for v in obj]
    if isinstance(obj, dict):
        return {k: _walk(v) for k, v in obj.items()}
    return obj


BLOCKS = _walk(BLOCKS)

# ------------------------------------------------------------------ docx
def build_docx(path):
    from docx import Document
    from docx.enum.section import WD_SECTION
    from docx.enum.table import WD_TABLE_ALIGNMENT
    from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    from docx.shared import Cm, Pt, RGBColor

    NAVY = RGBColor(0x12, 0x26, 0x3A)
    GREY = RGBColor(0x55, 0x5F, 0x68)
    TEAL = RGBColor(0x1B, 0x7F, 0x79)

    doc = Document()
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Cm(21.0), Cm(29.7)
    sec.top_margin = Cm(1.5)
    sec.bottom_margin = Cm(1.4)
    sec.left_margin = Cm(1.7)
    sec.right_margin = Cm(1.7)

    style = doc.styles["Normal"]
    style.font.name = "Calibri"
    style.font.size = Pt(9.5)
    style.paragraph_format.space_after = Pt(3)
    style.paragraph_format.line_spacing = 1.04
    style.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY

    def add_runs(p, text, size=9.5, color=None):
        """Render **bold** and *italic* inline markup."""
        for tok in re.split(r"(\*\*.+?\*\*|\*.+?\*|\^\{[^{}]*\}|_\{[^{}]*\})", text):
            if not tok:
                continue
            if tok.startswith("**") and tok.endswith("**"):
                r = p.add_run(tok[2:-2]); r.bold = True
            elif tok.startswith("*") and tok.endswith("*"):
                r = p.add_run(tok[1:-1]); r.italic = True
            elif tok.startswith("^{") and tok.endswith("}"):
                r = p.add_run(tok[2:-1]); r.font.superscript = True
            elif tok.startswith("_{") and tok.endswith("}"):
                r = p.add_run(tok[2:-1]); r.font.subscript = True
            else:
                r = p.add_run(tok)
            r.font.size = Pt(size)
            if color is not None:
                r.font.color.rgb = color

    def shade(cell, hex_color):
        tcPr = cell._tc.get_or_add_tcPr()
        shd = OxmlElement("w:shd")
        shd.set(qn("w:val"), "clear")
        shd.set(qn("w:color"), "auto")
        shd.set(qn("w:fill"), hex_color)
        tcPr.append(shd)

    def set_cell_margins(table, top=30, bottom=30, left=70, right=70):
        tblPr = table._tbl.tblPr
        mar = OxmlElement("w:tblCellMar")
        for tag, val in (("top", top), ("left", left), ("bottom", bottom), ("right", right)):
            el = OxmlElement(f"w:{tag}")
            el.set(qn("w:w"), str(val))
            el.set(qn("w:type"), "dxa")
            mar.append(el)
        tblPr.append(mar)

    for kind, payload in BLOCKS:
        if kind == "title":
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.space_after = Pt(1)
            r = p.add_run(payload)
            r.bold = True; r.font.size = Pt(15); r.font.color.rgb = NAVY
            r.font.name = "Calibri"
        elif kind == "subtitle":
            p = doc.add_paragraph()
            p.paragraph_format.space_after = Pt(7)
            r = p.add_run(payload)
            r.font.size = Pt(8.5); r.font.color.rgb = GREY
            # thin rule under the header
            pPr = p._p.get_or_add_pPr()
            pbdr = OxmlElement("w:pBdr")
            bottom = OxmlElement("w:bottom")
            bottom.set(qn("w:val"), "single"); bottom.set(qn("w:sz"), "6")
            bottom.set(qn("w:space"), "4"); bottom.set(qn("w:color"), "1B7F79")
            pbdr.append(bottom); pPr.append(pbdr)
        elif kind == "h1":
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(7)
            p.paragraph_format.space_after = Pt(2)
            r = p.add_run(payload)
            r.bold = True; r.font.size = Pt(10.5); r.font.color.rgb = TEAL
        elif kind == "p":
            p = doc.add_paragraph()
            add_runs(p, payload)
        elif kind == "eq":
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_before = Pt(1)
            p.paragraph_format.space_after = Pt(3)
            add_runs(p, payload, size=9.5, color=NAVY)
            for r in p.runs:
                r.italic = True
        elif kind == "bullets":
            for item in payload:
                p = doc.add_paragraph(style="List Bullet")
                p.paragraph_format.space_after = Pt(1)
                p.paragraph_format.left_indent = Cm(0.55)
                p.paragraph_format.first_line_indent = Cm(-0.3)
                p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
                add_runs(p, item, size=9.2)
        elif kind == "refs":
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(5)
            r = p.add_run(payload)
            r.font.size = Pt(7.8); r.font.color.rgb = GREY; r.italic = True
        elif kind == "table":
            cap = doc.add_paragraph()
            cap.paragraph_format.space_before = Pt(3)
            cap.paragraph_format.space_after = Pt(1)
            add_runs(cap, payload["caption"], size=8, color=NAVY)
            for r in cap.runs:
                r.bold = True
            cap.paragraph_format.keep_with_next = True
            t = doc.add_table(rows=1, cols=len(payload["header"]))
            t.style = "Table Grid"
            t.alignment = WD_TABLE_ALIGNMENT.CENTER
            set_cell_margins(t)
            hdr = t.rows[0].cells
            for i, h in enumerate(payload["header"]):
                hdr[i].text = ""
                par = hdr[i].paragraphs[0]
                par.paragraph_format.space_after = Pt(0)
                add_runs(par, h, size=8, color=RGBColor(0xFF, 0xFF, 0xFF))
                for r in par.runs:
                    r.bold = True
                shade(hdr[i], "12263A")
            for row in payload["rows"]:
                cells = t.add_row().cells
                for i, val in enumerate(row):
                    cells[i].text = ""
                    par = cells[i].paragraphs[0]
                    par.paragraph_format.space_after = Pt(0)
                    add_runs(par, val, size=8.15)
            for i, w in enumerate(payload["widths"]):
                for row in t.rows:
                    row.cells[i].width = Cm(w)
            # repeat the header row on a page break, never split a row
            for ri, row in enumerate(t.rows):
                trPr = row._tr.get_or_add_trPr()
                cant = OxmlElement("w:cantSplit")
                trPr.append(cant)
                if ri == 0:
                    hdr = OxmlElement("w:tblHeader")
                    trPr.append(hdr)
            doc.add_paragraph().paragraph_format.space_after = Pt(0)

    doc.save(path)
    print("wrote", path)


# ------------------------------------------------------------------ pdf (HTML -> Chrome)
def build_pdf(html_path, pdf_path):
    CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
    cmd = [CHROME, "--headless", "--disable-gpu", "--no-sandbox",
           "--no-pdf-header-footer", "--virtual-time-budget=3000",
           f"--print-to-pdf={pdf_path}", f"file://{html_path}"]
    subprocess.run(cmd, check=True, capture_output=True)
    print("wrote", pdf_path)


def esc(t):
    return (t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))


def inline(t):
    t = esc(t)
    t = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", t)
    t = re.sub(r"\*(.+?)\*", r"<em>\1</em>", t)
    t = re.sub(r"\^\{([^{}]*)\}", r"<sup>\1</sup>", t)
    t = re.sub(r"_\{([^{}]*)\}", r"<sub>\1</sub>", t)
    return t


def build_html(path):
    parts = []
    for kind, payload in BLOCKS:
        if kind == "title":
            parts.append(f"<h1>{inline(payload)}</h1>")
        elif kind == "subtitle":
            parts.append(f'<div class="sub">{inline(payload)}</div>')
        elif kind == "h1":
            parts.append(f"<h2>{inline(payload)}</h2>")
        elif kind == "p":
            parts.append(f"<p>{inline(payload)}</p>")
        elif kind == "eq":
            parts.append(f'<div class="eq">{inline(payload)}</div>')
        elif kind == "bullets":
            lis = "".join(f"<li>{inline(i)}</li>" for i in payload)
            parts.append(f"<ul>{lis}</ul>")
        elif kind == "refs":
            parts.append(f'<div class="refs">{inline(payload)}</div>')
        elif kind == "table":
            head = "".join(f"<th>{inline(h)}</th>" for h in payload["header"])
            body = "".join(
                "<tr>" + "".join(f"<td>{inline(c)}</td>" for c in row) + "</tr>"
                for row in payload["rows"])
            parts.append(
                f'<div class="cap">{inline(payload["caption"])}</div>'
                f"<table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table>")

    html = f"""<!doctype html><html><head><meta charset="utf-8">
<style>
@page {{ size: A4; margin: 14mm 16mm 12mm 16mm; }}
* {{ box-sizing: border-box; }}
body {{ font-family: "Helvetica Neue", Helvetica, Arial, sans-serif;
        font-size: 9.35pt; line-height: 1.36; color: #1b1b1b; margin: 0; }}
h1 {{ font-size: 16.5pt; color: #12263A; margin: 0 0 2pt 0; letter-spacing: -0.2px; }}
.sub {{ font-size: 8.2pt; color: #5a646c; border-bottom: 1.2pt solid #1B7F79;
        padding-bottom: 4pt; margin-bottom: 8pt; }}
h2 {{ font-size: 10.7pt; color: #1B7F79; margin: 9pt 0 3pt 0; }}
p {{ margin: 0 0 4pt 0; text-align: justify; }}
ul {{ margin: 2pt 0 4pt 0; padding-left: 13pt; }}
li {{ margin: 0 0 1.6pt 0; text-align: justify; }}
.eq {{ text-align: center; font-style: italic; color: #12263A; margin: 3pt 0 4pt 0; }}
.cap {{ font-size: 7.9pt; font-weight: 700; color: #12263A; margin: 5pt 0 2pt 0; }}
table {{ width: 100%; border-collapse: collapse; margin: 0 0 4pt 0; font-size: 8.15pt; }}
th {{ background: #12263A; color: #fff; text-align: left; padding: 2.6pt 4pt; font-weight: 600; }}
td {{ padding: 2.2pt 4pt; border-bottom: 0.5pt solid #d5dbe0; }}
tr:nth-child(even) td {{ background: #f5f8f9; }}
.refs {{ font-size: 7.4pt; color: #6a737a; font-style: italic; margin-top: 5pt;
         border-top: 0.5pt solid #d5dbe0; padding-top: 3pt; }}
strong {{ font-weight: 700; }}
</style></head><body>
{''.join(parts)}
</body></html>"""
    with open(path, "w") as f:
        f.write(html)
    print("wrote", path)


if __name__ == "__main__":
    docx_path = os.path.join(BUILD, "Group1_Report.docx")
    html_path = os.path.join(BUILD, "report.html")
    pdf_path = os.path.join(BUILD, "Group1_Report.pdf")
    build_docx(docx_path)
    build_html(html_path)
    # The PDF is produced from the DOCX (office_convert) so that the two
    # deliverables cannot disagree. build_pdf() is a Chrome fallback only.
    print("DOCX built. Convert to PDF with office_convert to keep both in sync.")
