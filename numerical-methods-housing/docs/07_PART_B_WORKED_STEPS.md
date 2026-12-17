# Part B — the work, step by step

This is the **worked solution**, not the slide talk. Every line of arithmetic is
here, using your actual data, so you can:

* study it until the procedure makes sense,
* write it on a whiteboard if the examiner asks "show me how that works",
* or narrate it as a walkthrough video.

Each step has **[WRITE]** (what goes on the board) and **[SAY]** (what you say).
The small examples use friendly numbers; then the same steps run on the 9 × 9.

---

## The six numbers to keep in front of you

| Quantity | Value |
|---|---|
| n (houses) | 1,000 |
| Σ sqft | 1,986,126.05 |
| Σ sqft² | 4,187,313,838.5 |
| Σ price | 270,653,624.40 |
| Σ sqft · price | 571,724,933,587 |
| κ(XᵀX) | 2.10 × 10⁹ |

---

## Step 1 — Build the system (Task 1)

### What X is

One row per house. Column 1 is all ones (the intercept); columns 2–9 are the
features.

```
        intercept  sqft    rooms  age  …  garage
house 1     1      2152.36   5.0   58  …    2.0
house 2     1      1480.01   4.0    3  …    0.0
  …         …         …       …     …  …     …
```

### The rule for XᵀX

**[WRITE]**  `(XᵀX)ᵢⱼ = column i · column j`   (a dot product of two columns)

**[SAY]**  "Every entry of X-transpose-X is one column dotted with another.
Because the first column is all ones, its dot product with itself is just the
count of houses: one thousand. That's the top-left entry."

Work three real entries:

**[WRITE]**
```
(XᵀX)₁₁ = 1·1 + 1·1 + … (1000 times)        = 1,000
(XᵀX)₁₂ = Σ sqft                            = 1,986,126.05
(XᵀX)₂₂ = Σ sqft²                           = 4,187,313,838.5
(Xᵀy)₁  = Σ price                           = 270,653,624.40
(Xᵀy)₂  = Σ sqft·price                      = 571,724,933,587
```

**[SAY]**  "Notice the jump from one thousand to four billion. That gap *is*
the conditioning problem, and we can see it before we solve anything."

### The smallest version of your problem

Drop every feature except sq ft. You get a 2 × 2 system you can solve on a
napkin — and it is still your data:

**[WRITE]**
```
1,000 β₀  +  1,986,126.05 β₁  =  270,653,624.40
1,986,126.05 β₀ + 4,187,313,838.5 β₁ = 571,724,933,587.0
```

**[SAY]**  "This is our whole problem shrunk to something you can check by
hand. If you understand this, you understand the nine-by-nine."

### The condition number

**[WRITE]**  `κ(XᵀX) = σmax² / σmin² = κ(X)²`   →  2.10 × 10⁹

**[SAY]**  "The biggest singular value of X is 207,474; the smallest is 4.53.
Their ratio squared is 2.1 billion. Double precision has sixteen digits, and
log-ten of 2.1 billion is 9.3 — so about nine digits are spent before we start.
Only six or seven are trustworthy."

---

## Step 2 — Solve by elimination (Task 2)

Use a 3 × 3 with friendly numbers so every step is visible. It is a real
least-squares system (built from three houses, two features):

**[WRITE]**
```
A = [ 3   6   7 ]        b = [ 22 ]
    [ 6  14  16 ]             [ 50 ]
    [ 7  16  21 ]             [ 60 ]
```

The true answer is β = (1, 2, 1). Now find it blind, the way the algorithm does.

### 2a. Partial pivoting: choose the pivot

**[WRITE]**  look at column 1: |3|, |6|, |7|

**[SAY]**  "The biggest absolute value is 7, in row 3. Partial pivoting says:
swap it to the top before dividing. That's the whole rule."

**[WRITE]**  swap rows 1 and 3
```
[ 7  16  21 | 60 ]
[ 6  14  16 | 50 ]
[ 3   6   7 | 22 ]
```

### 2b. Eliminate column 1

**[WRITE]**
```
multiplier for row 2:  m = 6/7  ≈ 0.857143
multiplier for row 3:  m = 3/7  ≈ 0.428571

row 2  −  (6/7)·row 1 :
   14 − (6/7)·16 = 2/7 ≈ 0.285714
   16 − (6/7)·21 = −2
   50 − (6/7)·60 = −10/7 ≈ −1.428571

row 3  −  (3/7)·row 1 :
    6 − (3/7)·16 = −6/7 ≈ −0.857143
    7 − (3/7)·21 = −2
   22 − (3/7)·60 = −26/7 ≈ −3.714286
```
```
[ 7   16    21 | 60        ]
[ 0   2/7   −2 | −10/7     ]
[ 0  −6/7   −2 | −26/7     ]
```

### 2c. Eliminate column 2

**[WRITE]**  column 2 candidates: |2/7| = 0.286 and |−6/7| = 0.857 → swap rows 2 and 3

**[SAY]**  "Same rule again — and this is the part people forget. You pivot at
*every* column, not just the first."

