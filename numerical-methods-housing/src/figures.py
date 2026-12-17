"""Generate every figure for the report and the deck.  Run after analysis.py."""
from __future__ import annotations

import json
import os
import sys
import warnings

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

sys.path.insert(0, os.path.dirname(__file__))
from rootfinding import bisection, newton_raphson, secant
from linsolve import jacobi, gauss_seidel, sor, lu_solve

warnings.filterwarnings("ignore", category=RuntimeWarning)   # Jacobi overflows by design

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIG = os.path.join(ROOT, "figures")
R = json.load(open(os.path.join(ROOT, "output", "results.json")))

NAVY, TEAL, ORANGE, CRIMSON, SAND, GREY = (
    "#12263A", "#1B7F79", "#E07A2F", "#B03A48", "#D9C5A0", "#8A9199")
GREEN = "#2E7D32"

plt.rcParams.update({
    "figure.dpi": 200, "savefig.dpi": 200,
    "font.family": "DejaVu Sans", "font.size": 11.5,
    "axes.titlesize": 14, "axes.titleweight": "bold",
    "axes.labelsize": 12, "axes.edgecolor": "#3A4651", "axes.linewidth": 1.1,
    "axes.grid": True, "grid.color": "#E2E7EB", "grid.linewidth": 0.9,
    "legend.frameon": False, "figure.facecolor": "white", "axes.facecolor": "white",
    "xtick.labelsize": 11, "ytick.labelsize": 11,
})

df = pd.read_csv(os.path.join(ROOT, "data", "housing.csv"))
feats = R["data"]["features"]
X = np.column_stack([np.ones(len(df))] + [df[f].to_numpy(float) for f in feats])
y = df["price"].to_numpy(float)


SHOW_TITLES = False


def TITLE(ax, text, **kw):
    if SHOW_TITLES:
        TITLE(ax, text, **kw)


def save(fig, name):
    fig.savefig(os.path.join(FIG, name), bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print("  ", name)


def P(s):
    return -0.01 * s**2 + 50.0 * s - 30000.0


def dP(s):
    return 50.0 - 0.02 * s


s_lo, s_hi = R["part_a"]["roots"]

# ======================================================================
# 1. the profit curve and the two break-even points
# ======================================================================
fig, ax = plt.subplots(figsize=(9.0, 5.0))
s = np.linspace(0, 5000, 900)
p = P(s)
ax.axhspan(-60000, 0, color="#FBEFF0", zorder=0)
ax.fill_between(s, 0, p, where=p > 0, color="#E8F5E9", alpha=0.95, zorder=1)
ax.plot(s, p, color=NAVY, lw=2.8, zorder=4)
ax.axhline(0, color="#3A4651", lw=1.3, zorder=3)

ax.plot([s_lo, s_hi], [0, 0], "o", ms=12, color=ORANGE, mec="white", mew=2,
        zorder=6, label="break-even points")
ax.plot([0, 5000], [-30000, -30000], "o", ms=7, color=CRIMSON, zorder=6)
ax.text(60, -34000, "−30,000", color=CRIMSON, fontsize=10, fontweight="bold")
ax.text(4940, -34000, "−30,000", color=CRIMSON, fontsize=10, fontweight="bold", ha="right")

ax.annotate("break-even 1\n697 sq ft", (s_lo, 0), xytext=(180, 9000),
            fontsize=11.5, color=ORANGE, fontweight="bold", ha="left",
            arrowprops=dict(arrowstyle="->", color=ORANGE, lw=1.7,
                            connectionstyle="arc3,rad=0.25"))
ax.annotate("break-even 2\n4,303 sq ft", (s_hi, 0), xytext=(3150, -13000),
            fontsize=11.5, color=ORANGE, fontweight="bold", ha="left",
            arrowprops=dict(arrowstyle="->", color=ORANGE, lw=1.7,
                            connectionstyle="arc3,rad=-0.25"))

ax.plot([2500], [P(2500)], "o", ms=9, color=TEAL, zorder=6)
ax.annotate("peak profit 32,500", (2500, P(2500)), xytext=(2680, 36200),
            fontsize=10.5, color=TEAL, fontweight="bold",
            arrowprops=dict(arrowstyle="->", color=TEAL, lw=1.4))

ax.text(1500, 7500, "profitable\nrange", ha="center", fontsize=11,
        color=GREEN, style="italic", fontweight="bold")

ax.text(2500, -51500,
        "The brief's bracket  [0 , 5 000] :   P(0) = P(5 000) = −30 000\n"
        "same sign at both ends  →  bisection cannot be started there",
        ha="center", va="center", fontsize=10.5, color=CRIMSON,
        bbox=dict(boxstyle="round,pad=0.55", fc="white", ec=CRIMSON, lw=1.3))

ax.set_xlabel("house size  s  (square feet)")
ax.set_ylabel("profit  P(s)  (KES)")
TITLE(ax, "Part A: profit is a downward parabola — there are two break-even sizes")
ax.set_xlim(-120, 5120)
ax.set_ylim(-59000, 44000)
ax.spines[["top", "right"]].set_visible(False)
save(fig, "fig01_profit_curve.png")

# ======================================================================
# 2. bisection mechanism + linear error decay
# ======================================================================
hist = bisection(P, 0.0, 2500.0, tol=1e-6, true_root=s_lo).history
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.6, 4.5))

