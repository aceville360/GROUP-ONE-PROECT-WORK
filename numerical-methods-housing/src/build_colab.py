"""
Build a single self-contained Google Colab notebook for Part B.

    python3 src/build_colab.py     ->  build/PartB_Group1.ipynb

The notebook carries its own solver implementations, so it runs in Colab with
nothing installed beyond numpy / pandas / matplotlib, and only housing.csv needs
to be uploaded.
"""
from __future__ import annotations

import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "build")
os.makedirs(OUT, exist_ok=True)

cells: list[dict] = []


def md(text: str) -> None:
    cells.append({"cell_type": "markdown", "metadata": {},
                  "source": text.strip("\n").splitlines(keepends=True)})


def code(text: str) -> None:
    cells.append({"cell_type": "code", "metadata": {}, "execution_count": None,
                  "outputs": [],
                  "source": text.strip("\n").splitlines(keepends=True)})


# ======================================================================
md(r"""
# Part B — Solving Systems of Linear Equations
### BAIDS 1301 · Numerical Methods and Computation · Group 1

**Run this top to bottom** (`Runtime → Run all`). It answers the five tasks in
order and prints every number you need for the presentation.

**Before you start:** upload `housing.csv` to this notebook
(folder icon on the left → upload, or just run the next cell — it will ask).

Everything below is implemented **from scratch**. `np.linalg.solve` appears once,
at the end of Task 2, and only as the reference solution the brief allows.

| Task | What it asks |
|---|---|
| 1 | Form XᵀX and Xᵀy, compute the condition number |
| 2 | Solve with Gaussian elimination + partial pivoting, LU, and np.linalg.solve |
| 3 | Compare the estimates — do they agree, and why? |
| 4 | Jacobi and Gauss–Seidel: converge? how many iterations? |
| 5 | SOR with ω = 1.2 — compare iteration counts |
""")

# ======================================================================
md("## Setup and data")
code(r"""
import os
import warnings

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

warnings.filterwarnings("ignore")          # Jacobi deliberately overflows later

FEATURES = ["sqft", "rooms", "age", "dist_city",
            "crime_rate", "school_rank", "lot_size", "garage"]

CANDIDATES = ["housing.csv", "data/housing.csv", "/content/housing.csv",
              "/content/drive/MyDrive/housing.csv"]
path = next((p for p in CANDIDATES if os.path.exists(p)), None)

if path is None:                           # running in Colab with no file yet
    from google.colab import files
    print("Please upload housing.csv")
    uploaded = files.upload()
    path = list(uploaded)[0]

df = pd.read_csv(path)

# Design matrix: a column of ones for the intercept, then the eight features
X = np.column_stack([np.ones(len(df))] + [df[f].to_numpy(float) for f in FEATURES])
y = df["price"].to_numpy(float)

print("Loaded:", path)
print(f"  {len(df):,} houses, {len(FEATURES)} features")
print(f"  X has shape {X.shape}   (1,000 rows x 9 columns)")
print(f"  y has shape {y.shape}")
display(df.head())
""")

# ======================================================================
md(r"""
## Task 1 — Form XᵀX and Xᵀy, and compute the condition number

We want nine numbers (an intercept plus one weight per feature) that predict
price. That is 1,000 equations in 9 unknowns, so there is no exact solution;
"solve" means **least squares**. The textbook route is the **normal equations**:

$$(X^TX)\,\beta = X^Ty$$

`XᵀX` is 9 × 9 — square, and therefore solvable. The **condition number** κ is
the factor by which a relative error in the data is amplified into a relative
error in the answer.
""")
code(r"""
A = X.T @ X          # 9 x 9
b = X.T @ y          # 9 x 1

sigma = np.linalg.svd(X, compute_uv=False)
eig = np.linalg.eigvalsh(A)

def condition_number(M):
    s = np.linalg.svd(M, compute_uv=False)
    return s[0] / s[-1]

kappa = condition_number(A)

print(f"X   shape : {X.shape}")
print(f"X'X shape : {A.shape}")
print(f"X'y shape : {b.shape}")
print()
print(f"singular values of X      : {np.round(sigma, 2)}")
print(f"kappa(X)   = sigma_max/sigma_min = {sigma[0]/sigma[-1]:,.0f}")
print(f"kappa(X'X) = kappa(X)^2          = {kappa:,.4e}")
print(f"  (check: smallest/largest eigenvalue of X'X -> {eig[-1]/eig[0]:,.4e})")
print()
print(f"double precision carries about 16 digits")
print(f"log10(kappa) = {np.log10(kappa):.1f}  ->  about {np.log10(kappa):.0f} digits are spent on conditioning")
print(f"so only about {16 - np.log10(kappa):.1f} digits of the answer are trustworthy")
print()
print(f"kappa * machine epsilon = {kappa * np.finfo(float).eps:.2e}")
print("   that is the relative accuracy we can expect, at best")

fig, ax = plt.subplots(figsize=(7.5, 3.6))
ax.bar(range(1, 10), sigma, color=["#12263A"] * 8 + ["#B03A48"])
ax.set_yscale("log")
ax.set_xlabel("index i")
ax.set_ylabel(r"singular value $\sigma_i$ of X")
ax.set_title("One direction in the data is almost invisible")
plt.tight_layout()
plt.show()
""")

