# The Collinear Housing Market

**BAIDS 1301 — Numerical Methods and Computation · Group 1**

Root-finding and linear-system solvers, implemented from scratch, applied to a
1,000-house price dataset.

Everything here is reproducible from `data/housing.csv` alone.

---

## The five findings worth presenting

1. **The brief's bracket cannot work.** `P(0) = P(5000) = −30,000`, so bisection
   has no sign change to work with. The parabola has **two** break-even sizes
   (697.22 and 4,302.78 sq ft), and `[0, 5000]` straddles the maximum between them.
2. **Newton is 7× faster but fragile.** 4 iterations versus 30 for bisection —
   but start it at the turning point and it divides by zero; start it near the
   turning point and the first step flies to −160,005.
3. **The system is solvable, and all three direct methods agree** to ~10⁻¹⁴.
   Un-pivoted elimination did *not* fail on this data — near-singular is not singular.
4. **Jacobi diverges** (ρ = 6.78 > 1). Gauss–Seidel converges in 2,336 iterations;
   SOR at ω = 1.2 in 1,720. At convergence the residual is 10⁻⁸ but the coefficient
   error is 850× larger.
5. **Most of the ill-conditioning is unit scaling, not collinearity.** κ goes from
   2.10 × 10⁹ (raw) to 3,750 (columns equilibrated) to 57 (standardised).
   Standardising also makes Jacobi converge and cuts Gauss–Seidel to 180 iterations.

---

## Layout

```
data/            housing.csv, housing_meta.json, brief.pdf
src/
  rootfinding.py   bisection, Newton–Raphson, secant (+ convergence-order estimate)
  linsolve.py      Gauss (pivoted/unpivoted), LU, Jacobi, GS, SOR, κ, ρ(B)
  analysis.py      runs everything, writes output/results.json
  figures.py       builds figures/*.png
  build_report.py  builds the 2-page report (.docx)
  build_deck.py    builds the presentation (.pptx)
  demo_part_b.py   live demo for Part B (run with --slow on stage)
  build_explainer.py  builds the 9-slide Morph walkthrough of Part B
  build_colab.py   builds the self-contained Colab notebook for Part B
  sanity.py        quick manual comparison against numpy
  explore.py       first-pass data exploration
tests/
  test_solvers.py  43 self-checking assertions, no framework needed
figures/           13 charts used in the deck
output/results.json every number quoted anywhere
build/             the deliverables
docs/              study guide, script, Q&A preparation
```

## Reproduce

```bash
pip install numpy pandas matplotlib python-docx python-pptx pillow

python3 src/analysis.py        # ~2 s, writes output/results.json
python3 src/figures.py         # writes figures/*.png
python3 tests/test_solvers.py  # 43 checks, should end "43 passed, 0 failed"

# deliverables
python3 src/build_report.py    # build/Group1_Report.docx
python3 src/build_deck.py      # build/Group1_Presentation.pptx
```

The PDF is produced from the DOCX (so the two cannot disagree); any
Office/LibreOffice converter will do.

## Deliverables

| File | What it is |
|---|---|
| `build/Group1_Report.pdf` | 2-page written report — the submission copy |
| `build/Group1_Report.docx` | Same content, editable (add your names/IDs) |
| `build/Group1_Presentation.pptx` | 19-slide deck with speaker notes on every slide |
| `docs/01_START_HERE.md` | Plain-English walkthrough of the whole assignment |
| `docs/04_PART_B_GUIDE.md` | **Part B explained, task by task** |
| `docs/05_PART_B_SCRIPT.md` | **Word-for-word Part B script + cheat sheet** |
| `docs/06_PART_B_QA.md` | **20 Part B questions with answers** |
| `docs/07_PART_B_WORKED_STEPS.md` | **The arithmetic, step by step — board-ready** |
| `docs/02_PRESENTATION_SCRIPT.md` | Part A script (kept for the group) |
| `docs/03_QA_DEFENSE.md` | 22 general questions with answers |
| `build/PartB_Group1.ipynb` | **Self-contained Colab notebook: all five Part B tasks** |
| `build/Group1_PartB_Explainer.pptx` | 9-slide visual walkthrough of Part B, built for Morph |
| `src/demo_part_b.py` | Live demo: Jacobi diverging, then standardised |
| `output/demo_output.txt` | Saved transcript of the demo, as a fallback |

## A note on honesty

The brief states that collinearity makes `XᵀX` nearly singular and that naive
elimination and the iterative solvers therefore degrade. Two of those three
claims are not what the data shows:

* un-pivoted Gaussian elimination is stable here (it fails only in single
  precision, or on a differently ordered matrix);
* the dominant cause of ill-conditioning is the **scale of the units**
  (sq ft ≈ 2,000 against garage spaces ≈ 1.4), not the collinear pair;
* Jacobi *does* degrade — it diverges — so that part of the brief is right.

The report says this plainly and shows the evidence. Present it as "we tested
the assumption", never as "the brief is wrong".

## The Morph explainer

`build/Group1_PartB_Explainer.pptx` is a nine-slide sequence where each shape
keeps its name between slides, so PowerPoint's Morph transition (or Keynote's
Magic Move) interpolates position, size and colour instead of cutting.

Transitions are deliberately **not** baked in: python-pptx cannot author them
safely, and a malformed transition makes PowerPoint offer to repair the file.
Two clicks add them:

* **PowerPoint:** select all slides → Transitions → **Morph** → Apply To All.
* **Keynote:** select all → Animate → **Magic Move** → Apply.

Scenes, in order: (1) 1,000 houses × 9 unknowns → (2) the rectangle becomes a
9×9 square → (3) κ = 2.10 × 10⁹ → (4) the conditioning decomposition → (5) three
solvers, one answer → (6) Jacobi diverges → (7) SOR → (8) residual vs error
→ (9) standardised. Every number is real text from `output/results.json`.

## Using Colab (Part B)

`build/PartB_Group1.ipynb` is self-contained: it carries its own solvers, so
Colab needs nothing beyond numpy, pandas and matplotlib.

1. Go to **colab.research.google.com** → *File → Upload notebook* → choose
   `PartB_Group1.ipynb`.
2. **Runtime → Run all.**
3. When it asks, upload `housing.csv` (from `data/`). If the file is already in
   `/content`, it is picked up automatically.
4. Share with *Share → Anyone with the link → Viewer*, or submit the `.ipynb`
   file itself.

Every cell has been executed end to end, and the numbers match the report and
the slides exactly. The **live demo cell** at the bottom prints Jacobi diverging
in one click — that satisfies the brief's "live demo of at least one method"
with no terminal and no setup.
