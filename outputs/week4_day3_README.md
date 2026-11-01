# Week 4 Day 3 - Member 2: Sandeep Pal

## Objective
Prepare competitor-pricing context for the team's visual diagnostics comparing actual revenue with the synthetic counterfactual.

## Input
- Day 2 market context: `C:\Users\sande\OneDrive\Desktop\Project_1_Algorithmic_Pricing\outputs\week4_day2_market_pricing_context.csv`
- Actual/synthetic trajectory: `Not supplied/discovered`

## Outputs
- `week4_day3_competitor_context_for_diagnostics.csv`: normalized time-series market context.
- `week4_day3_competitor_diagnostic_segment_summary.csv`: product/region price-position summary.
- `week4_day3_diagnostic_readiness_checks.csv`: date, price coverage and validity checks.
- `week4_day3_competitor_price_trend_diagnostic.png`: descriptive own-price vs competitor benchmark trend, if valid dated observations exist.
- `week4_day3_source_column_mapping.json`: source-to-standardized column mappings.
- `week4_day3_actual_synthetic_competitor_diagnostic_overlay.csv`: created only when a valid team trajectory file is supplied.

## Diagnostic definitions
- `price_gap = own_price - competitor_price_benchmark`
- `price_gap_pct = own_price / competitor_price_benchmark - 1`
- `price_index = own_price / competitor_price_benchmark * 100`; 100 means parity.

## Trajectory integration
No actual-vs-synthetic trajectory file was supplied or discovered. Competitor context outputs are still ready for chart integration.

## Review required
1. Confirm date/product/region matching keys and grain.
2. Confirm own and competitor prices use the same currency and unit.
3. Review unmatched rows and missing/non-positive prices; do not impute automatically.
4. Ask Mohamed/the model owner to confirm the actual and synthetic revenue series are approved outputs.
5. Do not interpret competitor-price association as causal impact.

## Scope boundary
This Member 2 task adds market-price context to diagnostics. It does not generate synthetic-control predictions, ATE/CATE, or causal revenue uplift.

## Chart note
Chart created from observed own and competitor prices; it is descriptive, not a causal result.
