"""Sanity checks: our solvers vs numpy reference on well- and ill-conditioned systems."""
import numpy as np
import sys
sys.path.insert(0, "src")
from linsolve import (gaussian_elimination, lu_solve, jacobi, gauss_seidel, sor,
                      condition_number, spectral_radius, relative_residual,
                      iteration_matrix)

rng = np.random.default_rng(0)

# ---- well-conditioned random 5x5
A = rng.normal(size=(5, 5)) + 5 * np.eye(5)
b = rng.normal(size=5)
x_ref = np.linalg.solve(A, b)
for name, fn in [("gauss pivot", lambda: gaussian_elimination(A, b)[0]),
                 ("gauss naive", lambda: gaussian_elimination(A, b, pivoting=False)[0]),
                 ("lu", lambda: lu_solve(A, b)[0])]:
    x = fn()
    print(f"{name:12s} rel.err={np.linalg.norm(x-x_ref)/np.linalg.norm(x_ref):.2e}")

# ---- Hilbert 8 (classic ill-conditioned test)
n = 8
H = np.array([[1.0 / (i + j + 1) for j in range(n)] for i in range(n)])
bh = H @ np.ones(n)
print("cond(H8) =", condition_number(H))
for name, fn in [("gauss pivot", lambda: gaussian_elimination(H, bh)[0]),
                 ("gauss naive", lambda: gaussian_elimination(H, bh, pivoting=False)[0]),
                 ("lu", lambda: lu_solve(H, bh)[0])]:
    x = fn()
    print(f"{name:12s} max|x-1|={np.max(np.abs(x-1)):.2e} resid={relative_residual(H,x,bh):.2e}")

# ---- iterative on a nice SPD tridiagonal
n = 30
T = 2 * np.eye(n) - np.eye(n, k=1) - np.eye(n, k=-1)
bt = np.ones(n)
for name, fn in [("jacobi", lambda: jacobi(T, bt, tol=1e-8, max_iter=20000)),
                 ("gs", lambda: gauss_seidel(T, bt, tol=1e-8, max_iter=20000)),
                 ("sor1.2", lambda: sor(T, bt, 1.2, tol=1e-8, max_iter=20000))]:
    x, h, ok, msg = fn()
    print(f"{name:8s} ok={ok} iters={len(h)} resid={h[-1]['residual']:.2e} rho={spectral_radius(iteration_matrix(T, 'jacobi' if name=='jacobi' else ('gs' if name=='gs' else 'sor'), 1.2)):.4f}")

# ---- now the real X^T X
X = np.load("output/X.npy"); y = np.load("output/y.npy")
A2 = X.T @ X; b2 = X.T @ y
print("\ncond(A) =", condition_number(A2))
xg, info = gaussian_elimination(A2, b2)
print("gauss pivots: min|pivot|=", info["min_abs_pivot"], " growth=", info["growth"])
print("naive...")
A3 = A2 / 1e9; b3 = b2 / 1e9
try:
    xn, info2 = gaussian_elimination(A3, b3, pivoting=False)
    print("naive ran, min piv", info2["min_abs_pivot"], "rel err vs piv:",
          np.linalg.norm(xn - xg) / np.linalg.norm(xg))
except Exception as e:
    print("naive FAILED:", e)

print("rho_jacobi =", spectral_radius(iteration_matrix(A2, "jacobi")))
print("rho_gs     =", spectral_radius(iteration_matrix(A2, "gs")))
print("rho_sor1.2 =", spectral_radius(iteration_matrix(A2, "sor", 1.2)))
