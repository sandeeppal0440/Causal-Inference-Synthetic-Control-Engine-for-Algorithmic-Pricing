from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.data_ingestion.ingestion import (
    load_transactions,
    validate_transactions,
)


def main():
    dataset_path = (
        PROJECT_ROOT
        / "data"
        / "raw"
        / "regional_transactions.csv"
    )

    df = load_transactions(dataset_path)

    print("\nTransaction dataset loaded successfully!")
    print("-" * 50)
    print(f"Total records: {len(df)}")
    print(f"Total columns: {len(df.columns)}")

    print("\nMissing values:")
    print(df.isnull().sum())

    print("\nDuplicate transaction IDs:")
    print(df["transaction_id"].duplicated().sum())

    print("\nPreparing the cleaned dataset...")

    original_count = len(df)

    # Remove exact duplicate rows.
    df = df.drop_duplicates().copy()
    duplicates_removed = original_count - len(df)

    # Stop if transaction IDs still conflict.
    if df["transaction_id"].duplicated().any():
        raise ValueError(
            "Conflicting records share transaction IDs. "
            "Inspect them before cleaning further."
        )

    # Fill missing region names using known region mappings.
    region_mapping = (
        df.dropna(subset=["region_name"])
        .groupby("region_id")["region_name"]
        .agg(lambda values: values.mode().iloc[0])
        .to_dict()
    )

    missing_regions_before = df["region_name"].isna().sum()

    df["region_name"] = df["region_name"].fillna(
        df["region_id"].map(region_mapping)
    )

    regions_filled = (
        missing_regions_before - df["region_name"].isna().sum()
    )

    # Remove records with missing selling prices.
    missing_prices_removed = df["selling_price"].isna().sum()
    df = df.dropna(subset=["selling_price"]).copy()

    # Remove records with invalid units.
    invalid_units_removed = int((df["units"] <= 0).sum())
    df = df[df["units"] > 0].copy()

    # Validate the cleaned dataset.
    validated_df = validate_transactions(df)

    # Save separately; leave the raw CSV unchanged.
    output_path = (
        PROJECT_ROOT
        / "data"
        / "processed"
        / "regional_transactions_cleaned.csv"
    )

    output_path.parent.mkdir(parents=True, exist_ok=True)
    validated_df.to_csv(output_path, index=False)

    print("\nCleaning and validation successful!")
    print("-" * 45)
    print(f"Original records: {original_count}")
    print(f"Exact duplicates removed: {duplicates_removed}")
    print(f"Region names recovered: {regions_filled}")
    print(f"Missing selling-price records removed: {missing_prices_removed}")
    print(f"Invalid-unit records removed: {invalid_units_removed}")
    print(f"Final validated records: {len(validated_df)}")
    print(f"\nCleaned dataset saved to:\n{output_path}")


if __name__ == "__main__":
    main()