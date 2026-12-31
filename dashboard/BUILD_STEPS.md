# Building the dashboard in Power BI

The tables come from `python scripts/09_dashboard_data.py`. The formulas are in `measures.dax`.

## Set up
1. **Get data > Text/CSV**, and load the four files in `dashboard/data`: `inspections_2026`, `states`, `scores`, `calibration`.
2. For `inspections_2026`, choose **Transform data** and set **Home ID** to **Text** (choose *Replace current*), or the leading zeros disappear.
3. **View > Themes > Browse for themes**, and pick `theme.json`.
4. In **Model view**, keep one relationship: `states[State]` (one) to `inspections_2026[State]` (many). Delete any others.
5. In `scores`, select **Method**, then **Sort by column > Order**.
6. Add the formulas from `measures.dax`.

## Page 1: Which homes to check first
- **Slicer:** `states[State name]`, dropdown, single select, starting on Pennsylvania.
- **Four cards:** Inspected, Flagged, Flagged and serious, Flagged hit rate.
- **Table:** State rank, Home, City, Predicted risk (data bars), Serious last time, Serious complaints, Residents, Nurse hours, Result. Filter it to `Flagged in state` = 1 and sort by State rank.

## Page 2: State gaps
- **Tile map:** a matrix with `Map row` as rows, `Map column` as columns and `Map label` as values. Set the background color and font color to **Field value**, using `Map color` and `Map text color`. Turn off headers, totals and gridlines.
- **Chart:** line and column chart. State on the X axis, `State actual rate` as columns, `State adjusted rate` as the line with the line turned off and markers on. Keep both on **one axis**. Sort by actual rate and hide blanks.
- **Average line:** Analytics pane > constant line, using `National average`.

## Page 3: How good is the model
- **Two bar charts** by Method: `Score nationally` and `Score within state`. Color by `Score color`, with data labels and the same axis (0% to 30%).
- **Column chart:** Risk group with Predicted and Actual.
- **Text box:** what the model misses, from `results/error_analysis_2026.txt`.

## Note for the bottom of every page
> Student project using public Medicare data. It predicts what inspectors cite, not how safe a home is. Not advice for choosing a nursing home.

## Check before sharing
With Pennsylvania selected, the cards should match the preview. With no state selected, they should read 7,437 inspected, 748 flagged, 152 flagged and serious, and 20.3%.
