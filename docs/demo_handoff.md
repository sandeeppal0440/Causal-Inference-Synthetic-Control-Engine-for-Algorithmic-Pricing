# Demo and Application Handoff

## 1. Project Overview

The Causal Inference & Synthetic Control Engine for Algorithmic Pricing processes regional transaction data, prepares analytical datasets, supports donor-market comparisons and provides a Streamlit dashboard.

## 2. Prerequisites

- Python
- pip package manager
- Required project data under data/processed/

## 3. Installation

From the project root, install dependencies:

    pip install -r requirements.txt

## 4. Launch the Application

Run:

    streamlit run dashboard/app.py

Open the local URL displayed by Streamlit, normally:

    http://localhost:8501

Press Ctrl + C in the terminal to stop the application.

## 5. Suggested Demo Flow

1. Home – introduce the application.
2. Daily Regional Data – demonstrate daily regional metrics.
3. Weekly Regional Data – demonstrate weekly aggregation.
4. Product Data – explain product-level analysis.
5. Transactions – show transaction-level records.
6. CATE Inputs – explain the prepared analytical dataset.
7. Actual vs Donor Comparison – demonstrate regional comparisons.
8. ATE/CATE Results – explain that approved causal estimates are pending.

## 6. Data Dependencies

The dashboard reads processed data from data/processed/.

Important files:

- regional_transactions_cleaned.csv
- regional_daily_aggregated.csv
- regional_weekly_aggregated.csv
- regional_product_daily_aggregated.csv
- cate/cate_matrix_v1.csv

## 7. Automated Testing

Run the test suite:

    python -m pytest -q

Latest test result: 107 passed, 3 warnings.

## 8. Known Limitations

- Approved ATE/CATE estimates have not been generated.
- Candidate CATE features require causal suitability review.
- Synthetic-control pre-treatment fit requires improvement.
- Currency and measurement units require confirmation.
- Detailed dashboard interaction testing remains outstanding.
- Reviewer and methodology approval are pending.

Exploratory comparisons must not be presented as confirmed causal effects.

## 9. Deployment Readiness

The application launches locally and all eight dashboard pages are accessible.

Production deployment is not yet approved. Analytical validation, unit confirmation, detailed QA and reviewer sign-off remain necessary.

## 10. Handoff Checklist

| Item | Status |
|---|---|
| Streamlit application | Available |
| Dependencies documented | Yes |
| Processed datasets | Available |
| Automated tests | Passed |
| Executive report | Prepared |
| QA report | Prepared |
| Demo instructions | Prepared |
| Causal estimates approved | Pending |
| Data units verified | Pending |
| Reviewer sign-off | Pending |
| Production deployment approval | Pending |
