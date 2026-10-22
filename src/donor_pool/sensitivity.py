
"""Evaluate sensitivity of pre-period fit to donor-pool selection."""

from pathlib import Path
from itertools import combinations

import numpy as np
import pandas as pd


DEFAULT_DATASET = (
    "data/processed/regional_transactions_cleaned.csv"
)

DEFAULT_OUTPUT_DIR = Path(
    "data/processed/donor_sensitivity"
)

DEFAULT_PRE_START = "2026-01-01"
DEFAULT_INTERVENTION_DATE = "2026-07-01"

DEFAULT_DONORS = [
    "R02",
    "R03",
    "R05",
    "R06",
    "R07",
    "R08",
]


class DonorSensitivityError(ValueError):
    """Raised when sensitivity analysis cannot be completed."""


def prepare_daily_revenue(df):
    """Aggregate transaction-level revenue into market-day totals."""

    required = {
        "region_id",
        "transaction_date",
        "revenue",
    }

    missing = required.difference(df.columns)

    if missing:
        raise DonorSensitivityError(
            f"Missing required columns: {sorted(missing)}"
        )

    if df.empty:
        raise DonorSensitivityError("The dataset is empty.")

    data = df.copy()

    if data["region_id"].isna().any():
        raise DonorSensitivityError(
            "Missing market IDs were found."
        )

    data["region_id"] = data["region_id"].astype(str)

    data["transaction_date"] = pd.to_datetime(
        data["transaction_date"],
        errors="coerce",
    )

    if data["transaction_date"].isna().any():
        raise DonorSensitivityError(
            "Invalid transaction dates were found."
        )

    data["revenue"] = pd.to_numeric(
        data["revenue"],
        errors="coerce",
    )

    invalid = (
        data["revenue"].isna()
        | ~np.isfinite(data["revenue"])
        | (data["revenue"] < 0)
    )

    if invalid.any():
        raise DonorSensitivityError(
            f"Found {int(invalid.sum())} invalid revenue rows."
        )

    daily = (
        data.groupby(
            ["region_id", "transaction_date"],
            as_index=False,
        )
        .agg(daily_revenue=("revenue", "sum"))
    )

    return daily


def build_donor_pools(eligible_donors):
    """
    Create reproducible donor-pool configurations.

    Pools include the full donor set and smaller subsets.
    """

    donors = sorted(set(str(x) for x in eligible_donors))

    if len(donors) < 3:
        raise DonorSensitivityError(
            "At least three eligible donors are required."
        )

    pools = {
        "full_pool": donors,
    }

    # Test every leave-one-out pool.
    for omitted in donors:
        remaining = [
            donor for donor in donors
            if donor != omitted
        ]

        pools[f"without_{omitted}"] = remaining

    # Test pools containing three donors.
    for group in combinations(donors, 3):
        label = "three_" + "_".join(group)
        pools[label] = list(group)

    return pools


def evaluate_pool(
    daily,
    treated_market,
    donors,
    pre_period_start,
    intervention_date,
):
    """Evaluate equal-weight donor fit against the treated market."""

    treated_market = str(treated_market)

    start = pd.Timestamp(pre_period_start)
    intervention = pd.Timestamp(intervention_date)

    if start >= intervention:
        raise DonorSensitivityError(
            "Pre-period start must precede the intervention date."
        )

    if not donors:
        raise DonorSensitivityError(
            "The donor pool cannot be empty."
        )

    if treated_market in donors:
        raise DonorSensitivityError(
            "The treated market cannot be included as a donor."
        )

    pre = daily.loc[
        (daily["transaction_date"] >= start)
        & (daily["transaction_date"] < intervention)
    ].copy()

    treated = (
        pre.loc[
            pre["region_id"] == treated_market,
            ["transaction_date", "daily_revenue"],
        ]
        .rename(
            columns={"daily_revenue": "treated_revenue"}
        )
    )

    if treated.empty:
        raise DonorSensitivityError(
            f"No pre-period data for {treated_market}."
        )

    donor_frames = []

    for donor in donors:
        donor_data = (
            pre.loc[
                pre["region_id"] == donor,
                ["transaction_date", "daily_revenue"],
            ]
            .rename(
                columns={"daily_revenue": donor}
            )
        )

        donor_frames.append(donor_data)

    # Inner join ensures all markets are compared on the same dates.
    aligned = treated.copy()

    for donor_data in donor_frames:
        aligned = aligned.merge(
            donor_data,
            on="transaction_date",
            how="inner",
            validate="one_to_one",
        )

    if aligned.empty:
        raise DonorSensitivityError(
            "No common pre-period dates across the selected markets."
        )

    donor_matrix = aligned[donors]

    # Equal weights are used as a transparent baseline.
    # This is NOT a fitted synthetic control model.
    synthetic_revenue = donor_matrix.mean(axis=1)

    treated_revenue = aligned["treated_revenue"]

    rmse = float(
        np.sqrt(
            np.mean(
                (treated_revenue - synthetic_revenue) ** 2
            )
        )
    )

    treated_mean = float(treated_revenue.mean())
    synthetic_mean = float(synthetic_revenue.mean())

    if treated_mean != 0:
        normalized_rmse = rmse / abs(treated_mean)
    else:
        normalized_rmse = np.nan

    correlation = np.nan

    if (
        len(aligned) >= 2
        and treated_revenue.nunique() > 1
        and synthetic_revenue.nunique() > 1
    ):
        correlation = float(
            treated_revenue.corr(synthetic_revenue)
        )

    return {
        "treated_market": treated_market,
        "donor_count": len(donors),
        "donor_markets": ", ".join(donors),
        "overlap_days": len(aligned),
        "treated_mean_revenue": treated_mean,
        "synthetic_mean_revenue": synthetic_mean,
        "pre_period_rmse": rmse,
        "normalized_rmse": normalized_rmse,
        "pre_period_correlation": correlation,
    }


