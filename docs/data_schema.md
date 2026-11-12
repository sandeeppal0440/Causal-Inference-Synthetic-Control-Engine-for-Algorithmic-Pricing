# Data Schema and Documentation

## 1. Purpose

This document describes the main transaction and processed datasets used by the Causal Inference & Synthetic Control Engine for Algorithmic Pricing.

## 2. Transaction-Level Dataset

**File:** `data/processed/regional_transactions_cleaned.csv`

**Grain:** One row per transaction.

| Column | Description |
|---|---|
| transaction_id | Unique transaction identifier |
| transaction_date | Date of transaction |
| order_hour | Hour of transaction |
| region_id | Region identifier |
| region_name | Region name |
| product_id | Product identifier |
| product_name | Product name |
| category | Product category |
| customer_segment | Customer segment |
| units | Quantity sold |
| list_price | Listed product price |
| selling_price | Actual selling price |
| discount_pct | Discount percentage |
| promotion_flag | Promotion indicator |
| inventory_level | Inventory level |
| demand_index | Demand measurement |
| dynamic_price_multiplier | Dynamic pricing multiplier |
| revenue | Transaction revenue |
| pricing_treatment_flag | Pricing treatment indicator |
| treatment_phase | Treatment period classification |
| channel | Sales channel |

## 3. Daily Regional Dataset

**File:** `data/processed/regional_daily_aggregated.csv`

**Grain:** One row per region per transaction date.

| Column | Description |
|---|---|
| transaction_date | Aggregation date |
| region_id | Region identifier |
| region_name | Region name |
| transaction_count | Number of transactions |
| total_units | Total units sold |
| total_revenue | Total regional revenue |
| average_revenue | Average revenue measure |
| average_selling_price | Average selling price |
| average_demand_index | Average demand index |
| treated_transaction_count | Treated transaction count |
| treated_revenue | Revenue from treated transactions |
| control_revenue | Revenue from control transactions |

## 4. Weekly Regional Dataset

**File:** `data/processed/regional_weekly_aggregated.csv`

**Grain:** Weekly regional aggregation.

This dataset contains regional measures aggregated by week. Refer to the CSV header for the exact fields used by the current implementation.

## 5. Product-Level Daily Dataset

**File:** `data/processed/regional_product_daily_aggregated.csv`

**Grain:** Product-level regional daily aggregation.

This dataset supports product and regional performance analysis.

The file `regional_product_daily_aggregated_new.csv` was checked and found to be identical to the canonical product aggregation file. The canonical dashboard input is `regional_product_daily_aggregated.csv`.

## 6. CATE Input Dataset

**File:** `data/processed/cate/cate_matrix_v1.csv`

**Purpose:** Prepared input matrix for heterogeneous treatment effect analysis.

**Rows:** 25,186

**Columns:**

- transaction_date
- revenue
- pricing_treatment_flag
- demand_index
- inventory_level
- customer_segment
- channel
- category

**Outcome:** revenue

**Treatment:** pricing_treatment_flag

**Candidate covariates:**

- demand_index
- inventory_level
- customer_segment
- channel
- category

These candidate features require review of measurement timing and causal suitability before estimation.

CATE estimation has not yet been performed.

## 7. Treatment Configuration

| Parameter | Configuration |
|---|---|
| Treated regions | R01, R04 |
| Potential donor regions | R02, R03, R05, R06, R07, R08 |
| Intervention date | 2026-07-01 |
| Pre-treatment period | 2026-01-01 to 2026-06-30 |
| Post-treatment period | 2026-07-01 to 2026-08-31 |
| Outcome for synthetic control | Daily regional revenue |

## 8. Data Types and Units

The processed transaction dataset contains:

- String or object fields for identifiers, dates and categories.
- Integer fields for counts, flags and quantities.
- Numeric fields for prices, revenue, percentages and demand measurements.

The transaction ingestion documentation does not independently confirm currency or measurement units.

Therefore:

| Field | Unit status |
|---|---|
| list_price | Requires source confirmation |
| selling_price | Requires source confirmation |
| revenue | Requires source confirmation |
| competitor_price | Requires source confirmation |
| units | Quantity definition requires confirmation |
| discount_pct | Percentage scale should be confirmed |

Do not assume a currency or unit without confirmation from the original data source or data owner.

## 9. Data Source and Reproducibility

The cleaned transaction dataset used in the recorded CATE workflow is:

`data/processed/regional_transactions_cleaned.csv`

Recorded SHA-256 hash:

`b4eb7e24f650dd92373653857bb4ca9af98492b51bd29e6ef9c64fdd2233beb2`

The workflow manifest is available at:

`data/processed/runs/workflow_manifest_v1.json`

It records workflow configuration and output artifact hashes.

## 10. Review Requirements

| Review item | Status |
|---|---|
| Transaction schema documented | Yes |
| Daily aggregation schema documented | Yes |
| Weekly aggregation grain documented | Yes |
| Product aggregation documented | Yes |
| CATE input schema documented | Yes |
| Currency verification | Pending |
| Measurement unit verification | Pending |
| Candidate covariate review | Pending |
| Data owner approval | Pending |
