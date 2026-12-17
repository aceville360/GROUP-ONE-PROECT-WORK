# Presentation script — Part B (slides 8–13)

**Target: 6 minutes 15 seconds.** About 900 spoken words.

Read the cheat sheet on the next page twice before you rehearse. Then rehearse
the transitions — they are what make a technical talk sound composed.

---

## Cheat sheet — hold this while you speak

| | |
|---|---|
| κ(XᵀX) | **2.10 × 10⁹** → ~9 of 16 digits gone |
| κ of X alone | 45,847 (it gets squared) |
| Direct solvers agree to | ~10⁻¹³ relative |
| Jacobi ρ | **6.78 → diverges** |
| Gauss–Seidel | ρ 0.996 → **2,336** iterations |
| SOR ω = 1.2 | **1,720** (26 % fewer) |
| SOR ω = 1.6 | 472 (80 % fewer) |
| residual vs error | 10⁻⁸ vs 8.4 × 10⁻⁶ → **846×** |
| after standardising | κ **57**, GS **180**, Jacobi **548** |

If you forget everything: **"Two billion. Nine digits. Jacobi explodes. Standardise and it's fine."**

---

## Slide 8 — the system, and its condition number (≈ 75 s)

> "Thank you [name]. Part A was one equation. Part B is a system of nine
> equations: an intercept and one weight for each of the eight features.
>
> We have a thousand houses, so a thousand equations and nine unknowns. There's
> no exact answer — prices don't sit perfectly on a plane — so 'solve' means
> find the nine weights that minimise the total squared error. That's the normal
> equations, X-transpose-X beta equals X-transpose y.
>
> Why X-transpose-X? Because you can't invert a thousand-by-nine rectangle.
> X-transpose-X is nine-by-nine — square, and solvable. It's the standard move
> that turns 'too many equations' into 'exactly enough'.
>
> Now the number that governs everything: the **condition number is 2.1
> billion**. Think of it as an error amplifier — it's the multiplier between a
> wobble in the data and a wobble in the answer. Double precision carries about
> sixteen digits. Two billion costs us about nine of them, so only six or seven
> are trustworthy.
>
> And you can see it in the picture: one direction in the data is almost
> invisible. Its singular value is four and a half, against two hundred thousand
> for the strongest."

*Point at the small red bar.*

---

## Slide 9 — where the conditioning comes from (≈ 65 s)

> "The brief says the cause is collinearity — square footage and rooms are
> nearly the same variable.
>
> That's true, but we tested *where* the conditioning actually comes from, and
> most of it is something else entirely.
>
> Raw, the condition number is 2.1 billion. Just divide each column by its size
> — fix the units — and it falls to 3,750. That's a factor of five hundred and
> sixty thousand, from units alone. Square footage is measured in thousands,
> garage spaces in ones, and inside X-transpose-X the big columns drown out the
> small ones.
>
> Standardising the rest of the way takes it to **57**. That last factor of 66
> is the collinearity. Real, but small.
>
> This matters because the fix is different. If it's collinearity you need
> regularisation. If it's units, you need to centre and scale — which is free."

---

## Slide 10 — three direct solvers (≈ 85 s)

> "Task two: solve it three ways.
>
> Gaussian elimination with partial pivoting — eliminate unknowns one at a time,
> and before each division swap in the row with the biggest number so you never
> divide by something tiny. That's the pivoting.
>
> One note on the brief's wording: it says 'naive elimination *with* partial
> pivoting', which is a contradiction — naive means no pivoting, pivoting is the
> fix for naive. We implemented both and report both.
>
> LU decomposition — same arithmetic, packaged so you factor the matrix once and
> reuse it. We checked the factorisation itself: the reconstruction error is at
> machine level.
>
> And numpy's solve, as the reference.
>
> **Do they agree? Yes — to about one part in ten to the thirteen.** On
> coefficients of order ten thousand, that is the last few bits of a double.
>
> But look at what that agreement does and does not mean. It means all three
> compute the same solution. It does **not** mean that solution is accurate to
> fifteen digits.
>
> Two experiments show it's the problem, not the algorithm. Nudge the data in
> the eighth decimal place and the coefficients move in the third — a 0.3 %
> change from a one-in-a-hundred-million input. And in single precision, the
> same algorithm loses five digits.
>
> One honest correction: un-pivoted elimination did **not** fail here. Near
> singular is not singular, and two billion is far below the ten-to-the-sixteen
> where double precision actually collapses."

---

## Slide 11 — Jacobi explodes (≈ 70 s)

