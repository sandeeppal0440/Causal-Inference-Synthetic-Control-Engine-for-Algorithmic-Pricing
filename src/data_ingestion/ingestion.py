from pathlib import Path

import pandas as pd


REQUIRED_COLUMNS = [
    "transaction_id",
    "date",
    "region",
    "product",
    "price",
    "quantity",
    "revenue",
    "competitor_price",
]

NUMERIC_COLUMNS = [
    "price",
    "quantity",
    "revenue",
    "competitor_price",
]


class TransactionIngestionError(Exception):
    """Raised when transaction ingestion fails."""


def load_transactions(file_path: str | Path) -> pd.DataFrame:
    """
    Load transaction records from a CSV file.

    Parameters
    ----------
    file_path:
        Path to the source CSV file.

    Returns
    -------
    pandas.DataFrame
        Loaded transaction records.

    Raises
    ------
    FileNotFoundError
        If the CSV file does not exist.
    TransactionIngestionError
        If the CSV cannot be read or has no records.
    """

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


def validate_transactions(
    df: pd.DataFrame,
) -> pd.DataFrame:
    """
    Validate the transaction schema and basic data integrity.

    Returns the validated DataFrame without modifying the
    original input.
    """

    if not isinstance(df, pd.DataFrame):
        raise TypeError(
            "Expected a pandas DataFrame."
        )

    # Work on a copy to avoid modifying the caller's DataFrame.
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

    # Validate text columns.
    for column in ["region", "product"]:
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
    df["date"] = pd.to_datetime(
        df["date"],
        errors="coerce",
    )

    if df["date"].isna().any():
        raise TransactionIngestionError(
            "Invalid or missing transaction dates were found."
        )

    # Validate numeric columns.
    for column in NUMERIC_COLUMNS:
        df[column] = pd.to_numeric(
            df[column],
            errors="coerce",
        )

        if df[column].isna().any():
            raise TransactionIngestionError(
                f"{column} contains missing or invalid values."
            )

    # Validate numerical ranges.
    for column in ["price", "competitor_price"]:
        if (df[column] <= 0).any():
            raise TransactionIngestionError(
                f"{column} must contain positive values."
            )

    if (df["quantity"] <= 0).any():
        raise TransactionIngestionError(
            "quantity must contain positive values."
        )

    if not (df["quantity"] % 1 == 0).all():
        raise TransactionIngestionError(
            "quantity must contain whole numbers."
        )

    if (df["revenue"] < 0).any():
        raise TransactionIngestionError(
            "revenue cannot be negative."
        )

    # Verify that revenue matches price multiplied by quantity.
    expected_revenue = df["price"] * df["quantity"]

    revenue_matches = (
        df["revenue"] - expected_revenue
    ).abs() <= 0.011

    if not revenue_matches.all():
        raise TransactionIngestionError(
            "Revenue does not match price multiplied by quantity."
        )

    # Use integer dtype for transaction quantities.
    df["quantity"] = df["quantity"].astype("int64")

    return df


def ingest_transactions(
    file_path: str | Path,
) -> pd.DataFrame:
    """
    Load and validate regional transaction data.

    This is the main reusable ingestion entry point.
    """

    df = load_transactions(file_path)

    df = validate_transactions(df)

    return df