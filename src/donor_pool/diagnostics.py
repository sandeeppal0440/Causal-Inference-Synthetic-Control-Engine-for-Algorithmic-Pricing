
"""Generate pre-intervention diagnostics for synthetic control donors."""

from pathlib import Path

import numpy as np
import pandas as pd


DEFAULT_DATASET = (
    "data/processed/regional_transactions_cleaned.csv"
)

DEFAULT_OUTPUT_DIR = Path("data/processed/donor_diagnostics")

DEFAULT_PRE_START = "2026-01-01"
DEFAULT_INTERVENTION_DATE = "2026-07-01"


class DonorDiagnosticsError(ValueError):
    """Raised when donor diagnostics cannot be calculated."""


def prepare_daily_revenue(df):
    """
    Convert transaction-level data into daily market revenue.

    Returns one row per market and date.
    """

    required_columns = {
        "region_id",
        "region_name",
        "transaction_date",
        "revenue",
    }

    missing_columns = required_columns.difference(df.columns)

    if missing_columns:
        raise DonorDiagnosticsError(
            f"Missing required columns: {sorted(missing_columns)}"
        )

    if df.empty:
        raise DonorDiagnosticsError(
            "The input dataset is empty."
        )

    data = df.copy()

    if data["region_id"].isna().any():
        raise DonorDiagnosticsError(
            "The dataset contains missing region IDs."
        )

    if data["transaction_date"].isna().any():
        raise DonorDiagnosticsError(
            "The dataset contains missing transaction dates."
        )

    data["region_id"] = data["region_id"].astype(str)
    data["transaction_date"] = pd.to_datetime(
        data["transaction_date"],
        errors="coerce",
    )

    if data["transaction_date"].isna().any():
        raise DonorDiagnosticsError(
            "Some transaction dates could not be parsed."
        )

    data["revenue"] = pd.to_numeric(
        data["revenue"],
        errors="coerce",
    )

    invalid_revenue = (
        data["revenue"].isna()
        | ~np.isfinite(data["revenue"])
        | (data["revenue"] < 0)
    )

    if invalid_revenue.any():
        raise DonorDiagnosticsError(
            f"Found {int(invalid_revenue.sum())} invalid revenue rows. "
            "Correct these rows before generating diagnostics."
        )

    daily = (
        data.groupby(
            ["region_id", "transaction_date"],
            as_index=False,
        )
        .agg(
            daily_revenue=("revenue", "sum"),
            transaction_count=("revenue", "size"),
        )
    )

    return daily


def calculate_donor_diagnostics(
    df,
    treated_market,
    pre_period_start=DEFAULT_PRE_START,
    intervention_date=DEFAULT_INTERVENTION_DATE,
    donor_markets=None,
):
    """
    Compare each donor's pre-intervention daily revenue with
    the selected treated market.

    Parameters
    ----------
    df : pandas.DataFrame
        Transaction-level dataset.
    treated_market : str
        Treated market ID, such as R01 or R04.
    pre_period_start : str
        First date of the pre-intervention period.
    intervention_date : str
        First date of the intervention period.
    donor_markets : list[str] or None
        Optional list of eligible donor market IDs.

    Returns
    -------
    pandas.DataFrame
        Donor diagnostic statistics and preliminary rankings.
    """

    pre_start = pd.Timestamp(pre_period_start)
    intervention = pd.Timestamp(intervention_date)

    if pre_start >= intervention:
        raise DonorDiagnosticsError(
            "The pre-period start must be earlier than "
            "the intervention date."
        )

    daily = prepare_daily_revenue(df)

    treated_market = str(treated_market)

    available_markets = set(daily["region_id"].unique())

    if treated_market not in available_markets:
        raise DonorDiagnosticsError(
            f"Treated market {treated_market} was not found."
        )

    if donor_markets is None:
        donor_markets = sorted(
            available_markets - {treated_market}
        )
    else:
        donor_markets = [
            str(market)
            for market in donor_markets
        ]

    donor_markets = sorted(
        set(donor_markets) - {treated_market}
    )

    unknown_donors = (
        set(donor_markets) - available_markets
    )

    if unknown_donors:
        raise DonorDiagnosticsError(
            "These donor markets were not found: "
            f"{sorted(unknown_donors)}"
        )

    pre_data = daily.loc[
        (daily["transaction_date"] >= pre_start)
        & (daily["transaction_date"] < intervention)
    ].copy()

    treated_data = (
        pre_data.loc[
            pre_data["region_id"] == treated_market,
            ["transaction_date", "daily_revenue"],
        ]
        .rename(
            columns={
                "daily_revenue": "treated_revenue"
            }
        )
    )

    if treated_data.empty:
        raise DonorDiagnosticsError(
            f"No pre-period observations found for "
            f"treated market {treated_market}."
        )

    if treated_data["transaction_date"].nunique() < 2:
        raise DonorDiagnosticsError(
            "At least two treated-market dates are required "
            "to calculate correlation and RMSE."
        )

    results = []

    for donor in donor_markets:

        donor_data = (
            pre_data.loc[
                pre_data["region_id"] == donor,
                ["transaction_date", "daily_revenue"],
            ]
            .rename(
                columns={
                    "daily_revenue": "donor_revenue"
                }
            )
        )

        # Align both markets on exactly the same dates.
        aligned = treated_data.merge(
            donor_data,
            on="transaction_date",
            how="inner",
            validate="one_to_one",
        )

        if aligned.empty:
            results.append(
                {
                    "treated_market": treated_market,
                    "donor_market": donor,
                    "overlap_days": 0,
                    "treated_mean_revenue": np.nan,
                    "donor_mean_revenue": np.nan,
                    "treated_revenue_std": np.nan,
                    "donor_revenue_std": np.nan,
                    "revenue_correlation": np.nan,
                    "pre_period_rmse": np.nan,
                    "revenue_ratio": np.nan,
                    "diagnostic_status": "No overlapping dates",
                }
            )
            continue

        treated_revenue = aligned["treated_revenue"]
        donor_revenue = aligned["donor_revenue"]

        treated_mean = treated_revenue.mean()
        donor_mean = donor_revenue.mean()

        correlation = np.nan

        if (
            len(aligned) >= 2
            and treated_revenue.nunique() > 1
            and donor_revenue.nunique() > 1
        ):
            correlation = treated_revenue.corr(
                donor_revenue
            )

        rmse = np.sqrt(
            np.mean(
                (treated_revenue - donor_revenue) ** 2
            )
        )

        revenue_ratio = (
            donor_mean / treated_mean
            if treated_mean != 0
            else np.nan
        )

        results.append(
            {
                "treated_market": treated_market,
                "donor_market": donor,
                "overlap_days": len(aligned),
                "treated_mean_revenue": treated_mean,
                "donor_mean_revenue": donor_mean,
                "treated_revenue_std": treated_revenue.std(
                    ddof=1
                ),
                "donor_revenue_std": donor_revenue.std(
                    ddof=1
                ),
                "revenue_correlation": correlation,
                "pre_period_rmse": rmse,
                "revenue_ratio": revenue_ratio,
                "diagnostic_status": "Calculated",
            }
        )

    diagnostics = pd.DataFrame(results)

    if diagnostics.empty:
        raise DonorDiagnosticsError(
            "No donor markets were supplied for comparison."
        )

    # Rank donors separately for each treated market.
    # Lower RMSE means closer revenue levels.
    diagnostics["rmse_rank"] = (
        diagnostics["pre_period_rmse"]
        .rank(method="min", ascending=True)
    )

    # Higher correlation means more similar movement,
    # but correlation is not available for every series.
    diagnostics["correlation_rank"] = (
        diagnostics["revenue_correlation"]
        .rank(method="min", ascending=False)
    )

    diagnostics = diagnostics.sort_values(
        ["rmse_rank", "correlation_rank"],
        na_position="last",
    ).reset_index(drop=True)

    return diagnostics


