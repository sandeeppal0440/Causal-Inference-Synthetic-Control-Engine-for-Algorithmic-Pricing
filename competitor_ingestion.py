from pathlib import Path
import pandas as pd

import competitor_ingestion


# ============================================================
# 1. PROJECT PATHS
# ============================================================

PROJECT_ROOT = Path(__file__).resolve().parents[1]

RAW_FILE = PROJECT_ROOT / "data" / "raw" / "competitor_pricing.csv"

OUTPUT_DIR = PROJECT_ROOT / "outputs"
REPORT_DIR = PROJECT_ROOT / "reports"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
REPORT_DIR.mkdir(parents=True, exist_ok=True)

OUTPUT_FILE = OUTPUT_DIR / "day1_competitor_pricing_ingested.csv"
REPORT_FILE = REPORT_DIR / "day1_competitor_ingestion_summary.csv"


# ============================================================
# 2. LOAD DATA
# ============================================================

def load_competitor_data(file_path):
    """
    Load competitor pricing telemetry from CSV.
    """

    print("\nLoading competitor pricing dataset...")

    df = pd.read_csv("C:\\Users\\sande\\Downloads\\Casual_pricing\\shared_data\\competitor_pricing.csv")

    print("Dataset loaded successfully.")
    print(f"Rows    : {df.shape[0]}")
    print(f"Columns : {df.shape[1]}")

    return df


# ============================================================
# 3. STANDARDIZE COLUMN NAMES
# ============================================================

def standardize_column_names(df):
    """
    Standardize column names to lower-case snake_case.
    """

    df = df.copy()

    df.columns = (
        df.columns
        .str.strip()
        .str.lower()
        .str.replace(" ", "_")
        .str.replace("-", "_")
    )

    return df


# ============================================================
# 4. VALIDATE EXPECTED COLUMNS
# ============================================================

def validate_schema(df):
    """
    Check whether expected competitor-pricing columns are available.
    """

    required_columns = [
        "quote_id",
        "quote_date",
        "hour_bucket",
        "region_id",
        "region_name",
        "product_id",
        "product_name",
        "competitor_id",
        "competitor_price",
        "competitor_discount_pct",
        "competitor_stock_status",
        "competitor_promo_flag",
        "scrape_source"
    ]

    missing_columns = [
        column
        for column in required_columns
        if column not in df.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Required columns missing: {missing_columns}"
        )

    print("\nSchema validation passed.")
    print("All required columns are available.")


# ============================================================
# 5. STANDARDIZE TEXT FIELDS
# ============================================================

def standardize_text_fields(df):
    """
    Standardize important categorical and ID columns.
    """

    df = df.copy()

    text_columns = [
        "quote_id",
        "region_id",
        "region_name",
        "product_id",
        "product_name",
        "competitor_id",
        "competitor_stock_status",
        "scrape_source"
    ]

    for column in text_columns:
        df[column] = df[column].astype("string").str.strip()

    # IDs are standardized to upper case
    df["quote_id"] = df["quote_id"].str.upper()
    df["region_id"] = df["region_id"].str.upper()
    df["product_id"] = df["product_id"].str.upper()
    df["competitor_id"] = df["competitor_id"].str.upper()

    # Human-readable text
    df["region_name"] = df["region_name"].str.title()
    df["product_name"] = df["product_name"].str.title()
    df["competitor_stock_status"] = (
        df["competitor_stock_status"]
        .str.title()
    )

    return df


# ============================================================
# 6. STANDARDIZE DATE AND TIME
# ============================================================

def standardize_datetime(df):
    """
    Convert quote date and time fields into consistent format.
    """

    df = df.copy()

    df["quote_date"] = pd.to_datetime(
        df["quote_date"],
        errors="coerce"
    )

    df["hour_bucket"] = (
        df["hour_bucket"]
        .astype("string")
        .str.strip()
    )

    # Combine quote_date and hour_bucket
    df["quote_timestamp"] = pd.to_datetime(
        df["quote_date"].dt.strftime("%Y-%m-%d")
        + " "
        + df["hour_bucket"],
        errors="coerce"
    )

    return df


