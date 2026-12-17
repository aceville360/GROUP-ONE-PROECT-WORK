"""
Master analysis for BAIDS 1301 Group 1 coursework.

Produces:
  output/results.json      every number quoted in the report and slides
  figures/*.png            all charts

Run:  python3 src/analysis.py
"""
from __future__ import annotations

import json
import os
import sys

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

sys.path.insert(0, os.path.dirname(__file__))
from rootfinding import bisection, newton_raphson, secant, observed_order
from linsolve import (gaussian_elimination, lu_solve, jacobi, gauss_seidel, sor,
                      condition_number, relative_residual, relative_error,
                      spectral_radius, iteration_matrix)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")
OUT = os.path.join(ROOT, "output")
FIG = os.path.join(ROOT, "figures")
os.makedirs(OUT, exist_ok=True)
os.makedirs(FIG, exist_ok=True)

# ----------------------------------------------------------------- style
NAVY = "#12263A"
TEAL = "#1B7F79"
ORANGE = "#E07A2F"
CRIMSON = "#B03A48"
SAND = "#D9C5A0"
GREY = "#8A9199"

plt.rcParams.update({
    "figure.dpi": 200, "savefig.dpi": 200,
    "font.family": "DejaVu Sans", "font.size": 11,
    "axes.titlesize": 13.5, "axes.titleweight": "bold",
    "axes.labelsize": 11.5, "axes.edgecolor": "#3A4651", "axes.linewidth": 1.0,
    "axes.grid": True, "grid.color": "#DDE3E8", "grid.linewidth": 0.8,
    "legend.frameon": False, "figure.facecolor": "white", "axes.facecolor": "white",
})


