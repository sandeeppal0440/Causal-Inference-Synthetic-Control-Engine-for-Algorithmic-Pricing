# Week 3 Day 2 — Competitor Pricing Feature Pipeline

**Owner:** Sandeep Pal (Member 2)  
**Branch:** `feature/competitor-pricing`

## Input
- Panel: `C:\Users\sande\OneDrive\Desktop\Project_1_Algorithmic_Pricing\outputs\week2_day5_final_modeling_panel.csv`
- Rows read: 11,660
- Date field detected: `analysis_date`
- Region/market field detected: `region_id`
- Product field detected: `product_id`

## Selected source fields
- Competitor price: `competitor_price_mean`
- Own selling price: `average_selling_price`
- Promotion signal: `competitor_promo_share`
- Discount signal: `competitor_discount_mean`

## Standardized feature definitions
- `competitor_price_mean`: valid positive competitor price parsed from `competitor_price_mean`.
- `own_selling_price`: valid positive own selling price parsed from `average_selling_price`.
- `price_gap`: own selling price minus mean competitor price. Positive means own price is higher.
- `price_ratio`: own selling price divided by mean competitor price.
- `relative_price_index`: 100 × price ratio. 100 means equal to competitor mean; above 100 means own price is higher; below 100 means own price is lower.
- `competitor_promotion_share`: standardized promotion indicator/share on a 0–1 scale where source values allow it.
- `competitor_discount_mean`: parsed discount value. Percentage-like values are converted to fractions only when percent/rate units are explicit.

## Feature calculation notes
- Price gap: Recomputed from own_selling_price minus competitor_price_mean.
- Price ratio: Recomputed as own_selling_price divided by competitor_price_mean.
- Relative price index: Recomputed as 100 multiplied by price_ratio.
- Promotion: Converted recognized promotion flags/shares to a 0–1 scale.
- Discount: Discount values were parsed but units were preserved because percentage units were not explicit. Verify units before comparing markets.

## Missing-price summary
- Missing/invalid competitor price rows: 11,660 (100.00%).
- Missing/unavailable own selling price rows: 0 (0.00%).
- Rows where both valid prices are available: 0 (0.00%).
- Rows written to missing-price diagnostic: 11,660.
- Invalid non-positive competitor price source values: 0.
- Invalid non-positive own price source values: 0.

## Validation checks
| check | status | value | details |
| --- | --- | --- | --- |
| Input panel loaded | PASS | C:\Users\sande\OneDrive\Desktop\Project_1_Algorithmic_Pricing\outputs\week2_day5_final_modeling_panel.csv | 11,660 rows loaded. |
| Competitor price field detected | PASS | competitor_price_mean | Values were parsed as numeric; zero/negative values were set missing. |
| Output row count preserved | PASS | 11,660 / 11,660 | No join was performed; the pipeline should preserve the panel row count. |
| Invalid non-positive competitor prices | PASS | 0 | These values were excluded from standardized competitor_price_mean. |
| Missing competitor prices | WARN | 11,660 (100.00%) | Review join keys and upstream market/date/product coverage; no imputation was applied. |
| Own selling price field | PASS | average_selling_price | Required to independently recompute price gap, ratio and index. |
| Missing own selling prices | PASS | 0 (0.00%) | Gap/ratio/index are unavailable where own or competitor price is missing. |
| Rows with price comparison ready | WARN | 0 (0.00%) | Both own selling price and valid competitor mean price are present. |
| Promotion signal field | PASS | competitor_promo_share | Converted recognized promotion flags/shares to a 0–1 scale. |
| Invalid promotion signal values | PASS | 0 | Out-of-range values were set missing; valid standardized values are in [0, 1]. |
| Competitor discount field | PASS | competitor_discount_mean | Discount values were parsed but units were preserved because percentage units were not explicit. Verify units before comparing markets. |
| Duplicate candidate panel keys | PASS | 0 | Duplicate rows counted using: analysis_date, region_id, product_id |

## Interpretation cautions
- Missing prices were not replaced with zero, means, or forward-filled values; imputation can bias downstream causal estimates.
- Confirm price currency/units are consistent across products, dates and regions before comparing values.
- If own price was not detected, existing gap/ratio/index fields (if present) were preserved but were not independently recomputed.
- Promotion values outside the 0–1 range after standardization were set missing and counted in validation.
- This is a feature-preparation and data-quality workflow, not an ATE/CATE estimator and not evidence of causal impact.

## Outputs
- Main feature panel: `C:\Users\sande\OneDrive\Desktop\Project_1_Algorithmic_Pricing\outputs\week3_day2_member2_pricing_feature_panel.csv`
- Missing-price rows: `C:\Users\sande\OneDrive\Desktop\Project_1_Algorithmic_Pricing\outputs\week3_day2_member2_rows_missing_pricing.csv`
- Validation: `C:\Users\sande\OneDrive\Desktop\Project_1_Algorithmic_Pricing\reports\week3_day2_member2_feature_validation.csv`
- Region coverage: `C:\Users\sande\OneDrive\Desktop\Project_1_Algorithmic_Pricing\reports\week3_day2_member2_price_coverage_by_region.csv`
- Feature profile: `C:\Users\sande\OneDrive\Desktop\Project_1_Algorithmic_Pricing\reports\week3_day2_member2_feature_profile.csv`
