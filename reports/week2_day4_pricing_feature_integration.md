# Week 2 Day 4 — Competitor Pricing Feature Integration

**Owner:** Sandeep Pal (Member 2)

## Input files
- Modeling panel: `C:\Users\sande\OneDrive\Desktop\Project_1_Algorithmic_Pricing\outputs\week2_day3_modeling_panel_quality_audited.csv`
- Pricing source: `C:\Users\sande\OneDrive\Desktop\Project_1_Algorithmic_Pricing\data\competitor_pricing.csv`

## Join configuration
- Panel date: `date`
- Pricing date: `quote_date`
- Panel market: `market_id`
- Pricing market: `region_id`
- Panel product: `product_id`
- Pricing product: `product_id`
- Product key used: `True`
- Competitor price field: `competitor_price`
- Own selling-price field: `average_selling_price`

## Join results
- Panel rows: 11,660
- Pricing source rows: 23,348
- Pricing rows with invalid join keys: 0
- Matched panel rows: 0
- Key matched but no valid positive price: 0
- No matching pricing keys: 11,660
- Matched rate: 0.0%

## Features
- Competitor price mean, median, minimum, maximum, standard deviation and record count
- Unique competitor count (when a competitor ID exists)
- Mean/maximum competitor discount (when discount data exists)
- Competitor promotion share (when promotion data exists)
- Competitor stock availability share (when stock status exists)
- Competitor price change percentage over time
- Price gap = panel selling price − mean competitor price (when own selling price exists)
- Price ratio = panel selling price ÷ mean competitor price (when own selling price exists)
- Relative price index = 100 × price ratio; 100 means equal to mean competitor price

## Output files
- Main panel: `C:\Users\sande\OneDrive\Desktop\Project_1_Algorithmic_Pricing\outputs\week2_day4_pricing_feature_panel.csv`
- Unmatched panel rows: `C:\Users\sande\OneDrive\Desktop\Project_1_Algorithmic_Pricing\outputs\week2_day4_unmatched_panel_rows.csv`
- Invalid pricing keys: `C:\Users\sande\OneDrive\Desktop\Project_1_Algorithmic_Pricing\outputs\week2_day4_invalid_pricing_keys.csv`
- Join summary: `C:\Users\sande\OneDrive\Desktop\Project_1_Algorithmic_Pricing\reports\week2_day4_pricing_feature_join_summary.csv`
- Market coverage: `C:\Users\sande\OneDrive\Desktop\Project_1_Algorithmic_Pricing\reports\week2_day4_pricing_feature_coverage.csv`
- Feature profile: `C:\Users\sande\OneDrive\Desktop\Project_1_Algorithmic_Pricing\reports\week2_day4_pricing_feature_profile.csv`

## Checks before causal modeling
1. Review the matched rate in the join summary.
2. Review market-level coverage and unmatched rows.
3. Check that the main panel row count equals the input panel row count.
4. Do not interpret a low match rate as success; verify that dates, region IDs and product IDs align.
5. The source bundle may be read directly from its ZIP file; it is not necessary to extract it manually.
