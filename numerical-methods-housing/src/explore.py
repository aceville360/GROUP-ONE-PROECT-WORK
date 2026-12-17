"""Quick exploration: data shape, Part A roots, Part B conditioning."""
import json
import numpy as np
import pandas as pd

pd.set_option("display.width", 200)
pd.set_option("display.max_columns", 50)

DATA = "data/housing.csv"
META = "data/housing_meta.json"

df = pd.read_csv(DATA)
print("shape:", df.shape)
print(df.describe().T)
print("\nmissing:", df.isna().sum().sum(), "| dtypes:", df.dtypes.to_dict())
print("\ncorr:\n", df.corr(numeric_only=True).round(3))

meta = json.load(open(META))
feats = meta["features"]
true_beta = np.array([meta["true_coefficients"][f] for f in feats])

# ---------------- PART A ----------------
def P(s):
    return -30000.0 + 50.0 * s - 0.01 * s**2

print("\n--- PART A ---")
print("P(0)   =", P(0.0))
print("P(2500)=", P(2500.0))
print("P(5000)=", P(5000.0))
disc = 50**2 - 4 * (-0.01) * (-30000)
print("a,b,c =", -0.01, 50, -30000, "disc =", disc)
r1 = (5000 - np.sqrt(13_000_000)) / 2
r2 = (5000 + np.sqrt(13_000_000)) / 2
print("roots:", r1, r2, "| P:", P(r1), P(r2))

# ---------------- PART B ----------------
print("\n--- PART B ---")
X = np.column_stack([np.ones(len(df))] + [df[f].to_numpy(float) for f in feats])
y = df["price"].to_numpy(float)
A = X.T @ X
b = X.T @ y
print("X shape", X.shape, "A shape", A.shape)

sv = np.linalg.svd(X, compute_uv=False)
ev = np.linalg.eigvalsh(A)
print("singular values of X:", sv)
print("cond(X)  =", sv.max() / sv.min())
print("eig(A) min/max:", ev.min(), ev.max())
print("cond(A)  =", ev.max() / ev.min())
print("cond(A) log10 =", np.log10(ev.max() / ev.min()))
print("np.cond(A,2) =", np.linalg.cond(A, 2))

np.save("output/X.npy", X)
np.save("output/y.npy", y)

beta_ref = np.linalg.solve(A, b)
print("\nbeta_ref (via A,b):", np.round(beta_ref, 4))
print("beta_lstsq        :", np.round(np.linalg.lstsq(X, y, rcond=None)[0], 4))
print("true beta         :", np.round(true_beta, 4))

# standardised version
Xs = X.copy()
mu = Xs[:, 1:].mean(0)
sd = Xs[:, 1:].std(0, ddof=1)
Xs[:, 1:] = (Xs[:, 1:] - mu) / sd
As = Xs.T @ Xs
print("\ncond(A standardised) =", np.linalg.cond(As, 2))

# collinearity only: correlation matrix of features
R = np.corrcoef(X[:, 1:].T)
print("cond(corr) =", np.linalg.cond(R, 2))
print("corr(sqft,rooms) =", np.corrcoef(df.sqft, df.rooms)[0, 1])
print("rooms*400 ~ sqft ?", np.corrcoef(df.rooms * 400, df.sqft)[0, 1])
print(np.polyfit(df.sqft, df.rooms, 1))
