# Part B — Q&A preparation

Twenty questions an examiner is likely to ask about **linear systems**, with
answers short enough to say out loud. The last three are whiteboard questions.

**Rule one:** if you don't know, say what the method requires and what you
measured. Never invent a number.

---

### 1. What is the condition number?

The factor by which a relative error in the data is amplified into a relative
error in the answer:

```
‖Δβ‖/‖β‖  ≤  κ · ‖Δb‖/‖b‖
```

Ours is 2.10 × 10⁹, which costs about nine of double precision's sixteen digits.

### 2. Why is κ(XᵀX) equal to κ(X) squared?

Because the singular values square: `σᵢ(XᵀX) = σᵢ(X)²`. So

```
κ(XᵀX) = σmax²/σmin² = (σmax/σmin)² = κ(X)²
```

We measured κ(X) = 45,847, and 45,847² = 2.10 × 10⁹ — matching the eigenvalue
ratio 4.30 × 10¹⁰ / 20.48 to eleven significant figures.

### 3. How did you form XᵀX and Xᵀy?

`X` is 1,000 × 9 — a column of ones for the intercept plus the eight features.
`A = XᵀX` is 9 × 9 and `b = Xᵀy` is 9 × 1. In code: `A = X.T @ X; b = X.T @ y`.

### 4. What does partial pivoting do, and why?

Before dividing by the diagonal entry, swap in the row below that has the
largest absolute value in that column. Dividing by a tiny number amplifies
rounding error; pivoting avoids it. It is a numerical safety habit, not a
mathematical requirement.

### 5. The brief says "naive Gaussian elimination with partial pivoting". Which did you implement?

Both, because the phrase is contradictory — *naive* means no pivoting, and
pivoting is the remedy for naive. We implemented elimination with partial
pivoting as specified, and also the un-pivoted variant as a control. On this
data in double precision both succeed, and we report that honestly.

### 6. Do the coefficient estimates agree?

Yes — to within 4 × 10⁻⁹ in absolute terms, about 8 × 10⁻¹⁴ relative. On
coefficients of order 10⁴ that is the last few bits of a double.

### 7. If they agree, why is there any problem at all?

Because agreement and accuracy are different things. All three algorithms are
backward-stable, so they compute the *same* solution — but that solution is only
correct to about seven digits, because the problem is ill-conditioned. Three
reliable witnesses agreeing on the same slightly-wrong answer.

The proof it's the problem, not the code: perturb the right-hand side by a
relative 10⁻⁸ and the coefficients move by 0.3 %. Same code, same stability, a
huge change in the answer.

### 8. What is the difference between the residual and the error?

* **Residual** ‖b − Ax‖ — how well the answer satisfies the equation.
* **Error** ‖x − x_true‖ — how far it is from the truth.

They are related by the condition number: `error ≲ κ · residual`. Ours: residual
10⁻⁸, coefficient error 8.4 × 10⁻⁶ — 846 times larger.

### 9. Why does Jacobi diverge?

Its iteration matrix has spectral radius 6.78. Each step multiplies the error by
6.8, so the error grows geometrically: 6.7 → 1.4 × 10⁴ → 2.0 × 10⁸ → 2.9 × 10¹²
→ 5.9 × 10²⁰, and 8.4 × 10²⁴ by iteration 30. It grows without bound.

### 10. What is the spectral radius?

The magnitude of the largest eigenvalue of the iteration matrix B — the factor
by which the error is multiplied per iteration. ρ < 1 converges, ρ > 1 diverges,
ρ near 1 converges very slowly.

### 11. Why does Gauss–Seidel converge when Jacobi doesn't?

`XᵀX` is symmetric positive definite, and for SPD matrices Gauss–Seidel
convergence is guaranteed. Jacobi carries no such guarantee. Intuitively,
Gauss–Seidel uses the freshest information each step, which damps error;
Jacobi re-injects the previous round's error, and in a nearly singular system
that gets amplified.

### 12. How many iterations did each take?

Gauss–Seidel 2,336; SOR at ω = 1.2, 1,720; Jacobi never converged. Tolerance
10⁻⁸ on the relative residual, started from x = 0.

### 13. What does ω do?

It over-corrects the Gauss–Seidel step:

```
x_new = (1 − ω)·x_old + ω·(Gauss–Seidel step)
```

ω = 1 is exactly Gauss–Seidel; 1 < ω < 2 over-relaxes. For SPD matrices SOR
converges for any 0 < ω < 2.

