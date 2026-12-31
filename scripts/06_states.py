"""STEP 6: do similar homes face different odds in different states?

Method: fit one model with a term for each state plus facts about the home. Then take the
SAME group of homes (the whole country's), pretend all of them sit in state X, and average
their predicted chances. Differences that remain are not explained by those facts.

This describes 2023-2025. 2026 is still not loaded.
Usage: python scripts/06_states.py
"""
import duckdb
import numpy as np
import pandas as pd
from joblib import Parallel, delayed
from sklearn.linear_model import LogisticRegression

HOME = ["log_residents", "nurse_hours_prd", "rn_hours_prd", "agency_share", "weekend_ratio"]
# Past violations are written by the same state's inspectors, so adjusting for them may hide
# part of the state effect. That is why they are only in the second version.
PAST = ["log_prev_violations", "prev_any_serious", "years_since_last"]
# "years_only" is still a model estimate (slightly smoothed), so it is not the actual rate.
VERSIONS = {"years_only": [], "home": HOME, "home_past": HOME + PAST}


def load():
    df = duckdb.connect("data/nursing.duckdb", read_only=True).execute("""
        SELECT * FROM model_table_staffing
        WHERE year BETWEEN 2023 AND 2025 AND nurse_hours_prd IS NOT NULL
        ORDER BY home_id, inspection_date""").df()
    df["log_residents"] = np.log(df.avg_residents)
    df["log_prev_violations"] = np.log1p(df.prev_violations)
    df["prev_any_serious"] = (df.prev_serious.astype(float) > 0).astype(int)
    df["years_since_last"] = df.days_since_last.clip(upper=1500) / 365
    df["weekend_ratio"] = df.weekend_ratio.fillna(df.weekend_ratio.median())
    df["agency_share"] = df.agency_share.fillna(0)
    return df


def adjusted(df, facts, states):
    """Each state's average chance if it had the whole country's mix of homes and years."""
    F = df[facts].to_numpy(float)
    F = (F - F.mean(0)) / F.std(0) if facts else F
    years = pd.get_dummies(df.year).to_numpy(float)[:, 1:]
    S = (df.state.to_numpy()[:, None] == np.asarray(states)[None, :]).astype(float)
    X = np.hstack([S, F, years])
    # alpha=1 gently pulls states with few inspections toward the middle
    m = LogisticRegression(alpha=1.0, max_iter=2000).fit(X, df.serious_next)
    b = m.coef_[0]; k = len(states)
    rest = m.intercept_[0] + X[:, k:] @ b[k:]
    return np.array([(1 / (1 + np.exp(-(rest + e)))).mean() for e in b[:k]])


def logit(p):
    return np.log(p / (1 - p))


def main():
    df = load()
    states = sorted(df.state.unique())
    out = pd.DataFrame({"n": df.groupby("state").size(), "serious": df.groupby("state").serious_next.sum()}).loc[states]
    out["actual"] = out.serious / out.n  # plain count, no model
    for name, facts in VERSIONS.items():
        out[name] = adjusted(df, facts, states)

    # 95% ranges: re-draw whole homes, since one home can have several inspections
    rng, rows = np.random.default_rng(0), df.groupby("home_id").indices
    groups = list(rows.values())
    picks = [np.concatenate([groups[i] for i in rng.integers(0, len(groups), len(groups))]) for _ in range(150)]
    small = df[["state", "year", "serious_next"] + HOME]
    draws = Parallel(n_jobs=4)(delayed(adjusted)(small.iloc[p], HOME, states) for p in picks)
    out["low"], out["high"] = np.percentile(draws, [2.5, 97.5], axis=0)

    avg = df.serious_next.mean()
    print(f"{len(df):,} inspections, {df.home_id.nunique():,} homes, {len(states)} states/territories, average {avg:.1%}")
    big = out[out.n >= 100].sort_values("home", ascending=False)
    fmt = {c: "{:.1%}".format for c in ["actual", "years_only", "home", "home_past", "low", "high"]}
    print("\nStates with 100+ inspections (actual -> adjusted for home facts -> also past violations)")
    print(pd.concat([big.head(10), big.tail(10)]).to_string(formatters=fmt))
    print("PA:", big.loc["PA"].round(3).to_dict())
    print(f"\nclearly above average: {(big.low > avg).sum()}, clearly below: {(big.high < avg).sum()}, of {len(big)}")
    for c in VERSIONS:
        print(f"{c:10} spread between states (std of log-odds) {logit(big[c]).std():.3f}; "
              f"90th vs 10th percentile state: {big[c].quantile(.9):.1%} vs {big[c].quantile(.1):.1%}")
    out.to_csv("data/state_comparison.csv")


if __name__ == "__main__":
    main()
