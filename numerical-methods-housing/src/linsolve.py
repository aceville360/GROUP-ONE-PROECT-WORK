"""
Direct and iterative linear solvers implemented from scratch (Topic 3).

No np.linalg.solve is used here; numpy is used only for array storage and
elementary operations (mat-vec, slicing).  np.linalg.solve appears only in the
reference comparison inside the analysis scripts.
"""

from __future__ import annotations

import numpy as np


# =====================================================================
#  Direct methods
# =====================================================================
def gaussian_elimination(A_in, b_in, pivoting: bool = True, tol: float = 1e-14):
    """Solve A x = b by Gaussian elimination + back substitution.

    pivoting=False reproduces the naive textbook algorithm, which is exactly
    what fails on an ill-conditioned X^T X.
    Returns (x, info) where info holds pivot magnitudes and the growth factor.
    """
    A = np.array(A_in, dtype=float, copy=True)
    b = np.array(b_in, dtype=float, copy=True)
    n = A.shape[0]
    if A.shape != (n, n):
        raise ValueError("A must be square")
    if b.shape[0] != n:
        raise ValueError("b has incompatible length")

    pivots = []
    for k in range(n - 1):
        if pivoting:
            p = k + int(np.argmax(np.abs(A[k:, k])))
            if p != k:
                A[[k, p], :] = A[[p, k], :]
                b[[k, p]] = b[[p, k]]

        pivot = A[k, k]
        pivots.append(pivot)
        if abs(pivot) < tol:
            raise ZeroDivisionError(
                f"Zero/near-zero pivot {pivot:.3e} at column {k}: "
                "elimination cannot continue without pivoting."
            )

        factors = A[k + 1:, k] / pivot
        A[k + 1:, k:] -= np.outer(factors, A[k, k:])
        b[k + 1:] -= factors * b[k]

    if pivoting:
        p = n - 1 + int(np.argmax(np.abs(A[n - 1:, n - 1])))
        if p != n - 1:
            A[[n - 1, p], :] = A[[p, n - 1], :]
            b[[n - 1, p]] = b[[p, n - 1]]
    pivots.append(A[n - 1, n - 1])

    x = back_substitution(A, b)

    # growth factor: max |multiplier-produced entry| / max |original entry|
    growth = np.max(np.abs(A)) / max(np.max(np.abs(np.asarray(A_in, float))), 1e-300)
    return x, {"pivots": pivots, "min_abs_pivot": float(np.min(np.abs(pivots))),
               "growth": float(growth)}


def lu_decompose(A_in, pivoting: bool = True):
    """Doolittle LU with partial pivoting:  P A = L U.

    The pivot is chosen from the *partially eliminated* column, not from the
    original matrix — that is what makes partial pivoting actually do its job.
    Returns (L, U, perm) with A[perm] == L @ U, so solving A x = b becomes
    L y = b[perm] then U x = y.
    """
    A = np.array(A_in, dtype=float, copy=True)
    n = A.shape[0]
    L = np.eye(n)
    U = np.zeros((n, n))
    perm = np.arange(n)

    for k in range(n):
        if pivoting:
            p = k + int(np.argmax(np.abs(A[k:, k])))
            if p != k:
                A[[k, p], :] = A[[p, k], :]
                perm[[k, p]] = perm[[p, k]]
                L[[k, p], :k] = L[[p, k], :k]

        if A[k, k] == 0.0:
            raise ZeroDivisionError(f"Zero pivot at column {k}: matrix is singular.")

        U[k, k:] = A[k, k:]
        for i in range(k + 1, n):
            L[i, k] = A[i, k] / A[k, k]
        A[k + 1:, k:] -= np.outer(L[k + 1:, k], A[k, k:])

    return L, U, perm


def forward_substitution(L, b):
    """Solve L y = b for lower-triangular L with unit diagonal."""
    n = len(b)
    y = np.zeros(n, dtype=float)
    for i in range(n):
        y[i] = b[i] - sum(L[i, j] * y[j] for j in range(i))
    return y


def back_substitution(U, b):
    """Solve U x = b for upper-triangular U."""
    n = len(b)
    x = np.zeros(n, dtype=float)
    for i in range(n - 1, -1, -1):
        if U[i, i] == 0.0:
            raise ZeroDivisionError(f"Zero diagonal entry at row {i} in back substitution.")
        x[i] = (b[i] - sum(U[i, j] * x[j] for j in range(i + 1, n))) / U[i, i]
    return x


def lu_solve(A, b):
    """Solve A x = b using P A = L U."""
    L, U, perm = lu_decompose(A, pivoting=True)
    y = forward_substitution(L, np.asarray(b, float)[perm])
    return back_substitution(U, y), (L, U, perm)


