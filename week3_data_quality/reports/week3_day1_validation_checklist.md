# Week 3 Day 1: Causal Modeling Data Quality Gates

Rows checked: **11,660**. Results: {'PASS': 15, 'WARN': 1}

| Gate | Result | Status | Rule |
|---|---|---|---|
| required_columns_present | all present | PASS | Every key, outcome, treatment and covariate column exists |
| missing_core_fields | 0 | PASS | Keys, outcome and treatment must have no missing values |
| missing_covariates | {'marketing_spend': '60 (0.51%)'} | WARN | Covariates: warn on any missing, fail above 5% |
| covariate_missing_above_5pct | 0.51% | PASS | No covariate may exceed 5% missing |
| duplicate_keys | 0 | PASS | date + region + product must be unique |
| invalid_dates | 0 | PASS | All dates must parse |
| dates_outside_expected_range | 0 | PASS | Dates must fall in 2026-01-01 to 2026-08-31 |
| invalid_average_selling_price | 0 | PASS | Prices must be present and above zero |
| invalid_competitor_avg_price | 0 | PASS | Prices must be present and above zero |
| outcome_missing | 0 | PASS | Outcome must be present |
| outcome_non_positive | 0 | PASS | Revenue must be above zero |
| outcome_in_all_four_cells | {('pre-treatment', 0): 6512, ('pre-treatment', 1): 2172, ('treatment-period', 0): 2232, ('treatment-period', 1): 744} | PASS | Outcome needed for treated/control in pre and treatment periods |
| treatment_flag_matches_calendar | 0 | PASS | treatment_active = treated region AND inside 2026-07-01..2026-08-31 |
| treatment_active_before_intervention | 0 | PASS | No treated rows before the intervention date |
| forbidden_variable_used_as_covariate | none | PASS | Post-treatment/outcome-derived variables are banned |
| covariate_near_copy_of_outcome_or_treatment | none | PASS | |correlation| above 0.95 suggests leakage |

**Checklist rule:** any FAIL blocks causal modeling; WARN needs a documented decision.