
import numpy as np
import pandas as pd


# Required columns from the cleaned transaction dataset.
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

# Additional columns required for product-level aggregation.
PRODUCT_REQUIRED_COLUMNS = [
    "product_id",
    "product_name",
    "category",
]


def prepare_transactions(df: pd.DataFrame) -> pd.DataFrame:
    """Validate and prepare transaction data before aggregation."""

    if not isinstance(df, pd.DataFrame):
        raise TypeError("Input must be a pandas DataFrame.")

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

    # Copy the DataFrame to avoid modifying the original.
    df = df.copy(deep=True)

    # Validate transaction identifiers.
    if df["transaction_id"].isna().any():
        raise ValueError("Missing transaction IDs were found.")

    if df["transaction_id"].duplicated().any():
        raise ValueError(
            "Duplicate transaction IDs were found "
            "(Duplicate transaction_id values)."
        )

    # Validate region information.
    if df["region_id"].isna().any():
        raise ValueError("Missing region_id values were found.")

    if df["region_name"].isna().any():
        raise ValueError("Missing region_name values were found.")

    # Convert and validate transaction dates.
    df["transaction_date"] = pd.to_datetime(
        df["transaction_date"],
        errors="coerce",
    )

    if df["transaction_date"].isna().any():
        raise ValueError(
            "Invalid or missing transaction dates were found."
        )

    # Remove time components from dates.
    df["transaction_date"] = (
        df["transaction_date"].dt.normalize()
    )

    # Convert required numeric columns.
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

    # Reject missing or invalid numeric values.
    if df[numeric_columns].isna().any().any():
        raise ValueError(
            "Missing or invalid numeric values were found "
            "in required aggregation columns."
        )

    # Reject positive and negative infinity.
    numeric_values = df[numeric_columns].to_numpy(dtype=float)

    if not np.isfinite(numeric_values).all():
        raise ValueError("Infinite numeric values were found.")

    # Validate units.
    if (df["units"] <= 0).any():
        raise ValueError("Units must be greater than zero.")

    if not (df["units"] % 1 == 0).all():
        raise ValueError("Units must contain whole numbers.")

    # Validate selling prices.
    if (df["selling_price"] < 0).any():
        raise ValueError("Selling prices cannot be negative.")

    # Validate revenue.
    if (df["revenue"] < 0).any():
        raise ValueError("Revenue cannot be negative.")

    # Validate the treatment flag.
    if not df["pricing_treatment_flag"].isin([0, 1]).all():
        raise ValueError(
            "pricing_treatment_flag must contain only 0 or 1."
        )

    # Calculate treated and control revenue.
    df["treated_revenue"] = (
        df["revenue"] * df["pricing_treatment_flag"]
    )

    df["control_revenue"] = (
        df["revenue"] * (1 - df["pricing_treatment_flag"])
    )

    df["treated_transaction"] = (
        df["pricing_treatment_flag"].astype(int)
    )

    return df


def _aggregate_by_period(
    df: pd.DataFrame,
    group_columns: list[str],
) -> pd.DataFrame:
    """Aggregate transactions using the specified grouping columns."""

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
            treated_transaction_count=("treated_transaction", "sum"),
            treated_revenue=("treated_revenue", "sum"),
            control_revenue=("control_revenue", "sum"),
        )
    )

    # Round monetary metrics.
    monetary_columns = [
        "total_revenue",
        "average_revenue",
        "average_selling_price",
        "treated_revenue",
        "control_revenue",
    ]

    grouped[monetary_columns] = (
        grouped[monetary_columns].round(2)
    )

    grouped["average_demand_index"] = (
        grouped["average_demand_index"].round(4)
    )

    # Convert count columns to integers.
    count_columns = [
        "transaction_count",
        "total_units",
        "treated_transaction_count",
    ]

    for column in count_columns:
        grouped[column] = grouped[column].astype(int)

    return (
        grouped.sort_values(group_columns)
        .reset_index(drop=True)
    )


def aggregate_daily(df: pd.DataFrame) -> pd.DataFrame:
    """Create one record per date and region."""

    prepared = prepare_transactions(df)

    return _aggregate_by_period(
        prepared,
        [
            "transaction_date",
            "region_id",
            "region_name",
        ],
    )


def aggregate_weekly(df: pd.DataFrame) -> pd.DataFrame:
    """Create one record per week and region; weeks start Monday."""

    prepared = prepare_transactions(df)

    prepared["week_start"] = (
        prepared["transaction_date"]
        - pd.to_timedelta(
            prepared["transaction_date"].dt.weekday,
            unit="D",
        )
    )

    return _aggregate_by_period(
        prepared,
        [
            "week_start",
            "region_id",
            "region_name",
        ],
    )


def aggregate_transactions(
    df: pd.DataFrame,
    frequency: str = "daily",
) -> pd.DataFrame:
    """Aggregate transactions using the requested time frequency."""

    if not isinstance(frequency, str):
        raise TypeError("frequency must be a string.")

    frequency = frequency.strip().lower()

    if frequency == "daily":
        return aggregate_daily(df)

    if frequency == "weekly":
        return aggregate_weekly(df)

    raise ValueError(
        f"Unsupported aggregation frequency: {frequency}"
    )


