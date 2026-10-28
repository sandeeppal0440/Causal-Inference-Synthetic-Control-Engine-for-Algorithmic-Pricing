# Week 3 Day 4 — Competitor Pricing Robustness Report

**Owner:** Sandeep Pal (Member 2)  
**Branch:** `feature/competitor-pricing`  
**Purpose:** Compare competitor-price aggregation windows and missing-price rules before downstream causal analysis.

## Inputs

- Analysis panel: `outputs/week3_day3_pricing_heterogeneity_panel.csv`
- Competitor pricing source: `competitor_pricing.csv`
- Pricing source mode: `raw_competitor_quotes`
- Analysis panel rows: 11,660
- Unique valid date-region-product keys: 11,660
- Competitor pricing source rows: 23,348
- Competitor pricing source date column: `quote_date`
- Competitor pricing source region column: `region_id`
- Competitor pricing source product column: `product_id`
- Competitor price column: `competitor_price`

## Scenarios tested

1. `same_day_mean`: average valid competitor quote price on the matching date.
2. `trailing_3d_mean`: mean of daily competitor-price means from the current date and previous two calendar days.
3. `trailing_7d_mean`: mean of daily competitor-price means from the current date and previous six calendar days.
4. `observed_only`: leave a missing scenario price missing.
5. `carry_forward_3d`: if the scenario value is missing, use the last observed daily competitor price only when it is no more than 3 calendar days old. No backward fill.
6. `historical_median_28d`: if the scenario value is missing, use the median of observed daily competitor prices in the prior 28 calendar days. The current date is excluded.

Trailing window means average daily means, so each observed day receives equal weight rather than each quote row receiving equal weight. Nonpositive competitor prices are excluded from price calculations and recorded in validation.

## Scenario coverage summary

| scenario | aggregation_window | missing_price_rule | panel_keys | price_available_count | price_missing_count | price_coverage_pct | imputed_count | imputed_pct_of_panel | mean_competitor_price | median_competitor_price | std_competitor_price | comparable_own_price_count | median_price_gap_own_minus_competitor | mean_price_ratio | mean_relative_price_index |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| same_day_mean__carry_forward_3d | same_day_mean | carry_forward_3d | 11660 | 11660 | 0 | 100.0 | 0 | 0.0 | 92.0439 | 81.395 | 47.3524 | 11660 | -0.25 | 0.99052 | 99.0518 |
| same_day_mean__historical_median_28d | same_day_mean | historical_median_28d | 11660 | 11660 | 0 | 100.0 | 0 | 0.0 | 92.0439 | 81.395 | 47.3524 | 11660 | -0.25 | 0.99052 | 99.0518 |
| same_day_mean__observed_only | same_day_mean | observed_only | 11660 | 11660 | 0 | 100.0 | 0 | 0.0 | 92.0439 | 81.395 | 47.3524 | 11660 | -0.25 | 0.99052 | 99.0518 |
| trailing_3d_mean__carry_forward_3d | trailing_3d_mean | carry_forward_3d | 11660 | 11660 | 0 | 100.0 | 0 | 0.0 | 92.0453 | 80.9375 | 47.3307 | 11660 | -0.105 | 0.9903 | 99.0301 |
| trailing_3d_mean__historical_median_28d | trailing_3d_mean | historical_median_28d | 11660 | 11660 | 0 | 100.0 | 0 | 0.0 | 92.0453 | 80.9375 | 47.3307 | 11660 | -0.105 | 0.9903 | 99.0301 |
| trailing_3d_mean__observed_only | trailing_3d_mean | observed_only | 11660 | 11660 | 0 | 100.0 | 0 | 0.0 | 92.0453 | 80.9375 | 47.3307 | 11660 | -0.105 | 0.9903 | 99.0301 |
| trailing_7d_mean__carry_forward_3d | trailing_7d_mean | carry_forward_3d | 11660 | 11660 | 0 | 100.0 | 0 | 0.0 | 92.0476 | 80.3018 | 47.3246 | 11660 | -0.0186 | 0.99021 | 99.0215 |
| trailing_7d_mean__historical_median_28d | trailing_7d_mean | historical_median_28d | 11660 | 11660 | 0 | 100.0 | 0 | 0.0 | 92.0476 | 80.3018 | 47.3246 | 11660 | -0.0186 | 0.99021 | 99.0215 |
| trailing_7d_mean__observed_only | trailing_7d_mean | observed_only | 11660 | 11660 | 0 | 100.0 | 0 | 0.0 | 92.0476 | 80.3018 | 47.3246 | 11660 | -0.0186 | 0.99021 | 99.0215 |

## Interpretation cautions

- Compare coverage and price-gap/index stability across scenarios; do not select a scenario only because it produces the most complete data.
- `carry_forward_3d` and `historical_median_28d` are sensitivity scenarios, not proof that a missing price equals the filled value.
- If prices vary sharply by product/region or price units differ across markets, investigate before interpreting the summaries.
- This script does not estimate ATE/CATE and does not establish a causal effect.
- Source input files are not modified.

## Outputs

- Enriched panel: `outputs/week3_day4_pricing_robustness_panel.csv`
- Long scenario comparison: `outputs/week3_day4_pricing_robustness_scenarios_long.csv`
- Scenario summary: `reports/week3_day4_robustness_scenario_summary.csv`
- Region-level comparison: `reports/week3_day4_robustness_by_region.csv`
- Validation checks: `reports/week3_day4_robustness_validation.csv`
