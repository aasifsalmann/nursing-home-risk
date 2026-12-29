# Nursing Home Risk Model

**If you could look closely at only 10% of U.S. nursing homes, which ones should you pick?**

This project uses public Medicare data to rank nursing homes by their chance of a serious violation (actual harm or immediate jeopardy to residents) at their next standard health inspection.

**Status:** in progress. The data, the first models and the staffing test are done. A comparison of similar homes across states, the final 2026 test and a Power BI dashboard are next.

## Results so far
Models learn from inspections through 2024 and are compared on 10,091 inspections from 2025. The table shows the share of homes with a serious violation that land in the riskiest 10%. Random guessing gets about 10%.

| Method | Top 10% nationally | Top 10% within each state | AUC |
|---|---|---|---|
| Last inspection only | 14.3% | 12.5% | 0.534 |
| State's past rate only | 17.9% | 5.5% | 0.612 |
| Logistic regression: past inspections, state, complaints | 21.2% | 14.4% | 0.647 |
| + home size | 21.2% | 15.5% | 0.653 |
| **+ home size and staffing** | **21.5%** | **15.5%** | **0.660** |
| Random forest, same data | 20.5% | 14.1% | 0.652 |

- **The model beats simple rules, but modestly.** About 25% of flagged homes had a serious violation, against 11.5% of all homes.
- **Staffing is related to violations but barely changes the list.** The lowest-staffed homes for their state had serious violations 15.7% of the time, the highest-staffed 9.9% (2023-2025). The gain in the top-10% score is small enough to be luck.
- **The random forest did not win,** so the simpler model stays.
- **State matters most.** Five states (IL, MI, MD, NC, CO) make up 57% of flagged homes but 14% of 2025 inspections.

The 2025 results were used to compare models, so they may be slightly optimistic. The 2026 inspections are saved for one final test, and no model has used them.

## How it avoids using the future
- Every input uses only records dated before the inspection.
- Staffing files come out months late, so each inspection sees only the newest file that was already public.
- State rates are running rates of past inspections only.
- `check_03.py` rebuilds 400 rows independently from the raw events and compares them.

## Limits
- It predicts what inspectors cite, which is not the same as how safe a home is. States may differ in strictness, in quality of care, or both.
- It covers only homes still open in November 2026.
- Complaint records start in November 2023, so earlier inspections have incomplete complaint history.
- It is a learning project, not advice for choosing a nursing home.

## Data
All public, from the Centers for Medicare & Medicaid Services:
- [Provider Data Catalog](https://data.cms.gov/provider-data/topics/nursing-homes), November 2026: health citations, survey dates, provider information
- [Payroll Based Journal Daily Nurse Staffing](https://data.cms.gov/quality-of-care/payroll-based-journal-daily-nurse-staffing), Q2 2022 to Q1 2026 (about 4 GB, reduced to 8 MB)

The data files are not stored in this repository.

## Run it
Put `NH_HealthCitations_Nov2026.csv`, `NH_SurveyDates_Nov2026.csv` and `NH_ProviderInfo_Nov2026.csv` in `data/raw/`, then run from the project folder:

```
pip install -r requirements.txt
python scripts/02_build.py sql/01_clean.sql sql/02_model_table.sql
python scripts/03_logistic.py
python scripts/04_staffing.py
python scripts/02_build.py sql/04_add_staffing.sql
python scripts/05_staffing_model.py
```

Checks: `check_03.py features`, `check_03.py model`, `check_05.py` and `check_05_auc.py` in `scripts/`.

**Tools:** SQL (DuckDB), Python, pandas, scikit-learn