# ======================================================================
md(r"""
## Task 2 — Three direct solvers

**Gaussian elimination with partial pivoting.** Eliminate one unknown at a time
from the equations below, then back-substitute. Before each division, swap in
the row with the largest absolute value in that column — you never divide by
something tiny, which is where rounding error explodes.

> The brief says *"naive Gaussian elimination with partial pivoting"*, which is
> contradictory: *naive* means no pivoting, and pivoting is the fix for naive.
> We implement **both** and report both.

**LU decomposition.** Same arithmetic, packaged: factor `P A = L U` once, then
each solve is two cheap triangular substitutions.

**np.linalg.solve.** LAPACK. Reference only, exactly as the brief allows.
""")
code(r"""
# ---------------------------------------------------------------- direct solvers
def gaussian_elimination(A_in, b_in, pivoting=True):
    A = np.array(A_in, float, copy=True)
    b = np.array(b_in, float, copy=True)
    n = A.shape[0]
    for k in range(n - 1):
        if pivoting:
            p = k + int(np.argmax(np.abs(A[k:, k])))
            if p != k:
                A[[k, p]] = A[[p, k]]
                b[[k, p]] = b[[p, k]]
        if A[k, k] == 0:
            raise ZeroDivisionError(f"zero pivot at column {k}")
        factors = A[k + 1:, k] / A[k, k]
        A[k + 1:, k:] -= np.outer(factors, A[k, k:])
        b[k + 1:] -= factors * b[k]
    return back_substitution(A, b)


def back_substitution(U, b):
    n = len(b)
    x = np.zeros(n)
    for i in range(n - 1, -1, -1):
        x[i] = (b[i] - U[i, i + 1:] @ x[i + 1:]) / U[i, i]
    return x


def lu_decompose(A_in):
    # Doolittle with partial pivoting: L, U, perm such that A[perm] = L @ U
    A = np.array(A_in, float, copy=True)
    n = A.shape[0]
    L = np.eye(n)
    U = np.zeros((n, n))
    perm = np.arange(n)
    for k in range(n):
        p = k + int(np.argmax(np.abs(A[k:, k])))   # pivot from the reduced column
        if p != k:
            A[[k, p]] = A[[p, k]]
            perm[[k, p]] = perm[[p, k]]
            L[[k, p], :k] = L[[p, k], :k]
        U[k, k:] = A[k, k:]
        for i in range(k + 1, n):
            L[i, k] = A[i, k] / A[k, k]
        A[k + 1:, k:] -= np.outer(L[k + 1:, k], A[k, k:])
    return L, U, perm


def forward_substitution(L, b):
    n = len(b)
    y = np.zeros(n)
    for i in range(n):
        y[i] = (b[i] - L[i, :i] @ y[:i]) / L[i, i]
    return y


def lu_solve(A, b):
    L, U, perm = lu_decompose(A)
    return back_substitution(U, forward_substitution(L, np.asarray(b, float)[perm])), (L, U, perm)


print("direct solvers defined")
""")
code(r"""
beta_ref = np.linalg.solve(A, b)                    # LAPACK, the reference
beta_piv = gaussian_elimination(A, b, pivoting=True)
beta_npv = gaussian_elimination(A, b, pivoting=False)
beta_lu, (L, U, perm) = lu_solve(A, b)

norm = np.linalg.norm(beta_ref)
print(f"{'method':42s}{'max |difference|':>18s}{'relative error':>18s}")
for name, x in [("Gaussian elimination + partial pivoting", beta_piv),
                ("Gaussian elimination, no pivoting", beta_npv),
                ("LU decomposition (P A = L U)", beta_lu),
                ("np.linalg.solve (LAPACK, reference)", beta_ref)]:
    rel = np.linalg.norm(x - beta_ref) / norm
    print(f"{name:42s}{np.max(np.abs(x - beta_ref)):>18.2e}{rel:>18.2e}")

print()
print(f"LU factorisation check: max|LU - PA| / max|A| = "
      f"{np.max(np.abs(L @ U - A[perm])) / np.max(np.abs(A)):.2e}")
print()
print("The coefficients all three agree on:")
for name, value in zip(["intercept"] + FEATURES, beta_ref):
    print(f"   {name:12s} {value:14,.4f}")
""")

