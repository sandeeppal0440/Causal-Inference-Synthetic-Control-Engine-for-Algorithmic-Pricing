
from pathlib import Path
import sys

import pandas as pd


# --------------------------------------------------
# Project configuration
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[1]

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


from src.data_ingestion.ingestion import (
    load_transactions,
    validate_transactions,
)


# --------------------------------------------------
# Input and output paths
# --------------------------------------------------

INPUT_FILE = (
    PROJECT_ROOT
    / "data"
    / "raw"
    / "regional_transactions.csv"
)

OUTPUT_FILE = (
    PROJECT_ROOT
    / "data"
    / "processed"
    / "regional_transactions_cleaned.csv"
)


# --------------------------------------------------
# Data cleaning helpers
# --------------------------------------------------

def recover_region_names(df: pd.DataFrame):
    """Fill missing region names using known region mappings."""

    missing_before = int(df["region_name"].isna().sum())

    # Build a mapping from region IDs to their most common
    # known region names.
    known_regions = df.dropna(
        subset=["region_id", "region_name"]
    )

    region_mapping = (
        known_regions.groupby("region_id")["region_name"]
        .agg(lambda values: values.mode().iloc[0])
        .to_dict()
    )

    df["region_name"] = df["region_name"].fillna(
        df["region_id"].map(region_mapping)
    )

    recovered = missing_before - int(
        df["region_name"].isna().sum()
    )

    return df, recovered


# --------------------------------------------------
# Main ingestion pipeline
# --------------------------------------------------

def main():
    """Load, clean, validate, and save transaction data."""

    print("=" * 60)
    print("TRANSACTION DATA INGESTION")
    print("=" * 60)

    # Step 1: Check the input file.
    print("\nStep 1: Checking the raw dataset...")

    if not INPUT_FILE.is_file():
        raise FileNotFoundError(
            f"Raw dataset not found:\n{INPUT_FILE}\n"
            "Place regional_transactions.csv in data/raw/."
        )

    print(f"Input file: {INPUT_FILE}")

    # Step 2: Load and validate the raw dataset schema.
    print("\nStep 2: Loading transaction data...")

    df = load_transactions(INPUT_FILE)

    print(f"Records loaded: {len(df):,}")
    print(f"Columns loaded: {len(df.columns):,}")

    # Step 3: Display initial data-quality information.
    print("\nStep 3: Inspecting data quality...")

    print("\nMissing values by column:")
    print(df.isna().sum().to_string())

    if "transaction_id" not in df.columns:
        raise ValueError(
            "The dataset does not contain transaction_id."
        )

    initial_duplicate_ids = int(
        df["transaction_id"].duplicated().sum()
    )

    print(
        "\nDuplicate transaction IDs before cleaning:",
        initial_duplicate_ids,
    )

    original_count = len(df)

    # Step 4: Remove exact duplicate records.
    print("\nStep 4: Removing exact duplicate rows...")

    df = df.drop_duplicates().copy()

    duplicates_removed = original_count - len(df)

    print(f"Exact duplicate rows removed: {duplicates_removed}")

    # Step 5: Reject conflicting transaction IDs.
    print("\nStep 5: Checking transaction ID uniqueness...")

    if df["transaction_id"].isna().any():
        raise ValueError(
            "Missing transaction IDs were found. "
            "Inspect the raw dataset before continuing."
        )

    if df["transaction_id"].duplicated().any():
        duplicate_ids = (
            df.loc[
                df["transaction_id"].duplicated(keep=False),
                "transaction_id",
            ]
            .unique()
            .tolist()
        )

        raise ValueError(
            "Conflicting records share transaction IDs. "
            f"Example duplicate IDs: {duplicate_ids[:10]}"
        )

    print("Transaction IDs are unique.")

    # Step 6: Recover missing region names.
    print("\nStep 6: Recovering missing region names...")

    required_region_columns = {"region_id", "region_name"}

    if not required_region_columns.issubset(df.columns):
        raise ValueError(
            "The dataset must contain region_id and region_name."
        )

    df, regions_recovered = recover_region_names(df)

    print(f"Region names recovered: {regions_recovered}")

    # Step 7: Remove records with missing or invalid prices.
    print("\nStep 7: Cleaning selling prices...")

    if "selling_price" not in df.columns:
        raise ValueError(
            "The dataset does not contain selling_price."
        )

    df["selling_price"] = pd.to_numeric(
        df["selling_price"],
        errors="coerce",
    )

    invalid_price_mask = (
        df["selling_price"].isna()
        | ~df["selling_price"].map(
            lambda value: pd.notna(value)
            and abs(value) != float("inf")
        )
        | (df["selling_price"] < 0)
    )

    invalid_prices_removed = int(invalid_price_mask.sum())

    df = df.loc[~invalid_price_mask].copy()

    print(
        "Records removed due to missing, invalid, "
        f"or negative selling prices: {invalid_prices_removed}"
    )

    # Step 8: Remove records with invalid units.
    print("\nStep 8: Cleaning transaction units...")

    if "units" not in df.columns:
        raise ValueError(
            "The dataset does not contain units."
        )

    df["units"] = pd.to_numeric(
        df["units"],
        errors="coerce",
    )

    invalid_units_mask = (
        df["units"].isna()
        | ~df["units"].map(
            lambda value: pd.notna(value)
            and abs(value) != float("inf")
        )
        | (df["units"] <= 0)
        | (df["units"] % 1 != 0)
    )

    invalid_units_removed = int(invalid_units_mask.sum())

    df = df.loc[~invalid_units_mask].copy()

    print(
        "Records removed due to missing, invalid, "
        f"or nonpositive units: {invalid_units_removed}"
    )

    # Step 9: Reject records that still have missing region names.
    print("\nStep 9: Checking region information...")

    missing_region_names = int(df["region_name"].isna().sum())

    if missing_region_names:
        raise ValueError(
            f"{missing_region_names} records still have missing "
            "region names after recovery. Inspect these records "
            "before continuing."
        )

    # Step 10: Validate the cleaned dataset.
    print("\nStep 10: Validating cleaned transactions...")

    validated_df = validate_transactions(df)

    if validated_df.empty:
        raise ValueError(
            "No valid transaction records remain after cleaning."
        )

    print("Transaction validation completed successfully.")

    # Step 11: Save the cleaned dataset.
    print("\nStep 11: Saving cleaned transaction data...")

    OUTPUT_FILE.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    validated_df.to_csv(
        OUTPUT_FILE,
        index=False,
    )

    # Step 12: Display the final summary.
    print("\n" + "=" * 60)
    print("INGESTION COMPLETED SUCCESSFULLY")
    print("=" * 60)

    print(f"\nOriginal records: {original_count:,}")
    print(f"Exact duplicate rows removed: {duplicates_removed:,}")
    print(f"Region names recovered: {regions_recovered:,}")
    print(f"Invalid prices removed: {invalid_prices_removed:,}")
    print(f"Invalid units removed: {invalid_units_removed:,}")
    print(f"Final validated records: {len(validated_df):,}")

    print(f"\nCleaned dataset saved to:\n{OUTPUT_FILE}")

    print("\nFinal missing-value summary:")
    print(validated_df.isna().sum().to_string())

    print("\nIngestion and validation completed successfully.")


if __name__ == "__main__":
    main()