```
[ 7   16    21 | 60        ]
[ 0  −6/7   −2 | −26/7     ]
[ 0   2/7   −2 | −10/7     ]
```
```
m = (2/7) ÷ (−6/7) = −1/3

row 3 − (−1/3)·row 2 :
   −2 + (1/3)(−2) = −8/3
   −10/7 + (1/3)(−26/7) = −8/3
```
```
[ 7   16    21 | 60    ]
[ 0  −6/7   −2 | −26/7 ]
[ 0    0  −8/3 | −8/3  ]
```

### 2d. Back substitution

**[WRITE]**
```
β₃ = (−8/3) ÷ (−8/3)                    = 1
β₂ = (−26/7 − (−2)(1)) ÷ (−6/7)         = 2
β₁ = (60 − 21·1 − 16·2) ÷ 7             = 1
```

**[SAY]**  "Bottom row first, then substitute upward. That's all elimination is."

### 2e. The same steps give LU

**[SAY]**  "LU is not a different method — it's the same elimination with the
multipliers written into a matrix instead of thrown away."

**[WRITE]**
```
L = [ 1      0     0 ]      U = [ 7   16   21 ]      P = rows (3, 1, 2)
    [ 3/7    1     0 ]          [ 0  −6/7   −2 ]
    [ 6/7  −1/3    1 ]          [ 0    0  −8/3 ]
```
Check: `P·A = L·U` exactly, which we verified numerically.

**[SAY]**  "The multipliers 3/7, 6/7, −1/3 are the numbers we divided by going
down. L stores them, U keeps the result, and together they replay the
elimination whenever we need it for a new right-hand side."

---

## Step 3 — The same on your data

### The 2 × 2, no pivoting

**[WRITE]**
```
1,000 β₀ + 1,986,126.05 β₁ = 270,653,624.40
1,986,126.05 β₀ + 4,187,313,838.5 β₁ = 571,724,933,587

m = 1,986,126.05 ÷ 1,000 = 1,986.126
```

**[SAY]**  "Look at that multiplier — nearly two thousand. Not because maths
is hard, but because the intercept column is in ones and the sq ft column is in
thousands. That is the units problem, in a system you can hold in your head."

```
col 2 : 4,187,313,838.5 − 1,986.126 × 1,986,126.05 = 242,617,152.0
rhs   : 571,724,933,587 − 1,986.126 × 270,653,624.40 = 34,172,719,639.2

β₁ = 34,172,719,639.2 ÷ 242,617,152.0 = 140.850387
β₀ = (270,653,624.40 − 1,986,126.05 × 140.850387) ÷ 1,000 = −9,092.9975
```

### With pivoting

**[SAY]**  "Pivoting swaps the rows first, because sq ft's column entry is
bigger than the intercept's. The multiplier drops from 1,986 to 0.0005 — and
the answer is identical: β₁ = 140.850387. Pivoting changes the arithmetic, not
the answer."

### The real 9 × 9

**[WRITE]**
```
max |β − β_LAPACK|:
   elimination + pivoting   6.8 × 10⁻¹⁰
   elimination, no pivoting 5.4 × 10⁻¹⁰
   LU                       4.3 × 10⁻⁹
   relative                  ≈ 8 × 10⁻¹⁴

LU factorisation check on the full system:
   max |LU − PA| / max |A| = 9.5 × 10⁻²⁰
```

---

## Step 4 — Do the estimates agree? (Task 3)

**[WRITE]**
```
β = (55,551.60, 116.72, 9,440.99, −829.10, −1,509.01,
     −428.40, −3,264.57, 1.59, 5,884.63)
```

**[SAY]**  "Yes — all three land on the same vector, to about 8 × 10⁻¹⁴
relative. On coefficients of order ten thousand, that's the last few bits."

**[SAY]**  "But agreeing is not the same as being accurate. All three are
stable, so they compute the same answer — and that answer is only right to
about seven digits."

**[WRITE]**
```
nudge b by 10⁻⁸ (relative)  →  β moves by 3 × 10⁻³   (0.3 %)
same code in float32        →  relative error 1.4 × 10⁻⁵
```

**[SAY]**  "A one-in-a-hundred-million change in the data moves the answer in
the third digit. That's the condition number at work, not a bug."

---

## Step 5 — Iterate instead (Task 4)

### The update rules

**[WRITE]**
```
Jacobi        xᵢᵏ⁺¹ = ( bᵢ − Σⱼ≠ᵢ aᵢⱼ xⱼᵏ ) / aᵢᵢ        (old values)
Gauss–Seidel  same, but use the new x₁, x₂ … as soon as they exist
```

### Worked: a 2 × 2 you can do in your head

**[WRITE]**
```
4x₁ +  x₂ = 1
 x₁ + 3x₂ = 2
```

**Jacobi**, starting from (0, 0):

