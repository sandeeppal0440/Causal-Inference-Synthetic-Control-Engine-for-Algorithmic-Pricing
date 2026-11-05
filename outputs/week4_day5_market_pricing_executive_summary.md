# Week 4 Day 5 — Competitor Pricing Executive Summary

## Market data overview

- Market context rows: 1458
- Distinct products: 6
- Distinct regions: 0
- Date coverage: 2026-01-01 to 2026-08-31
- Median own price: 81.420208
- Median competitor benchmark: 81.715
- Median price index: 99.890868
- Median price gap percentage: -0.001091
- Missing own-price rows: 0
- Missing competitor-price rows: 0

## Metric interpretation

Price index is:

`own price / competitor benchmark * 100`

A value above 100 indicates own price is higher than the competitor benchmark.
A value below 100 indicates own price is lower than the benchmark.

This is descriptive market positioning and is not, by itself, evidence
of a causal impact or a pricing action.

## Final handoff

- Selected source: DAY4_CAUSAL_STRATEGY_ASSESSMENT
- Handoff rows: 6
- Handoff file: `week4_day5_market_pricing_final_handoff.csv`
- Product/region summary: `week4_day5_market_position_summary.csv`

Review the source mapping and matching keys before integrating the
handoff into the Streamlit/Dash application.

## QA status

- QA checks marked FAIL: 0
- QA checks marked REVIEW: 3
- Expected inputs not found: day3_checks

See `week4_day5_final_qa_checks.csv` and `week4_day5_source_inventory.csv`

