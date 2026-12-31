"""STEP 7: the one-time final test on 2026. The rules are in docs/final_test_plan.md.

Usage: python scripts/07_final_test.py rehearse   (2025, to prove this code matches step 5)
       python scripts/07_final_test.py final      (2026)
"""
import contextlib
import importlib
import io
import sys

import numpy as np
import pandas as pd
from joblib import Parallel, delayed
from sklearn.metrics import roc_auc_score

sys.path.insert(0, "scripts")
s5 = importlib.import_module("05_staffing_model")
s3 = s5.s3
COLS = s5.OLD + s5.SIZE + ["staffing_missing"] + s5.STAFF


def predict(train_through, test_year):
    df = s5.load(last_year=test_year, train_through=train_through)
    train, test = df[df.year <= train_through], df[df.year == test_year].copy()
    assert train.inspection_date.max() < test.inspection_date.min()
    test["model"] = s3.fit(train, COLS).predict_proba(test[COLS])[:, 1]
    test["state_rate"] = test.state_past_rate
    test["last_inspection"] = test.prev_serious.astype(float)
    return len(train), test


def report(title, n_train, t):
    y = t.serious_next.values
    print(f"\n{title}\ntrained on {n_train:,}, tested on {len(t):,}; {y.sum():,} serious ({y.mean():.1%})")
    print(f"{'':18}{'caught':>8}{'in-state':>10}{'AUC':>7}")
    for c in ["last_inspection", "state_rate", "model"]:
        print(f"{c:18}{s3.caught(y, t[c]):8.1%}{s3.caught_within_state(t, t[c]):10.1%}{roc_auc_score(y, t[c]):7.3f}")
    m = t.model.values
    for b in ["state_rate", "last_inspection"]:
        lo, hi = s5.compare(t, m, t[b].values, n=500)
        print(f"model minus {b}: national {s3.caught(y, m) - s3.caught(y, t[b]):+.1%} ({lo[0]:+.1%} to {hi[0]:+.1%}), "
              f"in-state {s3.caught_within_state(t, m) - s3.caught_within_state(t, t[b]):+.1%} ({lo[1]:+.1%} to {hi[1]:+.1%})")
    top = np.argsort(-m, kind="stable")[:len(y) // 10]
    print(f"flagged {len(top)}: {y[top].sum()} had a serious violation ({y[top].mean():.1%})")
    g = t.assign(group=pd.qcut(t.model, 5, labels=False) + 1).groupby("group")
    print(g.agg(predicted=("model", "mean"), actual=("serious_next", "mean")).round(3).to_string())


def report_text(*job):
    """report() as text, so the three reports can run at the same time and still print in order."""
    with contextlib.redirect_stdout(io.StringIO()) as out:
        report(*job)
    return out.getvalue().rstrip("\n")


def main():
    if sys.argv[1:] == ["rehearse"]:
        report("REHEARSAL on 2025 (should match step 5)", *predict(2024, 2025))
    elif sys.argv[1:] == ["final"]:
        n, t = predict(2025, 2026)
        n24, old = predict(2024, 2026)
        jobs = [("MAIN TEST: January-July 2026", n, t[t.inspection_date < "2026-08-01"]),
                ("All 2026 inspections (later months incomplete)", n, t),
                ("Model trained through 2024, January-July 2026", n24, old[old.inspection_date < "2026-08-01"])]
        print("\n".join(Parallel(n_jobs=3)(delayed(report_text)(*j) for j in jobs)))
        t.to_csv("data/final_test_2026.csv", index=False)
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()