ss = np.linspace(550, 1350, 400)
ax1.plot(ss, P(ss), color=NAVY, lw=2.3)
cols = [ORANGE, TEAL, CRIMSON, GREEN]
for k in range(4):
    c = hist[k]["x"]
    ax1.axvline(c, color=cols[k], lw=1.4, alpha=0.9)
    ax1.plot([c], [P(c)], "o", color=cols[k], ms=7, zorder=5)
    ax1.annotate(f"$c_{k+1}$", (c, P(c)), textcoords="offset points",
                 xytext=(9, 13) if k % 2 == 0 else (9, -21), fontsize=13,
                 color=cols[k], fontweight="bold")
ax1.axhline(0, color="#3A4651", lw=1.0)
ax1.plot([s_lo], [0], "o", ms=12, color=ORANGE, mec="white", zorder=6)
ax1.annotate("root 697", (s_lo, 0), textcoords="offset points", xytext=(26, -44),
             ha="left", color=ORANGE, fontsize=11, fontweight="bold")
ax1.set_xlim(550, 1350)
ax1.set_ylim(-9000, 21000)
ax1.set_xlabel("house size  s")
ax1.set_ylabel("P(s)")
TITLE(ax1, "Every midpoint halves the bracket", fontsize=12.5)
ax1.spines[["top", "right"]].set_visible(False)

kk = np.arange(1, len(hist) + 1)
ax2.semilogy(kk, [h["width"] / 2 for h in hist], "o-", color=TEAL, ms=4.5, lw=1.9,
             label="guaranteed error bound")
ax2.semilogy(kk, 2500 / 2.0 ** kk, "--", color=GREY, lw=1.5, label=r"$2500\cdot 2^{-k}$")
ax2.set_xlabel("iteration k")
ax2.set_ylabel("half-width of bracket  (sq ft)")
TITLE(ax2, "Error halves at every step — no acceleration", fontsize=12.5)
ax2.legend(fontsize=10, loc="lower left")
ax2.spines[["top", "right"]].set_visible(False)
save(fig, "fig02_bisection.png")

# ======================================================================
# 3. convergence comparison  (the key Part A chart)
# ======================================================================
nb = bisection(P, 0.0, 2500.0, tol=1e-7, true_root=s_lo)
nn = newton_raphson(P, dP, 0.0, tol=1e-7, true_root=s_lo)
ns = secant(P, 0.0, 1500.0, tol=1e-7, true_root=s_lo)

fig, ax = plt.subplots(figsize=(9.0, 5.0))
eb = np.array([h["width"] / 2 for h in nb.history])
en = np.array([h["error"] for h in nn.history])
es = np.array([h["error"] for h in ns.history])
for e in (en, es):
    e[e <= 0] = np.nan
