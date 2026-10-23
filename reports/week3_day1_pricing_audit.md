# Week 3 Day 1 — Member 2 Competitor Pricing Audit

**Owner:** Sandeep Pal  
**Role:** Market Data Analyst  
**Branch:** `feature/competitor-pricing`  
**Run time:** 2026-10-23T20:06:31+05:30

## 1. Input summary

- Panel: `C:\Users\sande\OneDrive\Desktop\Project_1_Algorithmic_Pricing\outputs\week2_day5_final_modeling_panel.csv`
- Panel stage: Week 2 Day 5 final panel
- Panel rows and columns: 11,660 × 68
- Panel date range: 2026-01-01 to 2026-08-31
- Competitor pricing source: `C:\Users\sande\OneDrive\Desktop\Project_1_Algorithmic_Pricing\competitor_pricing.csv`
- print(f"- Pricing rows: 23348")

## 2. Coverage and key checks

                                                                                               panel_file              panel_stage  panel_rows                                                                       pricing_source  pricing_rows panel_date_column panel_region_column panel_product_column              join_grain  panel_unique_keys  duplicate_panel_key_groups  duplicate_panel_key_rows  pricing_rows_with_valid_keys_and_positive_price  pricing_unique_valid_keys  matched_panel_rows  panel_row_match_pct  matched_unique_panel_keys  unique_panel_key_match_pct existing_pricing_feature  existing_pricing_feature_non_missing_pct                             audit_status                                                                                                                                     notes
C:\Users\sande\OneDrive\Desktop\Project_1_Algorithmic_Pricing\outputs\week2_day5_final_modeling_panel.csv Week 2 Day 5 final panel       11660 C:\Users\sande\OneDrive\Desktop\Project_1_Algorithmic_Pricing\competitor_pricing.csv         23348  transaction_date           region_id           product_id date + region + product              11660                           0                         0                                            23312                      11664               11660                100.0                      11660                       100.0    competitor_price_mean                                       0.0 AUDIT COMPLETE: Week 2 Day 5 final panel Coverage uses date + region + product. Multiple raw quotes per key are expected; this audit checks whether a valid positive price exists.

## 3. Pricing features

Features detected: competitor_price_mean, competitor_price_median, competitor_price_min, competitor_price_max, competitor_price_std, competitor_price_record_count, competitor_unique_count, competitor_discount_mean, competitor_discount_max, competitor_promo_share, competitor_stock_available_share, competitor_price_change_pct, price_gap_vs_competitor, price_ratio_vs_competitor, relative_price_index

Expected features not detected: None.

See `week3_day1_pricing_feature_dictionary.csv` for definitions, observed ranges, missingness and scale notes.

## 4. Price-unit warning

The supplied dataset dictionary defines `competitor_price` as an observed competitor price greater than zero after cleaning, but does not specify the currency or price unit. Confirm this with the data owner/team; do not infer a currency from numeric values alone. Also confirm the scale used for discount percentages.

## 5. Region-level descriptive pricing

See `week3_day1_pricing_summary_by_region.csv` for quote counts, valid positive prices, missing/non-numeric prices, nonpositive prices, and descriptive price summaries.

## 6. Diagnostics

- Unmatched panel rows exported: 0
- Invalid pricing rows exported: 36
- Review `outputs/week3_day1_unmatched_panel_rows.csv`.
- Review `outputs/week3_day1_invalid_pricing_rows.csv`.

## 7. Required review before Day 2

1. Confirm that the Week 2 Day 5 final panel was selected. If this run is marked preliminary, rerun after the final panel is generated.
2. Confirm the join grain. Prefer date + region + product when both sources have those identifiers.
3. Confirm price currency/unit and discount percentage scale.
4. Review unmatched rows, invalid prices, and duplicate panel keys with the Data Quality Analyst.
5. Check that time-dependent price features use only current/prior observations, not future data.
6. Do not interpret these descriptive summaries as ATE or CATE estimates.

## 8. Outputs

- `reports/week3_day1_dataset_inventory.csv`
- `reports/week3_day1_schema_profile.csv`
- `reports/week3_day1_pricing_feature_dictionary.csv`
- `reports/week3_day1_pricing_coverage.csv`
- `reports/week3_day1_pricing_summary_by_region.csv`
- `reports/week3_day1_pricing_audit.md`
- `outputs/week3_day1_unmatched_panel_rows.csv`
- `outputs/week3_day1_invalid_pricing_rows.csv`
