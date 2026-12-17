# Q&A defence

22 questions an examiner is likely to ask, with answers short enough to say out
loud. Every number here is in `output/results.json`.

**Rule one:** if you don't know, say what the method *requires* and what you
measured. Never invent a digit.

---

## Part A — root-finding

**1. Why are there two break-even sizes?**
Because profit is a downward parabola — it's a hill. Price is linear in size;
cost is quadratic, so big houses cost more than proportionally more. A hill
crosses zero twice. 697.22 and 4,302.78 sq ft.

**2. Why exactly does bisection fail on [0, 5000]?**
`P(0) = P(5000) = −30,000`. Same sign at both ends, so the intermediate value
theorem guarantees nothing. Our implementation raises `ValueError` rather than
return a number.

**3. Why not just use the interval where the sign does change?**
That's exactly what we did — we split at the turning point 2,500, where
`P′(s) = 0`. Two brackets, two roots. The split point is not arbitrary: it's
where the parabola turns around.

**4. Bisection took 30 steps and Newton 4. Why is Newton allowed to be that much faster?**
Because near the root it is quadratic: the error squares at each step, so the
number of correct digits doubles. Bisection is linear: it halves the bracket,
so you gain one bit per step. But quadratic convergence is only a *local*
promise — see question 6.

**5. What does "order of convergence" mean?**
How fast the error shrinks. Order 1: error × constant each step. Order 2: error
squared each step — digits double. We measured 1.00, 1.99 and 1.65 against
theory's 1, 2 and 1.618.

**6. What happens if Newton starts far away?**
Three behaviours, all demonstrated. At exactly 2,500 the derivative is zero and
it fails at step one. At 2,490 the derivative is 0.2 and the first step lands at
−160,005 — 230 times the root — then it crawls back in 12 steps. Started at
20,000 or 200,000 it converges to the *other* root, 4,302.78. The starting guess
selects the basin.

**7. Which method is "best"?**
There is no single best. Newton is fastest when you have a derivative and a good
start. Secant is nearly as fast with no derivative. Bisection is slowest but
cannot fail and its error bound is known in advance. Production code uses Newton
inside a bisection safeguard.

**8. Why did you stop where you stopped?**
Tolerance 10⁻⁶ sq ft on the step size, `|x_{k+1} − x_k| < tol`. We report both
the solver's own stopping count and the count to reach *true* error < 10⁻⁶, and
they differ by a step or two — that's why our table says 30, 4, 6.

**9. What is the derivative you used?**
`P′(s) = 50 − 0.02s` — the slope of the profit hill. It is zero at the peak
(2,500), which is why Newton breaks there.

---

## Part B — linear systems

**10. What is a condition number, in one sentence?**
The factor by which a relative error in the data is amplified into a relative
error in the answer. Ours is `κ = 2.10 × 10⁹`.

**11. Why is `κ(XᵀX)` so much bigger than `κ(X)`?**
Because `κ(XᵀX) = κ(X)²`. X has κ = 45,847; squaring gives 2.10 × 10⁹. We
verified that independently with the eigenvalue ratio, 4.30 × 10¹⁰ / 20.48.

**12. Is 2 × 10⁹ actually a problem in double precision?**
Partly. Double precision is good to about 16 digits, and κ costs about 9 of
them, leaving 6–7 reliable digits. That's enough to predict prices, not enough
to quote a coefficient to four decimal places. In float32 the same algorithm
loses 5 digits and the answer stops being trustworthy.

**13. Did naive Gaussian elimination fail?**
No — and we report that honestly. Near-singular is not singular: the intercept
column provides a healthy first pivot, so elimination stays stable. It fails in
single precision, and it would fail on a differently ordered matrix, but on this
data in double precision it does not. That is a correction to the brief's
prediction, and we show the evidence rather than assert it.

**14. Then why do the answers agree if the system is ill-conditioned?**
Because all three algorithms are backward-stable and the perturbation is at the
level of rounding error (10⁻¹⁶ relative), which κ turns into 10⁻⁷ in the answer.
Agreement to 10⁻¹⁴ means they compute the *same* solution; it does not mean the
solution is accurate to 10⁻¹⁴. That distinction is the point of question 12.

