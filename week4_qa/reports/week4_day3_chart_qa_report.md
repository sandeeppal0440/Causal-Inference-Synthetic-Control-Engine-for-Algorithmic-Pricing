# Week 4 Day 3: Chart QA Results

Results: {'PASS': 9, 'WARN': 1, 'PENDING': 1}

| Check | Scope | Result | Status | Rule |
|---|---|---|---|---|
| required_chart_columns | reference actual series (panel) | all present | PASS | date, unit_id and actual_revenue must exist |
| invalid_dates | reference actual series (panel) | 0 | PASS | All dates must parse |
| duplicate_points | reference actual series (panel) | 0 | PASS | One point per date and unit |
| missing_periods | reference actual series (panel) | 0 | PASS | No skipped days between the first and last date of each unit |
| covers_full_window | reference actual series (panel) | 2026-01-01 to 2026-08-31 | PASS | Expected 2026-01-01 to 2026-08-31 |
| non_positive_actual_revenue | reference actual series (panel) | 0 | PASS | Revenue values must be above zero |
| chart_points_found_in_source | reference actual series (panel) | 0 unmatched of 243 | PASS | Every plotted point exists in the source table |
| units_match_source | reference actual series (panel) | median ratio 1.0000 | PASS | same units |
| plotted_values_match_source | reference actual series (panel) | 0 mismatched of 243 | PASS | Differences above 0.01 flagged |
| product_region_series_gaps | product-level charts | 4 missing points | WARN | A chart for the affected region + product will show a gap: R06/P005/2026-03-09; R06/P006/2026-02-03; R08/P004/2026-02-20; R08/P005/2026-06-02 |
| file_delivered | counterfactual export (Mohamed Aadhil M.) | not found | PENDING | Run again when the actual-vs-synthetic export arrives |

## Issue log

| ID | Check | Status | Owner |
|---|---|---|---|
| C01 | product_region_series_gaps | WARN | Nandini Ashok Bhole |
| C02 | file_delivered | PENDING | Mohamed Aadhil M. |

The reference series is built from the source panel to test the checks. The real actual-vs-synthetic export is checked as soon as it is delivered.