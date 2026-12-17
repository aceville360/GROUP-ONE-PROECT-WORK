# Start here

This is the version of the assignment written for someone who did not study
maths. Nothing below assumes calculus, and every symbol is explained the first
time it appears.

Read this once end-to-end (20 minutes), then read the presentation script.

---

## 1. What the assignment is actually asking

The brief is written like a technical spec, but underneath it asks four plain
questions:

| The brief says | It really means |
|---|---|
| "Find the break-even house size" | At what size does profit turn from negative to positive — and back? |
| "Solve the normal equations" | Find the best-fit line through 1,000 houses. |
| "Compare the methods" | Which one is fastest, which one is safest, and why? |
| "Explain the near-singularity" | Why does this dataset make the maths fragile, and what do we do about it? |

You are being marked on **whether you understand the methods**, not on whether
you can do arithmetic. That is why the deliverables are a presentation, a
report, working code and a Q&A — four chances to show understanding.

## 2. The whole analysis in one paragraph

We asked where profit is zero and found **two** answers, not one — because
profit is a hill, and a hill crosses zero twice. The bracket the brief gave us
starts and ends on the same side of zero, so the safest method in the world
(bisection) cannot even begin; we fixed it by splitting the bracket at the top
of the hill. Newton's method found the same answer in 4 steps instead of 30,
but only because we started it in a good place: started at the top of the hill
it divides by zero. For the regression, the system is genuinely ill-conditioned,
and we showed that **most of that comes from the units the features are measured
in**, not from the collinear pair the brief blames. Standardising the columns
fixes five of the nine lost digits, and makes the iterative solvers behave.

## 3. Part A, without calculus

### The setup

Profit = price − cost.

* `price(s) = 50,000 + 150s` — each extra square foot sells for 150.
* `cost(s) = 80,000 + 100s + 0.01s²` — each extra square foot costs 100, *plus*
  a term that grows with the square of size.

That last term is the whole story. Building costs rise faster than linearly —
big houses need more than proportionally more work. So profit rises, peaks, and
falls. Subtract and you get:

```
P(s) = −0.01 s² + 50 s − 30,000
```

The `−0.01 s²` is why the graph is a **downward parabola** (a hill).

### Why there are two answers

A hill crosses the ground line twice. We solved it exactly:

```
s = (5,000 ± √13,000,000) / 2  =  697.22   and   4,302.78
```

**Business reading:** below 697 sq ft you are too small to cover the fixed
costs; above 4,303 sq ft the quadratic cost term eats the profit. Between them,
you make money. Peak profit is 32,500 at 2,500 sq ft.

### Why the brief's bracket is broken

Bisection works like the game of "20 questions". You need a range where the
answer is *inside*, and you check that by seeing that the function has opposite
signs at the two ends: one end negative, one end positive, so it must cross zero
somewhere in between.

The brief says use `[0, 5000]`. But:

* `P(0) = −30,000`
* `P(5000) = −30,000`

Both ends are negative. The sign never changes. The two roots are *inside* the
range, but they are both between the endpoints — the ends don't bracket a root,
they bracket the **peak**. So the test fails and a correct program must refuse.

Our fix: split at the top of the hill, `s = 2500`, where the slope is zero.
Then `[0, 2500]` contains the first root and `[2500, 5000]` contains the second.
Both brackets now pass the sign test.

> This is the single best thing in our submission. It shows we checked the
> condition a method requires instead of blindly typing it in.

### The three methods, as pictures

* **Bisection** — keep halving. Slow but cannot fail. 30 steps.
* **Newton–Raphson** — draw the tangent line at your current guess, see where it
  hits zero, jump there. Very fast (4 steps) *if* you start close.
* **Secant** — same idea, but instead of a tangent you use the line through your
  last two guesses. No derivative needed. 6 steps.

The jargon you'll hear:

* **Order of convergence (p)** — how fast the error shrinks.
  p = 1 means the error is multiplied by a constant each step (linear).
  p = 2 means the number of correct digits *doubles* each step (quadratic).
  We measured 1.00, 1.99 and 1.65 against theory's 1, 2 and 1.618.
