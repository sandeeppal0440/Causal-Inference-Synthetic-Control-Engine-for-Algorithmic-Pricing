# Week 3 Day 5: Time-Aware Cross-Validation QA Report

Scheme: expanding-window blocked folds, **5** folds, **7-day** gap between train and test. Results: {'PASS': 7, 'WARN': 3}

## Fold dates and counts

| Fold | Train | Test | Gap | Train rows | Test rows | Treated (train/test) |
|---|---|---|---|---|---|---|
| 1 | 2026-01-01 to 2026-03-31 | 2026-04-08 to 2026-05-07 | 8 d | 4,317 | 1,440 | 0 / 0 |
| 2 | 2026-01-01 to 2026-04-30 | 2026-05-08 to 2026-06-06 | 8 d | 5,757 | 1,439 | 0 / 0 |
| 3 | 2026-01-01 to 2026-05-30 | 2026-06-07 to 2026-07-06 | 8 d | 7,197 | 1,440 | 0 / 72 |
| 4 | 2026-01-01 to 2026-06-29 | 2026-07-07 to 2026-08-05 | 8 d | 8,636 | 1,440 | 0 / 360 |
| 5 | 2026-01-01 to 2026-07-29 | 2026-08-06 to 2026-08-31 | 8 d | 10,076 | 1,248 | 348 / 312 |

## Checks

| Check | Result | Status | Rule |
|---|---|---|---|
| train_ends_before_test_starts_with_gap | all folds ok | PASS | Train must end at least 7 days before test starts |
| no_future_data_in_training | none | PASS | Latest training date must be earlier than the earliest test date |
| test_blocks_disjoint_and_chronological | True | PASS | Each test block starts after the previous one ends |
| no_row_in_both_train_and_test | 0 | PASS | date+region+product keys never shared |
| all_regions_and_products_in_every_fold | all folds ok | PASS | Each train and test set covers all regions and products |
| test_fold_size_consistency | 1.154 | PASS | Largest test fold at most 1.25x the smallest |
| forbidden_variables_in_features | none | PASS | No post-treatment or outcome-derived features |
| test_has_treated_rows_but_train_has_none | [3, 4] | WARN | Models cannot learn treated behavior from training data |
| folds_with_no_treated_test_rows | [1, 2] | WARN | Such folds cannot evaluate treatment-effect stability |
| test_fold_straddles_intervention_date | [3] | WARN | Test block contains both pre and post treatment days |

## Interpretation

- Boundaries and leakage checks decide validity: any FAIL means the folds must be fixed before use.
- Folds before 2026-07-01 contain no treated rows in test, so they evaluate baseline prediction only.
- `gap_days` is the date difference between the last training day and the first test day (8 means 7 full days are skipped).
- Fold results should be reported by fold, not only as an average.