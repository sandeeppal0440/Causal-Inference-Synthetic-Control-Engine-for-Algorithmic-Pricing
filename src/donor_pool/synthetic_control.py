
"""
Synthetic Control Model

Estimates optimized donor weights using pre-treatment revenue
and generates counterfactual revenue for the treated market.

This module does not perform statistical inference.
"""

import numpy as np
import pandas as pd

from scipy.optimize import minimize


def prepare_daily_revenue(
    data,
    region_col="region_id",
    date_col="transaction_date",
    revenue_col="revenue",
):
    """
    Aggregate transaction-level data into daily market-level revenue.
    """

    required_columns = {region_col, date_col, revenue_col}

    missing_columns = required_columns - set(data.columns)

    if missing_columns:
        raise ValueError(
            f"Missing required columns: {sorted(missing_columns)}"
        )

    df = data[[region_col, date_col, revenue_col]].copy()

    if df.isnull().any().any():
        raise ValueError("Input data contains missing values.")

    df[date_col] = pd.to_datetime(
        df[date_col],
        errors="coerce"
    )

    if df[date_col].isnull().any():
        raise ValueError("Invalid transaction dates found.")

    df[revenue_col] = pd.to_numeric(
        df[revenue_col],
        errors="coerce"
    )

    if not np.isfinite(df[revenue_col]).all():
        raise ValueError("Revenue contains invalid numeric values.")

    if (df[revenue_col] < 0).any():
        raise ValueError("Revenue cannot contain negative values.")

    daily = (
        df.groupby([region_col, date_col], as_index=False)
        .agg(revenue=(revenue_col, "sum"))
    )

    if daily.duplicated([region_col, date_col]).any():
        raise ValueError("Duplicate market-date records found.")

    return daily


