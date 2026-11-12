# Week 4 Final QA Sign-off

**Decision: CONDITIONAL: pending teammate inputs**

Check results: {'INFO': 2, 'PASS': 27, 'PENDING': 8, 'WARN': 5}

## Summary by area

| Area | PASS | WARN | FAIL | PENDING | INFO |
|---|---|---|---|---|---|
| inputs | 7 | 2 | 0 | 4 | 0 |
| charts | 9 | 1 | 0 | 1 | 0 |
| ATE/CATE | 0 | 2 | 0 | 2 | 2 |
| scenarios | 11 | 0 | 0 | 0 | 0 |
| report figures | 0 | 0 | 0 | 1 | 0 |

## Open issues

| ID | Check | Scope | Status | Owner | Action |
|---|---|---|---|---|---|
| F01 | date_continuity | panel | WARN | Sandeep Pal | Confirm the 4 missing region-product-days are true no-sale days; label gaps on product-level charts |
| F02 | subgroup_minimum_sizes | panel | WARN | Harshitha Annamaneni | Hide or label segments with NO_SUPPORT, SMALL or SINGLE_TREATED_REGION flags |
| F03 | file_delivered | scenario_inputs (Sandeep Pal) | PENDING | Sandeep Pal | Teammate to deliver the file, then rerun the QA scripts |
| F04 | file_delivered | counterfactual (Mohamed Aadhil M.) | PENDING | Mohamed Aadhil M. | Teammate to deliver the file, then rerun the QA scripts |
| F05 | file_delivered | effects (Harshitha Annamaneni) | PENDING | Harshitha Annamaneni | Teammate to deliver the file, then rerun the QA scripts |
| F06 | file_delivered | displayed_estimates (Bhumika) | PENDING | Bhumika | Teammate to deliver the file, then rerun the QA scripts |
| F07 | product_region_series_gaps | product-level charts | WARN | Sandeep Pal | Show a gap (not zero) on these charts and note it in the legend |
| F08 | segments_with_full_support | support table | WARN | Harshitha Annamaneni | Report segment effects only for fully supported segments |
| F09 | estimates_rest_on_two_treated_regions | support table | WARN | Harshitha Annamaneni | State in the report that all segment effects rest on regions R01 and R04 |
| F10 | executive_report_found | report figures | PENDING | Nandini Ashok Bhole | Review and document the decision |

## Approved figures for the executive report

| Figure | Value |
|---|---|
| panel_rows | 11660.0 |
| distinct_dates | 243.0 |
| treated_regions | 2.0 |
| pre_treatment_rows | 8684.0 |
| treated_rows_in_window | 744.0 |
| control_rows_in_window | 2232.0 |
| missing_marketing_spend_rows | 60.0 |
| missing_region_product_days | 4.0 |
| segments_total | 25.0 |
| segments_fully_supported | 16.0 |
| bonferroni_ci_level_percent | 99.69 |

## Decision rules

- **NOT APPROVED:** any FAIL. **CONDITIONAL:** no FAIL but teammate files still pending.
- **APPROVED WITH CAVEATS:** warnings only, each with an owner and action. **APPROVED:** all checks pass.

## Reminders for stakeholders

- A user-entered price is a scenario input, not a validated causal forecast.
- Only 2 regions (R01, R04) are treated; segment effects are exploratory and share the same regions.

QA reviewer: Nandini Ashok Bhole
Date: ____________