> "Task four: iterative methods. Instead of eliminating, you guess and improve.
>
> Jacobi updates every unknown using last round's values — fully parallel.
> Gauss–Seidel updates in order, each using the freshest values already computed.
>
> Whether that converges is decided by one number, the **spectral radius**: the
> factor by which the error is multiplied each step. Below one, it shrinks.
> Above one, it grows.
>
> Jacobi's is **6.78**. So each step multiplies the error by nearly seven.
>
> **[DEMO]** — let me show you rather than tell you."

*Run `python3 src/demo_part_b.py --slow` — it takes about 18 seconds, printing one
section at a time. A saved transcript is at `output/demo_output.txt` if the laptop
misbehaves. Talk over the Jacobi table:*

> "There's the residual going six, fourteen thousand, two hundred million,
> two-and-a-half trillion, four times ten to the sixteen… and at iteration 171
> it overflows to infinity. Jacobi does not slow down on this system — it
> explodes."

*Let the demo continue to the end or pause it; you'll return to it on slide 13.*

> "Gauss–Seidel's spectral radius is 0.996 — below one, so it converges. But
> barely: **2,336 iterations**. It works because X-transpose-X is symmetric
> positive definite, which guarantees Gauss–Seidel converges. Jacobi has no such
> guarantee, and here it fails."

---

## Slide 12 — SOR, and the trap (≈ 85 s)

> "Task five: SOR with omega equals 1.2.
>
> Gauss–Seidel moves in the right direction but doesn't go far enough, so SOR
> over-corrects by a factor omega. Omega equals one is exactly Gauss–Seidel.
> Between one and two it over-relaxes.
>
> At 1.2 we get **1,720 iterations instead of 2,336 — 26 % fewer.**
>
> But we scanned omega, and 1.2 is not the best choice. At 1.6 it's **472
> iterations — 80 % fewer.** Omega is a tuning parameter, not a constant. That's
> the kind of thing you'd actually do in practice.
>
> Now — the most important slide in my section.
>
> Look at Gauss–Seidel. Residual: ten to the minus eight. That looks solved.
>
> But its coefficients are still wrong by eight times ten to the minus six —
> **850 times larger than the residual suggests.**
>
> Because residual and error are different things. Residual asks: how well does
> my answer satisfy the equation? Error asks: how far is it from the truth? On
> an ill-conditioned system you can satisfy the equation and still be wrong,
> because the condition number sits between the two.
>
> That's why the brief's instruction — iterate until the residual is small — is
> not sufficient on its own. You have to report the condition number alongside
> it."

---

## Slide 13 — the fix (≈ 55 s)

> "So what do we do? Standardise the columns — subtract the mean, divide by the
> standard deviation — and run the *identical* code.
>
> Condition number: **two billion down to 57.**
> Jacobi: diverges → **548 iterations**.
> Gauss–Seidel: 2,336 → **180**.
> SOR: 1,720 → **129**.
>
> Nothing about the algorithms changed. The problem changed.
>
> So our recommendation is: centre and scale before you form X-transpose-X; use
> QR or SVD in production so you never form it at all; and if the coefficients
> themselves matter, regularise — ridge, with lambda about 6.8 chosen by
> cross-validation. That buys stability, not accuracy: prediction is 2 % worse,
> but the coefficients stop sliding around.
>
> Thank you — [next speaker] will take you through what this means for the
> business."

---

## If you are running late: the 3-minute version

Cut slides 10 and 12 and say one sentence each:

* "All three direct solvers agree to 10⁻⁹ — but agreement isn't accuracy; the
  answer is only good to seven digits."
* "SOR at 1.2 saves 26 % over Gauss–Seidel; a scan shows 1.6 saves 80 %."

Then go straight to slide 13. **Never cut slide 11** — Jacobi diverging is the
demonstration, and the live demo is what people remember.

## Delivery notes

* **Numbers:** say them slowly and point at where they are on the slide. "Six
  point seven eight" — pause — "which is above one, so it diverges."
* **The demo:** run it once, at slide 11, and let it scroll while you talk. If the
  laptop misbehaves, do not debug it on stage — open `output/demo_output.txt` or
  read the Jacobi row from the slide's figure.
* **The correction:** deliver it flatly, no apology. "We tested it; here's what
  we found." That reads as rigour, not as contradicting the lecturer.
* **Transitions** are where marks are won. Learn these three sentences exactly:
  * into slide 9: "The brief says the cause is collinearity — we tested where it
    actually comes from."
  * into slide 11: "Whether that converges is decided by one number."
  * into slide 12: "Now — the most important slide in my section."
