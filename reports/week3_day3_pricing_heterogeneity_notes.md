# Week 3 Day 3 — Pricing Heterogeneity Signals

**Owner:** Sandeep Pal (Member 2)  
**Branch:** `feature/competitor-pricing`

## Input
- Panel: `C:\Users\sande\OneDrive\Desktop\Project_1_Algorithmic_Pricing\outputs\week3_day2_member2_pricing_feature_panel.csv`
- Rows: 11,660
- Date field: `analysis_date`
- Region/market field: `region_id`
- Product field: `product_id`

## Pricing signal fields
- Competitor price: `competitor_price_mean`
- Own selling price: `own_selling_price`
- Discount signal: `competitor_discount_mean`
- Promotion signal: `competitor_promotion_share`
- Competitor-count field: `not detected`

## Analysis performed
- Compared price gap, price ratio and relative price index where data permitted.
- Created price-position categories using diagnostic thresholds: below competitor index < 98; near parity from 98 to 102; above competitor index > 102.
- Compared pricing features and coverage by region, product and region-product where keys were available.
- Reviewed discount and promotion signal availability and promotion presence.
- Flagged small groups below n=30 and unusually large/invalid price-index values.
- Preserved the input row count and did not impute missing prices or infer causal effects.

## Calculation notes
- Price comparison: Price gap, ratio and index were recalculated from valid own and competitor prices.
- Discount: Discount values were parsed; source units were preserved unless percentage units were explicit. Verify units before cross-market comparisons.
- Promotion: Promotion signal standardized where source values were interpretable.
- Competitor coverage: No explicit competitor-count field was detected; competitor coverage is measured as valid competitor-price availability.

## Key counts
- Missing/invalid competitor price: 11,660 (100.00%).
- Missing/unavailable own selling price: 0 (0.00%).
- Missing relative price index: 11,660 (100.00%).
- Missing discount signal: 11,660 (100.00%).
- Missing promotion signal: 11,660 (100.00%).
- Rows ready for direct own-vs-competitor comparison: 0 (0.00%).

## Validation
| check | status | value | details |
| --- | --- | --- | --- |
| Input panel loaded | PASS | C:\Users\sande\OneDrive\Desktop\Project_1_Algorithmic_Pricing\outputs\week3_day2_member2_pricing_feature_panel.csv | 11,660 rows loaded. |
| Output row count preserved | PASS | 11,660 / 11,660 | No joins or row filters were applied to the main panel. |
| Region field | PASS | region_id | Needed for region-level heterogeneity summaries. |
| Product field | PASS | product_id | Needed for product-level heterogeneity summaries. |
| Date field | PASS | analysis_date | Needed for time-aware diagnostics and duplicate candidate keys. |
| Competitor price field | PASS | competitor_price_mean | Valid positive competitor price values are used for coverage. |
| Own price field | PASS | own_selling_price | Required to independently recompute price gap, ratio and index. |
| Missing competitor price | WARN | 11,660 (100.00%) | Missing/invalid values are not imputed. |
| Missing relative price index | WARN | 11,660 (100.00%) | Index needs both own and competitor prices unless a precomputed index exists. |
| Rows ready for price comparison | WARN | 0 (0.00%) | Rows with both valid own and competitor prices. |
| Discount field | PASS | competitor_discount_mean | Discount values were parsed; source units were preserved unless percentage units were explicit. Verify units before cross-market comparisons. |
| Promotion field | PASS | competitor_promotion_share | Promotion signal standardized where source values were interpretable. |
| Competitor count field | WARN | NOT DETECTED | No explicit competitor-count field was detected; competitor coverage is measured as valid competitor-price availability. |
| Invalid non-positive competitor prices | PASS | 0 | These values were treated as missing in the standardized feature. |
| Invalid non-positive own prices | PASS | 0 | These values were treated as missing in the standardized feature. |
| Invalid promotion values | PASS | 0 | Out-of-range standardized promotion values were set missing. |
| Negative competitor counts | PASS | 0 | Negative counts were treated as missing. |
| Extreme price index (<0 or >500) | PASS | 0 | Review source units and unusually large ratios; the values are flagged, not automatically removed. |
| Invalid date values | PASS | 0 | Counted non-missing source dates that could not be parsed. |
| Duplicate candidate keys | PASS | 0 | Duplicate rows counted using: analysis_date, region_id, product_id |
| Small segment groups | PASS | 0 groups below n=30 | Small groups should be reviewed before interpretation or downstream subgroup modeling. |

