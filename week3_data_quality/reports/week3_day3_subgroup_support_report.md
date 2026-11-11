# Week 3 Day 3: Subgroup Support Report

Thresholds: at least **100** treated and **100** control rows in the treatment window; at least **2** treated regions.

Segments checked: **25**. Flag summary (first flag): {'OK': 16, 'NO_SUPPORT': 9}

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

## Leakage checks

- segment_uses_forbidden_variable: none (PASS)
- category_constant_within_product_id: 0 (PASS)
- income_tier_constant_within_region_id: 0 (PASS)
- segment_source_columns_allowed: none (PASS)

## Interpretation

- **Region segments:** each region is either fully treated or fully control, so no region has both arms. A region-level CATE cannot be compared within the region.
- **Single treated region:** where only R01 or R04 supplies treated rows, the segment effect rests on one region.
- **Only 2 treated regions:** even unflagged segments rest on R01 and R04, so uncertainty must allow for clustering by region.
- **Competitor promo day** comes from competitor data and could react to the treatment; treat that segment with caution.
- Report only segments that are not flagged, and show uncertainty for all of them.