**[WRITE]**
```
step 1:  x₁ = (1 − 1·0)/4 = 0.250000      x₂ = (2 − 1·0)/3 = 0.666667
step 2:  x₁ = (1 − 0.666667)/4 = 0.083333 x₂ = (2 − 0.250000)/3 = 0.583333
step 3:  x₁ = (1 − 0.583333)/4 = 0.104167 x₂ = (2 − 0.083333)/3 = 0.638889
true:    x₁ = 1/11 = 0.090909             x₂ = 7/11 = 0.636364
```

**[SAY]**  "Each line uses the *previous* row's numbers — that's Jacobi. It
creeps toward the answer."

**Gauss–Seidel**, same start:

**[WRITE]**
```
step 1:  x₁ = (1 − 0)/4   = 0.250000
         x₂ = (2 − 0.250000)/3 = 0.583333     ← uses the NEW x₁
step 2:  x₁ = (1 − 0.583333)/4 = 0.104167
         x₂ = (2 − 0.104167)/3 = 0.631944
```

**[SAY]**  "The only difference is that Gauss–Seidel uses the value it just
computed. That single change is why it usually converges about twice as fast."

### Why one of them fails here

**[WRITE]**  `error at step k+1 ≈ ρ(B) · error at step k`

**[SAY]**  "ρ is the spectral radius — the biggest multiplier in the update.
Below one, error shrinks; above one, it grows. For this little system ρ = 0.29,
so it converges fast."

**[WRITE]**
```
our 9×9:   ρ(Jacobi) = 6.776   →  6.8× growth per step  →  diverges
           ρ(Gauss–Seidel) = 0.9958  →  2,336 iterations
```

**[SAY]**  "Six point eight means the error is multiplied by nearly seven every
step: 6.7, then 14,000, then 200 million, then two and a half trillion… it
overflows at iteration 171."

---

## Step 6 — SOR (Task 5)

### The rule

**[WRITE]**
```
xᵢᵏ⁺¹ = (1 − ω)·xᵢᵏ  +  ω·( Gauss–Seidel value )
ω = 1  →  exactly Gauss–Seidel;   0 < ω < 2  required for SPD systems
```

### One step on your system

**[WRITE]**
```
Gauss–Seidel first component:  x₁ = b₁/a₁₁ = 270,653,624.40 / 1,000 = 270,653.62
SOR, ω = 1.2:                  x₁ = 0 + 1.2 × 270,653.62 = 324,784.35
```

**[SAY]**  "It deliberately goes 20 % further than Gauss–Seidel would. On this
system that extra push helps."

### Results

**[WRITE]**
```
ω = 1.0   2,336 iterations
ω = 1.2   1,720   (−26 %)     ← the brief's value
ω = 1.6     472   (−80 %)     ← the value that actually works best
```

**[SAY]**  "Omega is a tuning parameter, not a constant. You find it by
scanning the spectrum, which is what this table is."

---

## Step 7 — The trap, worked

**[WRITE]**
```
Gauss–Seidel converged with   ‖b − Aβ‖ / ‖b‖  = 9.97 × 10⁻⁹
but the coefficients are off   ‖β − β_true‖ / ‖β_true‖ = 8.43 × 10⁻⁶

ratio = 846×
```

**[SAY]**  "Residual asks: does my answer satisfy the equation? Error asks: is
it the right answer? On a well-conditioned system those move together. Here they
are 846 times apart, and the condition number is what sits between them."

---

## Step 8 — The fix, worked

**[WRITE]**
```
standardise:  z = (x − mean) / standard_deviation

sq ft:  mean = 1,986.13,  sd = 492.81
a 2,000 sq ft house  →  z = (2,000 − 1,986.13)/492.81 = 0.028
a 3,000 sq ft house  →  z = (3,000 − 1,986.13)/492.81 = 2.057
```

**[SAY]**  "Every column is now measured in the same units — standard
deviations — so no column can dominate. The diagonal of X-transpose-X becomes
about 999 for every feature instead of ranging from three thousand to four
billion."

**[WRITE]**
```
κ:  2.10 × 10⁹  →  57.1
Jacobi        diverges  →  548 iterations
Gauss–Seidel     2,336  →  180
SOR ω = 1.2      1,720  →  129
```

**[SAY]**  "Same data, same code. Only the units changed."

---

## Step 9 — Three things to be able to do on a board

**(a) Why κ(XᵀX) = κ(X)²**
> `XᵀX` has singular values σᵢ². The ratio of largest to smallest therefore
> squares: `(σmax/σmin)² = κ(X)²`.

**(b) One Jacobi step, by hand**
> `xᵢ = (bᵢ − Σ aᵢⱼxⱼ)/aᵢᵢ`, all x from the previous round.

**(c) The top-left entry of XᵀX**
> Column 1 is all ones, so `(XᵀX)₁₁` = 1 + 1 + … a thousand times = **1,000**.

---

## If you are asked "why does it matter?"

Because the deliverable is not the number — it is knowing how far to trust it.
κ = 2.1 × 10⁹ says: trust the prediction to about seven digits, do not trust a
single coefficient on its own, and standardise before you solve. That is the
practical answer, and every figure above supports it.
