"""Checks on the final test. Usage: python scripts/check_07.py"""
import importlib, sys
import duckdb, numpy as np, pandas as pd
sys.path.insert(0, "scripts")
m = importlib.import_module("07_final_test"); s3, s5 = m.s3, m.s5
t = pd.read_csv("data/final_test_2026.csv", parse_dates=["inspection_date"]); t = t[t.inspection_date < "2026-08-01"]
y, p = t.serious_next.values, t.model.values

# 1. Count the main score with plain sorting, and the answers straight from the violation records
con = duckdb.connect("data/nursing.duckdb", read_only=True)
truth = con.execute("""SELECT DISTINCT home_id, violation_date FROM violations
    WHERE from_standard AND is_serious AND violation_date BETWEEN '2026-01-01' AND '2026-07-31'""").df()
keys = set(zip(truth.home_id, truth.violation_date))
print("answers that disagree with raw records:", sum(((h, d) in keys) != bool(a) for h, d, a in zip(t.home_id.astype(str).str.zfill(6), t.inspection_date, y)))
top = np.argsort(-p, kind="stable")[:len(y) // 10]
print(f"plain count: {y[top].sum()} of {y.sum()} = {y[top].sum() / y.sum():.1%}")

# 2. Training on scrambled answers should catch about 10%
df = s5.load(2026, 2025); tr = df[df.year <= 2025]; te = df[(df.year == 2026) & (df.inspection_date < "2026-08-01")]
rng = np.random.default_rng(0)
sh = [s3.caught(te.serious_next, s3.fit(tr.assign(serious_next=rng.permutation(tr.serious_next.values)), m.COLS).predict_proba(te[m.COLS])[:, 1]) for _ in range(30)]
print(f"scrambled answers: mean {np.mean(sh):.1%}, range {min(sh):.1%} to {max(sh):.1%}")

# 3. Stress test (added AFTER the final test): hide the newest 60 days of violations and state results
con.execute("SET TimeZone='UTC'")
lag = con.execute("""
  WITH r AS (SELECT r.*, h.state FROM inspection_results r JOIN homes h USING (home_id)),
  st AS (SELECT a.state, a.inspection_date, (COALESCE(SUM((b.n_serious > 0)::INT), 0) + 6) / (COUNT(b.home_id) + 50) AS rate
         FROM (SELECT DISTINCT state, inspection_date FROM r) a
         LEFT JOIN r b ON b.state = a.state AND b.inspection_date < a.inspection_date - INTERVAL 60 DAY GROUP BY 1, 2),
  co AS (SELECT i.home_id, i.inspection_date, COUNT(*) n, SUM(v.is_serious::INT) s
         FROM inspection_results i JOIN violations v ON v.home_id = i.home_id AND v.from_complaint
          AND v.violation_date < i.inspection_date - INTERVAL 60 DAY AND v.violation_date >= i.inspection_date - INTERVAL 365 DAY
         GROUP BY 1, 2)
  SELECT t.home_id, t.inspection_date, st.rate, COALESCE(co.n, 0)::DOUBLE n, COALESCE(co.s, 0)::DOUBLE s
  FROM model_table t JOIN st USING (state, inspection_date) LEFT JOIN co USING (home_id, inspection_date)""").df()
L = df.merge(lag, on=["home_id", "inspection_date"], validate="1:1"); assert len(L) == len(df)
L["state_logodds"] = np.log(L.rate / (1 - L.rate))
L["log_complaints"] = np.log1p(L.n) * L.full_history; L["log_serious_complaints"] = np.log1p(L.s) * L.full_history
a, b = L[L.year <= 2025], L[(L.year == 2026) & (L.inspection_date < "2026-08-01")]
q = s3.fit(a, m.COLS).predict_proba(b[m.COLS])[:, 1]
print(f"newest 60 days hidden: model {s3.caught(b.serious_next, q):.1%} caught, {s3.caught_within_state(b, q):.1%} in-state; state rate {s3.caught(b.serious_next, b.rate):.1%}")
