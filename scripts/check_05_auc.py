"""Is the small ranking (AUC) gain from size + staffing real? Usage: python scripts/check_05_auc.py"""
import importlib, sys
import numpy as np
from sklearn.metrics import roc_auc_score as auc
sys.path.insert(0, "scripts")
m = importlib.import_module("05_staffing_model")
df = m.load(); tr, va = df[df.year <= 2024], df[df.year == 2025]; y = va.serious_next.values
print("latest date loaded:", df.inspection_date.max().date())
A = m.OLD; B = A + m.SIZE + ["staffing_missing"]; C = B + m.STAFF
p = {k: m.s3.fit(tr, c).predict_proba(va[c])[:, 1] for k, c in zip("ABC", (A, B, C))}
rng = np.random.default_rng(0); d = []
for _ in range(500):
    i = rng.integers(0, len(y), len(y)); a, b, c = (auc(y[i], p[k][i]) for k in "ABC"); d.append((c - b, c - a))
lo, hi = np.percentile(d, [2.5, 97.5], axis=0)
print(f"AUC gain 95% range: staffing alone {lo[0]:+.4f} to {hi[0]:+.4f}; size + staffing {lo[1]:+.4f} to {hi[1]:+.4f}")
top = np.argsort(-p["C"])[:len(y) // 10]; s = va.state.iloc[top].value_counts()
print("top-10% list:", len(top), "homes; hit rate", round(y[top].mean(), 3), "; top 5 states", s.head(5).to_dict(), f"= {s.head(5).sum()/len(top):.0%}; states with none:", va.state.nunique() - len(s))
print("those 5 states are", f"{va.state.isin(s.head(5).index).mean():.0%} of all 2025 inspections")