def validate_aggregation(
    original: pd.DataFrame,
    aggregated: pd.DataFrame,
) -> None:
    """Validate transaction counts, units, and revenue."""

    if aggregated.empty:
        raise ValueError("The aggregated dataset is empty.")

    required_columns = [
        "transaction_count",
        "total_units",
        "total_revenue",
    ]

    missing_columns = [
        column
        for column in required_columns
        if column not in aggregated.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Missing aggregated columns: {missing_columns}"
        )

    original_count = len(original)
    aggregated_count = aggregated["transaction_count"].sum()

    if original_count != aggregated_count:
        raise ValueError(
            f"Transaction count mismatch: "
            f"{original_count} != {aggregated_count}"
        )

    original_units = original["units"].sum()
    aggregated_units = aggregated["total_units"].sum()

    if not np.isclose(
        original_units,
        aggregated_units,
        atol=1e-8,
    ):
        raise ValueError(
            f"Units mismatch: {original_units} != {aggregated_units}"
        )

    original_revenue = original["revenue"].sum()
    aggregated_revenue = aggregated["total_revenue"].sum()

    if not np.isclose(
        original_revenue,
        aggregated_revenue,
        atol=0.02,
    ):
        raise ValueError(
            f"Revenue mismatch: "
            f"{original_revenue} != {aggregated_revenue}"
        )


def aggregate_daily_by_region_product(
    df: pd.DataFrame,
) -> pd.DataFrame:
    """
    Aggregate transactions by date, region, and product.

    Each output row represents one unique combination of:
    transaction_date + region_id + product_id.
    """

    if not isinstance(df, pd.DataFrame):
        raise TypeError("Input must be a pandas DataFrame.")

    if df.empty:
        raise ValueError("The transaction dataset is empty.")

    # Validate product columns.
    missing_product_columns = [
        column
        for column in PRODUCT_REQUIRED_COLUMNS
        if column not in df.columns
    ]

    if missing_product_columns:
        raise ValueError(
            f"Missing required columns: {missing_product_columns}"
        )

    # Reuse the existing transaction preparation function.
    prepared = prepare_transactions(df)

    # Validate product information.
    product_columns = [
        "product_id",
        "product_name",
        "category",
    ]

    if prepared[product_columns].isna().any().any():
        raise ValueError(
            "Missing product identifiers or descriptions were found."
        )

    # Ensure product IDs have consistent descriptions.
    product_description_counts = (
        prepared.groupby("product_id")[
            ["product_name", "category"]
        ].nunique()
    )

    if (product_description_counts > 1).any().any():
        raise ValueError(
            "A product_id has inconsistent product names or categories."
        )

    # Define the aggregation grain.
    group_columns = [
        "transaction_date",
        "region_id",
        "product_id",
    ]

    aggregated = (
        prepared.groupby(
            group_columns,
            as_index=False,
            sort=True,
            dropna=False,
        )
        .agg(
            region_name=("region_name", "first"),
            product_name=("product_name", "first"),
            category=("category", "first"),
            transaction_count=("transaction_id", "count"),
            total_units=("units", "sum"),
            total_revenue=("revenue", "sum"),
            average_revenue=("revenue", "mean"),
            average_selling_price=("selling_price", "mean"),
            average_demand_index=("demand_index", "mean"),
            treated_transaction_count=("treated_transaction", "sum"),
            treated_revenue=("treated_revenue", "sum"),
            control_revenue=("control_revenue", "sum"),
        )
    )

    # Calculate control transaction count.
    aggregated["control_transaction_count"] = (
        aggregated["transaction_count"]
        - aggregated["treated_transaction_count"]
    )

    # Convert count columns to integers.
    count_columns = [
        "transaction_count",
        "total_units",
        "treated_transaction_count",
        "control_transaction_count",
    ]

    for column in count_columns:
        aggregated[column] = aggregated[column].astype(int)

    # Round monetary metrics.
    monetary_columns = [
        "total_revenue",
        "average_revenue",
        "average_selling_price",
        "treated_revenue",
        "control_revenue",
    ]

    aggregated[monetary_columns] = (
        aggregated[monetary_columns].round(2)
    )

    aggregated["average_demand_index"] = (
        aggregated["average_demand_index"].round(4)
    )

    aggregated = (
        aggregated.sort_values(group_columns)
        .reset_index(drop=True)
    )

    # Validate unique aggregation keys.
    if aggregated.duplicated(group_columns).any():
        raise ValueError(
            "Duplicate date-region-product combinations found."
        )

    # Validate transaction counts.
    if int(aggregated["transaction_count"].sum()) != len(prepared):
        raise ValueError("Transaction count validation failed.")

    # Validate total units.
    if not np.isclose(
        aggregated["total_units"].sum(),
        prepared["units"].sum(),
        atol=1e-8,
    ):
        raise ValueError("Total units validation failed.")

    # Validate total revenue.
    if not np.isclose(
        aggregated["total_revenue"].sum(),
        prepared["revenue"].sum(),
        atol=0.02,
    ):
        raise ValueError("Total revenue validation failed.")

    # Validate treated and control transaction counts.
    reconciled_counts = (
        aggregated["treated_transaction_count"]
        + aggregated["control_transaction_count"]
    )

    if not reconciled_counts.equals(
        aggregated["transaction_count"]
    ):
        raise ValueError(
            "Treated/control transaction counts do not reconcile."
        )

    # Validate treated and control revenue.
    reconciled_revenue = (
        aggregated["treated_revenue"]
        + aggregated["control_revenue"]
    ).round(2)

    if not np.allclose(
        reconciled_revenue,
        aggregated["total_revenue"].round(2),
        atol=0.01,
    ):
        raise ValueError(
            "Treated/control revenue does not reconcile."
        )

    return aggregated

