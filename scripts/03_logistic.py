"""STEP 3: simple baselines vs logistic regression.

Learn from inspections through 2024, compare on 2025.
2026 is deliberately not loaded here: it is saved for one final test.
Usage: python scripts/03_logistic.py
"""
import duckdb
import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

TOP = 0.10  # inspectors can only look closely at some homes: assume 10%


def load(last_year=2025):  # only the final test (07) asks for 2026
    con = duckdb.connect("data/nursing.duckdb", read_only=True)
    df = con.execute(f"""SELECT * FROM model_table WHERE year <= {int(last_year)}
                        ORDER BY home_id, inspection_date""").df()
    # log1p squeezes big counts: going 0 -> 5 violations matters more than 40 -> 45
    df["log_prev_violations"] = np.log1p(df.prev_violations)
    df["log_prev_serious"] = np.log1p(df.prev_serious.astype(float))
    df["years_since_last"] = df.days_since_last.clip(upper=1500) / 365
    # log-odds is the scale logistic regression works on
    df["state_logodds"] = np.log(df.state_past_rate / (1 - df.state_past_rate))
    # Complaint records start Nov 2023, so early counts are too low.
    # Zero them when incomplete and let the flag absorb the difference.
    full = df.complaint_history_complete.astype(int)
    df["full_history"] = full
    df["log_complaints"] = np.log1p(df.complaints_12mo) * full
    df["log_serious_complaints"] = np.log1p(df.serious_complaints_12mo.astype(float)) * full
    return df


def caught(y, score, top=TOP):
    """Share of all serious violations found in the top 10% riskiest homes.
    Homes tied at the cutoff share the remaining places equally."""
    y, score = np.asarray(y, float), np.asarray(score, float)
    k = top * len(y)
    cut = np.sort(score)[::-1][int(np.ceil(k)) - 1]
    above, tied = score > cut, score == cut
    return (y[above].sum() + (k - above.sum()) * y[tied].mean()) / y.sum()


def caught_within_state(df, score):
    """Same, but picks the top 10% inside each state, so strict states can't dominate."""
    d = pd.DataFrame({"s": df.state.values, "y": df.serious_next.values, "p": np.asarray(score, float)})
    hits = sum(caught(g.y, g.p) * g.y.sum() for _, g in d.groupby("s") if g.y.sum() > 0)
    return hits / d.y.sum()


HISTORY = ["log_prev_violations", "log_prev_serious", "years_since_last"]
STATE = ["state_logodds"]
COMPLAINTS = ["log_complaints", "log_serious_complaints", "full_history"]


def fit(train, cols, alpha=1.0):  # alpha = how strongly to hold weights near zero
    return make_pipeline(StandardScaler(), LogisticRegression(alpha=alpha, max_iter=1000)).fit(
        train[cols], train.serious_next)


def main():
    df = load()
    train, val = df[df.year <= 2024], df[df.year == 2025]
    y = val.serious_next.values
    print(f"train {len(train):,} ({train.serious_next.mean():.1%} serious) | "
          f"2025 {len(val):,} ({y.mean():.1%} serious)\n")

    scores = {
        "Baseline: last inspection": val.prev_serious.astype(float).values,
        "Baseline: state rate": val.state_past_rate.values,
        "LR: history": fit(train, HISTORY).predict_proba(val[HISTORY])[:, 1],
    }
    for name, cols in [("LR: history + state", HISTORY + STATE),
                       ("LR: history + state + complaints", HISTORY + STATE + COMPLAINTS)]:
        scores[name] = fit(train, cols).predict_proba(val[cols])[:, 1]

    print(f"{'':36}{'caught':>8}{'in-state':>10}{'AUC':>7}")
    for name, s in scores.items():
        print(f"{name:36}{caught(y, s):8.1%}{caught_within_state(val, s):10.1%}{roc_auc_score(y, s):7.3f}")

    # Is the gain real or luck? Re-draw the 2025 homes 1,000 times and compare.
    best, base = scores["LR: history + state + complaints"], scores["Baseline: state rate"]
    rng = np.random.default_rng(0)
    diffs = []
    for _ in range(1000):
        i = rng.integers(0, len(y), len(y))
        diffs.append(caught(y[i], best[i]) - caught(y[i], base[i]))
    lo, hi = np.percentile(diffs, [2.5, 97.5])
    print(f"\nFull LR minus state baseline: {caught(y, best) - caught(y, base):+.1%} "
          f"(95% range {lo:+.1%} to {hi:+.1%})")

    cols = HISTORY + STATE + COMPLAINTS
    model = fit(train, cols)
    print("\nEffect of a one-standard-deviation increase on the odds:")
    for c, w in sorted(zip(cols, model[-1].coef_[0]), key=lambda t: -abs(t[1])):
        print(f"  {c:26} x{np.exp(w):.2f}")

    print("\nDo predicted chances match reality? (2025, five equal groups)")
    g = pd.DataFrame({"p": best, "y": y}).assign(group=lambda d: pd.qcut(d.p, 5, labels=False) + 1)
    print(g.groupby("group").agg(predicted=("p", "mean"), actual=("y", "mean")).round(3).to_string())

    print("\nRegularization check (caught on 2025):",
          {a: f"{caught(y, fit(train, cols, a).predict_proba(val[cols])[:, 1]):.1%}" for a in (0.1, 1, 10, 100)})


if __name__ == "__main__":
    main()
