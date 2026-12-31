# Power BI dashboard

Three pages: homes to check first (by state), state gaps, and model results.

1. Run the model scripts, then `python scripts/09_dashboard_data.py` to write the tables.
2. Run `python scripts/10_build_dashboard.py "C:/Users/you/Documents/NursingHomeRisk"`. Use a short folder path, because Power BI cannot open very long ones.
3. Open `NursingHomeRisk.pbip` in Power BI Desktop and click **Refresh now** to load the data. If it asks, click **Apply changes**, then save.

The formulas are in `measures.dax` and the colors are in `theme.json`.

**To check it:** Pennsylvania should show 437 inspected, 44 flagged, 7 flagged and serious, and 15.9%.

Page 1 lists homes by name, so it is not shown here. A flagged home may have had no serious violation.
