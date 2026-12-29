-- STEP 4: attach the newest staffing summary that was ALREADY PUBLIC on inspection day.
CREATE OR REPLACE TABLE staffing AS
WITH rates AS (
  SELECT home_id, quarter_start, usable_from,
         resident_days / days                    AS avg_residents,
         nurse_hours / resident_days             AS nurse_hours_prd,   -- per resident per day
         rn_hours / resident_days                AS rn_hours_prd,
         agency_hours / NULLIF(nurse_hours, 0)   AS agency_share,
         days_without_rn / days                  AS share_days_without_rn,
         (weekend_hours / NULLIF(weekend_resident_days, 0))
           / NULLIF((nurse_hours - weekend_hours) / NULLIF(resident_days - weekend_resident_days, 0), 0) AS weekend_ratio
  FROM 'data/staffing/*.parquet'
)
-- Under 1.5 or over 12 hours a day is almost surely a reporting error, so treat it as unknown.
SELECT * FROM rates WHERE nurse_hours_prd BETWEEN 1.5 AND 12;

CREATE OR REPLACE TABLE model_table_staffing AS
WITH joined AS (   -- ASOF JOIN = "the latest row at or before this date"
  SELECT m.*, s.* EXCLUDE (home_id)
  FROM model_table m
  ASOF LEFT JOIN staffing s ON s.home_id = m.home_id AND m.inspection_date >= s.usable_from
),
state_typical AS (  -- typical staffing in each state and quarter
  SELECT h.state, s.quarter_start, MEDIAN(s.nurse_hours_prd) AS state_nurse_hours
  FROM staffing s JOIN homes h USING (home_id) GROUP BY 1, 2
)
SELECT j.*, j.nurse_hours_prd - t.state_nurse_hours AS nurse_hours_vs_state,
       DATE_DIFF('day', j.quarter_start, j.inspection_date) AS staffing_age_days
FROM joined j LEFT JOIN state_typical t USING (state, quarter_start);
