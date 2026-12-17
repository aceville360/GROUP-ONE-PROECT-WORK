"""
LIVE DEMO for Part B — run this during the presentation.

    python3 src/demo_part_b.py          # instant
    python3 src/demo_part_b.py --slow   # pauses between lines, for the audience

It prints, in order:
  1. the size of the system and its condition number
  2. the three direct solvers, and how far apart they land
  3. Jacobi blowing up, in front of everyone
  4. Gauss-Seidel and SOR, with iteration counts
  5. the same two methods after standardising the columns

Total run time: about one second.
"""
from __future__ import annotations

import os
import sys
import time
import warnings

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from linsolve import (gaussian_elimination, lu_solve, jacobi, gauss_seidel,
                      sor, condition_number)

warnings.filterwarnings("ignore", category=RuntimeWarning)   # Jacobi overflows by design

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SLOW = "--slow" in sys.argv
PACE = 0.18 if SLOW else 0.0


def say(line=""):
    print(line)
    if PACE:
        time.sleep(PACE)


def rule(title):
    say("")
    say("─" * 66)
    say("  " + title)
    say("─" * 66)


# ---------------------------------------------------------------- the data
df = pd.read_csv(os.path.join(ROOT, "data", "housing.csv"))
FEATURES = ["sqft", "rooms", "age", "dist_city", "crime_rate",
            "school_rank", "lot_size", "garage"]
X = np.column_stack([np.ones(len(df))] + [df[f].to_numpy(float) for f in FEATURES])
y = df["price"].to_numpy(float)
A = X.T @ X
b = X.T @ y

say("BAIDS 1301 · Group 1 · Part B live demo")
say(f"{len(df):,} houses   ·   {X.shape[1]} unknowns (intercept + {len(FEATURES)} features)")

# ---------------------------------------------------------------- task 1
rule("TASK 1 — form X'X and X'y, then measure the conditioning")
say(f"X  has shape {X.shape}          X'X has shape {A.shape}          b has shape {b.shape}")
say(f"condition number of X'X :  kappa = {condition_number(A) / 1e9:.3f} × 10⁹")
say("")
say("  double precision carries about 16 digits")
say(f"  log10(kappa) = {np.log10(condition_number(A)):.1f} digits are spent on the conditioning")
say("  -> only about 6-7 digits of the answer can be trusted")
say("")
say("  ...and that is BEFORE the collinearity of sqft and rooms is even considered.")

# ---------------------------------------------------------------- tasks 2-3
rule("TASKS 2 & 3 — three direct solvers, and do their answers agree?")
ref = np.linalg.solve(A, b)
xg, _ = gaussian_elimination(A, b, pivoting=True)
xn, _ = gaussian_elimination(A, b, pivoting=False)
xl, _ = lu_solve(A, b)

say(f"{'method':46s}{'max |difference| vs reference':>32s}")
say(f"{'Gaussian elimination + partial pivoting':46s}{np.max(np.abs(xg - ref)):>32.2e}")
say(f"{'Gaussian elimination, no pivoting':46s}{np.max(np.abs(xn - ref)):>32.2e}")
say(f"{'LU decomposition (P A = L U)':46s}{np.max(np.abs(xl - ref)):>32.2e}")
say(f"{'np.linalg.solve (LAPACK, reference)':46s}{0.0:>32.2e}")
say("")
say("  They agree. Note what that does NOT mean:")
say("    * agreement says all three compute the SAME solution")
say("    * it does not say that solution is accurate to 15 digits")
say("")
say("  The coefficients they agree on:")
for name, value in zip(["intercept"] + FEATURES, ref):
    say(f"    {name:12s} {value:12.4f}")

# ---------------------------------------------------------------- task 4
rule("TASK 4 — Jacobi and Gauss-Seidel on the raw system")
say("Jacobi: watch the residual grow. Spectral radius is 6.78 > 1, so it must diverge.")
say(f"{'iteration':>10s}{'relative residual':>24s}")
xj, hj, okj, _ = jacobi(A, b, tol=1e-12, max_iter=200)
for k in [1, 5, 10, 15, 20, 25, 30]:
    if k <= len(hj) and hj[k - 1]["residual"] is not None:
        say(f"{k:>10d}{hj[k - 1]['residual']:>24.3e}")
    if PACE:
        time.sleep(0.15)
say("")
_finite = [v["residual"] for v in hj
           if v["residual"] is not None and np.isfinite(v["residual"])]
_first_inf = next((v["k"] for v in hj
                   if v["residual"] is None or not np.isfinite(v["residual"])), None)
say(f"  Jacobi never converged. Largest finite residual: {_finite[-1]:.1e}.")
if _first_inf:
    say(f"  At iteration {_first_inf} it overflowed to infinity — that is divergence,")
    say("  not slow convergence.")
say("")
say("Gauss-Seidel: same system, overlapping updates.")
xg_, hg, okg, _ = gauss_seidel(A, b, tol=1e-8, max_iter=20000)
say(f"  converged = {okg}   iterations = {len(hg):,}   final residual = {hg[-1]['residual']:.2e}")

# ---------------------------------------------------------------- task 5
rule("TASK 5 — SOR with omega = 1.2")
xs, hs, oks, _ = sor(A, b, 1.2, tol=1e-8, max_iter=20000)
say(f"  converged = {oks}   iterations = {len(hs):,}   final residual = {hs[-1]['residual']:.2e}")
say(f"  saving over Gauss-Seidel: {100 * (1 - len(hs) / len(hg)):.0f}%")
say("")
say("  A quick scan shows omega = 1.2 is not a good choice:")
for w in (1.0, 1.2, 1.4, 1.6, 1.8):
    _, h, _, _ = sor(A, b, w, tol=1e-8, max_iter=40000)
    say(f"    omega = {w:.1f}   ->   {len(h):,} iterations")

# ---------------------------------------------------------------- the trap
rule("THE TRAP — small residual, large error")
err = np.linalg.norm(xg_ - ref) / np.linalg.norm(ref)
say(f"  Gauss-Seidel reached residual      {hg[-1]['residual']:.2e}")
say(f"  but its coefficients are wrong by  {err:.2e}")
say(f"  ratio: the error is {err / hg[-1]['residual']:,.0f} times larger than the residual suggests")

# ---------------------------------------------------------------- the fix
rule("THE FIX — standardise the columns, run the same code again")
Xs = X.copy()
Xs[:, 1:] = (X[:, 1:] - X[:, 1:].mean(0)) / X[:, 1:].std(0, ddof=1)
As, bs = Xs.T @ Xs, Xs.T @ y
say(f"  condition number:  {condition_number(A) / 1e9:.3f} × 10⁹   ->   {condition_number(As):.1f}")
for label, fn in [("Jacobi", jacobi), ("Gauss-Seidel", gauss_seidel)]:
    _, h, ok, _ = fn(As, bs, tol=1e-8, max_iter=100000)
    was = "diverged" if label == "Jacobi" else f"{len(hg):,}"
    say(f"  {label:14s} {was:>10s}   ->   {len(h):,} iterations")
_, h, _, _ = sor(As, bs, 1.2, tol=1e-8, max_iter=100000)
say(f"  {'SOR 1.2':14s} {len(hs):>10,}   ->   {len(h):,} iterations")

say("")
say("Same data, same code. Only the units changed.")
say("")