* **Tolerance** — the accuracy at which you stop. We used 10⁻⁶ sq ft.
* **Robust** — keeps working when conditions are bad. Bisection is robust;
  Newton is fast but brittle.

### What goes wrong with Newton

Newton divides by the slope. At the top of the hill the slope is zero, so it
divides by zero — game over at the first step. Start just beside the top
(`s = 2490`) and the slope is 0.2, so the jump is enormous: 160,005 units away,
230 times the size of the answer. It crawls back, but takes 12 steps instead of 4.

Start far to the right and it finds the *other* root. So the starting guess
decides which answer you get — the method has a "basin of attraction".

## 4. Part B, without matrix algebra

### What "solving the normal equations" means

You have 1,000 houses with 8 features each and their prices. You want a weight
for each feature, so that `price ≈ intercept + w₁·sqft + w₂·rooms + …`.

The classic textbook route is to build `XᵀX` — a 9×9 table of sums and
cross-products — and solve `(XᵀX)β = Xᵀy` for the weights β. That's the "normal
equations". We had to implement the solvers ourselves.

### What a condition number (κ) is

Think of a badly calibrated scale: you put on 1 kg, it might read 0.98 or 1.02.
Now imagine a formula that multiplies that wobble by a billion.

The **condition number** is that multiplier. It relates the relative error in
your *inputs* to the relative error in your *answer*:

```
relative error in answer  ≤  κ × relative error in data
```

For our data, `κ = 2.10 × 10⁹`. Double precision carries about 16 digits.
Losing log₁₀(2.1 × 10⁹) ≈ 9.3 of them leaves roughly 6–7 trustworthy digits.
That's fine for predicting a price; it's not fine for claiming "a bedroom is
worth exactly 9,441".

### The finding that matters

We measured κ three ways:

| Preparation | κ | What changed |
|---|---|---|
| Raw | 2.10 × 10⁹ | — |
| Columns equilibrated | 3,750 | ÷ 560,000 — just fixing units |
| Centred + standardised | 57.1 | ÷ 66 — this is the collinearity |

So the brief is right that the matrix is nearly singular, but wrong about the
main cause. Square footage is around 2,000; garage spaces around 1.4. When you
form `XᵀX`, the big columns dominate and the small ones become invisible
noise. That's a **units** problem, and it's free to fix.

Collinearity is real — sq ft and rooms correlate at 0.965, VIF 14.6 — but it is
worth a factor of 66, not 10⁷.

### Direct versus iterative

* **Direct** (Gauss elimination, LU): do a fixed amount of work and get the
  answer. Here all three agree to ~10⁻¹⁴.
* **Iterative** (Jacobi, Gauss–Seidel, SOR): improve a guess over and over until
  it stops changing.

The number that decides whether an iterative method works is the **spectral
radius** ρ — the factor by which the error changes each iteration.

* ρ < 1 → converge.
* ρ > 1 → diverge (grow).

Jacobi here: ρ = 6.78, so each step multiplies the error by 6.8. It explodes.
Gauss–Seidel: ρ = 0.9958, technically converging, but 2,336 iterations. SOR at
ω = 1.2: 1,720. SOR at ω = 1.6: 472 — so the prescribed ω is not a good choice.

### The trap: residual is not error

* **Residual** = "how well does my answer satisfy the equation?"
* **Error** = "how far is my answer from the truth?"

On a well-conditioned problem these are similar. Here, Gauss–Seidel reaches a
residual of 10⁻⁸ while its coefficients are still wrong by 8.4 × 10⁻⁶ — **850
times worse**. You can satisfy the equation perfectly and still be far from the
right answer, precisely because the problem is ill-conditioned.

## 5. Part C, without maths

**Why it hurts direct solvers:** the algorithm is fine; the problem is not. The
error bound is κ × data error, so nine of your sixteen digits are spent before
you start.

**Why it hurts iterative solvers:** the convergence factor is roughly
`1 − O(1/κ)`, so as κ grows the factor creeps toward 1 and convergence stalls.
The iteration count grows with κ.

**Why it hurts the statistics:** when two features carry the same information,
you can shift weight from one to the other and the predictions barely change.
That's what our bootstrap shows — the two coefficients slide along a line,
correlation −0.97. The *model* is fine; the *individual coefficients* are not
separately identified.

