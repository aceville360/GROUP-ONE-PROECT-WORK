# Part B — Linear Systems: the deep version

You are presenting **slides 8–13**. This document is the understanding behind
those six slides, organised exactly as the brief's five tasks.

Read it once. Then read `05_PART_B_SCRIPT.md` for what to actually say.

---

## The five answers, in five lines

If you remember nothing else, remember this shape:

1. **κ = 2.10 × 10⁹.** About nine of the sixteen digits go on conditioning, so only 6–7 are trustworthy.
2. **All three direct solvers agree** to within 8 × 10⁻¹⁴ relative — but agreeing is not the same as being accurate.
3. **They agree because the algorithms are stable; the answer is still only good to 7 digits because the data is ill-conditioned.**
4. **Jacobi diverges** (its error ×6.78 per step). Gauss–Seidel converges in **2,336** iterations; SOR at ω = 1.2 in **1,720** — 26 % fewer.
5. **Most of the ill-conditioning is unit scaling, not collinearity.** Standardise and κ drops to 57, Jacobi converges, Gauss–Seidel needs 180.

---

## 1. What the system actually is

You have **1,000 houses**. Each has 8 features (sq ft, rooms, age, distance to
city, crime rate, school rank, lot size, garage) and a price.

You want 9 numbers — an intercept plus one weight per feature — such that

```
price ≈ intercept + w₁·sqft + w₂·rooms + … + w₈·garage
```

That's 1,000 equations in 9 unknowns. There is no exact solution (prices don't
sit perfectly on a plane), so "solve" means **least squares**: find the 9
weights that make the total squared error as small as possible.

The textbook way to get those weights is the **normal equations**:

```
(XᵀX) β = Xᵀy
```

where X is the 1,000 × 9 table of houses, y is the column of prices, and β is
the 9 weights.

Why does anyone form `XᵀX`? Because you cannot invert a 1,000 × 9 rectangle.
`XᵀX` is 9 × 9 — square, and solvable. It is the standard manoeuvre that turns
"too many equations" into "exactly enough".

In our code, `X` includes a column of ones for the intercept, so it really is
1,000 × 9 and `A = XᵀX` is 9 × 9.

---

## 2. Task 1 — the condition number

### The number

```
κ(XᵀX) = 2.102 × 10⁹
```

We computed it two independent ways and they agree:

* singular values of X: ratio 207,474 / 4.525 = 45,847, and `κ(XᵀX) = κ(X)²`;
* eigenvalues of `XᵀX`: ratio 4.3045 × 10¹⁰ / 20.479 = 2.102 × 10⁹.

### What it means, without the jargon

κ is an **error amplifier**. It relates a relative error in your *inputs* to a
relative error in your *answer*:

```
relative error in the answer  ≤  κ × relative error in the data
```

Double precision carries about 16 decimal digits. A κ of 2 × 10⁹ costs you
`log₁₀(2 × 10⁹) ≈ 9.3` of them. That leaves **six or seven good digits**.

Six or seven digits is plenty to predict a house price. It is not enough to
say "a bedroom adds exactly 9,441" — and that distinction is the intellectual
heart of your section.

### Why the brief's diagnosis is only half right

The brief says collinearity makes `XᵀX` nearly singular. We measured where the
conditioning actually comes from:

| Design | κ | What changed |
|---|---|---|
| Raw `XᵀX` | 2.10 × 10⁹ | — |
| Columns equilibrated | 3,750 | ÷ 560,000 — units only |
| Centred and standardised | 57.1 | ÷ 66 — collinearity |

Read that middle row. Just dividing each column by its size removes **five and
a half orders of magnitude**. Why? Because square footage is around 2,000 and
garage spaces around 1.4. Inside `XᵀX`, the big columns dominate, and the small
ones become rounding noise.

Collinearity is real — sq ft and rooms correlate at 0.965, VIF = 14.6 — but it
is worth a factor of 66, not 10⁷.

