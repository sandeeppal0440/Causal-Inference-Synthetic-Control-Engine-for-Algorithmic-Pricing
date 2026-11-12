# Week 4 Day 4: ATE/CATE QA Checklist

Results: {'INFO': 2, 'WARN': 2, 'PENDING': 2}

## Checks

| Check | Scope | Result | Status | Rule |
|---|---|---|---|---|
| segments_predefined | support table | 25 | INFO | Segments fixed before looking at effects |
| segments_with_full_support | support table | 16 of 25 | WARN | Only these may show a segment-level effect |
| multiple_comparison_level | support table | 99.69% intervals for 16 segments (alpha 0.0031) | INFO | Bonferroni-adjusted level if all supported segments are reported together |
| estimates_rest_on_two_treated_regions | support table | R01 and R04 | WARN | Segment effects share the same 2 treated regions, so they are not independent |
| file_delivered | effects table (Harshitha Annamaneni) | not found | PENDING | Run again when the ATE/CATE table arrives |
| file_delivered | displayed estimates (Bhumika) | not found | PENDING | Run again when the app's displayed values are exported |

## Segment support

| Segment type | Segment | Treated rows | Control rows | Treated regions | Flags |
|---|---|---|---|---|---|
| region_id | R01 | 372 | 0 | 1 | NO_SUPPORT |
| region_id | R02 | 0 | 372 | 0 | NO_SUPPORT |
| region_id | R03 | 0 | 372 | 0 | NO_SUPPORT |
| region_id | R04 | 372 | 0 | 1 | NO_SUPPORT |
| region_id | R05 | 0 | 372 | 0 | NO_SUPPORT |
| region_id | R06 | 0 | 372 | 0 | NO_SUPPORT |
| region_id | R07 | 0 | 372 | 0 | NO_SUPPORT |
| region_id | R08 | 0 | 372 | 0 | NO_SUPPORT |
| product_id | P001 | 124 | 372 | 2 | OK |
| product_id | P002 | 124 | 372 | 2 | OK |
| product_id | P003 | 124 | 372 | 2 | OK |
| product_id | P004 | 124 | 372 | 2 | OK |
| product_id | P005 | 124 | 372 | 2 | OK |
| product_id | P006 | 124 | 372 | 2 | OK |
| category | Beauty | 124 | 372 | 2 | OK |
| category | Electronics | 248 | 744 | 2 | OK |
| category | Essentials | 124 | 372 | 2 | OK |
| category | Home | 124 | 372 | 2 | OK |
| category | Lifestyle | 124 | 372 | 2 | OK |
| income_tier | high_income | 744 | 744 | 2 | OK |
| income_tier | low_income | 0 | 1488 | 0 | NO_SUPPORT |
| competitor_promo_day | no_promo | 562 | 1763 | 2 | OK |
| competitor_promo_day | promo | 182 | 469 | 2 | OK |
| day_type | weekday | 528 | 1584 | 2 | OK |
| day_type | weekend | 216 | 648 | 2 | OK |

## Cautions for the report

- Show a segment effect only when the segment has full support (no NO_SUPPORT, SMALL or SINGLE_TREATED_REGION flag).
- Label segment-level results exploratory and report adjusted intervals when many segments are shown.
- Do not describe an interval that includes zero as an increase or decrease.