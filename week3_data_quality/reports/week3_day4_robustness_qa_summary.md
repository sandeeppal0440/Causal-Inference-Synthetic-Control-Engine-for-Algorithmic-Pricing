# Week 3 Day 4: Robustness QA Summary

Subsets checked: **15**. Results: {'WARN': 14, 'FAIL': 1}

Gates: treated and control rows >= 100, covariate missing <= 5% (FAIL); outlier share <= 10% and propensity support >= 50% (WARN).

| Subset | Rows | Treated | Control | Treated regions | Support | Status | Failures | Warnings |
|---|---|---|---|---|---|---|---|---|
| full_sample | 11660 | 744 | 2232 | 2 | 0.007 | WARN | none | weak_overlap |
| pre_treatment_only | 8684 | 0 | 0 | 2 | 0.007 | FAIL | treated_rows<100;control_rows<100 | weak_overlap |
| treatment_window_only | 2976 | 744 | 2232 | 2 | 0.016 | WARN | none | weak_overlap |
| short_pre_window_last_90_days | 7295 | 744 | 2232 | 2 | 0.025 | WARN | none | weak_overlap |
| exclude_region_R01 | 10202 | 372 | 2232 | 1 | 0.002 | WARN | none | weak_overlap |
| exclude_region_R04 | 10202 | 372 | 2232 | 1 | 0.0 | WARN | none | weak_overlap |
| exclude_missing_marketing_spend | 11600 | 738 | 2226 | 2 | 0.007 | WARN | none | weak_overlap |
| exclude_revenue_outliers | 11424 | 720 | 2213 | 2 | 0.008 | WARN | none | weak_overlap |
| weekdays_only | 8300 | 528 | 1584 | 2 | 0.019 | WARN | none | weak_overlap |
| exclude_competitor_promo_days | 9040 | 562 | 1763 | 2 | 0.015 | WARN | none | weak_overlap |
| category_Beauty | 1944 | 124 | 372 | 2 | 0.122 | WARN | none | weak_overlap |
| category_Electronics | 3886 | 248 | 744 | 2 | 0.06 | WARN | none | weak_overlap |
| category_Essentials | 1944 | 124 | 372 | 2 | 0.113 | WARN | none | weak_overlap |
| category_Home | 1944 | 124 | 372 | 2 | 0.135 | WARN | none | weak_overlap |
| category_Lifestyle | 1942 | 124 | 372 | 2 | 0.127 | WARN | none | weak_overlap |

## Notes

- Subsets that drop R01 or R04 leave a single treated region, so their estimates would rest on one region.
- The pre-treatment-only subset has no treated rows by design, so it fails the sample gate for effect estimation (it is valid only for placebo and balance checks).
- WARN on overlap is expected across all subsets: treatment follows region traits.