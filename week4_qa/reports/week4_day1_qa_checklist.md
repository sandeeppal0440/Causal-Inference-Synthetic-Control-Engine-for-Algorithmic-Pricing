# Week 4 Day 1: Input and Model-Output QA Checklist

Rows checked: **11,660**. Results: {'PASS': 7, 'PENDING': 4, 'WARN': 2}

## Checklist results

| Check | Scope | Result | Status | Rule |
|---|---|---|---|---|
| required_columns | panel | all present | PASS | Every required column exists |
| unique_keys | panel | 0 | PASS | date + region + product unique |
| missingness | panel | max 0.00% | PASS | No required column above 5% missing |
| non_positive_total_revenue | panel | 0 | PASS | Prices and revenue must be above zero |
| non_positive_average_selling_price | panel | 0 | PASS | Prices and revenue must be above zero |
| non_positive_competitor_avg_price | panel | 0 | PASS | Prices and revenue must be above zero |
| dates_valid_and_in_range | panel | 0 | PASS | Dates parse and fall in 2026-01-01 to 2026-08-31 |
| date_continuity | panel | 4 missing of 11,664 | WARN | One row per region, product and day (gaps listed in week4_day1_date_gaps.csv) |
| subgroup_minimum_sizes | panel | 9 of 25 segments flagged | WARN | Each segment needs 100+ treated and 100+ control rows and 2+ treated regions |
| file_delivered | scenario_inputs (Sandeep Pal) | not found: outputs/week4_scenario_inputs.csv | PENDING | Run again when the file arrives |
| file_delivered | counterfactual (Mohamed Aadhil M.) | not found: outputs/week4_counterfactual_series.csv | PENDING | Run again when the file arrives |
| file_delivered | effects (Harshitha Annamaneni) | not found: outputs/week4_ate_cate_estimates.csv | PENDING | Run again when the file arrives |
| file_delivered | displayed_estimates (Bhumika) | not found: outputs/week4_displayed_estimates.csv | PENDING | Run again when the file arrives |

## Data contract for teammate files

| File | Owner | Required columns | Expected path |
|---|---|---|---|
| scenario_inputs | Sandeep Pal | product_id, region_id, date, own_price, competitor_benchmark, price_gap, price_ratio, price_index, promo_flag, units | `outputs/week4_scenario_inputs.csv` |
| counterfactual | Mohamed Aadhil M. | date, unit_id, actual_revenue, synthetic_revenue, gap, cumulative_gap, period | `outputs/week4_counterfactual_series.csv` |
| effects | Harshitha Annamaneni | segment_type, segment, estimate, ci_lower, ci_upper, unit, n_treated, n_control, method | `outputs/week4_ate_cate_estimates.csv` |
| displayed_estimates | Bhumika | segment_type, segment, estimate, ci_lower, ci_upper | `outputs/week4_displayed_estimates.csv` |

## Units and conventions

- Revenue and prices are in the currency of the source panel; the units must be stated in every file.
- Dates are `YYYY-MM-DD`; periods are `pre` before 2026-07-01 and `post` from 2026-07-01.
- Treated regions: R01 and R04. Control candidates: R02, R03, R05, R06, R07, R08.

## Status meanings

- **PASS** meets the rule. **WARN** needs a documented decision. **FAIL** blocks use in the app.
- **PENDING** means the teammate file has not arrived, so the check is not yet run.

## Sign-off

- QA reviewer: Nandini Ashok Bhole
- Source owner sign-off: ____________