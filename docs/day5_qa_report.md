# Day 5 – Quality Assurance Report

## 1. Purpose

This report records the quality checks performed for the Causal Inference & Synthetic Control Engine for Algorithmic Pricing.

## 2. Automated Testing

| Check | Result |
|---|---|
| Test command | `python -m pytest -q` |
| Tests passed | 107 |
| Tests failed | 0 |
| Warnings | 3 |
| Overall status | Passed |

The warnings relate to date parsing and should be reviewed separately.

## 3. Dashboard Smoke Testing

The Streamlit application was launched using:

`streamlit run dashboard/app.py`

The application opened successfully at the local Streamlit address.

The following eight pages were accessible during the manual navigation check:

1. Home
2. Daily Regional Data
3. Weekly Regional Data
4. Product Data
5. Transactions
6. CATE Inputs
7. Actual vs Donor Comparison
8. ATE/CATE Results

The ATE/CATE Results page displays an unavailable-results message because approved causal estimates have not yet been generated. This is an expected pending state, not a confirmed application failure.

Note: This check confirms page accessibility. It does not constitute exhaustive testing of every filter, chart, download or interactive control.

## 4. Data and Schema Checks

The following processed datasets were identified:

- `regional_transactions_cleaned.csv`
- `regional_daily_aggregated.csv`
- `regional_weekly_aggregated.csv`
- `regional_product_daily_aggregated.csv`

The transaction dataset contains transaction identifiers, dates, region and product information, prices, quantities, revenue, treatment indicators and other analytical fields.

The daily and weekly datasets contain regional aggregation measures.

The product-level aggregation file `regional_product_daily_aggregated_new.csv` was found to be identical to `regional_product_daily_aggregated.csv`. The latter is treated as the canonical dashboard input.

## 5. Causal Analysis Readiness

| Item | Status |
|---|---|
| CATE input matrix prepared | Yes |
| CATE metadata prepared | Yes |
| CATE estimation performed | No |
| Approved ATE estimates available | No |
| Synthetic-control implementation | Available |
| Synthetic-control pre-treatment fit | Requires improvement |

Synthetic-control diagnostic results are exploratory because the pre-treatment fit is weak. The observed post-treatment gaps must not be presented as confirmed causal effects.

## 6. Source and Unit Verification

| Item | Status |
|---|---|
| Transaction source file identified | Yes |
| Dataset columns documented | Yes |
| Currency confirmed by source documentation | Pending |
| Measurement units confirmed | Pending |
| Data owner/reviewer approval | Pending |

The transaction ingestion documentation identifies price, quantity, revenue and competitor-price fields but does not specify their currency or measurement units.

These details require confirmation from the data owner or original source.

## 7. Outstanding QA Items

1. Confirm currency and measurement units.
2. Review the candidate CATE covariates for causal suitability and measurement timing.
3. Investigate synthetic-control pre-treatment fit.
4. Generate and validate approved ATE/CATE estimates.
5. Complete detailed interaction testing of dashboard filters, charts and downloads.
6. Obtain reviewer sign-off.

## 8. QA Conclusion

The application launches successfully, its eight dashboard pages are accessible, and the automated test suite passes.

However, the project is not yet approved for final causal interpretation or production deployment. Unit verification, analytical review, detailed interaction testing and reviewer sign-off remain outstanding.

## 9. Reviewer Sign-off

| Review item | Status |
|---|---|
| Reviewer name | Pending |
| Review date | Pending |
| Schema approval | Pending |
| Unit verification | Pending |
| Analytical methodology approval | Pending |
| Final QA approval | Pending |
