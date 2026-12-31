# Final test plan

Written and committed on December 30, 2026, before any model was run on 2026 inspections.

**Seen before writing this:** 2026 inspection counts by month, the overall 2026 serious-violation rate and an early simple baseline from the first feasibility check. No model had been scored on 2026.

## The model
Logistic regression from step 5: past inspections, state, complaints, home size and staffing. Same inputs and settings (`alpha=1`). It is refit on all inspections through 2025, because that is what someone would have had at the start of 2026.

## The test
- **Main test:** inspections from January through July 2026. Monthly counts are steady near 1,000 through July, then fall (834, 515, 77), which suggests later inspections are not all reported yet.
- **Main score:** share of homes with a serious violation that land in the riskiest 10% nationally.
- **Compared with:** ranking homes by their state's past rate alone.
- **What counts as a win:** the 95% range for the gain over that baseline is entirely above zero. Otherwise the README will say the model did not clearly beat it.

## Also reported, whatever they show
- Top 10% within each state, compared with last inspection only
- AUC, hit rate among flagged homes, and predicted against actual rates
- All 2026 inspections, including the incomplete months
- The model trained only through 2024, unchanged from the 2025 comparison

## Rules
- No change to the model, inputs or scores after seeing the result.
- If a bug is found, the fix and both results will be reported.
- Looking at the model's mistakes comes after the test and will not be used to improve this score.