ax.semilogy(np.arange(1, len(eb) + 1), eb, "o-", color=TEAL, ms=4, lw=2.0,
            label="Bisection  —  order 1  (error bound)")
ax.semilogy(np.arange(1, len(en) + 1), en, "s-", color=ORANGE, ms=7, lw=2.0,
            label="Newton–Raphson  —  order 2")
ax.semilogy(np.arange(1, len(es) + 1), es, "^-", color=CRIMSON, ms=8, lw=2.0,
            label="Secant  —  order 1.618")
ax.set_xlabel("iteration k")
ax.set_ylabel("error  (square feet, log scale)")
TITLE(ax, "To reach 10⁻⁶ sq ft:  Newton 4 steps, secant 6, bisection 30")
ax.legend(fontsize=11, loc="upper right")
ax.set_xlim(0.5, 31)
ax.set_ylim(1e-14, 4e3)
ax.spines[["top", "right"]].set_visible(False)
save(fig, "fig03_convergence.png")

# ======================================================================
# 4. Newton started far away
# ======================================================================
far = newton_raphson(P, dP, 2490.0, tol=1e-7, true_root=None)
xs = np.array([h["x"] for h in far.history])
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.8, 4.6))

ss = np.linspace(-500, 5200, 900)
ax1.plot(ss, P(ss), color=NAVY, lw=2.3, zorder=3)
ax1.plot([2490], [P(2490)], "o", color=ORANGE, ms=9, zorder=6)
ax1.annotate("start at s = 2490\nslope P′ = 0.2 (almost flat)", (2490, P(2490) - 900),
             xytext=(150, -37000), fontsize=11, color=ORANGE, fontweight="bold",
             arrowprops=dict(arrowstyle="->", color=ORANGE, lw=1.5,
                             connectionstyle="arc3,rad=-0.12"))
ax1.text(0.03, 0.97,
         "P(s) / P′(s) explodes:\nthe next point lands at\n$s_1 \\approx -160{,}005$",
         transform=ax1.transAxes, fontsize=11, color=CRIMSON, fontweight="bold",
         va="top")
ax1.set_xlim(-500, 5200)
ax1.set_ylim(-46000, 52000)
ax1.set_xlabel("house size  s")
ax1.set_ylabel("P(s)")
TITLE(ax1, "A near-zero derivative sends Newton flying", fontsize=12.5)
ax1.spines[["top", "right"]].set_visible(False)

ax2.semilogy(np.arange(1, len(xs) + 1), np.abs(xs), "o-", color=CRIMSON, lw=1.9, ms=6)
ax2.axhline(s_lo, color=TEAL, ls="--", lw=1.5)
ax2.text(len(xs) * 0.40, s_lo * 1.35, "true root 697", color=TEAL,
         fontsize=10.5, fontweight="bold")
ax2.set_xlabel("iteration k")
ax2.set_ylabel("|$s_k$|   (log scale)")
TITLE(ax2, "…then crawls back: 12 iterations, not 4", fontsize=12.5)
ax2.spines[["top", "right"]].set_visible(False)
save(fig, "fig04_newton_far.png")

# ======================================================================
# 5. the collinear pair
# ======================================================================
fig, ax = plt.subplots(figsize=(7.8, 5.0))
ax.scatter(df.sqft, df.rooms, s=11, color=TEAL, alpha=0.32, edgecolors="none")
xx = np.linspace(df.sqft.min(), df.sqft.max(), 10)
ax.plot(xx, xx / 400.0, "--", color=ORANGE, lw=2.2, label="rooms = sqft / 400")
ax.set_xlabel("square footage  (sqft)")
ax.set_ylabel("number of rooms")
TITLE(ax, "The hidden problem: two features telling one story")
ax.legend(fontsize=11, loc="upper left")
ax.text(0.035, 0.055,
        f"r = {R['data']['corr_sqft_rooms']:.3f}\nVIF = {R['part_b']['system']['VIF_sqft']:.1f}",
        transform=ax.transAxes, fontsize=13, fontweight="bold", color=CRIMSON,
        bbox=dict(boxstyle="round,pad=0.45", fc="white", ec=CRIMSON, lw=1.3))
