# Week 4 Day 1 - Member 2: Sandeep Pal

## Datasets
Historical panel: C:\Users\sande\OneDrive\Desktop\Project_1_Algorithmic_Pricing\outputs\regional_product_daily_aggregated_new.csv
Competitor dataset: C:\Users\sande\OneDrive\Desktop\Project_1_Algorithmic_Pricing\competitor_pricing.csv

Rows profiled in historical panel: 11660
Columns in historical panel: 16

## Generated reports
1. week4_day1_dataset_inventory.csv
2. week4_day1_data_dictionary.csv
3. week4_day1_column_mapping.json
4. week4_day1_scenario_input_contract.csv
5. week4_day1_data_quality_checks.csv

## Team decisions required
1. Confirm the dataset row grain, such as one row per product-region-day.
2. Confirm the product, region and date keys.
3. Confirm own-price and competitor-price definitions.
4. Confirm currency and price unit before comparing prices.
5. Confirm how competitor prices are matched to product, region and date.
6. Confirm promotion and discount definitions.
7. Approve proposed-price bounds; historical ranges are descriptive only.
8. Confirm the owner and refresh frequency of competitor-price data.

## Analytical boundary
This work documents inputs and checks data readiness.
It does not estimate ATE/CATE or predict causal revenue uplift.
A proposed price entered by a user is not automatically a causal forecast.

Source datasets were not modified.