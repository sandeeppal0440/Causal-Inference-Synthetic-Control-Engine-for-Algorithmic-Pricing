# Dataset: Causal Inference & Synthetic Control for Algorithmic Pricing

Scope: 60 markets x 130 weeks (2023-10-02 -> 2026-03-23). Treatment: dynamic pricing live from week 105 (2025-09-29) in 8 markets.
Pre-period = weeks 1-104, post-period = weeks 105-130.

## Files
| File | Grain | Rows | Use |
|---|---|---|---|
| market_week_panel.csv | market x week | 7,800 | MAIN modelling table (Synthetic Control, DML, DiD) |
| market_attributes.csv | market | 60 | Static covariates, treated / neighbour flags |
| competitor_pricing_telemetry.csv | market x week x competitor | 23,400 | Competitor price scraping (has ~0.8% missing) |
| transactions_sample.csv | order | ~169k | 0.55% sample of orders, for ingestion / EDA pipeline |
| ground_truth_VALIDATION_ONLY.csv | market x week | 7,800 | TRUE counterfactual revenue. NEVER use as a feature. Only to validate estimates |

## market_week_panel.csv
- revenue_usd: OUTCOME (Y). Also usable in logs.
- dynamic_pricing_active: binary TREATMENT (1 for treated markets from week 105).
- price_change_pct: continuous treatment intensity (algorithm's price move vs legacy price).
- Pre-treatment CONFOUNDERS / covariates (safe for DML controls): competitor_price_index, marketing_spend_usd,
  temperature_c, holiday_flag, local_event_flag, fuel_price_index, plus market_attributes columns.
- POST-TREATMENT MEDIATORS (do NOT adjust for them; draw them as mediators in the DAG): avg_unit_price_usd,
  avg_order_value_usd, discount_rate, conversion_rate, active_sellers, orders.
- competitor_price_index is a confounder pre-treatment AND is moved by the algorithm after ~2 weeks (feedback). Lag it.
- sessions: exogenous traffic proxy.

## market_attributes.csv
treated_market (8 markets), adjacent_to_treated (14 neighbours, receive negative spillover -> exclude from donor pool
or use for spillover sensitivity), population, median_income_usd, urbanization_pct, tourism_index,
competitor_density, seller_density_per_10k, baseline_price_usd, basket_size, region.

## Built-in realism / challenges
1. Selection bias: treated markets are larger and more competitive (naive DiD in levels is ~4x too high).
2. Interactive fixed effects: markets share common trend/seasonal/macro factors with different loadings -> Synthetic Control applicable.
3. Treated markets are bigger than most donors -> use log revenue + de-meaned (or ratio) SC.
4. Heterogeneous effects: lift depends on price elasticity (income, urbanization) and competitor density -> CATE.
5. Ramp-up of 4 weeks after launch, then stable.
6. Network spillover (SUTVA violation) of about -1.4% on neighbouring markets.
7. Competitor reaction with lag (mediator/feedback).
8. Missing competitor telemetry, holiday spikes, local events.

## Known truth (for validation)
True ATT on revenue (treated, post) ~ +4.5% (about $12.6k per treated market-week). Effects range roughly +2% to +11% by market.
A de-meaned log Synthetic Control run as a smoke-test gave pre-fit RMSPE ~0.033 and +5.5% average estimate, so the signal is recoverable.
