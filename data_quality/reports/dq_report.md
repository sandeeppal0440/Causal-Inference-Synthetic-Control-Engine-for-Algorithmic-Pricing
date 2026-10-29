# Data Quality Report - Week 1

## regional_transactions (25,249 rows)

| Check | Column | Count | Percent |
|---|---|---|---|
| missing_values | region_name | 15 | 0.06% |
| missing_values | selling_price | 25 | 0.1% |
| duplicate_rows | ALL | 18 | 0.07% |
| duplicate_ids | transaction_id | 18 | 0.07% |
| invalid_dates | transaction_date | 0 | 0.0% |
| zero_or_negative | units | 20 | 0.08% |
| zero_or_negative | selling_price | 0 | 0.0% |
| zero_or_negative | list_price | 0 | 0.0% |
| zero_or_negative | revenue | 0 | 0.0% |
| outliers_iqr | units | 840 | 3.33% |
| outliers_iqr | selling_price | 0 | 0.0% |
| outliers_iqr | revenue | 1583 | 6.27% |

## competitor_pricing (23,348 rows)

| Check | Column | Count | Percent |
|---|---|---|---|
| missing_values | competitor_price | 36 | 0.15% |
| duplicate_rows | ALL | 20 | 0.09% |
| duplicate_ids | quote_id | 20 | 0.09% |
| invalid_dates | quote_date | 0 | 0.0% |
| zero_or_negative | competitor_price | 0 | 0.0% |
| outliers_iqr | competitor_price | 0 | 0.0% |

