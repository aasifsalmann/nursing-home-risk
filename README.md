# Nursing Home Risk Model

**If you could look closely at only 10% of U.S. nursing homes, which ones should you pick?**

This project uses public Medicare data to rank nursing homes by their chance of a serious violation (actual harm or immediate jeopardy to residents) at their next standard health inspection.

**Status:** in progress. The data, the first models, the staffing test and the state comparison are done. The final 2026 test and a Power BI dashboard are next.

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

## Main finding: similar homes, very different odds by state
The model takes the same national mix of homes and estimates their average chance of a serious violation if every one were in a given state (18,900 inspections, 2023-2025).

| State | Serious / inspections | Actual rate | Adjusted for size and staffing | 95% range | Also adjusted for past violations |
|---|---|---|---|---|---|
| Utah | 48 / 143 | 33.6% | 36.8% | 29.5-45.9% | 35.5% |
| Colorado | 94 / 311 | 30.2% | 30.5% | 26.0-35.5% | 28.7% |
| Illinois | 249 / 1,011 | 24.6% | 23.0% | 20.2-25.5% | 24.4% |
| *All homes* | *18,900 inspections* | *12.6%* | | | |
| California | 114 / 1,519 | 7.5% | 8.3% | 6.8-9.9% | 6.9% |
| Pennsylvania | 55 / 756 | 7.3% | 6.7% | 5.3-8.4% | 7.6% |
| Arizona | 2 / 190 | 1.1% | 2.2% | 1.4-3.3% | 2.4% |

- **Adjusting barely shrinks the gaps.** Size, staffing and past violations explain little of why states differ.
- **The gaps last.** States that ranked high in 2023-24 mostly ranked high again in 2025 (rank correlation 0.75).
- **They are not noise.** The spread between states is over three times the largest spread seen when state labels were shuffled 40 times.
- **What this does not prove:** the cause. Stricter inspectors, worse care, sicker residents or state rules could each play a part.

The table shows six examples from the 38 states with at least 100 inspections. Utah and Arizona are the highest and lowest, and both have few inspections, so their exact rates are uncertain. The model pulls small states slightly toward the average, which is why Arizona's adjusted rate is above its actual one.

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
python scripts/06_states.py
```

Checks: `check_03.py features`, `check_03.py model`, `check_05.py`, `check_05_auc.py` and `check_06.py` in `scripts/`.

**Tools:** SQL (DuckDB), Python, pandas, scikit-learn
