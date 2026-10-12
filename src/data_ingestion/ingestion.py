from pathlib import Path

import pandas as pd


REQUIRED_COLUMNS = [
    "transaction_id",
    "transaction_date",
    "order_hour",
    "region_id",
    "region_name",
    "product_id",
    "product_name",
    "category",
    "customer_segment",
    "units",
    "list_price",
    "selling_price",
    "discount_pct",
    "promotion_flag",
    "inventory_level",
    "demand_index",
    "dynamic_price_multiplier",
    "revenue",
    "pricing_treatment_flag",
    "treatment_phase",
    "channel",
]

NUMERIC_COLUMNS = [
    "order_hour",
    "units",
    "list_price",
    "selling_price",
    "discount_pct",
    "promotion_flag",
    "inventory_level",
    "demand_index",
    "dynamic_price_multiplier",
    "revenue",
    "pricing_treatment_flag",
]

TEXT_COLUMNS = [
    "transaction_id",
    "region_id",
    "region_name",
    "product_id",
    "product_name",
    "category",
    "customer_segment",
    "treatment_phase",
    "channel",
]


class TransactionIngestionError(Exception):
    """Raised when transaction ingestion fails."""


def load_transactions(file_path: str | Path) -> pd.DataFrame:
    """Load transaction records from a CSV file."""

    file_path = Path(file_path)

    if not file_path.exists():
        raise FileNotFoundError(
            f"Transaction dataset not found: {file_path}"
        )

    if not file_path.is_file():
        raise TransactionIngestionError(
            f"Expected a file, received: {file_path}"
        )

    try:
        df = pd.read_csv(file_path)
    except (pd.errors.ParserError, UnicodeDecodeError) as exc:
        raise TransactionIngestionError(
            f"Could not parse CSV file: {file_path}"
        ) from exc
    except OSError as exc:
        raise TransactionIngestionError(
            f"Could not read file: {file_path}"
        ) from exc

    # Normalize column names.
    df.columns = [
        str(column).strip().lower()
        for column in df.columns
    ]

    if df.empty:
        raise TransactionIngestionError(
            "The transaction dataset contains no records."
        )

    return df


def validate_transactions(df: pd.DataFrame) -> pd.DataFrame:
    """Validate the new transaction dataset's schema and integrity."""

    if not isinstance(df, pd.DataFrame):
        raise TypeError("Expected a pandas DataFrame.")

    df = df.copy()

    # Normalize column names.
    df.columns = [
        str(column).strip().lower()
        for column in df.columns
    ]

    # Check required columns.
    missing_columns = [
        column
        for column in REQUIRED_COLUMNS
        if column not in df.columns
    ]

    if missing_columns:
        raise TransactionIngestionError(
            f"Missing required columns: {missing_columns}"
        )

    if df.empty:
        raise TransactionIngestionError(
            "The transaction dataset contains no records."
        )

    # Validate transaction IDs.
    if df["transaction_id"].isna().any():
        raise TransactionIngestionError(
            "transaction_id contains missing values."
        )

    df["transaction_id"] = (
        df["transaction_id"].astype("string").str.strip()
    )

    if df["transaction_id"].eq("").any():
        raise TransactionIngestionError(
            "transaction_id contains empty values."
        )

    if df["transaction_id"].duplicated().any():
        raise TransactionIngestionError(
            "Duplicate transaction IDs were found."
        )

    # Validate required text fields.
    for column in TEXT_COLUMNS:
        if df[column].isna().any():
            raise TransactionIngestionError(
                f"{column} contains missing values."
            )

        df[column] = df[column].astype("string").str.strip()

        if df[column].eq("").any():
            raise TransactionIngestionError(
                f"{column} contains empty values."
            )

    # Validate dates.
    df["transaction_date"] = pd.to_datetime(
        df["transaction_date"],
        errors="coerce",
    )

    if df["transaction_date"].isna().any():
        raise TransactionIngestionError(
            "Invalid or missing transaction dates were found."
        )

    # Validate numeric fields.
    for column in NUMERIC_COLUMNS:
        df[column] = pd.to_numeric(
            df[column],
            errors="coerce",
        )

        if df[column].isna().any():
            raise TransactionIngestionError(
                f"{column} contains missing or invalid values."
            )

        if not df[column].map(
            lambda value: pd.notna(value) and abs(value) != float("inf")
        ).all():
            raise TransactionIngestionError(
                f"{column} contains non-finite values."
            )

    # Validate pricing and quantity.
    for column in ["list_price", "selling_price"]:
        if (df[column] <= 0).any():
            raise TransactionIngestionError(
                f"{column} must contain positive values."
            )

    if (df["units"] <= 0).any():
        raise TransactionIngestionError(
            "units must contain positive values."
        )

    if not (df["units"] % 1 == 0).all():
        raise TransactionIngestionError(
            "units must contain whole numbers."
        )

    if (df["revenue"] < 0).any():
        raise TransactionIngestionError(
            "revenue cannot be negative."
        )

    # Validate treatment flags.
    for column in ["promotion_flag", "pricing_treatment_flag"]:
        if not df[column].isin([0, 1]).all():
            raise TransactionIngestionError(
                f"{column} must contain only 0 or 1."
            )

    # Check the relationship between revenue, price, and units.
    expected_revenue = df["selling_price"] * df["units"]

    revenue_matches = (
        df["revenue"] - expected_revenue
    ).abs() <= 0.021

    if not revenue_matches.all():
        raise TransactionIngestionError(
            "Revenue does not match selling_price multiplied by units."
        )

    df["units"] = df["units"].astype("int64")

    return df


def ingest_transactions(
    file_path: str | Path,
) -> pd.DataFrame:
    """Load and validate regional transaction data."""

    df = load_transactions(file_path)
    return validate_transactions(df)