def generate_donor_diagnostics(
    input_path=DEFAULT_DATASET,
    output_dir=DEFAULT_OUTPUT_DIR,
    treated_markets=None,
    donor_markets=None,
    pre_period_start=DEFAULT_PRE_START,
    intervention_date=DEFAULT_INTERVENTION_DATE,
):
    """
    Generate diagnostic CSV files for one or more treated markets.

    Returns a dictionary mapping each treated market to its
    diagnostics DataFrame.
    """

    input_path = Path(input_path)
    output_dir = Path(output_dir)

    if not input_path.exists():
        raise FileNotFoundError(
            f"Dataset not found: {input_path}"
        )

    df = pd.read_csv(input_path)

    if treated_markets is None:
        # Identify markets with the treatment phase and flag.
        required = {
            "region_id",
            "treatment_phase",
            "pricing_treatment_flag",
            "transaction_date",
        }

        missing = required.difference(df.columns)

        if missing:
            raise DonorDiagnosticsError(
                "Cannot identify treated markets. Missing columns: "
                f"{sorted(missing)}"
            )

        df["transaction_date"] = pd.to_datetime(
            df["transaction_date"],
            errors="coerce",
        )

        intervention = pd.Timestamp(intervention_date)

        treated_rows = df.loc[
            (df["transaction_date"] >= intervention)
            & (
                df["treatment_phase"].astype(str).str.strip()
                == "Treatment"
            )
            & (
                pd.to_numeric(
                    df["pricing_treatment_flag"],
                    errors="coerce",
                )
                == 1
            ),
            "region_id",
        ]

        treated_markets = sorted(
            treated_rows.dropna().astype(str).unique()
        )

    if not treated_markets:
        raise DonorDiagnosticsError(
            "No treated markets were identified."
        )

    output_dir.mkdir(
        parents=True,
        exist_ok=True,
    )

    all_diagnostics = {}

    for treated_market in treated_markets:

        diagnostics = calculate_donor_diagnostics(
            df=df,
            treated_market=treated_market,
            pre_period_start=pre_period_start,
            intervention_date=intervention_date,
            donor_markets=donor_markets,
        )

        output_path = (
            output_dir
            / f"donor_diagnostics_{treated_market}.csv"
        )

        diagnostics.to_csv(
            output_path,
            index=False,
        )

        all_diagnostics[str(treated_market)] = diagnostics

        print(f"\nTreated market: {treated_market}")
        print(f"Saved diagnostics to: {output_path}")
        print(diagnostics.to_string(index=False))

    return all_diagnostics

