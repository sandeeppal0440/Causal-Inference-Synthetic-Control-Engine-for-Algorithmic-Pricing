from pathlib import Path

import pandas as pd


# Required columns from the Day 1 cleaned dataset
REQUIRED_COLUMNS = [
    "transaction_id",
    "transaction_date",
    "region_id",
    "region_name",
    "units",
    "selling_price",
    "revenue",
    "demand_index",
    "pricing_treatment_flag",
]


def prepare_transactions(df: pd.DataFrame) -> pd.DataFrame:
    """
    Validate and prepare transaction data before aggregation.
    """

    if df.empty:
        raise ValueError("The transaction dataset is empty.")

    missing_columns = [
        column
        for column in REQUIRED_COLUMNS
        if column not in df.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Missing required columns: {missing_columns}"
        )

    df = df.copy()

    # Convert transaction dates into datetime format
    df["transaction_date"] = pd.to_datetime(
        df["transaction_date"],
        errors="coerce",
    )

    if df["transaction_date"].isna().any():
        raise ValueError(
            "Invalid or missing transaction dates were found."
        )

    # Remove any time component to obtain a consistent daily date
    df["transaction_date"] = df["transaction_date"].dt.normalize()

    # Ensure numeric columns contain valid numeric values
    numeric_columns = [
        "units",
        "selling_price",
        "revenue",
        "demand_index",
        "pricing_treatment_flag",
    ]

    for column in numeric_columns:
        df[column] = pd.to_numeric(
            df[column],
            errors="coerce",
        )

    if df[numeric_columns].isna().any().any():
        raise ValueError(
            "Missing or invalid numeric values were found "
            "in required aggregation columns."
        )

    if (df["units"] <= 0).any():
        raise ValueError(
            "Units must be greater than zero."
        )

    if not df["pricing_treatment_flag"].isin([0, 1]).all():
        raise ValueError(
            "pricing_treatment_flag must contain only 0 or 1."
        )

    if df["region_id"].isna().any():
        raise ValueError(
            "Missing region_id values were found."
        )

    if df["region_name"].isna().any():
        raise ValueError(
            "Missing region_name values were found."
        )

    if df["transaction_id"].isna().any():
        raise ValueError(
            "Missing transaction IDs were found."
        )

    if df["transaction_id"].duplicated().any():
        raise ValueError(
            "Duplicate transaction IDs were found."
        )

    # Temporary columns used to calculate treatment metrics
    df["treated_revenue"] = (
        df["revenue"]
        * df["pricing_treatment_flag"]
    )

    df["control_revenue"] = (
        df["revenue"]
        * (1 - df["pricing_treatment_flag"])
    )

    df["treated_transaction"] = df["pricing_treatment_flag"]

    return df


def _aggregate_by_period(
    df: pd.DataFrame,
    group_columns: list[str],
) -> pd.DataFrame:
    """
    Aggregate transactions using the specified time and region columns.
    """

    grouped = (
        df.groupby(
            group_columns,
            as_index=False,
            sort=True,
            dropna=False,
        )
        .agg(
            transaction_count=("transaction_id", "count"),
            total_units=("units", "sum"),
            total_revenue=("revenue", "sum"),
            average_revenue=("revenue", "mean"),
            average_selling_price=("selling_price", "mean"),
            average_demand_index=("demand_index", "mean"),
            treated_transaction_count=(
                "treated_transaction",
                "sum",
            ),
            treated_revenue=("treated_revenue", "sum"),
            control_revenue=("control_revenue", "sum"),
        )
    )

    # Round monetary and average metrics for readability
    monetary_columns = [
        "total_revenue",
        "average_revenue",
        "average_selling_price",
        "treated_revenue",
        "control_revenue",
    ]

    grouped[monetary_columns] = grouped[
        monetary_columns
    ].round(2)

    grouped["average_demand_index"] = grouped[
        "average_demand_index"
    ].round(4)

    # Store counts as integers
    count_columns = [
        "transaction_count",
        "total_units",
        "treated_transaction_count",
    ]

    for column in count_columns:
        grouped[column] = grouped[column].astype(int)

    # Make region and time ordering consistent
    grouped = grouped.sort_values(
        group_columns
    ).reset_index(drop=True)

    return grouped


def aggregate_daily(df: pd.DataFrame) -> pd.DataFrame:
    """
    Create one record per region per transaction date.
    """

    prepared = prepare_transactions(df)

    daily = _aggregate_by_period(
        prepared,
        ["transaction_date", "region_id", "region_name"],
    )

    return daily


def aggregate_weekly(df: pd.DataFrame) -> pd.DataFrame:
    """
    Create one record per region per week.

    Weeks start on Monday.
    """

    prepared = prepare_transactions(df)

    # Calculate the Monday corresponding to each transaction date
    prepared["week_start"] = (
        prepared["transaction_date"]
        - pd.to_timedelta(
            prepared["transaction_date"].dt.weekday,
            unit="D",
        )
    )

    weekly = _aggregate_by_period(
        prepared,
        ["week_start", "region_id", "region_name"],
    )

    return weekly


def validate_aggregation(
    original: pd.DataFrame,
    aggregated: pd.DataFrame,
) -> None:
    """
    Check that transaction counts, units, and revenue are preserved.
    """

    if aggregated.empty:
        raise ValueError(
            "The aggregated dataset is empty."
        )

    original_count = len(original)
    aggregated_count = aggregated[
        "transaction_count"
    ].sum()

    if original_count != aggregated_count:
        raise ValueError(
            f"Transaction count mismatch: "
            f"{original_count} != {aggregated_count}"
        )

    original_units = original["units"].sum()
    aggregated_units = aggregated["total_units"].sum()

    if original_units != aggregated_units:
        raise ValueError(
            f"Units mismatch: "
            f"{original_units} != {aggregated_units}"
        )

    original_revenue = original["revenue"].sum()
    aggregated_revenue = aggregated["total_revenue"].sum()

    if abs(original_revenue - aggregated_revenue) > 0.02:
        raise ValueError(
            f"Revenue mismatch: "
            f"{original_revenue} != {aggregated_revenue}"
        )