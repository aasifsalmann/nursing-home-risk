"""Do the dashboard tables match the final test and the state comparison? Usage: python scripts/check_09.py"""
import duckdb, pandas as pd
D = "dashboard/data/"
t = pd.read_csv(D + "inspections_2026.csv", dtype={"Home ID": str}); s = pd.read_csv(D + "states.csv")
y = t["Serious violation found"]
for f in ["Flagged nationally", "Flagged in state"]:
    hit = (t[f] * y).sum(); print(f"{f}: {t[f].sum()} flagged, {hit} serious ({hit / t[f].sum():.1%}), {hit / y.sum():.1%} of all {y.sum()} caught")
print(pd.read_csv(D + "scores.csv").to_string(index=False)); print(pd.read_csv(D + "calibration.csv").to_string(index=False))
print("rows", len(t), "| repeat homes", t["Home ID"].duplicated().sum(), "| ID lengths", t["Home ID"].str.len().unique(), "| blanks", t.isna().sum()[lambda x: x > 0].to_dict())
q = duckdb.connect("data/nursing.duckdb", read_only=True).execute("""SELECT state State, COUNT(*) n, SUM(serious_next) s FROM model_table_staffing
    WHERE year BETWEEN 2023 AND 2025 AND nurse_hours_prd IS NOT NULL GROUP BY 1""").df().merge(s, on="State")
print("states matching the database:", ((q.n == q.Inspections) & (q.s == q.Serious)).sum(), "of", len(s))
print(s["Compared with average"].value_counts().to_dict(), "| not on map:", s[s["Map row"].isna()].State.tolist(),
      "| overlapping tiles:", s.dropna(subset=["Map row"]).duplicated(["Map row", "Map column"]).sum(), "| unknown states:", set(t.State) - set(s.State), "| unnamed:", s["State name"].isna().sum())