### 14. Why is ω = 1.2 not the best choice?

Because ω trades speed against stability, and 1.2 is conservative. We scanned:
1.2 → 1,720 iterations, 1.4 → 1,141, 1.6 → **472**, 1.8 → 1,131. The optimum
depends on the eigenvalue spectrum; you tune it, you don't assume it.

### 15. Why use LU if Gaussian elimination already solves it?

LU separates *factorising* from *solving*. Factor once (cost O(n³)), then each
new right-hand side costs only O(n²) in two triangular solves. For regression
with a fixed design and many targets — or for computing κ by inverse iteration —
that matters.

### 16. Our topic mentions sparse matrices. Where do they come in?

Not in this problem: `XᵀX` is 9 × 9 and completely dense, so sparse storage
would be pure overhead. Sparse methods matter when the design has thousands of
features and most entries are zero — then you never form `XᵀX` at all, you use
matrix-free methods like conjugate gradients and store only the non-zeros.

### 17. Why not just call `np.linalg.lstsq` and be done?

Because the brief asks for the implementations from scratch, and because the
diagnosis is the deliverable, not the number. `lstsq` would give the same
coefficients and hide the condition number — which is the thing the company
needs to know.

### 18. What is ridge regression and why λ ≈ 6.8?

Adding a penalty for large coefficients to the objective,

```
minimise ‖Xβ − y‖² + λ‖β‖²   ⟺   (XᵀX + λI)β = Xᵀy
```

which stabilises the near-singular direction. λ was chosen by 10-fold
cross-validation with the one-standard-error rule. Honest result: prediction is
2 % worse (RMSE 12,064 vs 11,832), κ falls 57 → 48, and the spread of the two
collinear coefficients falls about 15 %. It buys stability, not accuracy.

### 19. Is the regression model any good?

Yes. R² = 0.976, residual standard deviation 11,791, and all nine coefficients
sit within two standard errors of the values used to generate the data — we can
check that because the dataset ships with `housing_meta.json`. So the estimator
is unbiased and the model is right. The difficulty is numerical conditioning and
the separate identification of collinear coefficients, not model bias.

### 20. How do you know your code is correct?

Three independent checks: every solver is compared against LAPACK on the same
system; `P A = L U` is verified by reconstruction to 5.7 × 10⁻¹⁹; and 43
assertions in `tests/test_solvers.py` cover known roots, triangular solves, and
the identity `ρ(Gauss–Seidel) = ρ(Jacobi)²` on a tridiagonal SPD matrix.

---

## Whiteboard questions

### A. "Show me the first entry of XᵀX."

It's the dot product of column 1 with itself. Column 1 is the intercept — all
ones — so the entry is `1 + 1 + … + 1` a thousand times: **1,000**. That's why
the number appears in the top-left corner of A.

### B. "Why does squaring the matrix square the condition number?"

Because `XᵀX` has singular values `σᵢ²` if `X` has singular values `σᵢ`. The
ratio of the largest to the smallest therefore squares:

```
κ(XᵀX) = (σmax/σmin)² = κ(X)²
```

Which is the practical reason you should solve least squares by QR or SVD: it
works with `X` directly instead of `XᵀX`, so you never square κ.

### C. "Write the Jacobi update for a 2 × 2 system."

For

```
a₁₁x₁ + a₁₂x₂ = b₁
a₂₁x₁ + a₂₂x₂ = b₂
```

solve each equation for its own unknown, using the *previous* values on the
right-hand side:

```
x₁⁽ᵏ⁺¹⁾ = (b₁ − a₁₂x₂⁽ᵏ⁾) / a₁₁
x₂⁽ᵏ⁺¹⁾ = (b₂ − a₂₁x₁⁽ᵏ⁾) / a₂₂
```

Gauss–Seidel is the same, except `x₁⁽ᵏ⁺¹⁾` is used immediately in the second
equation — which is why it usually converges about twice as fast.

---

## What not to say

* Don't say **"the condition number means the answer is wrong."** It means the
  answer is accurate to about seven digits. That's the claim.
* Don't say **"naive elimination failed."** It didn't, on this data, in double
  precision. Say what you measured.
* Don't say **"SOR is better."** SOR at 1.2 saves 26 %; at 1.6 it saves 80 %.
  The ω matters more than the method.
* Don't say **"ridge improved the model."** It improved stability; prediction
  got 2 % worse and we say so.