# ============================================================
# 7. STANDARDIZE NUMERIC FIELDS
# ============================================================

def standardize_numeric_fields(df):
    """
    Convert pricing variables to numeric formats.
    """

    df = df.copy()

    numeric_columns = [
        "competitor_price",
        "competitor_discount_pct",
        "competitor_promo_flag"
    ]

    for column in numeric_columns:
        df[column] = pd.to_numeric(
            df[column],
            errors="coerce"
        )

    # Use nullable integer for binary promotion flag
    df["competitor_promo_flag"] = (
        df["competitor_promo_flag"]
        .astype("Int64")
    )

    return df


# ============================================================
# 8. ADD BASIC VALIDATION FLAGS
# ============================================================

def create_validation_flags(df):
    """
    Add flags only.

    Day 1 identifies issues but does not remove/fix every issue.
    """

    df = df.copy()

    # Duplicate quote IDs
    df["duplicate_quote_id_flag"] = (
        df.duplicated(
            subset=["quote_id"],
            keep=False
        ).astype(int)
    )

    # Complete duplicated rows
    original_columns = [
        "quote_id",
        "quote_date",
        "hour_bucket",
        "region_id",
        "region_name",
        "product_id",
        "product_name",
        "competitor_id",
        "competitor_price",
        "competitor_discount_pct",
        "competitor_stock_status",
        "competitor_promo_flag",
        "scrape_source"
    ]

    df["duplicate_row_flag"] = (
        df.duplicated(
            subset=original_columns,
            keep=False
        ).astype(int)
    )

    # Missing price
    df["missing_price_flag"] = (
        df["competitor_price"]
        .isna()
        .astype(int)
    )

    # Invalid/non-positive competitor price
    df["invalid_price_flag"] = (
        (
            df["competitor_price"].notna()
            & (df["competitor_price"] <= 0)
        )
        .astype(int)
    )

    # Invalid date/timestamp
    df["invalid_date_flag"] = (
        df["quote_date"]
        .isna()
        .astype(int)
    )

    df["invalid_timestamp_flag"] = (
        df["quote_timestamp"]
        .isna()
        .astype(int)
    )

    return df


# ============================================================
# 9. DATASET INSPECTION
# ============================================================

def inspect_dataset(df):
    """
    Print important Day-1 dataset information.
    """

    print("\n========================================")
    print("DATASET OVERVIEW")
    print("========================================")

    print("\nFirst 5 rows:")
    print(df.head())

    print("\nDataset shape:")
    print(df.shape)

    print("\nColumn names:")
    print(df.columns.tolist())

    print("\nData types:")
    print(df.dtypes)

    print("\nMissing values:")
    print(df.isnull().sum())

    print("\nUnique regions:")
    print(df["region_id"].nunique())

    print("\nRegions:")
    print(
        df[
            ["region_id", "region_name"]
        ]
        .drop_duplicates()
        .sort_values("region_id")
    )

    print("\nUnique products:")
    print(df["product_id"].nunique())

    print("\nUnique competitors:")
    print(df["competitor_id"].unique())

    print("\nDate range:")
    print(
        df["quote_date"].min(),
        "to",
        df["quote_date"].max()
    )

    print("\nCompetitor price statistics:")
    print(df["competitor_price"].describe())


# ============================================================
# 10. CREATE INGESTION SUMMARY
# ============================================================

