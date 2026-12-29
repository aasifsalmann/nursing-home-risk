-- STEP 2: one row per inspection, using ONLY facts known before that day.
CREATE OR REPLACE TABLE inspection_results AS
SELECT i.home_id, i.inspection_date,
       COUNT(v.home_id)                                        AS n_violations,
       COALESCE(SUM(CASE WHEN v.is_serious THEN 1 ELSE 0 END), 0) AS n_serious
FROM inspections i
LEFT JOIN violations v
  ON v.home_id = i.home_id AND v.violation_date = i.inspection_date AND v.from_standard
GROUP BY i.home_id, i.inspection_date;

CREATE OR REPLACE TABLE model_table AS
WITH with_previous AS (
  SELECT *,
         LAG(inspection_date) OVER w AS prev_date,
         LAG(n_violations)    OVER w AS prev_violations,
         LAG(n_serious)       OVER w AS prev_serious
  FROM inspection_results
  WINDOW w AS (PARTITION BY home_id ORDER BY inspection_date)
),
complaints AS (   -- complaint violations in the 365 days BEFORE the inspection
  SELECT p.home_id, p.inspection_date, COUNT(*) AS complaints_12mo,
         SUM(CASE WHEN v.is_serious THEN 1 ELSE 0 END) AS serious_complaints_12mo
  FROM with_previous p
  JOIN violations v ON v.home_id = p.home_id AND v.from_complaint
   AND v.violation_date <  p.inspection_date
   AND v.violation_date >= p.inspection_date - INTERVAL 365 DAY
  GROUP BY p.home_id, p.inspection_date
),
first_complaint AS (SELECT MIN(violation_date) AS d FROM violations WHERE from_complaint),
state_daily AS (  -- running totals of each state's results
  SELECT h.state, r.inspection_date, COUNT(*) AS n, SUM(CASE WHEN r.n_serious > 0 THEN 1 ELSE 0 END) AS bad
  FROM inspection_results r JOIN homes h USING (home_id) GROUP BY 1, 2
),
state_history AS (
  SELECT state, inspection_date,
         SUM(bad) OVER s AS past_bad, SUM(n) OVER s AS past_n
  FROM state_daily
  WINDOW s AS (PARTITION BY state ORDER BY inspection_date ROWS BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING)
)
SELECT p.home_id, h.state, p.inspection_date, YEAR(p.inspection_date) AS year,
       DATE_DIFF('day', p.prev_date, p.inspection_date) AS days_since_last,
       p.prev_violations, p.prev_serious,
       COALESCE(c.complaints_12mo, 0)         AS complaints_12mo,
       COALESCE(c.serious_complaints_12mo, 0) AS serious_complaints_12mo,
       p.inspection_date >= f.d + INTERVAL 365 DAY AS complaint_history_complete,
       -- shrink small states toward 12% so a few inspections cannot swing the rate
       (COALESCE(s.past_bad, 0) + 0.12 * 50) / (COALESCE(s.past_n, 0) + 50) AS state_past_rate,
       CASE WHEN p.n_serious > 0 THEN 1 ELSE 0 END AS serious_next
FROM with_previous p
JOIN homes h USING (home_id)
CROSS JOIN first_complaint f
LEFT JOIN complaints c ON c.home_id = p.home_id AND c.inspection_date = p.inspection_date
LEFT JOIN state_history s ON s.state = h.state AND s.inspection_date = p.inspection_date
WHERE p.prev_date IS NOT NULL;