ax.spines[["top", "right"]].set_visible(False)
save(fig, "fig05_collinearity.png")

# ======================================================================
# 6. singular-value spectrum
# ======================================================================
sv = np.array(R["part_b"]["system"]["singular_values_X"])
fig, ax = plt.subplots(figsize=(8.0, 4.7))
ax.bar(np.arange(1, len(sv) + 1), sv, color=[NAVY] * (len(sv) - 1) + [CRIMSON], width=0.66)
ax.set_yscale("log")
ax.set_xlabel("index  i")
ax.set_ylabel(r"singular value  $\sigma_i$  of  X")
TITLE(ax, r"$\kappa(X)=4.6\times10^4$; squaring it gives $\kappa(X^TX)=2.1\times10^9$")
ax.text(0.40, 0.95,
        f"$\\sigma_1 = {sv.max():,.0f}$      $\\sigma_9 = {sv.min():.2f}$\n"
        f"$\\kappa(X) = {sv.max()/sv.min():,.0f}$\n"
        f"$\\kappa(X^TX) = \\kappa(X)^2 = {R['part_b']['system']['kappa_A']/1e9:.2f}\\times10^9$",
        transform=ax.transAxes, fontsize=11.5, va="top",
        bbox=dict(boxstyle="round,pad=0.5", fc="#F4F6F8", ec=GREY, lw=1))
ax.spines[["top", "right"]].set_visible(False)
save(fig, "fig06_singular_values.png")

# ======================================================================
# 7. where the conditioning comes from
# ======================================================================
vals = [R["part_b"]["system"]["kappa_A"],
        R["part_b"]["system"]["kappa_A_colscaled"],
        R["part_b"]["system"]["kappa_A_standardised"]]
labels = ["raw\n$X^TX$", "columns\nequilibrated", "centred and\nstandardised"]
fig, ax = plt.subplots(figsize=(8.6, 4.7))
bars = ax.bar(labels, vals, color=[CRIMSON, ORANGE, TEAL], width=0.55)
ax.set_yscale("log")
ax.set_ylabel(r"condition number  $\kappa_2$   (log scale)")
TITLE(ax, "Most of the damage is unit scaling, not collinearity")
for b, v in zip(bars, vals):
    lab = f"{v/1e9:.2f}×10⁹" if v >= 1e6 else f"{v:,.0f}"
    ax.text(b.get_x() + b.get_width() / 2, v * 1.45, lab, ha="center",
            fontsize=13, fontweight="bold", color=NAVY)
ax.text(0.5, -0.235, "raw → equilibrated:  ÷ 560,000          equilibrated → standardised:  ÷ 66",
        transform=ax.transAxes, ha="center", fontsize=10.5, color=GREY, fontweight="bold")
ax.set_ylim(20, 2e10)
ax.spines[["top", "right"]].set_visible(False)
save(fig, "fig07_conditioning.png")

# ======================================================================
# 8. the model actually works + all coefficients consistent with truth
# ======================================================================
beta = np.array(R["part_b"]["direct"]["reference_beta"])
true = np.array(R["part_b"]["direct"]["true_beta"])
se = np.array(R["part_b"]["statistics"]["se"])
pred = X @ beta
labs = R["part_b"]["statistics"]["names"][1:]
z = (beta[1:] - true[1:]) / se[1:]

fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.0, 4.9),
                               gridspec_kw={"width_ratios": [1.05, 1]})
