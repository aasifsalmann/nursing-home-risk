-- Q1. How often is a serious violation found, by year?
SELECT year, COUNT(*) AS inspections, SUM(serious_next) AS serious, ROUND(100.0*AVG(serious_next),1) AS pct,
       ROUND(100.0*AVG(complaint_history_complete::INT),0) AS pct_full_complaint_history
FROM model_table GROUP BY year ORDER BY year;
-- Q2. Does a serious violation last time raise the risk this time?
SELECT prev_serious > 0 AS serious_last_time, COUNT(*) AS inspections, ROUND(100.0*AVG(serious_next),1) AS pct
FROM model_table WHERE year < 2026 GROUP BY 1 ORDER BY 1;
-- Q3. Does the number of violations last time matter?
SELECT CASE WHEN prev_violations=0 THEN 'a: 0' WHEN prev_violations<=5 THEN 'b: 1-5' WHEN prev_violations<=10 THEN 'c: 6-10' ELSE 'd: 11+' END AS last_time,
       COUNT(*) AS inspections, ROUND(100.0*AVG(serious_next),1) AS pct
FROM model_table WHERE year < 2026 GROUP BY 1 ORDER BY 1;
-- Q4. Do complaints in the past year matter? (only where the history is complete)
SELECT CASE WHEN serious_complaints_12mo>0 THEN 'c: serious' WHEN complaints_12mo>0 THEN 'b: some, none serious' ELSE 'a: none' END AS complaints,
       COUNT(*) AS inspections, ROUND(100.0*AVG(serious_next),1) AS pct
FROM model_table WHERE year < 2026 AND complaint_history_complete GROUP BY 1 ORDER BY 1;
-- Q5. Which states find serious violations most and least often?
SELECT state, COUNT(*) AS inspections, ROUND(100.0*AVG(serious_next),1) AS pct
FROM model_table WHERE year < 2026 GROUP BY state HAVING COUNT(*) >= 100
QUALIFY ROW_NUMBER() OVER (ORDER BY AVG(serious_next) DESC) <= 5 OR ROW_NUMBER() OVER (ORDER BY AVG(serious_next)) <= 5 OR state='PA' ORDER BY pct DESC;
-- Q6. Simple baselines for 2025: serious violations caught in the top 10%
WITH t AS (SELECT * FROM model_table WHERE year = 2025), r AS (
 SELECT serious_next,
  PERCENT_RANK() OVER (ORDER BY prev_serious DESC, prev_violations DESC, home_id) AS history_rank,
  PERCENT_RANK() OVER (ORDER BY state_past_rate DESC, home_id) AS state_rank FROM t)
SELECT ROUND(100.0*SUM(serious_next) FILTER (history_rank<=0.10)/SUM(serious_next),1) AS history_only_pct,
       ROUND(100.0*SUM(serious_next) FILTER (state_rank<=0.10)/SUM(serious_next),1) AS state_only_pct FROM r;
