"""STEP 8: where is the model wrong? January-July 2026, after the final test. Nothing here feeds back into the model.

Usage: python scripts/08_errors.py
"""
import duckdb
import numpy as np
import pandas as pd

t = pd.read_csv("data/final_test_2026.csv", parse_dates=["inspection_date"], dtype={"home_id": str})
t = t[t.inspection_date < "2026-08-01"].copy()
k = len(t) // 10
t["flagged"] = False
t.loc[t.sort_values("model", ascending=False, kind="stable").index[:k], "flagged"] = True
bad = t.serious_next == 1
t["kind"] = np.select([t.flagged & bad, ~t.flagged & bad, t.flagged], ["caught", "missed", "false alarm"], "correctly passed")

print("Typical home in each group")
t["any_serious_before"] = (t.prev_serious > 0).astype(float)
t["any_serious_complaint"] = (t.serious_complaints_12mo > 0).astype(float)
g = t.groupby("kind")
print(pd.DataFrame({"homes": g.size(), "predicted": g.model.mean(), "state_rate": g.state_past_rate.mean(),
                    "prev_violations": g.prev_violations.median(), "serious_last_time": g.any_serious_before.mean(),
                    "serious_complaint": g.any_serious_complaint.mean(), "residents": g.avg_residents.median(),
                    "nurse_hours": g.nurse_hours_prd.median()}).round(3).to_string())

print("\nBy the state's past rate (three equal groups of inspections)")
t["state_group"] = pd.qcut(t.state_past_rate.rank(method="first"), 3, labels=["low", "middle", "high"])
s = t.groupby("state_group", observed=True).agg(n=("home_id", "size"), serious=("serious_next", "sum"), flagged=("flagged", "sum"))
s["caught"] = t[t.kind == "caught"].groupby("state_group", observed=True).size()
s["share_caught"] = s.caught / s.serious
print(s.round(3).to_string())

print("\nFlagged homes: top states"); print(t[t.flagged].state.value_counts().head(8).to_dict())
print("States with inspections but no flagged home:", t.state.nunique() - t[t.flagged].state.nunique(), "of", t.state.nunique())

no_history = (t.prev_serious == 0) & (t.serious_complaints_12mo == 0)
print(f"\nMissed homes with no serious violation last time or in recent complaints: {no_history[t.kind == 'missed'].mean():.1%}"
      f" (caught homes: {no_history[t.kind == 'caught'].mean():.1%})")

con = duckdb.connect("data/nursing.duckdb", read_only=True)
v = con.execute("""SELECT home_id, violation_date AS inspection_date, category, severity FROM violations
                   WHERE from_standard AND is_serious AND year(violation_date) = 2026""").df()
v = v.merge(t[["home_id", "inspection_date", "kind"]], on=["home_id", "inspection_date"])
v["jeopardy"] = v.severity.isin(list("JKL"))
j = v.groupby(["home_id", "inspection_date", "kind"]).jeopardy.max().reset_index()
print("\nShare with immediate jeopardy (the worst level):", j.groupby("kind").jeopardy.mean().round(3).to_dict())
c = v.drop_duplicates(["home_id", "inspection_date", "category"])
n = c.groupby(["category", "kind"]).size().unstack(fill_value=0)
n["share_caught"] = n.caught / (n.caught + n.missed)
print("\nBy type of serious violation (a home can have several)"); print(n.sort_values("missed", ascending=False).round(3).to_string())