ax1.scatter(y / 1e3, pred / 1e3, s=12, color=TEAL, alpha=0.35, edgecolors="none")
lim = [min(y.min(), pred.min()) / 1e3, max(y.max(), pred.max()) / 1e3]
ax1.plot(lim, lim, "--", color=ORANGE, lw=2.0, label="perfect prediction")
ax1.set_xlabel("actual price  (thousand KES)")
ax1.set_ylabel("predicted price  (thousand KES)")
TITLE(ax1, f"The fitted model is accurate:  $R^2$ = {R['part_b']['statistics']['R2']:.3f}",
              fontsize=12.5)
ax1.legend(fontsize=10, loc="upper left")
ax1.spines[["top", "right"]].set_visible(False)

ypos = np.arange(len(z))[::-1]
ax2.axvspan(-2, 2, color="#E8F5E9", zorder=0)
ax2.axvline(0, color="#3A4651", lw=1)
ax2.hlines(ypos, 0, z, color=[TEAL if abs(v) < 2 else ORANGE for v in z], lw=2.2)
ax2.plot(z, ypos, "o", color=NAVY, ms=8, zorder=4)
ax2.set_yticks(ypos); ax2.set_yticklabels(labs)
ax2.set_xlabel("(estimate − true value) / standard error")
TITLE(ax2, "All nine within ±2 SE of the truth", fontsize=12.5)
ax2.set_xlim(-3.2, 3.2)
ax2.spines[["top", "right"]].set_visible(False)
save(fig, "fig08_coefficients.png")

# ======================================================================
# 9. iterative solvers on the raw normal equations
# ======================================================================
A, b = X.T @ X, X.T @ y
xj, hj, okj, _ = jacobi(A, b, tol=1e-8, max_iter=2000)
xg, hg, okg, _ = gauss_seidel(A, b, tol=1e-8, max_iter=20000)
xs_, hs, oks, _ = sor(A, b, 1.2, tol=1e-8, max_iter=20000)


def resid_series(h):
    r = np.array([v["residual"] if v["residual"] is not None else np.nan
                  for v in h], dtype=float)
    r[r <= 0] = np.nan
    return r


fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.0, 4.7),
                               gridspec_kw={"width_ratios": [1, 1.55]})
rj, rg, rs = resid_series(hj), resid_series(hg), resid_series(hs)
ax1.semilogy(np.arange(1, len(rj) + 1), rj, lw=2.4, color=CRIMSON, label="Jacobi")
ax1.semilogy(np.arange(1, 13), rg[:12], lw=2.0, color=TEAL, label="Gauss–Seidel")
ax1.semilogy(np.arange(1, 13), rs[:12], lw=2.0, color=ORANGE, label="SOR ω=1.2")
ax1.set_xlim(0, 10)
ax1.set_ylim(1e-4, 1e6)
ax1.set_xlabel("iteration k")
ax1.set_ylabel("relative residual")
TITLE(ax1, "Jacobi grows ×6.8 per step", fontsize=12.5)
ax1.legend(fontsize=10, loc="upper left")
ax1.spines[["top", "right"]].set_visible(False)

ax2.semilogy(np.arange(1, len(rg) + 1), rg, lw=2.0, color=TEAL,
             label="Gauss–Seidel — 2,336 iterations")
ax2.semilogy(np.arange(1, len(rs) + 1), rs, lw=2.0, color=ORANGE,
             label="SOR ω=1.2 — 1,720 iterations")
ax2.axhline(1e-8, color=GREY, ls=":", lw=1.3)
ax2.text(120, 1.6e-8, "target residual $10^{-8}$", fontsize=9.5, color=GREY)
ax2.set_xlabel("iteration k")
ax2.set_ylabel("relative residual")
TITLE(ax2, "Gauss–Seidel and SOR do converge — but very slowly", fontsize=12.5)
ax2.legend(fontsize=10, loc="upper right")
ax2.set_ylim(1e-9, 1)
ax2.spines[["top", "right"]].set_visible(False)
save(fig, "fig09_iterative.png")

