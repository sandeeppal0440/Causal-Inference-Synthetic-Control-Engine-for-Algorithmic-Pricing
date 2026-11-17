import numpy as np
import pandas as pd


INTERVENTION_DATE = pd.Timestamp("2026-07-01")


DONOR_POOLS = {
    "R01": ["R02", "R03", "R05"],
    "R04": ["R02", "R05", "R06"],
}


def build_comparison(
    daily_df,
    treated_market,
    donor_markets,
    start_date,
    end_date
):
    if treated_market not in DONOR_POOLS:
        raise ValueError(f"Unknown treated market: {treated_market}")

    if not donor_markets:
        raise ValueError("Select at least one donor market.")

    required_markets = [treated_market] + donor_markets

    filtered = daily_df[
        daily_df["region_id"].isin(required_markets)
        & daily_df["transaction_date"].between(
            pd.Timestamp(start_date),
            pd.Timestamp(end_date)
        )
    ].copy()

    pivot = filtered.pivot(
        index="transaction_date",
        columns="region_id",
        values="total_revenue"
    )

    missing = [
        market for market in required_markets
        if market not in pivot.columns
    ]

    if missing:
        raise ValueError(f"Missing market data: {missing}")

    aligned = pivot[required_markets].dropna()

    if aligned.empty:
        raise ValueError("No common dates available for comparison.")

    comparison = pd.DataFrame({
        "transaction_date": aligned.index,
        "actual_revenue": aligned[treated_market].values,
        "donor_average_revenue": aligned[donor_markets].mean(axis=1).values
    })

    comparison["revenue_difference"] = (
        comparison["actual_revenue"]
        - comparison["donor_average_revenue"]
    )

    pre_period = comparison[
        comparison["transaction_date"] < INTERVENTION_DATE
    ]

    rmse = np.nan
    correlation = np.nan

    if not pre_period.empty:
        differences = (
            pre_period["actual_revenue"]
            - pre_period["donor_average_revenue"]
        )

        rmse = float(np.sqrt(np.mean(differences ** 2)))

        if (
            pre_period["actual_revenue"].nunique() > 1
            and pre_period["donor_average_revenue"].nunique() > 1
        ):
            correlation = float(
                pre_period["actual_revenue"].corr(
                    pre_period["donor_average_revenue"]
                )
            )

    return comparison, {
        "treated_market": treated_market,
        "donor_markets": donor_markets,
        "pre_period_rmse": rmse,
        "pre_period_correlation": correlation,
        "comparison_days": len(comparison)
    }