# ======================================================================
md(r"""
## Task 3 — Do the estimates agree? If not, why?

**Yes — to about 10⁻⁹.** That looks like the end of the story, but the
interesting part is what it does *not* mean.

All three algorithms are **backward-stable**, so they compute the same solution.
But that solution is only right to about seven digits, because the *problem* is
ill-conditioned — three reliable witnesses agreeing on the same slightly-wrong
answer.

Two experiments prove it is the problem and not the code:
""")
code(r"""
# --- experiment 1: nudge the data in the 8th decimal place
rng = np.random.default_rng(7)
print("perturbing the right-hand side b:")
for eps in [1e-10, 1e-8, 1e-6]:
    db = rng.normal(size=len(b))
    db *= eps * np.linalg.norm(b) / np.linalg.norm(db)
    moved = gaussian_elimination(A, b + db)
    change = np.linalg.norm(moved - beta_ref) / np.linalg.norm(beta_ref)
    print(f"   ||db||/||b|| = {eps:.0e}   ->   ||dbeta||/||beta|| = {change:.2e}")

# --- experiment 2: same algorithm in single precision
beta32 = gaussian_elimination(A.astype(np.float32), b.astype(np.float32))
err32 = np.linalg.norm(beta32 - beta_ref) / np.linalg.norm(beta_ref)
print()
print(f"same algorithm in float32: relative error {err32:.2e}")
print(f"   (kappa * eps_32 = {condition_number(A) * np.finfo(np.float32).eps:.1f}, "
      f"so digits are being lost fast)")
""")

