"""Are the state gaps real and lasting? Usage: python scripts/check_06.py"""
import importlib, sys
import numpy as np, pandas as pd
sys.path.insert(0, "scripts")
m = importlib.import_module("06_states")
df = m.load(); print("latest date:", df.inspection_date.max().date())
n = df.groupby("state").size(); big = sorted(n[n >= 100].index); d = df[df.state.isin(big)]
sd = lambda p: m.logit(p).std()
# 1. Same states high in both periods?
a, b = (m.adjusted(d[d.year <= 2024], m.HOME, big), m.adjusted(d[d.year == 2025], m.HOME, big))
print(f"2023-24 vs 2025 state ranking: rank correlation {pd.Series(a).corr(pd.Series(b), method='spearman'):.2f}")
# 2. How big would gaps look if state meant nothing?
rng = np.random.default_rng(0)
fake = [sd(m.adjusted(d.assign(state=rng.permutation(d.state.values)), m.HOME, big)) for _ in range(40)]
print(f"spread real {sd(m.adjusted(d, m.HOME, big)):.3f} vs shuffled states max {max(fake):.3f}")
# 3. Model-free: compare only homes in the same size, staffing and past-violation group
q = lambda c, k: pd.qcut(d[c].rank(method="first"), k, labels=False)
cell = q("avg_residents", 3) * 9 + q("nurse_hours_prd", 3) * 3 + q("prev_violations", 3)
w = cell.value_counts(normalize=True)
r = d.assign(cell=cell).groupby(["state", "cell"]).serious_next.agg(["mean", "size"]).reset_index()
r["w"] = r.cell.map(w); r = r[r["size"] >= 5]
match = r.groupby("state").apply(lambda g: np.average(g["mean"], weights=g.w))
mod = pd.Series(m.adjusted(d, m.HOME + m.PAST, big), index=big)
print(f"matched groups vs model: correlation {match.corr(mod):.2f}")
print((pd.DataFrame({"matched": match, "model": mod}).loc[[s for s in ["UT","CO","IL","MI","OH","PA","CA","TX","FL","IN","AZ"] if s in big]]).round(3).to_string())
