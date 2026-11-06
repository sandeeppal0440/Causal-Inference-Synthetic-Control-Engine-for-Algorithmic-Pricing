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
- Pre-period gap (treated vs clean control): 587.62 (std 412.79)
- Correlation (treated vs control_clean): 0.029 (daily), 0.145 (weekly); weak
- % change in treatment period (treated): -6.06%
- % change in treatment period (control_clean): -6.68%

## Outputs
- outputs/transactions_with_period_group.csv
- outputs/baseline_trajectories.csv
- outputs/baseline_summary.csv
- outputs/baseline_comparison.csv

## Limitations
- Data ends on 2026-08-31, so there is no post-treatment period.
- Parallel trends should be checked visually before modeling.
- Daily and weekly correlation between treated and clean control is weak
  (0.029 and 0.145), so parallel trends are not clearly established.
  Treated and control groups fell by a similar amount (-6.06% vs -6.68%),
  so no clear treatment effect is visible from this descriptive comparison.
- Pre vs treatment % change is descriptive only, not a causal estimate.
  Causal effect will be estimated later by Member 5 (DoWhy).

## Next Steps
Hand over baselines to Member 5 (DoWhy) for causal estimation.