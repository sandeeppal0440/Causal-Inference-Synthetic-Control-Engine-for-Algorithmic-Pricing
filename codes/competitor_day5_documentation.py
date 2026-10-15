from pathlib import Path
import pandas as pd


# ============================================================
# PROJECT PATH
# ============================================================

PROJECT_ROOT = Path(__file__).resolve().parents[1]

INPUT_FILE = (
    PROJECT_ROOT
    / "outputs"
    / "day4_competitor_pricing_features.csv"
)

DOCS_DIR = PROJECT_ROOT / "docs"
REPORTS_DIR = PROJECT_ROOT / "reports"

DOCS_DIR.mkdir(parents=True, exist_ok=True)
REPORTS_DIR.mkdir(parents=True, exist_ok=True)


# ============================================================
# LOAD FINAL DAY-4 DATASET
# ============================================================

df = pd.read_csv(INPUT_FILE)

print("Dataset loaded successfully")

print("Rows:", len(df))
print("Columns:", len(df.columns))


# ============================================================
# BASIC VALIDATION
# ============================================================

duplicate_count = df.duplicated(
    subset=[
        "transaction_date",
        "region_id",
        "product_id"
    ]
).sum()

print("Duplicate keys:", duplicate_count)


# ============================================================
# BASIC SUMMARY
# ============================================================

market_counts = (
    df["market_position"]
    .value_counts()
)

below_market = market_counts.get(
    "Below Market",
    0
)

at_market = market_counts.get(
    "At Market",
    0
)

above_market = market_counts.get(
    "Above Market",
    0
)


summary = {
    "total_rows": len(df),

    "unique_regions":
        df["region_id"].nunique(),

    "unique_products":
        df["product_id"].nunique(),

    "average_our_price":
        round(
            df["average_selling_price"].mean(),
            2
        ),

    "average_competitor_price":
        round(
            df["competitor_avg_price"].mean(),
            2
        ),

    "average_price_gap":
        round(
            df["price_gap"].mean(),
            2
        ),

    "average_price_gap_pct":
        round(
            df["price_gap_pct"].mean(),
            2
        ),

    "average_relative_price_index":
        round(
            df["relative_price_index"].mean(),
            2
        ),

    "below_market_rows":
        below_market,

    "at_market_rows":
        at_market,

    "above_market_rows":
        above_market,

    "duplicate_keys":
        duplicate_count
}


summary_df = pd.DataFrame(
    summary.items(),
    columns=[
        "metric",
        "value"
    ]
)


# ============================================================
# SAVE SUMMARY REPORT
# ============================================================

summary_file = (
    REPORTS_DIR
    / "day5_competitor_pipeline_summary.csv"
)

summary_df.to_csv(
    summary_file,
    index=False
)


# ============================================================
# CREATE SIMPLE DOCUMENTATION
# ============================================================

documentation = f"""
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
{summary["total_rows"]}

Unique Regions:
{summary["unique_regions"]}

Unique Products:
{summary["unique_products"]}

Average Our Price:
{summary["average_our_price"]}

Average Competitor Price:
{summary["average_competitor_price"]}

Average Price Gap:
{summary["average_price_gap"]}

Average Price Gap Percentage:
{summary["average_price_gap_pct"]}

Average Relative Price Index:
{summary["average_relative_price_index"]}


## Market Position

Below Market:
{summary["below_market_rows"]}

At Market:
{summary["at_market_rows"]}

Above Market:
{summary["above_market_rows"]}


## Data Quality

Duplicate Date + Region + Product Keys:
{summary["duplicate_keys"]}


## Final Output

The competitor pricing dataset is now ready for:

- Causal Analysis
- Synthetic Control
- Double Machine Learning
- EDA
- Treatment Analysis

Main final dataset:

outputs/day4_competitor_pricing_features.csv
"""


documentation_file = (
    DOCS_DIR
    / "competitor_pricing_pipeline.md"
)


with open(
    documentation_file,
    "w",
    encoding="utf-8"
) as file:

    file.write(
        documentation
    )


print("\nDay 5 completed successfully")

print("\nFiles created:")

print(summary_file)

print(documentation_file)