**The fix — ridge regression.** Add a penalty for large coefficients to the
objective:

```
minimise  ||Xβ − y||²  +  λ||β||²
```

which is the same as solving `(XᵀX + λI)β = Xᵀy`. The `λ` is chosen by
cross-validation. On our data λ ≈ 6.8.

Honest result: prediction gets 2 % *worse*, but κ falls from 57 to 48 and the
spread of the two collinear coefficients falls about 15 %. Ridge buys
**stability**, not accuracy — which is exactly what you'd expect when the model
is already correct and only the coefficients are unstable.

---

## 6. Which section are you presenting — Part B

You've taken **linear systems (slides 8–13)**. That is the most technical block
in the deck, so this document is paired with three dedicated ones:

* `04_PART_B_GUIDE.md` — the understanding, organised by the brief's five tasks
* `05_PART_B_SCRIPT.md` — the word-for-word talk, 6 minutes 15 seconds
* `06_PART_B_QA.md` — the 20 questions you are most likely to get

Why Part B is a good choice, despite being the hardest to defend:

1. **It contains the project's headline finding.** "Most of the ill-conditioning
   is unit scaling, not collinearity" is the one result in this submission that
   shows independent thought rather than correct execution.
2. **It has the only live demonstration.** Jacobi diverging on screen is worth
   more than any slide.
3. **The tasks are unusually well-specified.** Five numbered questions, each with
   a number for an answer. You are never asked to invent structure.
4. **Your instinct for evidence helps.** The section is a sequence of
   "claim → measurement → caveat", which is exactly how you'd cross-examine.

The mitigation for the difficulty is preparation, not talent: the script is
written, the demo is built and tested, and every number in it is in
`output/results.json`.

Suggested split for four members:

| Member | Slides | Job |
|---|---|---|
| 1 | 3–7 | Part A: profit, the bracket flaw, three methods, Newton failure |
| **2 (you)** | **8–13** | **Part B: κ, direct solvers, Jacobi/GS/SOR, standardisation** |
| 3 | 14–15 | Part C: why it hurts, ridge |
| 4 | 16–17 | Evidence, recommendations, closing |

Part A's script (`02_PRESENTATION_SCRIPT.md`) is still in the repo in case the
group reallocates.

## 7. If you get a question you can't answer

Three honest moves, in order:

1. **Go back to the definition.** "Let me start from what bisection requires…"
   Most questions are answered by restating the condition the method needs.
2. **Use the number on your slide.** "We actually measured that — it's in row
   three: 2,336 iterations." Pointing at evidence is a complete answer.
3. **Say so, then offer the follow-up.** "We didn't test that; the natural next
   check would be X. I can follow up." Lecturers mark that better than a bluff.

Never invent a number. Every figure in this project is in
`output/results.json` — one file, all of them.

## 8. Before you submit — checklist

- [ ] Put **your name and student ID** on the report (item 7 of the instructions).
      The template has `[Member 1] …` placeholders on the cover slide.
- [ ] Open `Group1_Report.pdf` and confirm it is **2 pages** after you add names.
- [ ] Run `python3 tests/test_solvers.py` and screenshot "43 passed, 0 failed".
- [ ] Confirm the code in `src/` has no `np.linalg.solve` except in the comparison
      paths (the brief allows it "only as reference").
- [ ] Rehearse Part A out loud once with a timer: **4 minutes**.
- [ ] Each member answers one Q&A question — decide who covers which area.

## 9. About class notes

If you have them, send them — but they are not blocking. The three things I
would look for are:

1. **The stopping rule** — do they stop on the step size `|x_{k+1} − x_k|`, on
   `|f(x)|`, or on the bracket width? We used `|step| < tol`, and said so.
2. **Notation conventions** — e.g. whether ω multiplies the Gauss–Seidel update
   the way we wrote it, and how they label the LU factors.
3. **Presentation expectations** — anything the lecturer said about format,
   length, or which topic each group member should take.

Everything else (the methods, the formulas, the convergence orders) is standard
and already correct here.
