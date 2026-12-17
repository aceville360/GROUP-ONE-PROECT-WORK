# Presentation script — Part A

> **Note:** you are presenting **Part B**. This file is kept for reference
> and for the group. Your script is `05_PART_B_SCRIPT.md`.

Timing: **4 minutes** for slides 3–7. Roughly 550 spoken words. Rehearse once
with a timer; if you run long, cut the secant sentence on slide 5, not the
bracket story on slide 4.

Speak to the audience, not the screen. The slides carry the numbers; you carry
the argument.

---

## Slide 3 — There is not one break-even size (≈ 50 s)

> "We were asked to find the break-even size — the size at which a house stops
> losing money and starts making it.
>
> Here is the profit for a house of size *s*. Price rises steadily with size.
> Cost also rises with size, but cost has an *s-squared* term in it: big houses
> cost more than proportionally more to build. So profit goes up, peaks, and
> comes back down. It's a hill.
>
> **A hill crosses the ground twice.** We solved it exactly: 697 square feet and
> 4,303 square feet. Below 697 you can't cover your fixed costs. Above 4,303 the
> cost of size outweighs the price of size. In between, you make money — peaking
> at 32,500.
>
> So the honest answer isn't one break-even size. It's a range."

*Point at the green band when you say "in between".*

---

## Slide 4 — The bracket in the brief cannot work (≈ 60 s)

> "The brief tells us to find this root using bisection on the interval zero to
> five thousand.
>
> Bisection is the twenty-questions method: it needs the answer *inside* the
> interval, and the way we check that is to see that the function has opposite
> signs at the two ends — one end below zero, one end above. Then it must cross
> somewhere in the middle.
>
> But look at the two ends. At zero, profit is minus thirty thousand. At five
> thousand, profit is **also** minus thirty thousand. Same sign. No crossing is
> guaranteed, so bisection cannot even take its first step.
>
> This isn't a quibble — a correct implementation has to stop and raise an
> error. If it returns a number, that number is meaningless. And this is exactly
> what we'd expect from the picture: both roots are *inside* the interval, and
> the interval's endpoints are bracketing the **peak**, not a root.
>
> Our fix is one line: split at the top of the hill, twenty-five hundred, where
> the slope is zero. Now zero to twenty-five hundred contains the first root,
> and twenty-five hundred to five thousand contains the second. Both brackets
> pass the sign test.
>
> That's the part of this assignment we think matters most: a numerical method
> comes with a condition, and you have to check the condition before you trust
> the answer."

*If asked "wouldn't any student notice this?" — "Not if you call a library
function: it either throws or silently gives you a root. The point is that the
brief's own interval is invalid, and we can prove it in one line."*

---

## Slide 5 — Same root, three speeds (≈ 60 s)

> "Once we have valid brackets, we compare three methods.
>
> The teal line is bisection: halve the interval, keep the half that still has
> the sign change. On a log scale it's a straight line, which means **linear**
> convergence — you gain the same one digit per step, every step. Thirty steps.
>
> The orange line is Newton–Raphson. Instead of halving, you read the slope at
> your current guess, follow the tangent down to zero, and jump there. Near the
> answer the number of correct digits *doubles* each step. That's the plunge —
> four steps.
>
> The red line is the secant method, which is Newton without calculus: draw the
> line through your last two guesses instead of the tangent. It sits between the
> two, at order about 1.6 — the golden ratio — and it still only needs six steps
> and no derivative at all.
>
> The picture is the whole comparison. Straight line means slow but predictable;
> plunge means fast but only locally."

---

## Slide 6 — The numbers behind that picture (≈ 40 s)

> "Here are those results as a table. Thirty, four and six iterations to reach
> an accuracy of one millionth of a square foot.
>
> The important column is the fourth one: the **observed** order of convergence.
> We measured 1.00, 1.99 and 1.65 against the theoretical 1, 2 and 1.618. That
> agreement is our evidence that the implementations are correct — not just that
> they produced a plausible number.
>
> So which method wins? **Newton is fastest, and bisection is most robust.**
> Bisection cannot diverge, needs no derivative, and its error bound is known in
> advance. In production you use Newton inside a bisection safeguard — fast when
> it behaves, safe when it doesn't."

---

## Slide 7 — Newton is fast locally, fragile globally (≈ 50 s)

> "The brief asks specifically: what happens if you start Newton far from the
> root? We tested it, and the answer is uncomfortable.
>
> Start **at** the top of the hill — at twenty-five hundred — and the slope is
> zero. Newton divides by the slope. It fails on the very first step.
>
> Start **near** the top, at twenty-four ninety, and the slope is only 0.2. The
> formula still works, but it throws the next guess to minus a hundred and sixty
> thousand — two hundred and thirty times the size of the answer. It does come
> back, but it takes twelve steps instead of four.
>
> And start far to the **right**, and it converges to the *other* root entirely.
>
> So Newton's speed is a local promise, not a global one. The starting guess
> decides which answer you get — and whether you get one at all."

*Then hand over: "That's Part A. [Member 2] will take you through the regression."*

---

## Opening (if you introduce the whole talk)

Two sentences on slide 1, then move:

> "We were given a housing dataset and two numerical questions: where does
> profit reach zero, and how do we solve the regression system? Both turned out
> to be more interesting than the brief suggested — and one claim in the brief
> turned out to be only half right. We'll show you the evidence."

## Transitions you may need

* **Into Part B:** "Part A was one equation. Part B is a system of nine
  equations, and the difficulty there isn't the algorithm — it's the data."
* **If running early:** add the business framing — "for the firm, the profitable
  range is 697 to 4,303 square feet; that's a pricing and product decision, not
  just a root."

## Delivery notes

* Do not read the slides. The slide text is deliberately short so it doesn't
  compete with you.
* When you say a number, point at where it lives. "Thirty, four and six" —
  gesture at the table.
* Slow down on slide 4. That is the argument; give it room.
* If you lose your place, return to the sentence: "The method comes with a
  condition — did we check it?" It resets you to the through-line.
* Practise the bracket story three times. It is the only part that must sound
  effortless.