def create_ingestion_summary(df):
    """
    Generate Day-1 ingestion summary.
    """

    summary = {
        "total_rows": len(df),

        "total_columns": len(df.columns),

        "unique_quote_ids":
            df["quote_id"].nunique(),

        "unique_regions":
            df["region_id"].nunique(),

        "unique_products":
            df["product_id"].nunique(),

        "unique_competitors":
            df["competitor_id"].nunique(),

        "minimum_date":
            df["quote_date"].min(),

        "maximum_date":
            df["quote_date"].max(),

        "missing_competitor_price":
            df["competitor_price"].isna().sum(),

        "duplicate_quote_ids":
            df["duplicate_quote_id_flag"].sum(),

        "duplicate_rows":
            df["duplicate_row_flag"].sum(),

        "invalid_prices":
            df["invalid_price_flag"].sum(),

        "invalid_dates":
            df["invalid_date_flag"].sum(),

        "invalid_timestamps":
            df["invalid_timestamp_flag"].sum()
    }

    summary_df = pd.DataFrame(
        list(summary.items()),
        columns=["metric", "value"]
    )

    return summary_df


# ============================================================
# 11. MAIN PIPELINE
# ============================================================

def main():

    # Load
    df = load_competitor_data(RAW_FILE)

    # Standardize column names
    df = standardize_column_names(df)

    # Schema validation
    validate_schema(df)

    # Standardize fields
    df = standardize_text_fields(df)

    df = standardize_datetime(df)

    df = standardize_numeric_fields(df)

    # Add validation flags
    df = create_validation_flags(df)

    # Sort dataset
    df = df.sort_values(
        by=[
            "quote_timestamp",
            "region_id",
            "product_id",
            "competitor_id"
        ],
        na_position="last"
    ).reset_index(drop=True)

    # Inspect
    inspect_dataset(df)

    # Create summary
    summary_df = create_ingestion_summary(df)

    print("\n========================================")
    print("DAY 1 INGESTION SUMMARY")
    print("========================================")

    print(summary_df)

    # Save standardized dataset
    df.to_csv(
        OUTPUT_FILE,
        index=False
    )

    # Save ingestion report
    summary_df.to_csv(
        REPORT_FILE,
        index=False
    )

    print("\nFiles created successfully:")

    print(OUTPUT_FILE)
    print(REPORT_FILE)


# ============================================================
# RUN SCRIPT
# ============================================================

if __name__ == "__main__":
    main()

# ============================================================
# DAY 1 INGESTION PIPELINE COMPLETE
# ============================================================

from pathlib import Path
import pandas as pd

import competitor_ingestion


# ============================================================
# 1. PROJECT PATHS
# ============================================================

PROJECT_ROOT = Path(__file__).resolve().parents[1]

RAW_FILE = PROJECT_ROOT / "data" / "raw" / "competitor_pricing.csv"

OUTPUT_DIR = PROJECT_ROOT / "outputs"
REPORT_DIR = PROJECT_ROOT / "reports"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
REPORT_DIR.mkdir(parents=True, exist_ok=True)

OUTPUT_FILE = OUTPUT_DIR / "day1_competitor_pricing_ingested.csv"
REPORT_FILE = REPORT_DIR / "day1_competitor_ingestion_summary.csv"


# ============================================================
# 2. LOAD DATA
# ============================================================

def load_competitor_data(file_path):
    """
    Load competitor pricing telemetry from CSV.
    """

    print("\nLoading competitor pricing dataset...")

    df = pd.read_csv("C:\\Users\\sande\\Downloads\\Casual_pricing\\shared_data\\competitor_pricing.csv")

    print("Dataset loaded successfully.")
    print(f"Rows    : {df.shape[0]}")
    print(f"Columns : {df.shape[1]}")

    return df


# ============================================================
# 3. STANDARDIZE COLUMN NAMES
# ============================================================

def standardize_column_names(df):
    """
    Standardize column names to lower-case snake_case.
    """

    df = df.copy()

    df.columns = (
        df.columns
        .str.strip()
        .str.lower()
        .str.replace(" ", "_")
        .str.replace("-", "_")
    )

    return df


# ============================================================
# 4. VALIDATE EXPECTED COLUMNS
# ============================================================

