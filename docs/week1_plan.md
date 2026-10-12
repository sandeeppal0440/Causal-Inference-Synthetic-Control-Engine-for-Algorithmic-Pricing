# Week 1 - Data Engineering plan (branch: feature/data-ingestion)

## Your role
Build the reliable, reusable pipeline that turns raw regional transactions and competitor prices into a clean,
causal-ready dataset. You do NOT implement Synthetic Control / DML. You make sure their input is correct.

```
raw transactions + competitor prices
        -> ingest (Day 1)  -> validate / repair / quarantine
        -> aggregate (Day 2) -> daily + weekly region/product metrics
        -> causal dataset (Day 3) -> treated / post / D, pre-post split, donor pool
        -> modular pipeline (Day 4) -> docs (Day 5) -> causal team (DAG, Synthetic Control, DML)
```

## Repository structure
```
causal-pricing-engine/
  data/
    raw/            transactions.csv, competitor_prices.csv, market_master.csv, product_master.csv, fx_rates.csv, treatment_config.csv
    sample/         1,000-row sample input + its output (small, committed to Git)
    processed/      validated_*.csv, rejected_*.csv, ingestion_report.json   (generated)
    validation/     ground truth + answer key (tests / Week 3 only)
  src/
    config.py                      all tunables (date window, tolerances, chunk size)
    data/
      load_transactions.py         DAY 1  chunked text read
      load_competitor_prices.py    DAY 1
      clean.py                     DAY 1  parse dates/money, standardise regions, safe repairs
      validate.py                  DAY 1  schema + business rules, quarantine logic
      aggregate.py                 DAY 2  (next)
      prepare_causal_data.py       DAY 3  (later)
    pipeline.py                    DAY 1 now, grows into the full pipeline by Day 4
  tests/    test_ingestion.py (unit), test_against_answer_key.py (finds exactly the injected problems)
  notebooks/01_transaction_data_checks.ipynb
  docs/     data_schema.md, week1_plan.md
  tools/generate_day1_dataset.py   regenerates the dataset
```

## Day by day
| Day | Task | Deliverable | Status |
|---|---|---|---|
| 1 | Transaction + competitor ingestion | load, schema check, repairs, rejects, report, tests, sample in/out | **DONE (code provided)** |
| 2 | Aggregation | `aggregate.py`: daily and weekly region x product metrics: orders, units, revenue_inr, revenue_usd, average selling price = revenue / units (never an average of prices), average discount; competitor weekly aggregation; check missing dates and duplicate keys; reconcile totals with validated transactions | next |
| 3 | Causal dataset | `prepare_causal_data.py`: join `treatment_config` -> `treated`, `post`, `D = treated x post`; pre/post split; donor pool = never-treated AND not neighbours; keep confounders (competitor price, festival, region attributes); flag post-treatment variables (price, discount) as mediators, do not call them confounders | later |
| 4 | Modularize | `run_pipeline(transaction_path, competitor_path, treated_regions, treatment_date)`: nothing hard-coded; error messages; stable output schema | later |
| 5 | Docs | README, schema doc, usage, validation rules, sample outputs, limitations, final commits | later |

## Suggested commits (only after the work exists)
Day 1 `feat: add transaction ingestion, validation and quarantine` |
Day 2 `feat: implement daily and weekly regional aggregation` |
Day 3 `feat: prepare treatment indicators and pre/post split` |
Day 4 `refactor: modularize ingestion pipeline` | Day 5 `docs: document schemas and pipeline usage`

## Hand-off to the causal team (agree these with them)
Outcome = revenue_inr (weekly, per region; optionally per product). Treatment = D. Treated regions and launch date from
`treatment_config.csv`. Donor pool excludes the 4 neighbour regions (Udupi, Tumakuru, Thrissur, Madurai) because the
pricing change can spill over to them. Unit of analysis = region-week.

## Known limitations
1. SIMULATED data (realistic mechanics, known built-in effect). Say so in every report.
2. Weekly revenue per region is noisy (about 110-250 orders a week per small region). Single-region Synthetic Control
   estimates can be off by about 2-3 points; pooled estimates and product-level panels are more stable. On noise-free
   expected revenue the same method recovers the truth (5.5 vs 5.6 %), so the noise is sampling noise, not a data bug.
3. Only 5 treated regions: conditional effects (CATE) by region characteristics rest on 5 points; use product-level
   variation (8 products with different elasticities) for heterogeneity.
4. Festival dates and the FX path are approximations.
