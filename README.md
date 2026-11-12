# Causal Inference & Synthetic Control Engine for Algorithmic Pricing

## Project Overview

This project provides a data processing and analysis application for examining regional pricing interventions and revenue performance.

It includes transaction ingestion, data validation, daily and weekly aggregation, product-level analysis, donor-market comparisons, synthetic-control functionality, CATE input preparation and a Streamlit dashboard.

## Key Features

- Transaction data ingestion and validation
- Daily and weekly regional aggregation
- Product-level aggregation
- CATE input dataset preparation
- Donor-market comparison
- Synthetic-control estimation functionality
- Interactive Streamlit dashboard
- Automated tests and reproducibility documentation

## Technology Stack

- Python
- Pandas
- NumPy
- SciPy
- Streamlit
- Pytest
- Matplotlib

## Project Structure

- dashboard/ - Streamlit application
- data/ - Raw and processed datasets
- docs/ - Project documentation
- scripts/ - Execution scripts
- src/ - Source code
- tests/ - Automated tests
- requirements.txt - Project dependencies

## Installation

Install dependencies from the project root:

    pip install -r requirements.txt

## Running the Dashboard

Execute:

    streamlit run dashboard/app.py

Open the local URL displayed by Streamlit, normally http://localhost:8501.

## Running Tests

Execute:

    python -m pytest -q

Latest recorded test result: 107 passed, 0 failed, 3 warnings.

## Processed Data

The dashboard uses datasets stored under data/processed/.

Important files:

- regional_transactions_cleaned.csv
- regional_daily_aggregated.csv
- regional_weekly_aggregated.csv
- regional_product_daily_aggregated.csv
- cate/cate_matrix_v1.csv

## Documentation

- docs/transaction_ingestion.md - Transaction ingestion process
- docs/data_schema.md - Dataset schemas and definitions
- docs/treatment_documentation.md - Treatment configuration
- docs/week4_day1_app_architecture.md - Application architecture
- docs/executive_report.md - Project summary and findings
- docs/day5_qa_report.md - Quality assurance results
- docs/demo_handoff.md - Application launch and demo instructions

## Current Analytical Status

The dashboard provides eight accessible application pages.

CATE input preparation is complete, but CATE estimation has not yet been performed. Approved ATE estimates are also unavailable.

The synthetic-control implementation is available, but its pre-treatment fit requires improvement. Exploratory post-treatment gaps must not be interpreted as confirmed causal effects.

Currency and measurement units require confirmation from the original data source or data owner.

## Future Work

- Improve synthetic-control pre-treatment fit.
- Review candidate CATE covariates.
- Generate and validate approved ATE/CATE estimates.
- Confirm currency and measurement units.
- Complete detailed dashboard interaction testing.
- Obtain analytical and reviewer sign-off.

Production deployment and final causal interpretation remain pending these reviews.
