# Transaction Ingestion Documentation

## 1. Overview

The transaction ingestion component is responsible for loading regional transaction data into the Causal Inference and Synthetic Control Engine for Algorithmic Pricing project.

The dataset contains transaction-level information, including transaction dates, regions, products, selling prices, quantities, revenue, and competitor prices.

The ingestion process prepares the source data for validation, aggregation, and subsequent causal analysis.

## 2. Transaction Data Source

The primary transaction dataset is stored in CSV format.

* **Source file:** `data/raw/regional_transactions.csv`
* **Data format:** CSV (Comma-Separated Values)
* **Data type:** Synthetic regional transaction data

The dataset represents transactions across multiple regions and products. It includes pricing and competitor-price information that can support the analysis of market behaviour and the potential impact of pricing changes.

The raw dataset serves as the input to the data ingestion pipeline.

## 3. Transaction Schema

The transaction dataset contains the following fields:

| Column             | Data Type | Description                                           |
| ------------------ | --------- | ----------------------------------------------------- |
| `transaction_id`   | String    | Unique identifier for each transaction                |
| `date`             | Date      | Date on which the transaction occurred                |
| `region`           | String    | Geographic region associated with the transaction     |
| `product`          | String    | Product associated with the transaction               |
| `price`            | Numeric   | Selling price of the product                          |
| `quantity`         | Numeric   | Quantity sold in the transaction                      |
| `revenue`          | Numeric   | Revenue associated with the transaction               |
| `competitor_price` | Numeric   | Price of a comparable product offered by a competitor |

### 3.1 Schema Validation

The ingestion component validates the transaction dataset before downstream processing.

The relevant validation checks include:

* Verifying that all required columns are present.
* Checking transaction identifiers for duplicates.
* Ensuring dates follow a consistent format.
* Validating price and quantity fields as numeric values.
* Identifying missing or invalid values.
* Checking revenue consistency against price and quantity, if implemented in the validation logic.

The handling of invalid records depends on the validation rules implemented in the ingestion module.

## 4. Transaction Loading Process

The ingestion pipeline loads the raw transaction dataset and prepares it for downstream processing.

### Step 1: Read the Source Dataset

The source CSV file is located at:

`data/raw/regional_transactions.csv`

The dataset is loaded into a Pandas DataFrame for processing.

### Step 2: Validate the Schema

The ingestion component checks whether the dataset contains the required transaction columns.

If required columns are missing, the dataset is handled according to the validation and error-handling logic implemented in the ingestion module.

### Step 3: Validate and Prepare Records

The transaction records are checked using the validation rules implemented in the ingestion component.

These checks may include duplicate transaction identifiers, missing values, invalid dates, and invalid numeric values.

### Step 4: Prepare the Data

The validated transaction records are prepared for downstream aggregation.

The raw input is kept separate from processed data to preserve the original source for reference and reproducibility.

### Step 5: Execute the Ingestion Pipeline

The ingestion functionality is implemented in:

`src/data_ingestion/ingestion.py`

The pipeline entry point and execution process depend on the scripts and configuration available in the project.

The output location, file naming conventions, and error-handling behaviour are determined by the actual implementation.

## 5. Aggregation Grain

Aggregation grain defines the level of detail represented by each row in an aggregated dataset.

The project uses aggregation to organise transaction records for regional and product-level analysis.

### 5.1 Daily Regional Aggregation

**Aggregation grain:** One row per date and region.

Transactions sharing the same date and region are grouped together to calculate the relevant aggregate metrics.

This aggregation level supports comparisons of regional performance over time.

### 5.2 Daily Regional-Product Aggregation

**Aggregation grain:** One row per date, region, and product.

Transactions are grouped by date, region, and product to provide a more detailed view of product performance within each region.

### 5.3 Weekly Regional Aggregation

**Aggregation grain:** One row per week and region.

Transactions are grouped into weekly periods and regional groups to support the analysis of broader regional trends over time.

The aggregation metrics and output filenames are defined by the project's aggregation implementation.

## 6. Relationship Between Ingestion and Aggregation

The ingestion and aggregation components have separate responsibilities.

### Data Ingestion

* Loads the raw transaction dataset.
* Checks the input schema.
* Validates and prepares transaction records.
* Supplies transaction-level data for further processing.

### Data Aggregation

* Groups transaction records at the required aggregation grain.
* Calculates the relevant aggregate metrics.
* Prepares aggregated data for downstream analysis.

The overall data-processing workflow is:

**Raw Transaction CSV → Data Loading → Schema and Data Validation → Prepared Transaction Records → Aggregation → Aggregated Datasets → Downstream Causal Analysis**

## 7. Importance to the Project

Reliable transaction ingestion and aggregation are essential for the causal inference engine.

Incorrect dates, missing values, duplicate records, or inconsistent pricing information can affect the quality of downstream analysis.

Consistent aggregation grains ensure that regional and product-level observations are organised at the appropriate level of detail.

These components establish the data foundation for evaluating pricing changes and estimating their potential impact on revenue.

## 8. Summary

The transaction ingestion component loads and prepares regional transaction data for analysis.

The transaction schema defines the structure of the source dataset, while the loading process describes how transaction records enter the pipeline.

Aggregation grain determines the level of detail represented by each aggregated observation, such as a date-region, date-region-product, or week-region combination.

Together, transaction ingestion and aggregation provide structured data for the subsequent stages of the Causal Inference and Synthetic Control Engine for Algorithmic Pricing project.
