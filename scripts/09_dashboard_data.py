"""STEP 9: write the small tables the Power BI dashboard reads. No modeling happens here.

Usage: python scripts/09_dashboard_data.py   (needs 06_states.py and 07_final_test.py final first)
"""
import importlib
import sys
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score

sys.path.insert(0, "scripts")
s3 = importlib.import_module("03_logistic")
OUT = Path("dashboard/data")

# state, row, column in a tile map, so the map needs no online map service
GRID = """AK00 ME011 VT110 NH111 WA21 ID22 MT23 ND24 MN25 IL26 WI27 MI28 NY29 RI210 MA211
OR31 NV32 WY33 SD34 IA35 IN36 OH37 PA38 NJ39 CT310 CA41 UT42 CO43 NE44 MO45 KY46 WV47 VA48 MD49 DE410
AZ52 NM53 KS54 AR55 TN56 NC57 SC58 DC59 OK64 LA65 MS66 AL67 GA68 HI70 TX74 FL79""".split()
NAMES = dict(p.split(":") for p in (
    "AL:Alabama,AK:Alaska,AZ:Arizona,AR:Arkansas,CA:California,CO:Colorado,CT:Connecticut,DE:Delaware,"
    "DC:District of Columbia,FL:Florida,GA:Georgia,HI:Hawaii,ID:Idaho,IL:Illinois,IN:Indiana,IA:Iowa,KS:Kansas,"
    "KY:Kentucky,LA:Louisiana,ME:Maine,MD:Maryland,MA:Massachusetts,MI:Michigan,MN:Minnesota,MS:Mississippi,"
    "MO:Missouri,MT:Montana,NE:Nebraska,NV:Nevada,NH:New Hampshire,NJ:New Jersey,NM:New Mexico,NY:New York,"
    "NC:North Carolina,ND:North Dakota,OH:Ohio,OK:Oklahoma,OR:Oregon,PA:Pennsylvania,RI:Rhode Island,"
    "SC:South Carolina,SD:South Dakota,TN:Tennessee,TX:Texas,UT:Utah,VT:Vermont,VA:Virginia,WA:Washington,"
    "WV:West Virginia,WI:Wisconsin,WY:Wyoming,PR:Puerto Rico,GU:Guam").split(","))


def inspections():
    t = pd.read_csv("data/final_test_2026.csv", parse_dates=["inspection_date"], dtype={"home_id": str})
    t = t[t.inspection_date < "2026-08-01"].reset_index(drop=True)
    # Name and city are only labels for people reading the list. They were never model inputs.
    label = duckdb.sql("""SELECT "CMS Certification Number (CCN)" AS home_id, "Provider Name" AS home_name, "City/Town" AS city
                          FROM read_csv('data/raw/NH_ProviderInfo*.csv', all_varchar=true)""").df()
    t = t.merge(label, on="home_id", how="left", validate="m:1")
    order = t.sort_values("model", ascending=False, kind="stable").index
    t.loc[order, "national_rank"] = np.arange(1, len(t) + 1)
    t["state_rank"] = t.groupby("state").national_rank.rank().astype(int)
    size = t.groupby("state").home_id.transform("size")
    t["flagged_national"] = (t.national_rank <= len(t) // 10).astype(int)
    # 10% of each state, rounded, with at least one per state
    t["flagged_in_state"] = (t.state_rank <= np.maximum(1, np.floor(size * 0.10 + 0.5))).astype(int)
    return t


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    t = inspections()
    y = t.serious_next.values
    pd.DataFrame({
        "Home ID": t.home_id, "Home": t.home_name.str.title().str.replace("'S", "'s"), "City": t.city.str.title(),
        "State": t.state, "Inspection date": t.inspection_date.dt.date, "Predicted risk": t.model.round(4),
        "National rank": t.national_rank.astype(int), "State rank": t.state_rank,
        "Flagged nationally": t.flagged_national, "Flagged in state": t.flagged_in_state,
        "Serious violation found": y, "Serious last time": (t.prev_serious > 0).astype(int),
        "Violations last time": t.prev_violations, "Serious complaints": t.serious_complaints_12mo.astype(int),
        "Residents": t.avg_residents.round(),
        "Nurse hours": t.nurse_hours_prd.where(t.staffing_missing == 0).round(2),
    }).to_csv(OUT / "inspections_2026.csv", index=False)

    s = pd.read_csv("data/state_comparison.csv")
    grid = pd.DataFrame([(g[:2], int(g[2]), int(g[3:])) for g in GRID], columns=["state", "row", "col"])
    s = s.merge(grid, on="state", how="left")
    enough = s.n >= 100  # under 100 inspections is too few to show a rate
    avg = s.serious.sum() / s.n.sum()
    pd.DataFrame({
        "State": s.state, "State name": s.state.map(NAMES), "Inspections": s.n, "Serious": s.serious,
        "Actual rate": (s.serious / s.n).where(enough).round(4), "Adjusted rate": s.home.where(enough).round(4),
        "Range low": s.low.where(enough).round(4), "Range high": s.high.where(enough).round(4),
        "Compared with average": np.select([~enough, s.low > avg, s.high < avg],
                                           ["Too few inspections", "Clearly above", "Clearly below"], "Not clearly different"),
        "Map row": s.row.astype("Int64"), "Map column": s.col.astype("Int64"),
    }).to_csv(OUT / "states.csv", index=False)

    rows = [("Random guessing", 1, 0.10, 0.10, 0.5)]
    for i, (name, c) in enumerate([("Last inspection only", "last_inspection"), ("State's past rate only", "state_rate"),
                                   ("Final model", "model")], 2):
        rows.append((name, i, s3.caught(y, t[c]), s3.caught_within_state(t, t[c]), roc_auc_score(y, t[c])))
    pd.DataFrame(rows, columns=["Method", "Order", "Caught nationally", "Caught within state", "AUC"]
                 ).round(4).to_csv(OUT / "scores.csv", index=False)

    g = t.assign(group=pd.qcut(t.model, 5, labels=False) + 1).groupby("group")
    c = g.agg(predicted=("model", "mean"), actual=("serious_next", "mean"), n=("model", "size")).reset_index()
    c.columns = ["Risk group", "Predicted", "Actual", "Inspections"]
    c["Risk group"] = ["1 (lowest)", "2", "3", "4", "5 (highest)"]
    c.round(4).to_csv(OUT / "calibration.csv", index=False)
    print("wrote", *[f"{f.name} ({f.stat().st_size // 1024} KB)" for f in sorted(OUT.glob("*.csv"))])


if __name__ == "__main__":
    main()
