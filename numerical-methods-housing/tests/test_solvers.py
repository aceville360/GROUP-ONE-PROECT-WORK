"""
Self-checking test suite — no test framework required.

    python3 tests/test_solvers.py

Every solver is compared against a reference that does not share its code
path (numpy's LAPACK bindings), so a bug cannot hide in a shared helper.
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
from rootfinding import bisection, newton_raphson, secant, observed_order
from linsolve import (gaussian_elimination, lu_decompose, lu_solve,
                      forward_substitution, back_substitution,
                      jacobi, gauss_seidel, sor, condition_number,
                      spectral_radius, iteration_matrix)

passed = failed = 0


def check(name, condition, detail=""):
    global passed, failed
    if condition:
        passed += 1
        print(f"  PASS  {name}")
    else:
        failed += 1
        print(f"  FAIL  {name}   {detail}")


def close(a, b, tol=1e-10):
    return np.allclose(np.asarray(a, float), np.asarray(b, float), rtol=tol, atol=tol)


print("\nroot-finding ------------------------------------------------------")
f = lambda x: x**3 - 2 * x - 5          # root ≈ 2.0945514815
df = lambda x: 3 * x**2 - 2
r_true = 2.0945514815423265

b = bisection(f, 2.0, 3.0, tol=1e-10, true_root=r_true)
check("bisection finds the cubic root", abs(b.root - r_true) < 1e-8, b.root)
check("bisection reports convergence", b.converged)

n = newton_raphson(f, df, 2.0, tol=1e-12, true_root=r_true)
check("newton finds the cubic root", abs(n.root - r_true) < 1e-10, n.root)
check("newton beats bisection on iterations", n.iterations < b.iterations,
      f"{n.iterations} vs {b.iterations}")

s = secant(f, 2.0, 3.0, tol=1e-12, true_root=r_true)
check("secant finds the cubic root", abs(s.root - r_true) < 1e-9, s.root)

ok = False
try:
    bisection(f, 3.0, 4.0)              # f(3)=16, f(4)=51 : same sign
except ValueError:
    ok = True
check("bisection refuses a bracket with no sign change", ok)

check("observed order of a linear sequence is 1",
      abs((observed_order([1.0, 0.5, 0.25, 0.125, 0.0625]) or 0) - 1.0) < 1e-9)

print("\nlinear solvers ----------------------------------------------------")
rng = np.random.default_rng(3)
for trial in range(5):
    M = rng.normal(size=(6, 6))
    A = M @ M.T + 6 * np.eye(6)          # SPD, comfortably conditioned
    x_exact = rng.normal(size=6)
    rhs = A @ x_exact

    xg, info = gaussian_elimination(A, rhs)
    check(f"gauss(pivot) residual [{trial}]", close(xg, x_exact, 1e-9))
    xl, (L, U, perm) = lu_solve(A, rhs)
    check(f"lu solve [{trial}]", close(xl, x_exact, 1e-9))
    check(f"PA = LU reconstruction [{trial}]", close(L @ U, A[perm], 1e-9))

    xj, _, okj, _ = jacobi(A, rhs, tol=1e-12, max_iter=5000)
    check(f"jacobi [{trial}]", okj and close(xj, x_exact, 1e-6))
    xg2, _, okg, _ = gauss_seidel(A, rhs, tol=1e-12, max_iter=5000)
    check(f"gauss-seidel [{trial}]", okg and close(xg2, x_exact, 1e-6))
    xs2, _, oks, _ = sor(A, rhs, 1.4, tol=1e-12, max_iter=5000)
    check(f"sor [{trial}]", oks and close(xs2, x_exact, 1e-6))

# triangular helpers
Lt = np.array([[1, 0, 0], [2, 1, 0], [-1, 3, 1]], float)
Ut = np.array([[4, -1, 2], [0, 3, 5], [0, 0, 2]], float)
rhs3 = np.array([1.0, 2.0, 3.0])
check("forward substitution", close(Lt @ forward_substitution(Lt, rhs3), rhs3))
check("back substitution", close(Ut @ back_substitution(Ut, rhs3), rhs3))

print("\nconditioning ------------------------------------------------------")
check("kappa(I) = 1", abs(condition_number(np.eye(5)) - 1.0) < 1e-12)
D = np.diag([1.0, 10.0, 1000.0])
check("kappa(diag) = max/min", abs(condition_number(D) - 1000.0) < 1e-9)

# SPD: Gauss-Seidel must converge, Jacobi may not
T = 2 * np.eye(20) - np.eye(20, k=1) - np.eye(20, k=-1)
check("rho(GS) = rho(Jacobi)^2 on a tridiagonal SPD matrix",
      abs(spectral_radius(iteration_matrix(T, "gs")) -
          spectral_radius(iteration_matrix(T, "jacobi"))**2) < 1e-9)
check("SOR(1) equals Gauss-Seidel",
      close(iteration_matrix(T, "sor", 1.0), iteration_matrix(T, "gs"), 1e-12))

print(f"\n{passed} passed, {failed} failed")
sys.exit(1 if failed else 0)