def estimate_synthetic_control(
    data,
    treated_region,
    donor_regions,
    intervention_date="2026-07-01",
    pre_start="2026-01-01",
    post_end="2026-08-31",
):
    """
    Estimate synthetic control weights and counterfactual revenue.

    Donor weights are optimized using only pre-treatment observations.

    Returns:
        Dictionary containing:
        - weights
        - daily_results
        - metrics
    """

    if not donor_regions:
        raise ValueError("At least one donor region is required.")

    donor_regions = list(donor_regions)

    if len(donor_regions) != len(set(donor_regions)):
        raise ValueError("Duplicate donor regions are not allowed.")

    if treated_region in donor_regions:
        raise ValueError(
            "Treated region cannot also be a donor region."
        )

    intervention_date = pd.Timestamp(intervention_date)
    pre_start = pd.Timestamp(pre_start)
    post_end = pd.Timestamp(post_end)

    if pre_start >= intervention_date:
        raise ValueError(
            "Pre-treatment start must be before intervention date."
        )

    if post_end < intervention_date:
        raise ValueError(
            "Post-treatment end must be on or after intervention date."
        )

    # Step 1: Prepare daily market-level revenue
    daily = prepare_daily_revenue(data)

    required_regions = [treated_region] + donor_regions

    available_regions = set(daily["region_id"].unique())

    missing_regions = set(required_regions) - available_regions

    if missing_regions:
        raise ValueError(
            f"Regions not found in data: {sorted(missing_regions)}"
        )

    # Step 2: Filter the analysis period
    daily = daily[
        (daily["transaction_date"] >= pre_start)
        & (daily["transaction_date"] <= post_end)
    ].copy()

    # Step 3: Create the market-date matrix
    panel = daily.pivot(
        index="transaction_date",
        columns="region_id",
        values="revenue"
    ).sort_index()

    # Step 4: Separate pre-treatment and post-treatment periods
    pre_dates = panel.index[
        (panel.index >= pre_start)
        & (panel.index < intervention_date)
    ]

    post_dates = panel.index[
        (panel.index >= intervention_date)
        & (panel.index <= post_end)
    ]

    if len(pre_dates) == 0:
        raise ValueError("No pre-treatment observations available.")

    if len(post_dates) == 0:
        raise ValueError("No post-treatment observations available.")

    # Step 5: Check complete date coverage
    analysis_dates = pre_dates.union(post_dates)

    selected = panel.loc[
        analysis_dates,
        required_regions
    ]

    if selected.isnull().any().any():
        raise ValueError(
            "Missing market-date observations detected. "
            "All treated and donor regions must have matching dates."
        )

    # Step 6: Prepare pre-treatment values
    treated_pre = panel.loc[
        pre_dates,
        treated_region
    ].to_numpy(dtype=float)

    donor_pre = panel.loc[
        pre_dates,
        donor_regions
    ].to_numpy(dtype=float)

    number_of_donors = len(donor_regions)

    # Step 7: Scale revenue for numerical stability
    scale = max(
        float(np.std(treated_pre)),
        float(np.mean(np.abs(treated_pre))),
        1.0
    )

    scaled_treated_pre = treated_pre / scale
    scaled_donor_pre = donor_pre / scale

    # Step 8: Define the optimization objective
    def objective(weights):

        synthetic_pre = scaled_donor_pre @ weights

        errors = scaled_treated_pre - synthetic_pre

        return np.mean(errors ** 2)

    # Step 9: Calculate the analytical gradient
    def gradient(weights):

        synthetic_pre = scaled_donor_pre @ weights

        errors = scaled_treated_pre - synthetic_pre

        return (
            -2.0 / len(scaled_treated_pre)
            * scaled_donor_pre.T @ errors
        )

    # Step 10: Set optimization constraints
    bounds = [
        (0.0, 1.0)
        for _ in range(number_of_donors)
    ]

    constraints = [
        {
            "type": "eq",
            "fun": lambda weights: np.sum(weights) - 1.0,
            "jac": lambda weights: np.ones(number_of_donors)
        }
    ]

    initial_weights = np.full(
        number_of_donors,
        1.0 / number_of_donors
    )

    # Step 11: Optimize donor weights
    result = minimize(
        objective,
        initial_weights,
        jac=gradient,
        method="SLSQP",
        bounds=bounds,
        constraints=constraints,
        options={
            "maxiter": 2000,
            "ftol": 1e-10,
            "disp": False
        }
    )

    if not result.success:
        raise RuntimeError(
            f"Synthetic Control optimization failed: {result.message}"
        )

    weights = result.x.copy()

    # Remove very small numerical values
    weights[np.abs(weights) < 1e-10] = 0.0

    # Normalize weights
    weights = weights / weights.sum()

    # Step 12: Calculate pre-treatment synthetic revenue
    synthetic_pre = donor_pre @ weights

    pre_errors = treated_pre - synthetic_pre

    pre_mspe = float(np.mean(pre_errors ** 2))

    pre_rmse = float(np.sqrt(pre_mspe))

    # Step 13: Calculate post-treatment counterfactual revenue
    treated_post = panel.loc[
        post_dates,
        treated_region
    ].to_numpy(dtype=float)

    donor_post = panel.loc[
        post_dates,
        donor_regions
    ].to_numpy(dtype=float)

    synthetic_post = donor_post @ weights

    revenue_gap = treated_post - synthetic_post

    # Step 14: Prepare daily results
    pre_results = pd.DataFrame({
        "transaction_date": pre_dates,
        "region_id": treated_region,
        "actual_revenue": treated_pre,
        "counterfactual_revenue": synthetic_pre,
        "revenue_gap": pre_errors,
        "period": "Pre-treatment"
    })

    post_results = pd.DataFrame({
        "transaction_date": post_dates,
        "region_id": treated_region,
        "actual_revenue": treated_post,
        "counterfactual_revenue": synthetic_post,
        "revenue_gap": revenue_gap,
        "period": "Post-treatment"
    })

    daily_results = pd.concat(
        [pre_results, post_results],
        ignore_index=True
    )

    # Step 15: Prepare donor weights
    weights_df = pd.DataFrame({
        "donor_region": donor_regions,
        "weight": weights
    })

    # Step 16: Prepare model metrics
    metrics = {
        "treated_region": treated_region,
        "intervention_date": intervention_date.strftime("%Y-%m-%d"),
        "pre_start": pre_start.strftime("%Y-%m-%d"),
        "post_end": post_end.strftime("%Y-%m-%d"),
        "pre_period_days": len(pre_dates),
        "post_period_days": len(post_dates),
        "pre_mspe": pre_mspe,
        "pre_rmse": pre_rmse,
        "average_post_revenue_gap": float(np.mean(revenue_gap)),
        "total_post_revenue_gap": float(np.sum(revenue_gap)),
        "weights_sum": float(weights.sum()),
        "optimization_success": bool(result.success)
    }

    return {
        "weights": weights_df,
        "daily_results": daily_results,
        "metrics": metrics
    }