**Say it like this:** "The matrix is nearly singular, as the brief says — but we
tested *why*, and most of it is the units the features are measured in. That
matters, because the fix is different."

---

## 3. Task 2 — the three direct solvers

### Gaussian elimination with partial pivoting

The method you learned at school: use the first equation to eliminate the first
unknown from all the others, then the second unknown from the rest, and so on,
until you have a triangle. Then work backwards.

**Partial pivoting** is the safety habit: before dividing by the diagonal entry,
swap in the row below that has the largest absolute value in that column. You
never divide by something tiny, which is where rounding blows up.

> **Careful — the brief's wording is contradictory.** It says "naive Gaussian
> elimination with partial pivoting". Naive means *no* pivoting; pivoting is the
> fix for naive. We implemented both and report both. That is the honest reading,
> and it is worth a sentence in your talk.

### LU decomposition

Same arithmetic, different packaging. You write `P A = L U` where L is
lower-triangular and U upper-triangular, once. Then solving for a new set of
prices is two cheap triangular solves instead of redoing all the elimination.

Think of it as **factoring the cost**: pay once to split the matrix apart, then
reuse the pieces. In production you would factor the design once and reuse it
for every new target variable.

We verified the factorisation directly: `max|LU − PA| / max|A| = 5.7 × 10⁻¹⁹` —
the reconstruction error is at machine level.

### np.linalg.solve

LAPACK, via numpy. This is our **reference**, not a competitor. It is allowed by
the brief for exactly this purpose.

### The result

| Method | Max difference | Relative error |
|---|---|---|
| Gaussian elimination + partial pivoting | 6.8 × 10⁻¹⁰ | 1.6 × 10⁻¹⁴ |
| Gaussian elimination, no pivoting | 5.4 × 10⁻¹⁰ | 1.2 × 10⁻¹⁴ |
| LU decomposition | 4.3 × 10⁻⁹ | 7.6 × 10⁻¹⁴ |
| np.linalg.solve | — | — |

---

## 4. Task 3 — do the estimates agree, and if not, why?

**Yes, they agree** — to about 4 × 10⁻⁹ in absolute terms, which is 10⁻¹³ in
relative terms. On coefficients of order 10⁴, that is the last few bits of a
double.

Here is what they agree on:

| | coefficient |
|---|---|
| intercept | 55,551.6 |
| sqft | 116.72 |
| rooms | 9,440.99 |
| age | −829.10 |
| dist_city | −1,509.01 |
| crime_rate | −428.40 |
| school_rank | −3,264.57 |
| lot_size | 1.595 |
| garage | 5,884.63 |

### The answer the marker is really looking for

"Do they agree?" is a trap question. The interesting answer has three layers:

**Layer 1 — yes, they agree.** All three compute the same solution to the same
rounding-level accuracy.

**Layer 2 — including the one that shouldn't.** Un-pivoted elimination also
succeeded. Near-singular is not singular: the intercept column of ones gives a
healthy first pivot, and κ ≈ 2 × 10⁹ is far below the ~10¹⁶ where double
precision actually collapses. We report this honestly instead of pretending
naive elimination broke.

**Layer 3 — agreement is not accuracy.** This is the point. Three different
stable algorithms can agree with each other to 15 digits while all three are
only right to 7. They agree on the same *slightly wrong* answer, because they
are all solving the same ill-conditioned problem.

And to prove it is the problem and not the algorithm, two experiments:

* **nudge the data** — change `Xᵀy` by a relative 10⁻⁸ (the eighth decimal
  place) and the coefficients move by 0.3 %. A one-in-a-hundred-million change
  moves the answer in the third digit.
* **drop to single precision** — the identical algorithm in float32 loses five
  digits: relative error 1.4 × 10⁻⁵.

---

## 5. Task 4 — Jacobi and Gauss–Seidel

### What iteration means

