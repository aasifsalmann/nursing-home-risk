"""Does the ownership finding hold up? Usage: python scripts/check_11.py"""
import importlib, sys
import numpy as np, pandas as pd
from joblib import Parallel, delayed
sys.path.insert(0, "scripts")
m = importlib.import_module("11_ownership"); df = m.load()
gap = lambda d, f=[]: 100 * (lambda p: p[0] - p[1])(m.adjusted(d, f))
# 1. No model: within each state, for-profit rate minus nonprofit rate, weighted by the smaller group
d = df[df.owner != "Government"]
t = d.groupby(["state", "owner"]).serious_next.agg(["mean", "size"]).unstack()
t = t[(t["size"].min(axis=1) >= 20)]; w = t["size"]["For profit"] * t["size"]["Non profit"] / t["size"].sum(axis=1)
diff = t["mean"]["For profit"] - t["mean"]["Non profit"]
print(f"no model, within state: {100 * np.average(diff, weights=w):+.1f} points; for-profit higher in {(diff > 0).sum()} of {len(diff)} states; model: {gap(df):+.1f}")
# 2. Each year alone
for y, g in df.groupby("year"): print(y, f"{len(g):,} inspections: {gap(g):+.1f} points")
# 3. Drop homes that changed owner in the last 12 months
print("changed-owner values:", df.changed.value_counts().to_dict()); s = df[df.changed == "N"]; print(f"without recent owner changes ({len(s):,}): {gap(s):+.1f} points")
# 4. How big a gap appears by chance if owner labels are shuffled inside each state (whole homes)?
h = df.drop_duplicates("home_id")[["home_id", "state", "owner"]]; rng = np.random.default_rng(0)
labels = [df.home_id.map(h.set_index("home_id").groupby("state").owner.transform(lambda x: rng.permutation(x.values))) for _ in range(100)]
small = df[["state", "year", "serious_next"]]
p = Parallel(n_jobs=4)(delayed(m.adjusted)(small.assign(owner=l), []) for l in labels); f = [100 * (a[0] - a[1]) for a in p]
print(f"shuffled owners: {min(f):+.1f} to {max(f):+.1f} points")
