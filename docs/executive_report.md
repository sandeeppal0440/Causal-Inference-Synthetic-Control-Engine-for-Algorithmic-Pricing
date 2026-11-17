# Executive Report
## Causal Inference & Synthetic Control Engine for Algorithmic Pricing

### 1. Executive Summary

This project provides a data processing, market analysis and dashboard application for examining the relationship between pricing interventions and regional revenue performance.

The application integrates transaction ingestion, data cleaning, daily and weekly aggregation, product-level analysis, donor diagnostics, synthetic-control functionality and a Streamlit dashboard.

The dashboard contains eight accessible pages.

The application is operational. However, final causal conclusions remain pending because approved ATE/CATE estimates are not available and synthetic-control pre-treatment fit requires improvement.

### 2. Project Configuration

| Parameter | Configuration |
|---|---|
| Project | Causal Inference & Synthetic Control Engine for Algorithmic Pricing |
| Treated markets | R01, R04 |
| Potential donor markets | R02, R03, R05, R06, R07, R08 |
| Intervention date | 1 July 2026 |
| Pre-intervention period | 1 January - 30 June 2026 |
| Post-intervention period | 1 July - 31 August 2026 |
| Primary outcome | Revenue |
| Primary aggregation grain | Daily market-level |
| Dashboard framework | Streamlit |

### 3. Data Sources

The application uses the following processed datasets:

| Dataset | File |
|---|---|
| Cleaned transactions | regional_transactions_cleaned.csv |
| Daily aggregation | regional_daily_aggregated.csv |
| Weekly aggregation | regional_weekly_aggregated.csv |
| Product aggregation | regional_product_daily_aggregated.csv |
| CATE input matrix | cate_matrix_v1.csv |
| Donor diagnostics | donor_diagnostics_R01.csv, donor_diagnostics_R04.csv |
| Donor sensitivity | donor_sensitivity_R01.csv, donor_sensitivity_R04.csv |

The files regional_product_daily_aggregated.csv and regional_product_daily_aggregated_new.csv have identical SHA256 hashes. The former is treated as the primary dataset.

### 4. Data Preparation

The cleaned transaction dataset contains 21 columns covering:

- Transaction identification and date
- Region and product information
- Customer segment and sales channel
- Units and pricing information
- Discounts and promotions
- Inventory and demand indicators
- Revenue
- Treatment indicators and treatment phase

The daily aggregation contains 12 columns, including transaction count, total units, total revenue and average selling price.

The CATE input matrix contains 25,186 observations:

- Untreated observations: 23,401
- Treated observations: 1,785

Five candidate covariates are included:

- demand_index
- inventory_level
- customer_segment
- channel
- category

These features require causal suitability and measurement-timing review.

### 5. Analysis and Reproducibility

The project includes:

- Transaction ingestion and validation
- Daily and weekly aggregation
- Product-level aggregation
- Donor diagnostics
- Donor sensitivity analysis
- CATE input preparation
- Workflow configuration and reproducibility manifest
- Synthetic-control estimation functionality

The workflow manifest records the DML estimator configuration, training and evaluation periods, input dataset hash and generated CATE artifact hashes.

The manifest documents workflow preparation. It does not establish that DML estimation was completed.

### 6. Dashboard Overview

The Streamlit application provides eight pages:

1. Home
2. Daily Regional Data
3. Weekly Regional Data
4. Product Data
5. Transactions
6. CATE Inputs
7. Actual vs Donor Comparison
8. ATE/CATE Results

All eight pages were accessible during the initial manual dashboard check.

The ATE/CATE Results page correctly indicates that approved result files are unavailable.

### 7. Synthetic Control Findings and Limitations

Synthetic-control functionality has been implemented and tested.

However, the pre-intervention fit for the treated markets R01 and R04 is poor.

Previously observed pre-treatment correlations were approximately:

- R01: 0.0993
- R04: 0.0261

These values indicate weak correspondence between the treated markets and their synthetic controls.

Consequently, post-intervention revenue gaps must not be interpreted as reliable causal effects.

Further donor-pool evaluation, model refinement and validation are required.

### 8. Causal Estimation Status

| Component | Status |
|---|---|
| CATE input preparation | Completed |
| DML workflow configuration | Prepared |
| DML estimation | Not confirmed |
| CATE estimation | Not performed |
| Approved ATE results | Unavailable |
| Approved CATE results | Unavailable |
| Reviewer approval | Pending |

No unverified causal estimates are presented as approved results.

### 9. Recommendations

1. Review candidate covariates for causal suitability.
2. Investigate the poor pre-intervention synthetic-control fit.
3. Reassess donor-market suitability.
4. Complete and validate the ATE and CATE estimation workflows.
5. Obtain reviewer approval before publishing causal results.
6. Perform further end-to-end testing before production deployment.

### 10. Executive Conclusion

The project has reached an operational application and analysis-preparation stage.

The data processing components, dashboard pages, synthetic-control functionality and reproducibility documentation provide a foundation for further causal analysis.

The application is suitable for demonstration of its implemented functionality, subject to clearly communicating the outstanding estimation, validation and approval requirements.

### 11. Reviewer Sign-off

| Field | Details |
|---|---|
| Reviewer name | Pending |
| Review date | Pending |
| Data source and schema approval | Pending |
| Unit verification | Pending |
| Analytical methodology approval | Pending |
| Final reviewer comments | Pending |
| Overall approval status | Pending |
