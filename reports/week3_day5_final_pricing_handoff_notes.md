# Week 3 Day 5 — Final Competitor-Pricing Handoff

*Owner:* Sandeep Pal (Member 2)  
*Branch:* `feature/competitor-pricing`  
*Week 3 task:* Finalize competitor-feature coverage and missing-price notes for the final analysis sample.

## Input sources

- Analysis sample: `outputs/week3_day4_pricing_robustness_panel.csv`
- Competitor-pricing source: `competitor_pricing.csv`
- Source mode: `raw competitor quote aggregation`
- Date field: `analysis_date`; region field: `region_id`; product field: `product_id`
- Own-price field: `own_selling_price`
- Sample date range: `2026-01-01` to `2026-08-31`

## Final sample coverage

| panel_source | competitor_pricing_source | sample_rows | valid_date_region_product_key_rows | unique_valid_date_region_product_keys | duplicate_panel_key_rows_preserved | rows_missing_panel_keys | competitor_price_rows | competitor_price_coverage_pct | rows_missing_competitor_price | rows_with_no_quote_match | rows_with_quotes_but_no_valid_price | rows_missing_panel_key_status | own_price_coverage_pct | price_gap_coverage_pct | price_ratio_coverage_pct | relative_price_index_coverage_pct | competitor_promotion_coverage_pct | competitor_discount_coverage_pct | no_imputation_applied | source_units_verified_by_script |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| outputs/week3_day4_pricing_robustness_panel.csv | competitor_pricing.csv | 11660 | 11660 | 11660 | 0 | 0 | 11660 | 100 | 0 | 0 | 0 | 0 | 100 | 100 | 100 | 100 | 100 | 100 | True | False |

## Region coverage (first 20 rows)

| region_id | region_name | sample_rows | rows_with_valid_competitor_price | competitor_price_coverage_pct | rows_missing_competitor_price | rows_with_no_quote_match | rows_with_quotes_but_no_valid_price | own_price_coverage_pct | price_gap_coverage_pct | promotion_signal_coverage_pct | discount_signal_coverage_pct | median_relative_price_index |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| R01 | North Metro | 1458 | 1458 | 100 | 0 | 0 | 0 | 100 | 100 | 100 | 100 | 99.21 |
| R02 | South Metro | 1458 | 1458 | 100 | 0 | 0 | 0 | 100 | 100 | 100 | 100 | 99.38 |
| R03 | East Metro | 1458 | 1458 | 100 | 0 | 0 | 0 | 100 | 100 | 100 | 100 | 99.58 |
| R04 | West Metro | 1458 | 1458 | 100 | 0 | 0 | 0 | 100 | 100 | 100 | 100 | 99.44 |
| R05 | Central | 1458 | 1458 | 100 | 0 | 0 | 0 | 100 | 100 | 100 | 100 | 99.6 |
| R06 | Coastal | 1456 | 1456 | 100 | 0 | 0 | 0 | 100 | 100 | 100 | 100 | 99.84 |
| R07 | Hill | 1458 | 1458 | 100 | 0 | 0 | 0 | 100 | 100 | 100 | 100 | 100.2 |
| R08 | Lakeside | 1456 | 1456 | 100 | 0 | 0 | 0 | 100 | 100 | 100 | 100 | 100.1 |

## Product coverage (first 20 rows)

| product_id | product_name | sample_rows | rows_with_valid_competitor_price | competitor_price_coverage_pct | rows_missing_competitor_price | rows_with_no_quote_match | rows_with_quotes_but_no_valid_price | own_price_coverage_pct | price_gap_coverage_pct | promotion_signal_coverage_pct | discount_signal_coverage_pct | median_relative_price_index |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| P001 | Everyday Essentials | 1944 | 1944 | 100 | 0 | 0 | 0 | 100 | 100 | 100 | 100 | 99.4 |
| P002 | Home Care Pack | 1944 | 1944 | 100 | 0 | 0 | 0 | 100 | 100 | 100 | 100 | 99.5 |
| P003 | Beauty Combo | 1944 | 1944 | 100 | 0 | 0 | 0 | 100 | 100 | 100 | 100 | 99.66 |
| P004 | Smart Accessory | 1943 | 1943 | 100 | 0 | 0 | 0 | 100 | 100 | 100 | 100 | 99.82 |
| P005 | Fitness Bundle | 1942 | 1942 | 100 | 0 | 0 | 0 | 100 | 100 | 100 | 100 | 99.77 |
| P006 | Premium Gadget | 1943 | 1943 | 100 | 0 | 0 | 0 | 100 | 100 | 100 | 100 | 99.77 |

## Treatment-phase coverage

| period | sample_rows | rows_with_valid_competitor_price | competitor_price_coverage_pct | rows_missing_competitor_price | rows_with_no_quote_match | rows_with_quotes_but_no_valid_price | own_price_coverage_pct | price_gap_coverage_pct | promotion_signal_coverage_pct | discount_signal_coverage_pct | median_relative_price_index |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| UNASSIGNED | 11660 | 11660 | 100 | 0 | 0 | 0 | 100 | 100 | 100 | 100 | 99.65 |

## Missing-price interpretation

- `no_competitor_quote_match`: no competitor quote matched on the same date, region, and product.
- `matched_quotes_no_valid_price`: quotes matched, but all prices were missing, unparseable, or nonpositive.
- `no_valid_price_in_panel`: the raw quote source was not used and the selected panel's competitor price was missing or invalid.
- `missing_panel_key`: date, region, or product key is missing/unparseable; the row cannot be matched reliably.
- Missing prices are **not imputed** in this handoff. Day 4 rolling/carry-forward/historical-median results remain sensitivity scenarios and should not be treated as ground truth without team approval.
- The price gap is own selling price minus competitor price; the price ratio is own price divided by competitor price; the relative index is 100 times that ratio. Index 100 means parity only if price units and currency are consistent.
- Verify the currency/unit and discount conventions across regions before using these features in a causal model.
- This deliverable is a market-data coverage handoff. It does not estimate ATE/CATE or claim a causal effect.

## Outputs

- Enriched handoff panel: `outputs/week3_day5_final_pricing_handoff_panel.csv`
- Rows requiring pricing review: `outputs/week3_day5_rows_missing_pricing_coverage.csv`
- Overall coverage: `reports/week3_day5_pricing_coverage_overall.csv`
- Coverage by region: `reports/week3_day5_pricing_coverage_by_region.csv`
- Coverage by product: `reports/week3_day5_pricing_coverage_by_product.csv`
- Coverage by treatment phase/flag: `reports/week3_day5_pricing_coverage_by_treatment_phase.csv`
- Feature dictionary: `reports/week3_day5_feature_dictionary.csv`
- Validation checks: `reports/week3_day5_pricing_handoff_validation.csv`

## Final handoff checks

- Confirm row count is preserved after the join.
- Review every `WARN`/`FAIL` in the validation report.
- Confirm source price currency/units and discount scale with the team.
- Agree with Member 1/5/6 on which pricing scenario, if any, enters the final model; do not choose a scenario solely to maximize coverage.
- Commit the script and lightweight reports; avoid committing row-level panels unless the team approves.