# ======================================================================
# 10. perturbation amplification
# ======================================================================
pert = R["part_b"]["perturbation"]
_p = [(q["rel_b_change"], q["rel_x_change"]) for q in pert if q["rel_x_change"] > 0]
ex = np.array([p0 for p0, _ in _p])
ey = np.array([p1 for _, p1 in _p])
kap = R["part_b"]["system"]["kappa_A"]
fig, ax = plt.subplots(figsize=(8.0, 4.7))
ax.loglog(ex, ey, "o-", color=CRIMSON, lw=2.0, ms=8, label="measured change in  β")
ax.loglog(ex, ex, ":", color=GREY, lw=1.5, label="no amplification (1 : 1)")
ax.loglog(ex, ex * kap, "--", color=NAVY, lw=1.5, label=f"worst case  κ = {kap/1e9:.2f}×10⁹")
ax.set_xlabel("relative perturbation of the data,  $\\Vert\\delta b\\Vert / \\Vert b\\Vert$")
ax.set_ylabel("relative change in the answer,  $\\Vert\\delta\\beta\\Vert / \\Vert\\beta\\Vert$")
TITLE(ax, "A one-in-100-million change in the data moves the answer by 0.3%")
ax.legend(fontsize=10, loc="upper left")
ax.spines[["top", "right"]].set_visible(False)
save(fig, "fig10_perturbation.png")

# ======================================================================
# 11. ridge path
# ======================================================================
ridge = R["part_b"]["ridge"]
lams = np.array(ridge["lambdas"])
mu = X[:, 1:].mean(0); sd = X[:, 1:].std(0, ddof=1)
Xs = X.copy(); Xs[:, 1:] = (X[:, 1:] - mu) / sd
As, bs = Xs.T @ Xs, Xs.T @ y
paths = np.array([lu_solve(As + lam * np.eye(len(bs)), bs)[0][1:] for lam in lams])

fig, ax = plt.subplots(figsize=(8.8, 4.8))
show = ["sqft", "rooms", "age", "school_rank", "garage", "lot_size"]
for nm, c in zip(show, [TEAL, CRIMSON, ORANGE, NAVY, GREY, GREEN]):
    j = feats.index(nm)
    ax.plot(lams, paths[:, j], lw=2.0, color=c, label=nm)
ax.set_xscale("log")
ax.axvline(ridge["one_se_lambda"], color=GREY, ls="--", lw=1.4)
ax.annotate(f"λ ≈ {ridge['one_se_lambda']:.1f}  (1-SE rule)",
            xy=(ridge['one_se_lambda'], -28000), ha="center",
            fontsize=10, color=GREY, fontweight="bold")
ax.set_ylim(-33000, 64000)
ax.set_xlabel("penalty  λ  (log scale)")
ax.set_ylabel("standardised coefficient")
TITLE(ax, "Ridge re-balances the collinear pair rather than shrinking it blindly",
             fontsize=13)
ax.legend(fontsize=10, ncol=2, loc="upper right")
ax.spines[["top", "right"]].set_visible(False)
save(fig, "fig11_ridge_path.png")

# ======================================================================
# 12. bootstrap trade-off cloud
# ======================================================================
bs = R["part_b"]["bootstrap"]
ols = np.array(bs["ols"]); rdg = np.array(bs["ridge"])
fig, ax = plt.subplots(figsize=(7.8, 5.4))
ax.scatter(ols[:, 0], ols[:, 1], s=15, color=ORANGE, alpha=0.40, edgecolors="none",
           label=f"OLS    sd = {bs['ols_sd'][0]:,.0f} , {bs['ols_sd'][1]:,.0f}")
ax.scatter(rdg[:, 0], rdg[:, 1], s=15, color=TEAL, alpha=0.45, edgecolors="none",
           label=f"ridge   sd = {bs['ridge_sd'][0]:,.0f} , {bs['ridge_sd'][1]:,.0f}")
ax.set_xlabel("coefficient on standardised sqft")
ax.set_ylabel("coefficient on standardised rooms")
TITLE(ax, "Why one coefficient on its own is not trustworthy")
ax.legend(fontsize=10, loc="upper right")
ax.text(0.035, 0.045,
        f"bootstrap correlation = {bs['ols_corr']:.2f}\n"
        "the two features trade off against each other",
        transform=ax.transAxes, fontsize=10.5, color=CRIMSON, fontweight="bold")
