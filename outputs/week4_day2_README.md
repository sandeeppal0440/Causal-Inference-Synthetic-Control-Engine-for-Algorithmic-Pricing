# Week 4 Day 2 - Member 2: Sandeep Pal

Historical panel: regional_transactions.csv
Competitor file: competitor_pricing.csv

Outputs:
- market_pricing_context.csv
- scenario_inputs_template.csv
- week4_day2_column_mapping.json
- week4_day2_scenario_input_contract.json
- week4_day2_validation_summary.csv
- week4_day2_market_pricing_segment_summary.csv

Metrics: price_gap = own - competitor benchmark; price_gap_pct = own / benchmark - 1; price_ratio = own / benchmark; price_index = ratio * 100 (100 = parity).

Default technical scenario guardrail: +/-30% of baseline own price. This is not an approved commercial policy. Confirm it with the Product Manager.

Review detected column mappings, currency, price units, date grain, match coverage and all REVIEW checks. Missing prices are not imputed. This script does not estimate ATE/CATE or revenue uplift and does not modify source data.
