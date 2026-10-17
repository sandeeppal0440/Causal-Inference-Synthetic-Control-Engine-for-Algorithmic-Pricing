# Week 2 - Day 1: Modeling Panel Schema

**Owner:** Sandeep Pal (Member 2)

## Input and panel definition

- Input dataset: `outputs\regional_product_daily_aggregated_new.csv`
- Observation grain: one row per `region_product` and date
- Panel key: `market_id` + `date`
- Region source column: `region_id`
- Product source column: `product_id`
- Date source column: `transaction_date`
- Outcome source column selected: `total_revenue`

**Confirm the outcome with the team before causal estimation.**
Revenue is preferred by the automatic selection logic when present.
If the causal question is about demand/units sold, configure that column explicitly.

## Modeling fields

- `date`: standardized observation date
- `region_id`: geographic market identifier
- `product_id`: product identifier, if available
- `market_id`: derived panel unit identifier
- `outcome`: numeric outcome variable
- `own_price`, `competitor_price`, `discount_pct`,
  `promotion_flag`, `quantity`: included only when source columns exist
- `is_treated`: to be defined once the treated unit is agreed
- `post_treatment`: to be defined once the intervention date is agreed
- `pre_treatment`: to be derived after the intervention date is agreed

## Validation rules

1. Date, region, and outcome must be identifiable.
2. Date values must be parseable.
3. The outcome must be numeric.
4. A market-date pair should normally be unique.
5. Missing core fields and duplicate market-date keys are flagged.
6. The script preserves rows and flags issues rather than silently deleting them.

## Day 1 boundary

This script defines and audits the schema. It does not select the treated market,
invent an intervention date, fit Synthetic Control, or estimate a DML effect.

Review the quality summary before using the candidate panel for modeling.
