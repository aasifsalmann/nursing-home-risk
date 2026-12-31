# Nursing Home Risk Model

**If you could look closely at only 10% of U.S. nursing homes, which ones should you pick?**

This project uses public Medicare data to rank nursing homes by their chance of a serious violation (actual harm or immediate jeopardy to residents) at their next standard health inspection.

## Dashboard
A three-page [Power BI dashboard](dashboard/README.md) shows which homes to check first in each state, how states differ, and how well the model did.

![State gaps page: a map and a chart of serious violation rates by state](docs/images/state_gaps.jpg)

![Model results page: final test scores and what the model gets wrong](docs/images/model_results.jpg)

## Final test on 2026
The [test plan](docs/final_test_plan.md) was committed before any model was run on 2026. The model learned from 20,359 inspections through 2025 and was scored once on 7,437 inspections from January to July 2026, of which 779 (10.5%) found a serious violation.

| Method | Top 10% nationally | Top 10% within each state | AUC |
|---|---|---|---|
| Last inspection only | 17.4% | 14.2% | 0.549 |
| State's past rate only | 24.0% | 5.2% | 0.651 |
| **Final model** | **26.2%** | **19.5%** | **0.695** |

- **Nationally, the model did not clearly beat the state's past rate.** The gain was 2.2 points, with a 95% range of -0.3 to +5.2. The plan required the whole range to be above zero.
- **Within a state, it is clearly better than looking at the last inspection:** 5.3 points more (+2.8 to +7.9).
- **27.5% of flagged homes had a serious violation,** against 10.5% of all homes.
- Including the later, incomplete months of 2026 gives nearly the same scores. [Full output](results/final_test_2026.txt)

### What it gets wrong
- **It misses about three out of four homes with a serious violation** (575 of 779).
- **It mostly looks in strict states.** It caught 46% of serious cases in the third of inspections with the highest past state rates, and 1% in the lowest third.
- **Many misses gave little warning.** 67% had no serious violation at their last inspection or in recent complaints, against 26% of the homes it caught.
- **It is not better at finding the worst cases.** 32% of missed homes had immediate jeopardy, the most severe level, against 23% of caught homes.

[Full error analysis](results/error_analysis_2026.txt)

## Choosing the model on 2025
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

These 2025 results were used to choose the model. The 2026 test above is the fair score.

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

## Side question: do for-profit homes get more serious violations?
Slightly, and the gap goes away once homes are compared at the same size and staffing (18,900 inspections, 2023-2025).

| Comparison | For-profit | Nonprofit | Gap in points (95% range) |
|---|---|---|---|
| Actual rates | 13.1% | 11.1% | +2.0 |
| Same states | 13.0% | 11.1% | +1.9 (+0.4 to +3.1) |
| Same states and size | 12.7% | 12.0% | +0.8 (-0.8 to +2.0) |
| Same states, size and staffing | 12.4% | 13.3% | -0.9 (-2.6 to +0.6) |

- **For-profit homes are bigger and have fewer nurse hours.** The typical one has 80 residents and 3.5 nurse hours per resident per day, against 59 and 4.2 at nonprofits.
- **This does not mean ownership is irrelevant.** Owners choose staffing levels, so lower staffing may be part of how ownership matters. This data cannot settle that.
- **Location matters far more.** The ownership gap is about 2 points. The gap between the highest and lowest states is over 30.
- Ownership is as of November 2026, so some homes had a different owner when inspected.

## How it avoids using the future
- Every input uses only records dated before the inspection.
- Staffing files come out months late, so each inspection sees only the newest file that was already public.
- State rates are running rates of past inspections only.
- `check_03.py` rebuilds 400 rows independently from the raw events and compares them. `check_03.py features 2026 2026` does the same for the test year.

## Limits
- Violations and state results are treated as known the day after they happen, though publishing takes longer. Hiding the newest 60 days, a check added after the final test, gave almost the same score (26.3%).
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
python scripts/07_final_test.py final
python scripts/08_errors.py
python scripts/11_ownership.py
python scripts/09_dashboard_data.py
python scripts/10_build_dashboard.py "C:/Users/you/Documents/NursingHomeRisk"
```

Checks: `check_03.py features`, `check_03.py model`, `check_05.py`, `check_05_auc.py`, `check_06.py`, `check_07.py`, `check_09.py` and `check_11.py` in `scripts/`.

**Tools:** SQL (DuckDB), Python, pandas, scikit-learn, Power BI (DAX)