# =====================================================================
#  Iterative methods
# =====================================================================
def _split(A):
    D = np.diag(np.diag(A))
    L = np.tril(A, -1)
    U = np.triu(A, 1)
    return D, L, U


def _iterate(A, b, x0, tol, max_iter, step, name):
    """Generic stationarity-driven iteration driver.

    Stops when the relative residual falls below tol, which is the standard
    stopping rule for iterative linear solvers.
    """
    b_norm = np.linalg.norm(b)
    x = np.array(x0, dtype=float, copy=True)
    history = []

    for k in range(1, max_iter + 1):
        x_new = step(x)
        resid = np.linalg.norm(b - A @ x_new) / b_norm
        history.append({"k": k, "residual": float(resid),
                        "err": float(np.linalg.norm(x_new - x))})
        if not np.all(np.isfinite(x_new)):
            return x_new, history, False, "Iteration diverged (non-finite values)."
        if resid < tol:
            return x_new, history, True, f"relative residual {resid:.2e} < {tol:g}"
        x = x_new

    return x, history, False, f"no convergence in {max_iter} iterations (residual {history[-1]['residual']:.2e})"


def jacobi(A, b, x0=None, tol=1e-8, max_iter=1000):
    """Jacobi: uses only the previous iterate, hence fully parallel."""
    A = np.asarray(A, float)
    b = np.asarray(b, float)
    n = len(b)
    d = np.diag(A)
    if np.any(d == 0.0):
        raise ZeroDivisionError("Jacobi requires non-zero diagonal entries.")
    if x0 is None:
        x0 = np.zeros(n)
    R = A - np.diag(d)

    def step(x):
        return (b - R @ x) / d

    return _iterate(A, b, x0, tol, max_iter, step, "Jacobi")


def gauss_seidel(A, b, x0=None, tol=1e-8, max_iter=1000):
    """Gauss-Seidel: uses updated values as soon as they are computed."""
    A = np.asarray(A, float)
    b = np.asarray(b, float)
    n = len(b)
    D, L, U = _split(A)
    if np.any(np.diag(A) == 0.0):
        raise ZeroDivisionError("Gauss-Seidel requires non-zero diagonal entries.")

    def step(x):
        x_new = x.copy()
        for i in range(n):
            x_new[i] = (b[i] - L[i, :] @ x_new - U[i, :] @ x) / A[i, i]
        return x_new

    if x0 is None:
        x0 = np.zeros(n)
    return _iterate(A, b, x0, tol, max_iter, step, "Gauss-Seidel")


def sor(A, b, omega=1.2, x0=None, tol=1e-8, max_iter=2000):
    """Successive Over-Relaxation, 0 < omega < 2 for SPD systems."""
    A = np.asarray(A, float)
    b = np.asarray(b, float)
    n = len(b)
    D, L, U = _split(A)
    if np.any(np.diag(A) == 0.0):
        raise ZeroDivisionError("SOR requires non-zero diagonal entries.")

    def step(x):
        x_new = x.copy()
        for i in range(n):
            gs = (b[i] - L[i, :] @ x_new - U[i, :] @ x) / A[i, i]
            x_new[i] = (1.0 - omega) * x[i] + omega * gs
        return x_new

    if x0 is None:
        x0 = np.zeros(n)
    return _iterate(A, b, x0, tol, max_iter, step, f"SOR (omega={omega})")


# =====================================================================
#  Diagnostics
# =====================================================================
def condition_number(A) -> float:
    """2-norm condition number  kappa = sigma_max / sigma_min."""
    s = np.linalg.svd(np.asarray(A, float), compute_uv=False)
    return float(s[0] / s[-1])


def relative_residual(A, x, b) -> float:
    return float(np.linalg.norm(b - A @ x) / np.linalg.norm(b))


def relative_error(x, x_ref) -> float:
    return float(np.linalg.norm(x - x_ref) / np.linalg.norm(x_ref))


def _solve_matrix(A, B):
    """Solve A X = B column by column with the same LU code path."""
    B = np.asarray(B, float)
    cols = [lu_solve(A, B[:, j])[0] for j in range(B.shape[1])]
    return np.column_stack(cols)


def spectral_radius(M) -> float:
    return float(np.max(np.abs(np.linalg.eigvals(np.asarray(M, float)))))


def iteration_matrix(A, method="jacobi", omega=1.2):
    """Return the iteration matrix whose spectral radius governs convergence."""
    A = np.asarray(A, float)
    D = np.diag(np.diag(A))
    L = np.tril(A, -1)
    U = np.triu(A, 1)
    if method == "jacobi":
        return -_solve_matrix(D, L + U)
    if method == "gs":
        return -_solve_matrix(D + L, U)
    if method == "sor":
        return _solve_matrix(D + omega * L, (1 - omega) * D - omega * U)
    raise ValueError(method)