# ======================================================================
md(r"""
## Task 4 — Jacobi and Gauss–Seidel

Instead of eliminating, **iterate**: start with all weights zero and improve the
guess repeatedly.

* **Jacobi** — every unknown updates from *last round's* values. Fully parallel.
* **Gauss–Seidel** — updates in order, each using the *freshest* values.

Whether it converges is decided by the **spectral radius ρ** of the iteration
matrix: the factor by which the error is multiplied each step. ρ < 1 shrinks,
ρ > 1 grows.
""")
code(r"""
def _solve_matrix(M, B):
    # Solve M X = B column by column, reusing our own LU
    B = np.asarray(B, float)
    return np.column_stack([lu_solve(M, B[:, j])[0] for j in range(B.shape[1])])


def iteration_matrix(A, method="jacobi", omega=1.2):
    D = np.diag(np.diag(A))
    Lo = np.tril(A, -1)
    Uu = np.triu(A, 1)
    if method == "jacobi":
        return -_solve_matrix(D, Lo + Uu)
    if method == "gs":
        return -_solve_matrix(D + Lo, Uu)
    return _solve_matrix(D + omega * Lo, (1 - omega) * D - omega * Uu)


def spectral_radius(M):
    return float(np.max(np.abs(np.linalg.eigvals(M))))


def _iterate(A, b, step, tol, max_iter):
    x = np.zeros(len(b))
    b_norm = np.linalg.norm(b)
    history = []
    for k in range(1, max_iter + 1):
        x_new = step(x)
        resid = np.linalg.norm(b - A @ x_new) / b_norm
        history.append((k, resid))
        if not np.all(np.isfinite(x_new)):
            return x_new, history, False
        if resid < tol:
            return x_new, history, True
        x = x_new
    return x, history, False


def jacobi(A, b, tol=1e-8, max_iter=2000):
    d = np.diag(A)
    R = A - np.diag(d)
    return _iterate(A, b, lambda x: (b - R @ x) / d, tol, max_iter)


def gauss_seidel(A, b, tol=1e-8, max_iter=20000):
    D = np.diag(np.diag(A)); Lo = np.tril(A, -1); Uu = np.triu(A, 1)
    def step(x):
        xn = x.copy()
        for i in range(len(b)):
            xn[i] = (b[i] - Lo[i, :] @ xn - Uu[i, :] @ x) / A[i, i]
        return xn
    return _iterate(A, b, step, tol, max_iter)


def sor(A, b, omega=1.2, tol=1e-8, max_iter=20000):
    D = np.diag(np.diag(A)); Lo = np.tril(A, -1); Uu = np.triu(A, 1)
    def step(x):
        xn = x.copy()
        for i in range(len(b)):
            gs = (b[i] - Lo[i, :] @ xn - Uu[i, :] @ x) / A[i, i]
            xn[i] = (1 - omega) * x[i] + omega * gs
        return xn
    return _iterate(A, b, step, tol, max_iter)


print("iterative solvers defined")
""")
code(r"""
rho_j = spectral_radius(iteration_matrix(A, "jacobi"))
rho_g = spectral_radius(iteration_matrix(A, "gs"))
rho_s = spectral_radius(iteration_matrix(A, "sor", 1.2))
print(f"spectral radii on the raw system:  Jacobi {rho_j:.3f}   GS {rho_g:.4f}   SOR(1.2) {rho_s:.4f}")
print("Jacobi's rho is above 1, so it must diverge. Watch it happen:")
print()
print(f"{'iteration':>10s}{'relative residual':>24s}")
xj, hj, okj = jacobi(A, b, tol=1e-12, max_iter=200)
for k in [1, 5, 10, 15, 20, 25, 30]:
    if k <= len(hj):
        print(f"{k:>10d}{hj[k-1][1]:>24.3e}")
finite = [r for _, r in hj if np.isfinite(r)]
print(f"\n   never converged; largest finite residual {finite[-1]:.1e}, then overflow")

xg, hg, okg = gauss_seidel(A, b)
xs, hs, oks = sor(A, b, 1.2)
print(f"\nGauss-Seidel : converged={okg}  iterations={len(hg):,}  residual={hg[-1][1]:.2e}")
print(f"SOR w=1.2    : converged={oks}  iterations={len(hs):,}  residual={hs[-1][1]:.2e}")

fig, ax = plt.subplots(figsize=(8, 3.6))
for h, c, lab in [(hj, "#B03A48", "Jacobi"),
                  (hg, "#1B7F79", "Gauss-Seidel"),
                  (hs, "#E07A2F", "SOR 1.2")]:
    r = np.array([v for _, v in h], float)
    r[r <= 0] = np.nan
    ax.semilogy(np.arange(1, len(r) + 1), r, lw=2, color=c, label=lab)
ax.set_xlabel("iteration k"); ax.set_ylabel("relative residual")
ax.set_ylim(1e-9, 1e6); ax.legend()
ax.set_title("Jacobi diverges; the other two converge slowly")
plt.tight_layout(); plt.show()
""")

# ======================================================================
md(r"""
## Task 5 — SOR with ω = 1.2

Gauss–Seidel moves in the right direction but not far enough. **SOR
over-corrects** by a factor ω, where ω = 1 is exactly Gauss–Seidel and
0 < ω < 2 is required for convergence on a symmetric positive definite system.

Then the trap: at convergence the residual is 10⁻⁸, but the **coefficients are
still wrong by 8.4 × 10⁻⁶** — 846 times larger.
""")
code(r"""
print(f"{'omega':>8s}{'iterations':>14s}")
for w in [1.0, 1.2, 1.4, 1.6, 1.8]:
    _, h, ok = sor(A, b, w)
    print(f"{w:>8.1f}{len(h):>14,}")

print(f"\nsaving from omega = 1.2 : {100 * (1 - len(hs) / len(hg)):.0f}%")

err = np.linalg.norm(xg - beta_ref) / np.linalg.norm(beta_ref)
print(f"\nTHE TRAP")
print(f"   Gauss-Seidel residual      : {hg[-1][1]:.2e}")
print(f"   coefficient error          : {err:.2e}")
print(f"   ratio                      : {err / hg[-1][1]:,.0f}x")
print("   a small residual is not a small error")
""")

