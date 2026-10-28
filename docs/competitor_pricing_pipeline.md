
# Competitor Pricing Pipeline - Week 1

## Owner

Sandeep Pal

Role: Member 2 - Market Data Analyst


## Day 1 - Competitor Data Ingestion

Loaded competitor pricing telemetry.

Main work:

- Loaded competitor pricing dataset
- Standardized columns
- Converted date and numeric fields
- Checked missing values
- Checked duplicate records


## Day 2 - Competitor Data Cleaning

Cleaned and aggregated competitor pricing data.

Main work:

- Removed duplicate records
- Handled missing competitor prices
- Standardized promotion and stock fields
- Aggregated data by:

Date + Region + Product


## Day 3 - Merge Pricing Data

Merged competitor pricing data with Member-1 regional transaction data.

Merge keys:

transaction_date
region_id
product_id

Join Type:

LEFT JOIN


## Day 4 - Pricing Features

Created competitor-relative pricing features.

Important features:

price_gap

price_gap_pct

price_ratio

relative_price_index

market_position

price_competitive_flag

competitor_promo_pressure_flag

competitor_stock_pressure_flag


## Day 5 - Final Summary

Total Rows:
11660

Unique Regions:
8

Unique Products:
6

Average Our Price:
91.16

Average Competitor Price:
92.04

Average Price Gap:
-0.89

Average Price Gap Percentage:
-0.95

Average Relative Price Index:
99.05


## Market Position

Below Market:
3120

At Market:
6959

Above Market:
1581


## Data Quality

Duplicate Date + Region + Product Keys:
0


## Final Output

The competitor pricing dataset is now ready for:

- Causal Analysis
- Synthetic Control
- Double Machine Learning
- EDA
- Treatment Analysis

Main final dataset:

outputs/day4_competitor_pricing_features.csv
