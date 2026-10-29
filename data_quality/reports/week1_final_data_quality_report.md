# Week 1 Final Data Quality Report

**Prepared by:** Nandini Ashok Bhole (Member 3, Data Quality Analyst)

## 1. Summary

| Dataset | Records processed | Duplicate rows | Missing values | Invalid records | Usable rows |
|---|---|---|---|---|---|
| regional_transactions | 25,249 | 18 | 40 | 45 | 25,186 (99.75%) |
| competitor_pricing | 23,348 | 20 | 36 | 36 | 23,293 (99.76%) |

*Usable rows = records left after removing duplicates and invalid records.*

## 2. Regional transactions

- Records processed: **25,249**
- Duplicate rows: **18** (0.07%)
- Missing values by column: {'region_name': 15, 'selling_price': 25}
- Invalid (units zero or negative): **20**
- Invalid (selling price missing): **25**
- Rows removed in total: **63**
- Usable rows: **25,186**

## 3. Competitor pricing

- Records processed: **23,348**
- Duplicate rows: **20** (0.09%)
- Missing values by column: {'competitor_price': 36}
- Invalid (competitor price missing): **36**
- Rows removed in total: **55**
- Usable rows: **23,293**

## 4. Merged dataset validation

- Regional rows: 11,660; competitor daily rows: 11,664; merged rows: 11,660
- Merged rows equal regional rows: **PASS**
- Duplicate keys after merge: **0**
- Missing competitor prices after merge: **0**
- Competitor keys with no transactions (dropped by the join): **4**

## 5. Issue log

| Dataset | Issue | Count | Severity | Recommended handling |
|---|---|---|---|---|
| regional_transactions | Duplicate rows | 18 | Medium | Remove exact duplicate rows, keep the first copy |
| regional_transactions | Missing selling_price | 25 | High | Exclude from price analysis (cannot recover the price reliably) |
| regional_transactions | Units zero or negative | 20 | High | Exclude; revenue does not match units on these rows |
| regional_transactions | Missing region_name | 15 | Low | Fill from region_id |
| competitor_pricing | Duplicate rows | 20 | Medium | Remove exact duplicate rows, keep the first copy |
| competitor_pricing | Missing competitor_price | 36 | High | Exclude, or impute from same region/product/day average |
| merged_dataset | Competitor day-region-product keys with no transactions | 4 | Low | Expected: left join drops them |

## 6. Automated checks delivered

- `dq_checks.py`: initial validation checks (Day 1)
- `dq_report.py`: automated quality report with outlier counts (Day 2)
- `dq_merge_validation.py`: merged dataset validation (Day 3)
- `tests/test_data_quality.py`: 20 automated pytest checks (Day 4)
- `dq_final_report.py`: this report and the issue log (Day 5)

## 7. Conclusion

The data is of good overall quality: 99.75% of transaction rows and 99.76% of competitor rows are usable after cleaning. The merge is sound, with no lost or duplicated rows. Remaining issues are small and listed above with a recommended handling for each.