def save(fig, name):
    fig.savefig(os.path.join(FIG, name), bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print("  wrote", name)


results = {"part_a": {}, "part_b": {}, "part_c": {}}

# ======================================================================
#  DATA
# ======================================================================
df = pd.read_csv(os.path.join(DATA, "housing.csv"))
meta = json.load(open(os.path.join(DATA, "housing_meta.json")))
feats = meta["features"]
names = ["intercept"] + feats
true_beta = np.array([meta["true_coefficients"]["intercept"]] +
                     [meta["true_coefficients"][f] for f in feats])
X = np.column_stack([np.ones(len(df))] + [df[f].to_numpy(float) for f in feats])
y = df["price"].to_numpy(float)
n, p = X.shape

results["data"] = {
    "n": int(n), "p": int(p), "features": feats,
    "missing": int(df.isna().sum().sum()),
    "price_mean": float(y.mean()), "price_sd": float(y.std(ddof=1)),
    "corr_sqft_rooms": float(np.corrcoef(df.sqft, df.rooms)[0, 1]),
}

# ======================================================================
#  PART A — ROOT FINDING
# ======================================================================
A2, A1, A0 = -0.01, 50.0, -30000.0          # P(s) = -0.01 s^2 + 50 s - 30000


def profit(s):
    return A2 * s**2 + A1 * s + A0


def dprofit(s):
    return 2 * A2 * s + A1                   # 50 - 0.02 s


disc = A1**2 - 4 * A2 * A0
s1 = (-A1 + np.sqrt(disc)) / (2 * A2)
s2 = (-A1 - np.sqrt(disc)) / (2 * A2)
s_lo, s_hi = sorted([s1, s2])

print("\nPART A " + "-" * 60)
print(f"roots = {s_lo:.6f}, {s_hi:.6f}")
print(f"P(0)={profit(0):.1f}  P(2500)={profit(2500):.1f}  P(5000)={profit(5000):.1f}")

results["part_a"].update({
    "polynomial": {"a": A2, "b": A1, "c": A0}, "discriminant": float(disc),
    "roots": [float(s_lo), float(s_hi)],
    "P_at_0": float(profit(0)), "P_at_2500": float(profit(2500)),
    "P_at_5000": float(profit(5000)),
    "peak_s": 2500.0, "peak_P": float(profit(2500)),
})

# --- the bracket given in the brief cannot work
bracket_error = None
try:
    bisection(profit, 0.0, 5000.0, true_root=s_lo)
except ValueError as exc:
    bracket_error = str(exc)
results["part_a"]["bracket_0_5000_error"] = bracket_error
print("bracket [0,5000]:", bracket_error)

TOL = 1e-6
bis_lo = bisection(profit, 0.0, 2500.0, tol=TOL, true_root=s_lo)
bis_hi = bisection(profit, 2500.0, 5000.0, tol=TOL, true_root=s_hi)
results["part_a"]["bisection"] = {
    "left": {"root": float(bis_lo.root), "iters": bis_lo.iterations,
             "error": float(abs(bis_lo.root - s_lo))},
    "right": {"root": float(bis_hi.root), "iters": bis_hi.iterations,
              "error": float(abs(bis_hi.root - s_hi))},
}
_w = [h["width"] for h in bis_lo.history]
results["part_a"]["bisection_width_ratio"] = float(
    np.mean([_w[i + 1] / _w[i] for i in range(len(_w) - 1)]))
print(f"bisection left  root={bis_lo.root:.8f}  iters={bis_lo.iterations}  "
      f"width ratio={results['part_a']['bisection_width_ratio']:.4f}")
print(f"bisection right root={bis_hi.root:.8f}  iters={bis_hi.iterations}")

newton_good = newton_raphson(profit, dprofit, 0.0, tol=TOL, true_root=s_lo)
sec_good = secant(profit, 0.0, 1500.0, tol=TOL, true_root=s_lo)
print(f"newton  x0=0      root={newton_good.root:.8f}  iters={newton_good.iterations}")
print(f"secant (0,1500)   root={sec_good.root:.8f}  iters={sec_good.iterations}")

# Newton started far away / at the turning point
newton_far = {}
for x0 in [2490.0, 2500.0, 20000.0, 200000.0, -5000.0]:
    r = newton_raphson(profit, dprofit, x0, tol=TOL, true_root=None)
    newton_far[f"{x0:g}"] = {
        "converged": bool(r.converged), "root": float(r.root) if np.isfinite(r.root) else None,
        "which_root": ("left" if np.isfinite(r.root) and abs(r.root - s_lo) < abs(r.root - s_hi)
                       else "right") if np.isfinite(r.root) else None,
        "iters": r.iterations, "message": r.message,
        "path": [float(h["x"]) for h in r.history[:8]],
    }
    print(f"newton x0={x0:>8.0f}  -> {newton_far[f'{x0:g}']['message'][:60]}  "
          f"iters={r.iterations}")
results["part_a"]["newton_far"] = newton_far

# convergence comparison to a common accuracy of 1e-6
def iters_to_accuracy(history, key, target=1e-6):
    for h in history:
        e = h.get(key)
        if e is not None and np.isfinite(e) and e < target:
            return h["k"]
    return None


conv = {
    "Bisection": {"iters": iters_to_accuracy(bis_lo.history, "error"),
                  "errors": [h["error"] for h in bis_lo.history]},
    "Newton-Raphson": {"iters": iters_to_accuracy(newton_good.history, "error"),
                       "errors": [h["error"] for h in newton_good.history]},
    "Secant": {"iters": iters_to_accuracy(sec_good.history, "error"),
               "errors": [h["error"] for h in sec_good.history]},
}
for k, v in conv.items():
    v["observed_order"] = observed_order(v["errors"])
    v["final_error"] = v["errors"][-1] if v["errors"] else None
results["part_a"]["comparison"] = {
    k: {"iters_to_1e-6": v["iters"], "observed_order": v["observed_order"],
        "final_error": float(v["final_error"])} for k, v in conv.items()
}
print("\niterations to |error|<1e-6 :",
      {k: v["iters_to_1e-6"] for k, v in results["part_a"]["comparison"].items()})
print("observed order            :",
      {k: (round(v["observed_order"], 2) if v["observed_order"] else None)
       for k, v in results["part_a"]["comparison"].items()})

# ======================================================================
#  PART B — LINEAR SYSTEMS
# ======================================================================
print("\nPART B " + "-" * 60)

A = X.T @ X
rhs = X.T @ y
ev = np.linalg.eigvalsh(A)
sv = np.linalg.svd(X, compute_uv=False)
kappa = condition_number(A)

# column equilibration (scale only, no centring)
norms = np.sqrt((X**2).sum(axis=0))
Dinv = np.diag(1.0 / norms)
kappa_col = condition_number(Dinv @ A @ Dinv)

# standardisation (centre + scale)
mu_f = X[:, 1:].mean(axis=0)
sd_f = X[:, 1:].std(axis=0, ddof=1)
Xs = X.copy()
Xs[:, 1:] = (X[:, 1:] - mu_f) / sd_f
As, bs = Xs.T @ Xs, Xs.T @ y
kappa_std = condition_number(As)
R = np.corrcoef(X[:, 1:].T)
vif = 1.0 / (1.0 - R[0, 1] ** 2)

results["part_b"]["system"] = {
    "kappa_A": float(kappa),
    "kappa_X": float(sv.max() / sv.min()),
    "kappa_A_colscaled": float(kappa_col),
    "kappa_A_standardised": float(kappa_std),
    "VIF_sqft": float(vif),
    "eig_min": float(ev.min()), "eig_max": float(ev.max()),
    "singular_values_X": [float(v) for v in sv],
    "cond_number_equals_square": float((sv.max() / sv.min()) ** 2),
}
print(f"kappa(A) = {kappa:.4e}   kappa(X) = {sv.max()/sv.min():.4e}   "
      f"kappa(A) - kappa(X)^2 = {kappa - (sv.max()/sv.min())**2:.2e}")
print(f"kappa(A) column-scaled = {kappa_col:.4g}   standardised = {kappa_std:.4g}   VIF = {vif:.2f}")

# -------------------------------------------------- direct solvers
beta_ref = np.linalg.solve(A, rhs)
solvers = {}
xg, info_g = gaussian_elimination(A, rhs, pivoting=True)
xn, info_n = gaussian_elimination(A, rhs, pivoting=False)
xl, (L, U, perm) = lu_solve(A, rhs)

for label, x, extra in [
    ("Gaussian elimination (partial pivoting)", xg, info_g),
    ("Gaussian elimination (no pivoting)", xn, info_n),
    ("LU decomposition (PA = LU)", xl, {}),
    ("np.linalg.solve (reference)", beta_ref, {}),
]:
    solvers[label] = {
        "beta": [float(v) for v in x],
        "rel_error_vs_reference": float(relative_error(x, beta_ref)),
        "max_abs_coef_diff": float(np.max(np.abs(x - beta_ref))),
        "rel_residual": float(relative_residual(A, x, rhs)),
        **({"min_abs_pivot": float(extra["min_abs_pivot"]),
            "growth_factor": float(extra["growth"])} if extra else {}),
    }
    print(f"{label:42s} rel.err={solvers[label]['rel_error_vs_reference']:.2e}  "
          f"resid={solvers[label]['rel_residual']:.2e}")

results["part_b"]["direct"] = {
    "solvers": solvers,
    "reference_beta": [float(v) for v in beta_ref],
    "true_beta": [float(v) for v in true_beta],
}

# factorisation residual: L U vs P A
perm_pa = A[perm]
results["part_b"]["lu_factorisation_error"] = float(
    np.max(np.abs(L @ U - perm_pa)) / np.max(np.abs(perm_pa)))
print(f"max|LU - PA| / max|A| = {results['part_b']['lu_factorisation_error']:.2e}")

# ------------------------------------------- precision experiment
A32, b32 = A.astype(np.float32), rhs.astype(np.float32)
x32, _ = gaussian_elimination(A32, b32)
res32 = float(relative_error(x32.astype(float), beta_ref))
eps = np.finfo(float).eps
eps32 = np.finfo(np.float32).eps
results["part_b"]["precision"] = {
    "float32_rel_error": res32,
    "kappa_times_eps64": float(kappa * eps),
    "kappa_times_eps32": float(kappa * eps32),
    "digits_lost_64": float(np.log10(kappa * eps)),
    "digits_lost_32": float(np.log10(kappa * eps32)),
}
print(f"float32 solution error = {res32:.2e}   (kappa*eps32 = {kappa*eps32:.3g})")

# ------------------------------------------- perturbation sensitivity
rng = np.random.default_rng(7)
pert = []
for e in [1e-14, 1e-12, 1e-10, 1e-8, 1e-6, 1e-4]:
    db = rng.normal(size=p)
    db *= e * np.linalg.norm(rhs) / np.linalg.norm(db)
    xp = gaussian_elimination(A, rhs + db)[0]
    change = relative_error(xp, beta_ref)
    pert.append({"rel_b_change": float(e), "rel_x_change": float(change),
                 "amplification": float(change / e)})
    print(f"  d b/b={e:.0e} -> d x/x={change:.2e}   amplification={change/e:.1e}")
results["part_b"]["perturbation"] = pert

# ------------------------------------------- iterative methods
radii = {
    "jacobi": spectral_radius(iteration_matrix(A, "jacobi")),
    "gauss_seidel": spectral_radius(iteration_matrix(A, "gs")),
    "sor_1.2": spectral_radius(iteration_matrix(A, "sor", 1.2)),
}
results["part_b"]["spectral_radius_raw"] = {k: float(v) for k, v in radii.items()}
print("raw A: rho_J=%.4f  rho_GS=%.6f  rho_SOR(1.2)=%.6f" %
      (radii["jacobi"], radii["gauss_seidel"], radii["sor_1.2"]))

it = {}
xj, hj, okj, msgj = jacobi(A, rhs, tol=1e-8, max_iter=2000)
xg_, hg, okg, msgg = gauss_seidel(A, rhs, tol=1e-8, max_iter=20000)
xs_, hs, oks, msgs = sor(A, rhs, 1.2, tol=1e-8, max_iter=20000)
for label, x, h, ok, msg in [("Jacobi", xj, hj, okj, msgj),
                             ("Gauss-Seidel", xg_, hg, okg, msgg),
                             ("SOR (omega=1.2)", xs_, hs, oks, msgs)]:
    it[label] = {
        "converged": bool(ok), "iterations": len(h), "message": msg,
        "final_residual": (float(h[-1]["residual"])
                           if np.isfinite(h[-1]["residual"]) else None),
        "diverged_at": next((v["k"] for v in h if not np.isfinite(v["residual"])), None),
        "rel_error_vs_reference": float(relative_error(x, beta_ref)) if np.all(np.isfinite(x)) else None,
        "residual_history": [float(v["residual"]) if np.isfinite(v["residual"]) else None
                             for v in h[:600]],
    }
    print(f"{label:16s} converged={ok}  iters={len(h):5d}  "
          f"resid={h[-1]['residual']:.2e}  err={it[label]['rel_error_vs_reference']}  "
          f"diverged_at={it[label]['diverged_at']}")
results["part_b"]["iterative_raw"] = it

# SOR omega study
sor_study = []
for w in [0.8, 1.0, 1.2, 1.4, 1.6, 1.8, 1.9]:
    x_, h_, ok_, _ = sor(A, rhs, w, tol=1e-8, max_iter=40000)
    sor_study.append({"omega": w, "converged": bool(ok_), "iterations": len(h_),
                      "rho": float(spectral_radius(iteration_matrix(A, "sor", w)))})
    print(f"  SOR omega={w:.1f} rho={sor_study[-1]['rho']:.6f} iters={len(h_)}")
results["part_b"]["sor_study"] = sor_study

# ------------------------------------------- same methods, standardised system
radii_std = {
    "jacobi": spectral_radius(iteration_matrix(As, "jacobi")),
    "gauss_seidel": spectral_radius(iteration_matrix(As, "gs")),
    "sor_1.2": spectral_radius(iteration_matrix(As, "sor", 1.2)),
}
std_iter = {}
for label, fn in [("Jacobi", lambda: jacobi(As, bs, tol=1e-8, max_iter=100000)),
                  ("Gauss-Seidel", lambda: gauss_seidel(As, bs, tol=1e-8, max_iter=100000)),
                  ("SOR (omega=1.2)", lambda: sor(As, bs, 1.2, tol=1e-8, max_iter=100000))]:
    x_, h_, ok_, msg_ = fn()
    std_iter[label] = {"converged": bool(ok_), "iterations": len(h_),
                       "final_residual": float(h_[-1]["residual"])}
    print(f"standardised {label:16s} rho={radii_std[{'Jacobi':'jacobi','Gauss-Seidel':'gauss_seidel','SOR (omega=1.2)':'sor_1.2'}[label]]:.5f} "
          f"converged={ok_} iters={len(h_)}")
results["part_b"]["spectral_radius_std"] = {k: float(v) for k, v in radii_std.items()}
results["part_b"]["iterative_std"] = std_iter

# ------------------------------------------- statistics: standard errors
resid = y - X @ beta_ref
dof = n - p
s2 = float(resid @ resid / dof)
sigma = float(np.sqrt(s2))
cov = s2 * np.linalg.inv(A)
se = np.sqrt(np.diag(cov))
r2 = float(1 - (resid @ resid) / ((y - y.mean()) @ (y - y.mean())))
results["part_b"]["statistics"] = {
    "sigma": sigma, "R2": r2, "dof": int(dof),
    "se": [float(v) for v in se],
    "t_stat": [float(beta_ref[i] / se[i]) for i in range(p)],
    "z_score_vs_true": [float((beta_ref[i] - true_beta[i]) / se[i]) for i in range(p)],
    "names": names,
}
print(f"sigma={sigma:,.0f}  R2={r2:.4f}")
for i, nm in enumerate(names):
    print(f"  {nm:12s} beta={beta_ref[i]:11.3f} se={se[i]:9.3f} "
          f"true={true_beta[i]:10.1f}  (b-t)/se={(beta_ref[i]-true_beta[i])/se[i]:6.2f}")

# ------------------------------------------- ridge regression fix
# Ridge is fitted on the STANDARDISED design: the penalty is not scale-free,
# so penalising raw columns would punish "rooms" (coef ~ 9441) far harder
# than "sqft" (coef ~ 117) purely because of units.
lams = np.logspace(-4, 4, 49)
k_folds = 10
idx = rng.permutation(n)
folds = np.array_split(idx, k_folds)
cv_sse = np.zeros(len(lams))
for j, lam in enumerate(lams):
    sse = 0.0
    for f in folds:
        tr = np.setdiff1d(idx, f)
        A_tr = Xs[tr].T @ Xs[tr] + lam * np.eye(p)
        b_tr = Xs[tr].T @ y[tr]
        w = lu_solve(A_tr, b_tr)[0]
        sse += float(np.sum((y[f] - Xs[f] @ w) ** 2))
    cv_sse[j] = sse

cv_rmse = np.sqrt(cv_sse / n)
j_best = int(np.argmin(cv_rmse))
best_lam = float(lams[j_best])
# 1-standard-error rule: largest lambda whose CV error is within one SE of the best
se_cv = float(cv_rmse[j_best] / np.sqrt(2 * n))       # rough SE of an RMSE
within = np.where(cv_rmse <= cv_rmse[j_best] + se_cv)[0]
lam_1se = float(lams[within.max()])

ridge_info = {}
for lam in [1e-4, 1e-2, 1.0, 10.0, lam_1se, best_lam, 100.0]:
    w = lu_solve(As + lam * np.eye(p), bs)[0]
    ridge_info[f"{lam:.4g}"] = {
        "kappa": float(condition_number(As + lam * np.eye(p))),
        "sqft_std": float(w[1]), "rooms_std": float(w[2]),
    }

results["part_b"]["ridge"] = {
    "lambdas": [float(v) for v in lams],
    "cv_rmse": [float(v) for v in cv_rmse],
    "best_lambda": best_lam,
    "best_cv_rmse": float(cv_rmse[j_best]),
    "one_se_lambda": lam_1se,
    "ols_cv_rmse": float(cv_rmse[0]),
    "kappa_vs_lambda": [float(condition_number(As + lam * np.eye(p))) for lam in lams],
    "selected": ridge_info,
}
print(f"ridge CV: min at lambda={best_lam:.3g} (RMSE {cv_rmse[j_best]:,.0f}); "
      f"1-SE rule lambda={lam_1se:.3g} (RMSE {cv_rmse[within.max()]:,.0f}); "
      f"OLS RMSE {cv_rmse[0]:,.0f}")

# ------------------------------------------- bootstrap: coefficient trade-off
B = 400
boot_ols = np.empty((B, 2))
boot_ridge = np.empty((B, 2))
lam_boot = lam_1se if lam_1se > 0 else best_lam
for k in range(B):
    ii = rng.integers(0, n, n)
    Ak = Xs[ii].T @ Xs[ii]
    bk = Xs[ii].T @ y[ii]
    w_ols = lu_solve(Ak, bk)[0]
    w_rdg = lu_solve(Ak + lam_boot * np.eye(p), bk)[0]
    boot_ols[k] = w_ols[1:3]
    boot_ridge[k] = w_rdg[1:3]
results["part_b"]["bootstrap"] = {
    "lambda": lam_boot,
    "ols": boot_ols.tolist(), "ridge": boot_ridge.tolist(),
    "ols_sd": [float(boot_ols[:, 0].std()), float(boot_ols[:, 1].std())],
    "ridge_sd": [float(boot_ridge[:, 0].std()), float(boot_ridge[:, 1].std())],
    "ols_corr": float(np.corrcoef(boot_ols.T)[0, 1]),
    "ridge_corr": float(np.corrcoef(boot_ridge.T)[0, 1]),
}
print(f"bootstrap sd (sqft_std, rooms_std): OLS={results['part_b']['bootstrap']['ols_sd']}, "
      f"ridge={results['part_b']['bootstrap']['ridge_sd']}")
print(f"bootstrap corr: OLS={results['part_b']['bootstrap']['ols_corr']:.3f} "
      f"ridge={results['part_b']['bootstrap']['ridge_corr']:.3f}")

# ======================================================================
#  PART C — SYNTHESIS NUMBERS
# ======================================================================
results["part_c"] = {
    "kappa": float(kappa),
    "kappa_over_1000": float(kappa / 1000),
    "digits_lost": float(np.log10(kappa)),
    "amplification_bound_1e8": float(kappa * 1e-8),
    "measured_amplification_1e8": float([q for q in pert if q["rel_b_change"] == 1e-8][0]["amplification"]),
    "gs_iterations": it["Gauss-Seidel"]["iterations"],
    "sor_iterations": it["SOR (omega=1.2)"]["iterations"],
    "jacobi_rho": float(radii["jacobi"]),
    "residual_vs_error_ratio": float(it["Gauss-Seidel"]["rel_error_vs_reference"] /
                                     it["Gauss-Seidel"]["final_residual"]),
}
print("\nPART C " + "-" * 64)
print(f"digits lost at double precision = {np.log10(kappa):.1f}")
print(f"residual/error mismatch factor = {results['part_c']['residual_vs_error_ratio']:.1e}")

def _clean(obj):
    """Replace NaN/Inf with None so the JSON is strictly portable."""
    if isinstance(obj, dict):
        return {k: _clean(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_clean(v) for v in obj]
    if isinstance(obj, float):
        return obj if np.isfinite(obj) else None
    if isinstance(obj, (np.integer,)):
        return int(obj)
    if isinstance(obj, (np.floating,)):
        return float(obj) if np.isfinite(float(obj)) else None
    return obj


with open(os.path.join(OUT, "results.json"), "w") as f:
    json.dump(_clean(results), f, indent=2)
print("\nwrote output/results.json")