**15. Why does Jacobi diverge while Gauss–Seidel converges?**
Convergence is governed by the spectral radius of the iteration matrix. Jacobi's
is 6.78 > 1, so the error grows by 6.8× per step. Gauss–Seidel's is 0.9958 < 1.
The matrix is symmetric positive definite, which guarantees Gauss–Seidel
converges but guarantees nothing for Jacobi.

**16. Why is the residual small when the answer is still wrong?**
Because the residual measures how well you satisfy the equation, and the error
measures how far you are from the truth. On an ill-conditioned system you can
satisfy the equation and still be far from the answer: our Gauss–Seidel solution
has residual 10⁻⁸ and coefficient error 8.4 × 10⁻⁶ — 850× larger.

**17. The brief says ω = 1.2. Was that a good choice?**
No. We compared: ω = 1.2 needs 1,720 iterations, but a scan shows ω = 1.6 needs
472. The optimal ω depends on the spectrum; a good rule is the one that
minimises the spectral radius, which we computed numerically.

**18. Who is the "real" culprit — collinearity, as the brief says?**
Only partly. κ falls from 2.10 × 10⁹ to 3,750 just by equilibrating columns —
that's units, and it is a factor of 560,000. Standardising the rest of the way
to 57 is the collinearity (VIF 14.6). So most of the ill-conditioning is unit
scaling, and the remedy is standardisation first, regularisation second.

---

## Part C — synthesis and method

**19. Why does near-singularity hurt *iterative* methods specifically?**
Their convergence factor is roughly `1 − O(1/κ)`; as κ grows it approaches 1, so
iterations grow with κ — 2,336 here for Gauss–Seidel. It's the same conditioning
problem, showing up as slowness instead of inaccuracy.

**20. You used ridge. Did it help?**
It helped stability, not accuracy. Cross-validation chose λ ≈ 6.8; prediction
got 2 % worse (RMSE 12,064 vs 11,832) but κ fell from 57 to 48 and the bootstrap
spread of the two collinear coefficients fell about 15 %. That's the honest
trade: ridge is bias for variance, and here there was little variance to remove
because the model is already correct.

**21. Why not just drop one of the collinear features?**
That is a legitimate fix, and we say so in the report. It changes the
interpretation — you can no longer separate the effect of size from the effect of
rooms, which may matter commercially. Ridge keeps both and stabilises them. QR
or SVD would be the production answer because they never form `XᵀX` at all.

**22. How do you know the "true" coefficients?**
The dataset ships with `housing_meta.json`, which records the coefficients used
to generate it. That lets us check the *statistics* separately from the
*numerics*: all nine estimates sit within 2 standard errors of the truth, so the
estimator is unbiased and the model is right. The numerical difficulty is
conditioning, not bias. Most assignments can't do this check — we could.

---

## Three harder ones

**"So you're saying the brief is wrong?"**

> "We're saying one assumption in it doesn't hold on this data, and we tested it
> rather than assumed it. The brief predicts naive elimination degrades; it
> doesn't, in double precision. And it attributes the conditioning to
> collinearity; most of it is unit scaling. The Jacobi failure it predicts is
> real. We've shown all three results with measurements."

**"Isn't 2,336 iterations just a slow computer?"**

> "No — it's a property of the matrix, not the machine. The spectral radius is
> 0.9958, so each iteration removes only 0.42 % of the error. You'd need about
> 2,300 iterations on any computer. Standardising the columns cuts it to 180."

**"What would you do with another week?"**

> "Three things: implement QR and SVD and show the same coefficients without
> forming `XᵀX`; run the whole comparison in float32 and float64 side by side as
> a conditioning demonstration; and cross-validate λ properly with repeated
> k-fold rather than a single split."

---

## What not to say

* Don't say **"the code is right because the answer looks sensible."** Say what
  you compared it against (LAPACK, the analytic roots, the theoretical order).
* Don't say **"the condition number is 2.1 billion so the answer is wrong."**
  It's accurate to about 7 digits; that's the claim.
* Don't apologise for the correction to the brief. Present it as evidence.
* Don't claim ridge "improved the model". It improved *stability*; prediction
  was 2 % worse and we say so.
