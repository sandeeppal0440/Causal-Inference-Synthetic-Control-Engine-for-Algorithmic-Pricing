# Treatment Periods (Member 6)

Treatment: Adaptive Dynamic Pricing v1
Pre-treatment: before 2026-07-01
Treatment period: 2026-07-01 to 2026-08-31
Post-treatment: after 2026-08-31

Treated regions: R01 North Metro, R04 West Metro

Control (clean): R07 Hill, R08 Lakeside
Control (network-exposed, flagged): R02, R03, R05, R06
Reason: spillover links to treated regions (region_network.csv)


# Treatment Baseline Documentation (Member 6)

## Objective
Define treatment periods, split regions into treated/control groups,
and build pre-treatment baseline trajectories for synthetic control.

## Periods
- Pre: 2026-01-01 to 2026-06-30
- Treatment: 2026-07-01 to 2026-08-31

## Groups
- Treated: R01 (North Metro), R04 (West Metro)
- Clean control: R07 (Hill), R08 (Lakeside)
- Exposed control (flagged): R02, R03, R05, R06
  - Reason: spillover links to treated regions (region_network.csv)
- Exposed controls are excluded from the main baseline comparison.

## Control Region Selection
- Clean controls (R07, R08) are the primary control group
  because they have no network links to treated regions.
- Exposed controls are kept only for sensitivity checks.

## Method
1. Loaded regional_transactions.csv (25,249 rows, 21 columns)
2. Labeled each row with period and group
3. Built daily revenue baseline per group (pre-period)
4. Compared treated vs control (gap, correlation, indexed trend)
5. Calculated pre vs treatment % change per group

## Key Findings
- Pre-period gap (treated vs clean control): <GAP NUMBER>
- Correlation (treated vs control_clean): <CORRELATION NUMBER>
- % change in treatment period (treated): <TREATED %>
- % change in treatment period (control_clean): <CONTROL %>

## Outputs
- outputs/transactions_with_period_group.csv
- outputs/baseline_trajectories.csv
- outputs/baseline_summary.csv
- outputs/baseline_comparison.csv

## Limitations
- Data ends on 2026-08-31, so there is no post-treatment period.
- Parallel trends should be checked visually before modeling.
- Pre vs treatment % change is descriptive only, not a causal estimate.
  Causal effect will be estimated later by Member 5 (DoWhy).

## Next Steps
Hand over baselines to Member 5 (DoWhy) for causal estimation.