Instead of eliminating, you guess. Start with all weights zero. Apply a rule
that turns your guess into a better guess. Repeat until it stops changing.

* **Jacobi** — everyone updates using **last round's** values. Fully parallel.
* **Gauss–Seidel** — updates in order, each using the **freshest** values already
  computed this round.

Same equations, different order of information. That difference decides whether
it works at all.

### The number that decides everything: spectral radius ρ

For any iterative method you can write the update as

```
error at step k+1  =  B · (error at step k)
```

where B is the "iteration matrix". The **spectral radius ρ** is the size of the
biggest multiplier in B. Each step multiplies the error by roughly ρ.

* ρ < 1 → the error shrinks → **converges**
* ρ > 1 → the error grows → **diverges**
* ρ close to 1 → converges, but glacially

### The results

| Method | ρ | Iterations | Outcome |
|---|---|---|---|
| Jacobi | **6.776** | — | **diverges** |
| Gauss–Seidel | 0.9958 | **2,336** | converges |
| SOR, ω = 1.2 | 0.9935 | **1,720** | converges |

Jacobi's residual, printed live: 6.7 → 1.4 × 10⁴ → 2.0 × 10⁸ → 2.9 × 10¹² →
4.1 × 10¹⁶ → 5.9 × 10²⁰ → 8.4 × 10²⁴ by iteration 30 — and it is still multiplying
by 6.8 every step. That is not slow convergence; it is divergence.

### Why Jacobi fails and Gauss–Seidel does not

`XᵀX` is **symmetric positive definite** (it is a Gram matrix). For SPD matrices,
Gauss–Seidel is *guaranteed* to converge — there is a theorem. Jacobi carries no
such guarantee, and here it fails badly.

Intuition: Gauss–Seidel uses the most recent information, which damps error fast;
Jacobi keeps re-injecting the previous round's error into the next round, and in
a nearly singular system that error is amplified.

**One-sentence answer:** "Jacobi's iteration matrix has spectral radius 6.78, so
each step multiplies the error by 6.8; it cannot converge. Gauss–Seidel's is
0.996, below one, and because the matrix is symmetric positive definite its
convergence is guaranteed."

---

## 6. Task 5 — SOR at ω = 1.2

### What ω does

Gauss–Seidel tends to move in the right direction but not far enough. SOR takes
the Gauss–Seidel step and then **over-corrects** by a factor ω:

```
new value = (1 − ω) · old value  +  ω · Gauss–Seidel step
```

* ω = 1 → exactly Gauss–Seidel
* 1 < ω < 2 → over-relaxation (usually faster)
* 0 < ω < 1 → under-relaxation (slower but steadier)

For SPD matrices, SOR converges for any `0 < ω < 2`. So the question is not
*whether* it converges, but *how fast*.

### The result, and the honest comparison

| ω | Iterations |
|---|---|
| 1.0 (= Gauss–Seidel) | 2,336 |
| **1.2 (as prescribed)** | **1,720** — 26 % fewer |
| 1.4 | 1,141 |
| **1.6** | **472** — 80 % fewer |
| 1.8 | 1,131 |

So ω = 1.2 helps, but only modestly. The best choice on this system is around
ω = 1.6. That is not a criticism of the brief — it is the kind of tuning a real
analyst does, and it shows you understand what ω is *for*.

**Say it like this:** "At ω = 1.2 we save 26 %. But we scanned ω, and 1.6 would
save 80 %. ω is a tuning parameter, not a constant."

---

## 7. The trap that makes your section memorable

At convergence, Gauss–Seidel reports a **relative residual of 10⁻⁸**. That looks
like a solved problem.

But its coefficients are still wrong by **8.4 × 10⁻⁶** relative to the true
solution — **846 times larger** than the residual.

* **Residual** = how well your answer satisfies the equation.
* **Error** = how far your answer is from the truth.