## Region summary preview
| region_id | row_count | price_index_n | price_index_mean | price_index_median | price_gap_mean | price_gap_median | discount_mean | promotion_mean | promotion_signal_n | promotion_present_pct_of_rows | competitor_price_coverage_pct | own_price_coverage_pct | price_comparison_ready_pct | discount_coverage_pct | competitor_count_mean | below_competitor_index_pct | near_parity_index_pct | above_competitor_index_pct |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| R01 | 1458 | 0 |  |  |  |  |  |  | 0 | 0.0 | 0.0 | 100.0 | 0.0 | 0.0 |  | 0.0 | 0.0 | 0.0 |
| R02 | 1458 | 0 |  |  |  |  |  |  | 0 | 0.0 | 0.0 | 100.0 | 0.0 | 0.0 |  | 0.0 | 0.0 | 0.0 |
| R03 | 1458 | 0 |  |  |  |  |  |  | 0 | 0.0 | 0.0 | 100.0 | 0.0 | 0.0 |  | 0.0 | 0.0 | 0.0 |
| R04 | 1458 | 0 |  |  |  |  |  |  | 0 | 0.0 | 0.0 | 100.0 | 0.0 | 0.0 |  | 0.0 | 0.0 | 0.0 |
| R05 | 1458 | 0 |  |  |  |  |  |  | 0 | 0.0 | 0.0 | 100.0 | 0.0 | 0.0 |  | 0.0 | 0.0 | 0.0 |
| R07 | 1458 | 0 |  |  |  |  |  |  | 0 | 0.0 | 0.0 | 100.0 | 0.0 | 0.0 |  | 0.0 | 0.0 | 0.0 |
| R06 | 1456 | 0 |  |  |  |  |  |  | 0 | 0.0 | 0.0 | 100.0 | 0.0 | 0.0 |  | 0.0 | 0.0 | 0.0 |
| R08 | 1456 | 0 |  |  |  |  |  |  | 0 | 0.0 | 0.0 | 100.0 | 0.0 | 0.0 |  | 0.0 | 0.0 | 0.0 |

## Interpretation cautions
- Index categories use configurable diagnostic cutoffs (default 98 and 102), not universal commercial rules.
- Confirm prices use consistent currencies, units and aggregation grain before comparing segments.
- Competitor-price coverage means valid competitor-price availability. An explicit competitor count is summarized separately when detected.
- A missing promotion/discount column is not the same as zero promotion/discount; it is reported as unavailable.
- Small or unsupported groups should not be interpreted as stable effects.
- This is descriptive feature heterogeneity and data-quality analysis. It does not estimate ATE/CATE or establish causal impact.

## Outputs
- Enriched panel: `C:\Users\sande\OneDrive\Desktop\Project_1_Algorithmic_Pricing\outputs\week3_day3_pricing_heterogeneity_panel.csv`
- Missing-signal rows: `C:\Users\sande\OneDrive\Desktop\Project_1_Algorithmic_Pricing\outputs\week3_day3_rows_missing_heterogeneity_signals.csv`
- By region: `C:\Users\sande\OneDrive\Desktop\Project_1_Algorithmic_Pricing\reports\week3_day3_heterogeneity_by_region.csv`
- By product: `C:\Users\sande\OneDrive\Desktop\Project_1_Algorithmic_Pricing\reports\week3_day3_heterogeneity_by_product.csv`
- By region and product: `C:\Users\sande\OneDrive\Desktop\Project_1_Algorithmic_Pricing\reports\week3_day3_heterogeneity_by_region_product.csv`
- By price-position and promotion segment: `C:\Users\sande\OneDrive\Desktop\Project_1_Algorithmic_Pricing\reports\week3_day3_heterogeneity_by_price_promotion_segment.csv`
- Validation: `C:\Users\sande\OneDrive\Desktop\Project_1_Algorithmic_Pricing\reports\week3_day3_heterogeneity_validation.csv`