def run_sensitivity_analysis(
    input_path=DEFAULT_DATASET,
    output_dir=DEFAULT_OUTPUT_DIR,
    treated_markets=None,
    eligible_donors=None,
    pre_period_start=DEFAULT_PRE_START,
    intervention_date=DEFAULT_INTERVENTION_DATE,
):
    """
    Evaluate multiple donor pools for each treated market.

    Writes one CSV per treated market and returns the results.
    """

    input_path = Path(input_path)
    output_dir = Path(output_dir)

    if not input_path.exists():
        raise FileNotFoundError(
            f"Dataset not found: {input_path}"
        )

    df = pd.read_csv(input_path)
    daily = prepare_daily_revenue(df)

    if treated_markets is None:
        required = {
            "treatment_phase",
            "pricing_treatment_flag",
        }

        missing = required.difference(df.columns)

        if missing:
            raise DonorSensitivityError(
                "Cannot identify treated markets; missing columns: "
                f"{sorted(missing)}"
            )

        dates = pd.to_datetime(
            df["transaction_date"],
            errors="coerce",
        )

        flags = pd.to_numeric(
            df["pricing_treatment_flag"],
            errors="coerce",
        )

        treated_rows = df.loc[
            (dates >= pd.Timestamp(intervention_date))
            & (
                df["treatment_phase"].astype(str).str.strip()
                == "Treatment"
            )
            & (flags == 1),
            "region_id",
        ]

        treated_markets = sorted(
            treated_rows.dropna().astype(str).unique()
        )

    if not treated_markets:
        raise DonorSensitivityError(
            "No treated markets were identified."
        )

    if eligible_donors is None:
        eligible_donors = DEFAULT_DONORS

    eligible_donors = sorted(
        set(str(x) for x in eligible_donors)
    )

    if not eligible_donors:
        raise DonorSensitivityError(
            "No eligible donors were provided."
        )

    output_dir.mkdir(
        parents=True,
        exist_ok=True,
    )

    all_results = {}

    for treated_market in treated_markets:

        if str(treated_market) in eligible_donors:
            raise DonorSensitivityError(
                f"{treated_market} cannot be both treated and donor."
            )

        pools = build_donor_pools(eligible_donors)

        rows = []

        for pool_name, donors in pools.items():

            try:
                result = evaluate_pool(
                    daily=daily,
                    treated_market=treated_market,
                    donors=donors,
                    pre_period_start=pre_period_start,
                    intervention_date=intervention_date,
                )

                result["pool_name"] = pool_name
                result["status"] = "success"
                result["error"] = ""

            except DonorSensitivityError as exc:
                result = {
                    "treated_market": str(treated_market),
                    "pool_name": pool_name,
                    "donor_count": len(donors),
                    "donor_markets": ", ".join(donors),
                    "status": "failed",
                    "error": str(exc),
                }

            rows.append(result)

        results = pd.DataFrame(rows)

        # Lower normalized RMSE means better fit relative to
        # the treated market's average revenue level.
        results["fit_rank"] = (
            results["normalized_rmse"]
            .rank(method="min", ascending=True)
        )

        results = results.sort_values(
            ["fit_rank", "pool_name"],
            na_position="last",
        ).reset_index(drop=True)

        output_path = (
            output_dir
            / f"donor_sensitivity_{treated_market}.csv"
        )

        results.to_csv(output_path, index=False)

        all_results[str(treated_market)] = results

        print(f"\nTreated market: {treated_market}")
        print(f"Saved results to: {output_path}")
        print(results.to_string(index=False))

    return all_results

