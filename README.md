# Nursing Home Risk Model

**If you could only look closely at 10% of U.S. nursing homes, which ones would you pick?**

Inspectors can't be everywhere, so I wanted to see if public Medicare data could point them to the right homes. This model ranks nursing homes by how likely they are to get a serious violation at their next standard inspection. "Serious" means a resident was actually harmed or was in immediate jeopardy.

**The short version:** within a state, the model picks homes better than going by the last inspection. Across the whole country, it's not clearly better than just knowing how each state usually does. The biggest finding is how much the state itself matters.

## Dashboard
I put the results in a three-page [Power BI dashboard](dashboard/README.md).

![State gaps page: a map and a chart of serious violation rates by state](docs/images/state_gaps.jpg)

![Model results page: final test scores and what the model gets wrong](docs/images/model_results.jpg)

## Did it work?
Partly. The model learned from 20,359 inspections through 2025. Then it got one shot at 7,437 inspections from January to July 2026, and 779 of those (10.5%) found a serious violation. The [test plan](docs/final_test_plan.md) was locked in before any model touched the 2026 data, so there was no going back to make the score look better.

This is the share of serious violations each method catches if you only check 10% of homes:

| Method | Top 10% nationally | Top 10% within each state | AUC |
|---|---|---|---|
| Last inspection only | 17.4% | 14.2% | 0.549 |
| State's past rate only | 24.0% | 5.2% | 0.651 |
| **Final model** | **26.2%** | **19.5%** | **0.695** |

- **Within a state, it's a real improvement.** It caught 5.3 points more than going by the last inspection (95% range +2.8 to +7.9).
- **Nationally, I can't call it a win.** It beat the state rate by 2.2 points, but the range runs from -0.3 to +5.2. The plan said the whole range had to be above zero, and it wasn't.
- **Being flagged does mean something.** 27.5% of the homes it flagged nationally had a serious violation, against 10.5% of all homes.

The later months of 2026 weren't fully reported yet, so they're not in the main test. Adding them barely changes the scores. The [full output](results/final_test_2026.txt) has both.

### Where it falls short
- It misses about three out of four homes with a serious violation (575 of 779).
- It mostly looks at strict states. It caught 46% of serious cases in the third of inspections with the highest past state rates, and only 1% in the lowest third.
- A lot of the misses came out of nowhere: 67% had no serious violation last time or in recent complaints. For the homes it caught, that was 26%.
- It isn't better at finding the worst cases. 32% of the homes it missed had immediate jeopardy, the most severe level, against 23% of the ones it caught.

There's more in the [error analysis](results/error_analysis_2026.txt).

## The state matters a lot
About a third of inspections in Utah found a serious violation. In Arizona, it was about 1 in 100.

The obvious guess is that some states just have bigger homes or fewer nurses. To check, the model takes the same national mix of homes and asks what would happen if they were all in one state. The gaps barely moved.

| State | Serious / inspections | Actual rate | Adjusted for size and staffing | 95% range | Also adjusted for past violations |
|---|---|---|---|---|---|
| Utah | 48 / 143 | 33.6% | 36.8% | 29.5-45.9% | 35.5% |
| Colorado | 94 / 311 | 30.2% | 30.5% | 26.0-35.5% | 28.7% |
| Illinois | 249 / 1,011 | 24.6% | 23.0% | 20.2-25.5% | 24.4% |
| *All homes* | *18,900 inspections* | *12.6%* | | | |
| California | 114 / 1,519 | 7.5% | 8.3% | 6.8-9.9% | 6.9% |
| Pennsylvania | 55 / 756 | 7.3% | 6.7% | 5.3-8.4% | 7.6% |
| Arizona | 2 / 190 | 1.1% | 2.2% | 1.4-3.3% | 2.4% |

It isn't a fluke either. States that were high in 2023-24 were mostly high again in 2025 (rank correlation 0.75), and the real gaps are over three times bigger than anything that showed up when the state labels were shuffled 40 times.

