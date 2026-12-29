-- STEP 1: load the raw files, fix types, keep only the columns we need.
CREATE OR REPLACE TABLE homes AS
SELECT "CMS Certification Number (CCN)" AS home_id, "Provider Name" AS home_name, "State" AS state
FROM read_csv('data/raw/NH_ProviderInfo_Nov2026.csv', all_varchar = true);

-- One row per regular ("standard") health inspection.
CREATE OR REPLACE TABLE inspections AS
SELECT DISTINCT "CMS Certification Number (CCN)" AS home_id, CAST("Survey Date" AS DATE) AS inspection_date
FROM read_csv('data/raw/NH_SurveyDates_Nov2026.csv', all_varchar = true)
WHERE "Type of Survey" = 'Health Standard';

-- One row per violation. Severity G to L = actual harm or immediate danger.
CREATE OR REPLACE TABLE violations AS
SELECT "CMS Certification Number (CCN)" AS home_id,
       CAST("Survey Date" AS DATE)      AS violation_date,
       "Deficiency Category"            AS category,
       "Scope Severity Code"            AS severity,
       "Scope Severity Code" IN ('G','H','I','J','K','L') AS is_serious,
       "Standard Deficiency" = 'Y'      AS from_standard,
       "Complaint Deficiency" = 'Y'     AS from_complaint
FROM read_csv('data/raw/NH_HealthCitations_Nov2026.csv', all_varchar = true);
