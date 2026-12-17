"""
Root-finding methods implemented from scratch (Topic 2).

Every solver returns the full iteration history so that convergence can be
studied rather than merely asserted.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field


@dataclass
class RootResult:
    """Outcome of a root-finding run."""
    method: str
    root: float
    iterations: int
    converged: bool
    history: list = field(default_factory=list)   # list of dicts
    message: str = ""


# ---------------------------------------------------------------- bisection
def bisection(f, a: float, b: float, tol: float = 1e-8,
              max_iter: int = 200, true_root: float | None = None) -> RootResult:
    """Classic bisection. Requires f(a) and f(b) to have opposite signs."""
    fa, fb = f(a), f(b)
    if fa == 0.0:
        return RootResult("Bisection", a, 0, True, [])
    if fb == 0.0:
        return RootResult("Bisection", b, 0, True, [])
    if fa * fb > 0.0:
        raise ValueError(
            "Bisection needs a bracket where f changes sign: "
            f"f({a}) = {fa:.6g} and f({b}) = {fb:.6g} have the same sign."
        )

    history = []
    c = 0.5 * (a + b)
    for k in range(1, max_iter + 1):
        c = 0.5 * (a + b)
        fc = f(c)
        row = {
            "k": k, "a": a, "b": b, "x": c, "f(x)": fc,
            "width": b - a,
            "error": abs(c - true_root) if true_root is not None else float("nan"),
        }
        history.append(row)

        if fc == 0.0 or 0.5 * (b - a) < tol:
            break
        if fa * fc < 0.0:
            b, fb = c, fc
        else:
            a, fa = c, fc

    width = 0.5 * (b - a)
    return RootResult("Bisection", c, len(history), width < tol, history,
                      message=f"final half-width = {width:.3e}")


# ----------------------------------------------------------- Newton-Raphson
def newton_raphson(f, df, x0: float, tol: float = 1e-8, max_iter: int = 100,
                   true_root: float | None = None) -> RootResult:
    """Newton-Raphson: x_{k+1} = x_k - f(x_k)/f'(x_k)."""
    x = float(x0)
    history = []
    message = ""

    for k in range(1, max_iter + 1):
        fx = f(x)
        dfx = df(x)
        if dfx == 0.0:
            message = f"Zero derivative at x = {x:.6g}: Newton breaks down."
            history.append({"k": k, "x": x, "f(x)": fx, "f'(x)": dfx,
                            "step": float("nan"),
                            "error": abs(x - true_root) if true_root is not None else float("nan")})
            return RootResult("Newton-Raphson", x, len(history), False, history, message)

        step = fx / dfx
        x_new = x - step
        err = abs(x_new - true_root) if true_root is not None else float("nan")
        history.append({"k": k, "x": x, "f(x)": fx, "f'(x)": dfx,
                        "step": step, "x_next": x_new, "error": err})

        if abs(step) < tol or fx == 0.0:
            return RootResult("Newton-Raphson", x_new, len(history), True, history,
                              message=f"|step| = {abs(step):.3e}")
        if not math.isfinite(x_new):
            return RootResult("Newton-Raphson", x_new, len(history), False, history,
                              message="Iterate became non-finite (divergence).")
        x = x_new

    return RootResult("Newton-Raphson", x, len(history), False, history,
                      message="Maximum iterations reached without convergence.")


# ------------------------------------------------------------------- secant
def secant(f, x0: float, x1: float, tol: float = 1e-8, max_iter: int = 100,
           true_root: float | None = None) -> RootResult:
    """Secant: x_{k+1} = x_k - f(x_k)(x_k - x_{k-1}) / (f(x_k) - f(x_{k-1}))."""
    x_prev, x_curr = float(x0), float(x1)
    f_prev, f_curr = f(x_prev), f(x_curr)
    history = []

    for k in range(1, max_iter + 1):
        denom = f_curr - f_prev
        if denom == 0.0:
            return RootResult("Secant", x_curr, len(history), False, history,
                              message="Zero denominator: the two points have equal f values.")
        x_new = x_curr - f_curr * (x_curr - x_prev) / denom
        f_new = f(x_new)
        err = abs(x_new - true_root) if true_root is not None else float("nan")
        history.append({"k": k, "x": x_curr, "f(x)": f_curr, "x_next": x_new,
                        "step": x_new - x_curr, "error": err})

        if abs(x_new - x_curr) < tol or f_new == 0.0:
            return RootResult("Secant", x_new, len(history), True, history,
                              message=f"|step| = {abs(x_new - x_curr):.3e}")
        x_prev, f_prev = x_curr, f_curr
        x_curr, f_curr = x_new, f_new

    return RootResult("Secant", x_curr, len(history), False, history,
                      message="Maximum iterations reached without convergence.")


# ------------------------------------------------------- helper: order of convergence
def observed_order(errors, floor: float = 1e-11) -> float | None:
    """Estimate the convergence order p from successive errors.

    Uses  p ~ log(e_{k+1}/e_k) / log(e_k/e_{k-1})  for every strictly
    decreasing triple above the floating-point noise floor, and returns the
    median.  Without the floor, the last error is 0 or noise and the estimate
    is meaningless.
    """
    import statistics

    e = [x for x in errors if x is not None and math.isfinite(x) and x > floor]
    estimates = []
    for i in range(1, len(e) - 1):
        a, b, c = e[i - 1], e[i], e[i + 1]
        if a > b > c > 0.0:
            try:
                estimates.append(math.log(c / b) / math.log(b / a))
            except (ValueError, ZeroDivisionError):
                pass
    return float(statistics.median(estimates)) if estimates else None
