"""STEP 5: does staffing help? Does a random forest beat logistic regression?

Same rules as step 3: learn through 2024, compare on 2025, never load 2026.
Usage: python scripts/05_staffing_model.py
"""
import importlib
import sys

import duckdb
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import roc_auc_score

sys.path.insert(0, "scripts")
s3 = importlib.import_module("03_logistic")

OLD = s3.HISTORY + s3.STATE + s3.COMPLAINTS
SIZE = ["log_residents"]
STAFF = ["nurse_hours_prd", "nurse_hours_vs_state", "rn_hours_prd", "weekend_ratio",
         "agency_share", "share_days_without_rn"]


def load(last_year=2025, train_through=2024):
    df = s3.load(last_year)
    con = duckdb.connect("data/nursing.duckdb", read_only=True)
    extra = con.execute(f"""SELECT home_id, inspection_date, avg_residents, staffing_age_days,
                                  nurse_hours_prd, nurse_hours_vs_state, rn_hours_prd, weekend_ratio,
                                  agency_share, share_days_without_rn
                           FROM model_table_staffing WHERE year <= {int(last_year)}""").df()
    df = df.merge(extra, on=["home_id", "inspection_date"], how="left", validate="1:1")
    df["log_residents"] = np.log(df.avg_residents)
    df["staffing_missing"] = df.nurse_hours_prd.isna().astype(int)
    # Fill gaps with the typical TRAINING value; the flag tells the model it was a guess
    typical = df[df.year <= train_through][SIZE + STAFF].median()
    df[SIZE + STAFF] = df[SIZE + STAFF].fillna(typical)
    return df


def forest(train, cols, seed=0):
    # 400 trees; each final group needs 40+ inspections so trees can't memorize single homes
    return RandomForestClassifier(400, min_samples_leaf=40, max_features="sqrt", n_jobs=4,
                                  random_state=seed).fit(train[cols], train.serious_next)


def compare(val, a, b, n=300):
    """95% range for (a minus b), nationally and in-state, by re-drawing the 2025 homes."""
    y, rng, out = val.serious_next.values, np.random.default_rng(0), []
    for _ in range(n):
        i = rng.integers(0, len(y), len(y)); v = val.iloc[i]
        out.append((s3.caught(y[i], a[i]) - s3.caught(y[i], b[i]),
                    s3.caught_within_state(v, a[i]) - s3.caught_within_state(v, b[i])))
    return np.percentile(out, [2.5, 97.5], axis=0)


def main():
    df = load()
    train, val = df[df.year <= 2024], df[df.year == 2025]
    y, flag = val.serious_next.values, ["staffing_missing"]
    print(f"staffing found: train {1 - train.staffing_missing.mean():.1%}, 2025 {1 - val.staffing_missing.mean():.1%}\n")
    sets = {"old": OLD, "+ size": OLD + SIZE + flag, "+ size + staffing": OLD + SIZE + flag + STAFF}
    scores = {}
    for name, cols in sets.items():
        scores["LR " + name] = s3.fit(train, cols).predict_proba(val[cols])[:, 1]
    for name, cols in sets.items():
        scores["Forest " + name] = forest(train, cols).predict_proba(val[cols])[:, 1]
    print(f"{'':30}{'caught':>8}{'in-state':>10}{'AUC':>7}")
    for name, s in scores.items():
        print(f"{name:30}{s3.caught(y, s):8.1%}{s3.caught_within_state(val, s):10.1%}{roc_auc_score(y, s):7.3f}")

    print("\nGain, 95% range:             national            in-state")
    for a, b in [("LR + size", "LR old"), ("LR + size + staffing", "LR + size"),
                 ("LR + size + staffing", "LR old"), ("Forest + size + staffing", "LR + size + staffing")]:
        lo, hi = compare(val, scores[a], scores[b])
        print(f"  {a} vs {b}: {lo[0]:+.1%} to {hi[0]:+.1%}   {lo[1]:+.1%} to {hi[1]:+.1%}")

    cols = sets["+ size + staffing"]
    print("\nOdds change per one-standard-deviation increase:")
    for c, w in sorted(zip(cols, s3.fit(train, cols)[-1].coef_[0]), key=lambda t: -abs(t[1])):
        print(f"  {c:26} x{np.exp(w):.2f}")


if __name__ == "__main__":
    main()