ax.spines[["top", "right"]].set_visible(False)
save(fig, "fig12_bootstrap.png")

# ======================================================================
# 13. what standardising does to the iterative methods
# ======================================================================
it_raw = R["part_b"]["iterative_raw"]
it_std = R["part_b"]["iterative_std"]
methods = ["Jacobi", "Gauss-Seidel", "SOR (omega=1.2)"]
pretty = ["Jacobi", "Gauss–Seidel", "SOR ω = 1.2"]

raw_iters = [it_raw[m]["iterations"] if it_raw[m]["converged"] else None for m in methods]
std_iters = [it_std[m]["iterations"] for m in methods]

fig, ax = plt.subplots(figsize=(8.8, 4.7))
xp = np.arange(len(methods)); w = 0.35
for i, m in enumerate(methods):
    if raw_iters[i] is not None:
        ax.bar(i - w / 2, raw_iters[i], w, color=CRIMSON)
        ax.text(i - w / 2, raw_iters[i] * 1.35, f"{raw_iters[i]:,}", ha="center",
                fontsize=11.5, fontweight="bold", color=NAVY)
    else:
        ax.text(i - w / 2, 2200, "✗", ha="center", va="center", fontsize=23,
                color=CRIMSON, fontweight="bold")
        ax.text(i - w / 2, 800, "diverged", ha="center", va="center", fontsize=9,
                color=CRIMSON, fontweight="bold")
    ax.bar(i + w / 2, std_iters[i], w, color=TEAL)
    ax.text(i + w / 2, std_iters[i] * 1.35, f"{std_iters[i]:,}", ha="center",
            fontsize=11.5, fontweight="bold", color=NAVY)

ax.set_yscale("log")
ax.set_xticks(xp); ax.set_xticklabels(pretty)
ax.set_ylabel("iterations to reach residual $10^{-8}$  (log)")
TITLE(ax, "Same data, same methods — standardising changes the verdict")
from matplotlib.patches import Patch
ax.legend(handles=[Patch(color=CRIMSON, label="raw $X^TX$"),
                   Patch(color=TEAL, label="standardised")],
          fontsize=10.5, loc="upper right")
ax.set_ylim(20, 2e5)
ax.set_xlim(-0.62, 2.62)
ax.spines[["top", "right"]].set_visible(False)
save(fig, "fig13_std_iterative.png")


# ======================================================================
# 2b. bisection mechanism alone (deck slide)
# ======================================================================
fig, axm = plt.subplots(figsize=(6.6, 4.6))
ss = np.linspace(550, 1350, 400)
axm.plot(ss, P(ss), color=NAVY, lw=2.6)
cols = [ORANGE, TEAL, CRIMSON, GREEN]
for k in range(4):
    c = hist[k]["x"]
    axm.axvline(c, color=cols[k], lw=1.5, alpha=0.9)
    axm.plot([c], [P(c)], "o", color=cols[k], ms=8, zorder=5)
    axm.annotate(f"$c_{k+1}$", (c, P(c)), textcoords="offset points",
                 xytext=(10, 14) if k % 2 == 0 else (10, -24), fontsize=15,
                 color=cols[k], fontweight="bold")
axm.axhline(0, color="#3A4651", lw=1.0)
axm.plot([s_lo], [0], "o", ms=13, color=ORANGE, mec="white", mew=1.5, zorder=6)
axm.annotate("root 697", (s_lo, 0), textcoords="offset points", xytext=(28, -48),
             ha="left", color=ORANGE, fontsize=12, fontweight="bold")
axm.set_xlim(550, 1350)
axm.set_ylim(-9000, 21000)
axm.set_xlabel("house size  s")
axm.set_ylabel("P(s)")
axm.spines[["top", "right"]].set_visible(False)
save(fig, "fig02b_bisection_steps.png")

print("\nall figures written to figures/")
