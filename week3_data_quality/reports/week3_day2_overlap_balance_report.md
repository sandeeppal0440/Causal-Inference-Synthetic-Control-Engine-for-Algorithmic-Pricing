# Week 3 Day 2: Overlap and Balance Diagnostics

## Sample sizes

| Period | Group | Rows | Regions | Products | Dates |
|---|---|---|---|---|---|
| pre-treatment | control regions | 6,512 | 6 | 6 | 181 |
| pre-treatment | treated regions | 2,172 | 2 | 6 | 181 |
| treatment-period | control regions | 2,232 | 6 | 6 | 62 |
| treatment-period | treated regions | 744 | 2 | 6 | 62 |

## Balance (pre-treatment)

- Severely imbalanced covariates (|SMD| > 0.25): **['demand_index', 'marketing_spend', 'region_income_index']**
- Rows are region-day-product, so region-level variables repeat; SMD values are large by construction.

## Propensity-score support

- Common support range: 0.5350 to 0.6227
- Treated rows inside support: **2.3%**; control rows inside support: **0.1%**
- Regions flagged UNSUPPORTED: **['R01', 'R02', 'R03', 'R04', 'R05', 'R06', 'R07', 'R08']**

## Warnings

- Only 2 regions (R01, R04) are treated, so treatment is almost perfectly predicted by region traits.
- Estimates for areas outside common support are extrapolation, not comparison.
- Plots: `week3_day2_balance_plot.png`, `week3_day2_propensity_overlap.png`.