def validate_schema(df):
    """
    Check whether expected competitor-pricing columns are available.
    """

    required_columns = [
        "quote_id",
        "quote_date",
        "hour_bucket",
        "region_id",
        "region_name",
        "product_id",
        "product_name",
        "competitor_id",
        "competitor_price",
        "competitor_discount_pct",
        "competitor_stock_status",
        "competitor_promo_flag",
        "scrape_source"
    ]

    missing_columns = [
        column
        for column in required_columns
        if column not in df.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Required columns missing: {missing_columns}"
        )

    print("\nSchema validation passed.")
    print("All required columns are available.")


# ============================================================
# 5. STANDARDIZE TEXT FIELDS
# ============================================================

def standardize_text_fields(df):
    """
    Standardize important categorical and ID columns.
    """

    df = df.copy()

    text_columns = [
        "quote_id",
        "region_id",
        "region_name",
        "product_id",
        "product_name",
        "competitor_id",
        "competitor_stock_status",
        "scrape_source"
    ]

    for column in text_columns:
        df[column] = df[column].astype("string").str.strip()

    # IDs are standardized to upper case
    df["quote_id"] = df["quote_id"].str.upper()
    df["region_id"] = df["region_id"].str.upper()
    df["product_id"] = df["product_id"].str.upper()
    df["competitor_id"] = df["competitor_id"].str.upper()

    # Human-readable text
    df["region_name"] = df["region_name"].str.title()
    df["product_name"] = df["product_name"].str.title()
    df["competitor_stock_status"] = (
        df["competitor_stock_status"]
        .str.title()
    )

    return df


# ============================================================
# 6. STANDARDIZE DATE AND TIME
# ============================================================

def standardize_datetime(df):
    """
    Convert quote date and time fields into consistent format.
    """

    df = df.copy()

    df["quote_date"] = pd.to_datetime(
        df["quote_date"],
        errors="coerce"
    )

    df["hour_bucket"] = (
        df["hour_bucket"]
        .astype("string")
        .str.strip()
    )

    # Combine quote_date and hour_bucket
    df["quote_timestamp"] = pd.to_datetime(
        df["quote_date"].dt.strftime("%Y-%m-%d")
        + " "
        + df["hour_bucket"],
        errors="coerce"
    )

    return df


# ============================================================
# 7. STANDARDIZE NUMERIC FIELDS
# ============================================================

def standardize_numeric_fields(df):
    """
    Convert pricing variables to numeric formats.
    """

    df = df.copy()

    numeric_columns = [
        "competitor_price",
        "competitor_discount_pct",
        "competitor_promo_flag"
    ]

    for column in numeric_columns:
        df[column] = pd.to_numeric(
            df[column],
            errors="coerce"
        )

    # Use nullable integer for binary promotion flag
    df["competitor_promo_flag"] = (
        df["competitor_promo_flag"]
        .astype("Int64")
    )

    return df


# ============================================================
# 8. ADD BASIC VALIDATION FLAGS
# ============================================================

def create_validation_flags(df):
    """
    Add flags only.

    Day 1 identifies issues but does not remove/fix every issue.
    """

    df = df.copy()

    # Duplicate quote IDs
    df["duplicate_quote_id_flag"] = (
        df.duplicated(
            subset=["quote_id"],
            keep=False
        ).astype(int)
    )

    # Complete duplicated rows
    original_columns = [
        "quote_id",
        "quote_date",
        "hour_bucket",
        "region_id",
        "region_name",
        "product_id",
        "product_name",
        "competitor_id",
        "competitor_price",
        "competitor_discount_pct",
        "competitor_stock_status",
        "competitor_promo_flag",
        "scrape_source"
    ]

    df["duplicate_row_flag"] = (
        df.duplicated(
            subset=original_columns,
            keep=False
        ).astype(int)
    )

    # Missing price
    df["missing_price_flag"] = (
        df["competitor_price"]
        .isna()
        .astype(int)
    )

    # Invalid/non-positive competitor price
    df["invalid_price_flag"] = (
        (
            df["competitor_price"].notna()
            & (df["competitor_price"] <= 0)
        )
        .astype(int)
    )

    # Invalid date/timestamp
    df["invalid_date_flag"] = (
        df["quote_date"]
        .isna()
        .astype(int)
    )

    df["invalid_timestamp_flag"] = (
        df["quote_timestamp"]
        .isna()
        .astype(int)
    )

    return df