On a well-conditioned system these track each other. Here they don't, because
κ multiplies the gap: `error ≈ κ × residual`.

This is why the brief's own instruction — iterate until the residual is small —
is not enough on its own. **Always report κ alongside the residual.** That is
the single most useful sentence in your part of the talk.

---

## 8. The remedy — and why it belongs at the end of your section

Standardise the columns (subtract the mean, divide by the standard deviation)
and re-run the *identical* code:

| | raw | standardised |
|---|---|---|
| κ | 2.10 × 10⁹ | **57.1** |
| Jacobi | diverges | **548 iterations** |
| Gauss–Seidel | 2,336 | **180 iterations** |
| SOR ω = 1.2 | 1,720 | **129 iterations** |

Nothing about the algorithms changed. The *problem* changed.

If the marker asks "so what would you actually do?", the answer is:

1. **Centre and scale** before forming `XᵀX`. Free, and removes most of the damage.
2. **Solve by QR or SVD in production**, never by forming `XᵀX` — squaring the
   condition number is self-inflicted.
3. **Regularise if the coefficients themselves matter** — ridge, `(XᵀX + λI)β = Xᵀy`, with λ ≈ 6.8 chosen by cross-validation. It buys stability, not accuracy: prediction is 2 % worse, κ falls 57 → 48, and the spread of the collinear pair falls 15 %.

---

## 9. If you are asked to explain the code

Point at the file, not the screen:

| File | Function | What it does |
|---|---|---|
| `src/linsolve.py` | `gaussian_elimination(A, b, pivoting=True)` | elimination; `pivoting=False` gives the naive version |
| | `lu_decompose` / `lu_solve` | `P A = L U`, then two triangular solves |
| | `jacobi`, `gauss_seidel`, `sor` | the three iterative methods |
| | `spectral_radius`, `iteration_matrix` | the ρ that predicts convergence |
| `src/analysis.py` | — | runs everything, writes `output/results.json` |
| `tests/test_solvers.py` | — | 43 checks against LAPACK and known roots |

If asked "did you write it yourself?" — yes, and the proof is that every solver
is tested against an independent reference, and `np.linalg.solve` appears only
in the comparison lines.

---

## 10. The numbers you must know cold

| Number | Value |
|---|---|
| κ(XᵀX) | **2.10 × 10⁹** |
| κ(X) | 45,847 |
| digits lost | ≈ 9 of 16 |
| Max difference between direct solvers | 4.3 × 10⁻⁹ (8 × 10⁻¹⁴ relative) |
| ρ(Jacobi) | **6.78** → diverges |
| ρ(Gauss–Seidel) | 0.996 → 2,336 iterations |
| ρ(SOR 1.2) | 0.994 → 1,720 iterations (26 % fewer) |
| best ω found | 1.6 → 472 iterations |
| residual vs error | 10⁻⁸ vs 8.4 × 10⁻⁶ → 846× |
| κ after standardising | **57.1** |
| iterations after standardising | 548 / 180 / 129 |

---

## 11. Phrases for when you are stuck

* **"What is the condition number?"** → "The multiplier between a relative error
  in the data and a relative error in the answer. Ours is 2.1 billion, which
  costs about nine of double precision's sixteen digits."
* **"Why doesn't the answer come out exactly?"** → "Because a thousand houses
  don't sit on a plane. Least squares finds the best compromise; the condition
  number tells us how far that compromise can wobble."
* **"Which solver would you use?"** → "For this size, LAPACK. In production, QR
  or SVD so you never form XᵀX. For a huge sparse system where you can't
  factorise, conjugate gradients."
* **"Did the brief's prediction come true?"** → "It came true for Jacobi, which
  diverges exactly as predicted. It did not come true for naive elimination in
  double precision, and we show why. And the main cause of the conditioning
  turned out to be units, not collinearity."
* **If you simply don't know** → "We didn't test that. The natural check would
  be X — I can follow it up." Never invent a number.