**What I don't know is why.** It could be stricter inspectors, worse care, sicker residents or state rules. This data can't tell them apart.

These are six examples from the 38 states with at least 100 inspections, all from 2023-2025. Utah and Arizona are the two extremes, but neither has many inspections, so don't take their exact numbers too seriously. The model also pulls small states a little toward the average, which is why Arizona's adjusted rate is higher than its actual one.

## Are for-profit homes worse?
A little, but it's not that simple.

| Comparison | For-profit | Nonprofit | Gap in points (95% range) |
|---|---|---|---|
| Actual rates | 13.1% | 11.1% | +2.0 |
| Same states | 13.0% | 11.1% | +1.9 (+0.4 to +3.1) |
| Same states and size | 12.7% | 12.0% | +0.8 (-0.8 to +2.0) |
| Same states, size and staffing | 12.4% | 13.3% | -0.9 (-2.6 to +0.6) |

For-profit homes tend to be bigger, with fewer nurses to go around. The typical one has 80 residents and 3.5 nurse hours per resident per day. At nonprofits it's 59 residents and 4.2 hours. Compare homes with similar size and staffing, and there's no clear gap left.

That doesn't let owners off the hook, though. They decide how many nurses to hire, so low staffing could be exactly how ownership matters. And next to the gap of more than 30 points between states, 2 points is small. (Ownership is from November 2026, so some homes had a different owner when they were inspected.)

## How I picked the model
Each option learned from inspections through 2024 and was compared on 10,091 inspections from 2025.

| Method | Top 10% nationally | Top 10% within each state | AUC |
|---|---|---|---|
| Last inspection only | 14.3% | 12.5% | 0.534 |
| State's past rate only | 17.9% | 5.5% | 0.612 |
| Logistic regression: past inspections, state, complaints | 21.2% | 14.4% | 0.647 |
| + home size | 21.2% | 15.5% | 0.653 |
| **+ home size and staffing** | **21.5%** | **15.5%** | **0.660** |
| Random forest, same data | 20.5% | 14.1% | 0.652 |

The random forest didn't beat logistic regression, so the simpler model won. Staffing helped less than you might expect. The lowest-staffed homes for their state do get more serious violations (15.7%, against 9.9% for the highest-staffed), but adding staffing barely changed which homes got flagged.

These scores helped choose the model, so the 2026 test is the one to trust.

## No peeking at the future
It's easy to fool yourself with this kind of data, so:
- Every input only uses records from before the inspection date.
- Staffing files come out months late, so each inspection only sees the newest file that was already public.
- State rates only count past inspections.
- `check_03.py` rebuilds 400 rows from the raw records and compares them. `check_03.py features 2026 2026` does the same for the test year.

One shortcut: violations count as known the day after they happen, but publishing them takes longer. Hiding the newest 60 days gave almost the same score (26.3%). I added that check after the final test.

## Keep in mind
- This predicts what inspectors write up, which isn't the same as how safe a home is.
- It only includes homes that were still open in November 2026.
- Complaint records start in November 2023, so older inspections are missing some history.
- It's a student project. Please don't use it to choose a nursing home.

## Data
It's all public, from the Centers for Medicare & Medicaid Services:
- [Provider Data Catalog](https://data.cms.gov/provider-data/topics/nursing-homes), November 2026: health citations, survey dates, provider information
- [Payroll Based Journal Daily Nurse Staffing](https://data.cms.gov/quality-of-care/payroll-based-journal-daily-nurse-staffing), Q2 2022 to Q1 2026 (about 4 GB, boiled down to 8 MB)

The data files are too big to keep in this repo.

## Run it yourself
Put `NH_HealthCitations_Nov2026.csv`, `NH_SurveyDates_Nov2026.csv` and `NH_ProviderInfo_Nov2026.csv` in `data/raw/`, then run these from the project folder:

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

The `check_*.py` files in `scripts/` test the main steps.

**Built with:** SQL (DuckDB), Python, pandas, scikit-learn, Power BI (DAX)
