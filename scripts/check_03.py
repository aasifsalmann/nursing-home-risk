"""Checks on step 3. Usage: python scripts/check_03.py features [first_year last_year] | model"""
import importlib, sys
import duckdb, numpy as np, pandas as pd
sys.path.insert(0, "scripts")
m = importlib.import_module("03_logistic")
rng = np.random.default_rng(1)

if sys.argv[1] == "features":
    # Rebuild features by hand from the raw events, using only rows dated BEFORE the inspection.
    con = duckdb.connect("data/nursing.duckdb", read_only=True)
    lo, hi = map(int, sys.argv[2:4] or (0, 2025))
    t = con.execute(f"SELECT * FROM model_table WHERE year BETWEEN {lo} AND {hi} ORDER BY home_id, inspection_date").df().sample(400, random_state=1)
    v = con.execute("SELECT home_id, violation_date d, is_serious, from_standard, from_complaint FROM violations").df()
    r = con.execute("SELECT home_id, state, inspection_date d, n_serious > 0 bad FROM inspection_results JOIN homes USING (home_id)").df()
    vg, rg, sg = dict(list(v.groupby("home_id"))), dict(list(r.groupby("home_id"))), dict(list(r.groupby("state")))
    bad = dict(prev_violations=0, prev_serious=0, complaints=0, serious_complaints=0, days=0, state=0, target=0)
    for x in t.itertuples():
        D = x.inspection_date
        past = rg[x.home_id]; prev = past[past.d < D].d.max()
        ev = vg.get(x.home_id, v.iloc[:0])
        p = ev[(ev.d == prev) & ev.from_standard]
        c = ev[ev.from_complaint & (ev.d < D) & (ev.d >= D - pd.Timedelta(days=365))]
        now = ev[(ev.d == D) & ev.from_standard]
        s = sg[x.state]; s = s[s.d < D]
        bad["prev_violations"] += len(p) != x.prev_violations
        bad["prev_serious"] += p.is_serious.sum() != x.prev_serious
        bad["complaints"] += len(c) != x.complaints_12mo
        bad["serious_complaints"] += c.is_serious.sum() != x.serious_complaints_12mo
        bad["days"] += (D - prev).days != x.days_since_last
        bad["state"] += abs((s.bad.sum() + 6) / (len(s) + 50) - x.state_past_rate) > 1e-9
        bad["target"] += int(now.is_serious.any()) != x.serious_next
    print("mismatches in 400 hand-rebuilt rows:", bad)
else:
    df = m.load(); tr, va = df[df.year <= 2024], df[df.year == 2025]; y = va.serious_next.values
    print("latest date loaded:", df.inspection_date.max().date())
    cols = m.HISTORY + m.STATE + m.COMPLAINTS
    rnd = [(m.caught(y, s), m.caught_within_state(va, s)) for s in rng.random((50, len(y)))]
    print("random guesses, overall / in-state:", np.mean(rnd, axis=0).round(3))
    sh = [m.caught(y, m.fit(tr.assign(serious_next=rng.permutation(tr.serious_next.values)), cols).predict_proba(va[cols])[:, 1]) for _ in range(30)]
    print("trained on scrambled answers: mean %.3f, range %.3f-%.3f" % (np.mean(sh), min(sh), max(sh)))
    p = m.fit(tr, cols).predict_proba(va[cols])[:, 1]
    k = len(y) // 10; top = np.argsort(-p)[:k]
    print(f"plain count: {y[top].sum()} of {y.sum()} caught in {k} homes = {y[top].sum()/y.sum():.3f}; hit rate {y[top].mean():.3f}")
    print("state mix of top 10%:", va.state.iloc[top].value_counts().head(8).to_dict())
    fh = tr[tr.full_history == 1]; c2 = [c for c in cols if c != "full_history"]
    print(f"train on complete complaint history only (n={len(fh)}): {m.caught(y, m.fit(fh, c2).predict_proba(va[c2])[:, 1]):.3f}")
    d = [m.caught_within_state(va.iloc[i], p[i]) - m.caught_within_state(va.iloc[i], np.asarray(va.prev_serious, float)[i]) for i in (rng.integers(0, len(y), len(y)) for _ in range(200))]
    print("in-state gain over last-inspection baseline, 95%% range: %.3f to %.3f" % tuple(np.percentile(d, [2.5, 97.5])))
