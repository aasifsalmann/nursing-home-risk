"""Checks on the staffing join. Usage: python scripts/check_05.py"""
import duckdb
c = duckdb.connect("data/nursing.duckdb", read_only=True)
def show(title, q): print("\n" + title + "\n" + c.execute(q).df().to_string(index=False))
show("rows, unique rows, used before public, rows changed vs model_table", """
 SELECT COUNT(*) n, COUNT(DISTINCT (home_id, inspection_date)) uniq,
  SUM(CASE WHEN usable_from > inspection_date THEN 1 ELSE 0 END) too_early,
  (SELECT COUNT(*) FROM (SELECT * FROM model_table EXCEPT SELECT * EXCLUDE (quarter_start, usable_from, avg_residents, nurse_hours_prd, rn_hours_prd, agency_share, share_days_without_rn, weekend_ratio, nurse_hours_vs_state, staffing_age_days) FROM model_table_staffing)) changed
 FROM model_table_staffing""")
show("a newer public quarter existed but was not used (should be 0)", """
 SELECT COUNT(*) n FROM model_table_staffing m JOIN staffing s USING (home_id)
 WHERE s.usable_from <= m.inspection_date AND s.quarter_start > m.quarter_start""")
show("coverage and age by year", """
 SELECT year, COUNT(*) n, ROUND(AVG(CASE WHEN nurse_hours_prd IS NULL THEN 0 ELSE 1 END),3) found, MEDIAN(staffing_age_days) med_age, MAX(staffing_age_days) max_age
 FROM model_table_staffing GROUP BY 1 ORDER BY 1""")
show("our numbers vs Medicare's own published hours (Nov 2026 file; checking only, never a model input)", """
 SELECT COUNT(*) n, ROUND(CORR(s.nurse_hours_prd, p.x),3) corr, ROUND(MEDIAN(s.nurse_hours_prd),2) ours, ROUND(MEDIAN(p.x),2) theirs, ROUND(MEDIAN(ABS(s.nurse_hours_prd-p.x)),3) typical_gap
 FROM staffing s JOIN (SELECT "CMS Certification Number (CCN)" home_id, TRY_CAST("Reported Total Nurse Staffing Hours per Resident per Day" AS DOUBLE) x
  FROM read_csv('data/raw/NH_ProviderInfo*.csv', all_varchar=true)) p USING (home_id) WHERE s.quarter_start='2026-01-01'""")
for col in ["nurse_hours_vs_state", "avg_residents", "agency_share", "weekend_ratio"]:
    show(f"serious rate by quarter of homes, low to high {col} (2023-2025)", f"""
 SELECT g, COUNT(*) n, ROUND(MEDIAN(x),3) mid, ROUND(AVG(serious_next),3) serious FROM
 (SELECT {col} x, serious_next, NTILE(4) OVER (ORDER BY {col}) g FROM model_table_staffing WHERE year BETWEEN 2023 AND 2025 AND {col} IS NOT NULL) GROUP BY g ORDER BY g""")