# ======================================================================
md(r"""
## The fix — standardise the columns

Nothing about the algorithms changes. The *problem* changes.
""")
code(r"""
Xs = X.copy()
Xs[:, 1:] = (X[:, 1:] - X[:, 1:].mean(0)) / X[:, 1:].std(0, ddof=1)
As, bs = Xs.T @ Xs, Xs.T @ y

print(f"condition number: {condition_number(A):.3g}  ->  {condition_number(As):.1f}")
print(f"Jacobi rho      : {spectral_radius(iteration_matrix(A, 'jacobi')):.3f}"
      f"  ->  {spectral_radius(iteration_matrix(As, 'jacobi')):.3f}")
print()

counts = {}
for label, fn in [("Jacobi", jacobi), ("Gauss-Seidel", gauss_seidel)]:
    _, h, ok = fn(As, bs, tol=1e-8, max_iter=100000)
    counts[label] = len(h)
    print(f"{label:14s} converged={ok}  iterations={len(h):,}")
_, h, ok = sor(As, bs, 1.2, tol=1e-8, max_iter=100000)
counts["SOR 1.2"] = len(h)
print(f"{'SOR 1.2':14s} converged={ok}  iterations={len(h):,}")

fig, ax = plt.subplots(figsize=(7.5, 3.4))
before = [0, len(hg), len(hs)]     # Jacobi had no count
after = [counts["Jacobi"], counts["Gauss-Seidel"], counts["SOR 1.2"]]
labels = ["Jacobi", "Gauss-Seidel", "SOR 1.2"]
xpos = np.arange(3); w = 0.38
ax.bar(xpos - w / 2, [max(b, 1) for b in before], w, color="#B03A48", label="raw")
ax.bar(xpos + w / 2, after, w, color="#1B7F79", label="standardised")
ax.set_xticks(xpos); ax.set_xticklabels(labels)
ax.set_ylabel("iterations (log)")
ax.set_yscale("log"); ax.legend()
ax.set_title("Same data, same code, only the units changed")
plt.tight_layout(); plt.show()
""")

# ======================================================================
md(r"""
## Live demo cell — run this during Q&A

One click, and Jacobi explodes in front of the marker.
""")
code(r"""
print("Jacobi on the raw normal equations:")
print(f"{'iteration':>10s}{'residual':>20s}")
_, h, ok = jacobi(A, b, tol=1e-14, max_iter=200)
for k in [1, 5, 10, 15, 20, 25, 30]:
    if k <= len(h):
        print(f"{k:>10d}{h[k-1][1]:>20.3e}")
print()
print("and after standardising:")
_, h2, ok2 = jacobi(As, bs, tol=1e-8, max_iter=100000)
print(f"   converged={ok2} in {len(h2):,} iterations")
""")

# ======================================================================
md(r"""
## Summary — the five answers to say out loud

1. **κ(XᵀX) = 2.10 × 10⁹.** About nine of double precision's sixteen digits go
   on conditioning, so only six or seven are trustworthy.
2. **All three direct solvers agree** to within 8 × 10⁻¹⁴ relative.
3. **They agree because the algorithms are stable — but agreement is not
   accuracy.** The answer is only good to ~7 digits because the data is
   ill-conditioned. A 10⁻⁸ nudge in the data moves β by 0.3 %; float32 loses
   five digits.
4. **Jacobi diverges** (ρ = 6.78 > 1). Gauss–Seidel converges in **2,336**
   iterations.
5. **SOR at ω = 1.2 needs 1,720** — 26 % fewer. A scan shows ω = 1.6 needs only
   472, so ω should be tuned, not assumed.

And the sentence that ties it together: **most of the ill-conditioning is unit
scaling, not collinearity** — κ falls from 2.10 × 10⁹ to 3,750 just by fixing
units, and to 57 by standardising. Standardising also makes Jacobi converge
(548 iterations) and cuts Gauss–Seidel to 180.
""")

# ======================================================================
notebook = {
    "cells": cells,
    "metadata": {
        "kernelspec": {"display_name": "Python 3", "language": "python",
                       "name": "python3"},
        "language_info": {"name": "python", "version": "3.10"},
        "colab": {"provenance": [], "toc_visible": True},
    },
    "nbformat": 4,
    "nbformat_minor": 0,
}

out = os.path.join(OUT, "PartB_Group1.ipynb")
with open(out, "w") as f:
    json.dump(notebook, f, indent=1)
print("wrote", out, "with", len(cells), "cells")
