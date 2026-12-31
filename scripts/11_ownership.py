"""STEP 11: do for-profit homes get more serious violations than nonprofit ones?

Location matters a lot (step 6), so the fair comparison is between homes in the same state.
This describes 2023-2025. It does not change the model or the final test.
Limit: ownership is as of November 2026, so some homes had a different owner when inspected.
Usage: python scripts/11_ownership.py
"""
import importlib
import sys

import duckdb
import numpy as np
import pandas as pd
from joblib import Parallel, delayed
from sklearn.linear_model import LogisticRegression

sys.path.insert(0, "scripts")
s6 = importlib.import_module("06_states")
GROUPS = ["For profit", "Non profit", "Government"]
SIZE, STAFF = ["log_residents"], ["nurse_hours_prd", "rn_hours_prd", "agency_share", "weekend_ratio"]


def load():
    own = duckdb.sql("""SELECT "CMS Certification Number (CCN)" AS home_id, split_part("Ownership Type", ' - ', 1) AS owner,
                               "Provider Changed Ownership in Last 12 Months" AS changed
                        FROM read_csv('data/raw/NH_ProviderInfo*.csv', all_varchar=true)""").df()
    df = s6.load().merge(own, on="home_id", validate="m:1")
    assert set(df.owner) == set(GROUPS), set(df.owner)
    return df


def adjusted(df, facts, by_state=True):
    """Average chance for each owner type if it ran the same mix of homes (same states, years and facts)."""
    own = (df.owner.to_numpy()[:, None] == np.array(GROUPS[1:])).astype(float)
    parts = [own, pd.get_dummies(df.year).to_numpy(float)[:, 1:]]
    if by_state:
        parts.append(pd.get_dummies(df.state).to_numpy(float))
    if facts:
        F = df[facts].to_numpy(float)
        parts.append((F - F.mean(0)) / F.std(0))
    X = np.hstack(parts)
    m = LogisticRegression(alpha=1.0, max_iter=2000).fit(X, df.serious_next)
    b = m.coef_[0]
    rest = m.intercept_[0] + X[:, 2:] @ b[2:]
    return np.array([(1 / (1 + np.exp(-(rest + e)))).mean() for e in (0, b[0], b[1])])


def spread(df, facts, n=200):
    """95% ranges from re-drawing whole homes: each owner type, then for-profit minus each other type."""
    groups = list(df.groupby("home_id").indices.values())
    rng = np.random.default_rng(0)
    picks = [np.concatenate([groups[i] for i in rng.integers(0, len(groups), len(groups))]) for _ in range(n)]
    small = df[["owner", "state", "year", "serious_next"] + SIZE + STAFF]
    d = np.array(Parallel(n_jobs=4)(delayed(adjusted)(small.iloc[p], facts) for p in picks))
    d = np.column_stack([d, d[:, 0] - d[:, 1], d[:, 0] - d[:, 2]])
    return np.percentile(d, [2.5, 97.5], axis=0)


def main():
    df = load()
    print(f"{len(df):,} inspections, {df.home_id.nunique():,} homes, 2023-2025")
    out = df.groupby("owner").agg(inspections=("serious_next", "size"), serious=("serious_next", "sum"), actual=("serious_next", "mean"),
                                  residents=("avg_residents", "median"), nurse_hours=("nurse_hours_prd", "median")).loc[GROUPS]
    print(out.round(3).to_string())
    for name, facts in [("same states", []), ("same states and size", SIZE), ("same states, size and staffing", SIZE + STAFF)]:
        p = adjusted(df, facts); lo, hi = spread(df, facts)
        print(f"\n{name}: " + ", ".join(f"{g} {v:.1%}" for g, v in zip(GROUPS, p)))
        for g, i in [("Non profit", 1), ("Government", 2)]:
            print(f"   for profit minus {g.lower()}: {100 * (p[0] - p[i]):+.1f} points (95% range {100 * lo[2 + i]:+.1f} to {100 * hi[2 + i]:+.1f})")


if __name__ == "__main__":
    main()