# ============================================================
# 9. DATASET INSPECTION
# ============================================================

def inspect_dataset(df):
    """
    Print important Day-1 dataset information.
    """

    print("\n========================================")
    print("DATASET OVERVIEW")
    print("========================================")

    print("\nFirst 5 rows:")
    print(df.head())

    print("\nDataset shape:")
    print(df.shape)

    print("\nColumn names:")
    print(df.columns.tolist())

    print("\nData types:")
    print(df.dtypes)

    print("\nMissing values:")
    print(df.isnull().sum())

    print("\nUnique regions:")
    print(df["region_id"].nunique())

    print("\nRegions:")
    print(
        df[
            ["region_id", "region_name"]
        ]
        .drop_duplicates()
        .sort_values("region_id")
    )

    print("\nUnique products:")
    print(df["product_id"].nunique())

    print("\nUnique competitors:")
    print(df["competitor_id"].unique())

    print("\nDate range:")
    print(
        df["quote_date"].min(),
        "to",
        df["quote_date"].max()
    )

    print("\nCompetitor price statistics:")
    print(df["competitor_price"].describe())


# ============================================================
# 10. CREATE INGESTION SUMMARY
# ============================================================

def create_ingestion_summary(df):
    """
    Generate Day-1 ingestion summary.
    """

    summary = {
        "total_rows": len(df),

        "total_columns": len(df.columns),

        "unique_quote_ids":
            df["quote_id"].nunique(),

        "unique_regions":
            df["region_id"].nunique(),

        "unique_products":
            df["product_id"].nunique(),

        "unique_competitors":
            df["competitor_id"].nunique(),

        "minimum_date":
            df["quote_date"].min(),

        "maximum_date":
            df["quote_date"].max(),

        "missing_competitor_price":
            df["competitor_price"].isna().sum(),

        "duplicate_quote_ids":
            df["duplicate_quote_id_flag"].sum(),

        "duplicate_rows":
            df["duplicate_row_flag"].sum(),

        "invalid_prices":
            df["invalid_price_flag"].sum(),

        "invalid_dates":
            df["invalid_date_flag"].sum(),

        "invalid_timestamps":
            df["invalid_timestamp_flag"].sum()
    }

    summary_df = pd.DataFrame(
        list(summary.items()),
        columns=["metric", "value"]
    )

    return summary_df


# ============================================================
# 11. MAIN PIPELINE
# ============================================================

def main():

    # Load
    df = load_competitor_data(RAW_FILE)

    # Standardize column names
    df = standardize_column_names(df)

    # Schema validation
    validate_schema(df)

    # Standardize fields
    df = standardize_text_fields(df)

    df = standardize_datetime(df)

    df = standardize_numeric_fields(df)

    # Add validation flags
    df = create_validation_flags(df)

    # Sort dataset
    df = df.sort_values(
        by=[
            "quote_timestamp",
            "region_id",
            "product_id",
            "competitor_id"
        ],
        na_position="last"
    ).reset_index(drop=True)

    # Inspect
    inspect_dataset(df)

    # Create summary
    summary_df = create_ingestion_summary(df)

    print("\n========================================")
    print("DAY 1 INGESTION SUMMARY")
    print("========================================")

    print(summary_df)

    # Save standardized dataset
    df.to_csv(
        OUTPUT_FILE,
        index=False
    )

    # Save ingestion report
    summary_df.to_csv(
        REPORT_FILE,
        index=False
    )

    print("\nFiles created successfully:")

    print(OUTPUT_FILE)
    print(REPORT_FILE)


# ============================================================
# RUN SCRIPT
# ============================================================

if __name__ == "__main__":
    main()