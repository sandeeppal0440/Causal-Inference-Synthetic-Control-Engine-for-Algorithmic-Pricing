from pathlib import Path
import sys

import pandas as pd


# Locate the project root
PROJECT_ROOT = Path(__file__).resolve().parents[1]

# Allow imports from the src directory
sys.path.insert(0, str(PROJECT_ROOT))

from src.data_aggregation.aggregation import (
    prepare_transactions,
    aggregate_daily,
    aggregate_weekly,
    validate_aggregation,
)


# Input and output paths
INPUT_FILE = (
    PROJECT_ROOT
    / "data"
    / "processed"
    / "regional_transactions_cleaned.csv"
)

DAILY_OUTPUT_FILE = (
    PROJECT_ROOT
    / "data"
    / "processed"
    / "regional_daily_aggregated.csv"
)

WEEKLY_OUTPUT_FILE = (
    PROJECT_ROOT
    / "data"
    / "processed"
    / "regional_weekly_aggregated.csv"
)


def main():
    print("=" * 60)
    print("DAY 2: TRANSACTION AGGREGATION")
    print("=" * 60)

    # Step 1: Check whether the input dataset exists
    if not INPUT_FILE.exists():
        raise FileNotFoundError(
            f"Cleaned dataset not found: {INPUT_FILE}\n"
            "Run the Day 1 ingestion script first."
        )

    # Step 2: Load the cleaned transaction dataset
    print("\nStep 1: Loading cleaned transaction data...")

    raw_df = pd.read_csv(INPUT_FILE)

    print(f"Input file: {INPUT_FILE.name}")
    print(f"Original transaction count: {len(raw_df):,}")

    # Step 3: Prepare and validate the transactions
    print("\nStep 2: Preparing transaction data...")

    df = prepare_transactions(raw_df)

    print("Date conversion: successful")
    print("Required-column validation: successful")
    print("Transaction ID validation: successful")

    # Step 4: Generate daily aggregation
    print("\nStep 3: Generating daily aggregation...")

    daily_df = aggregate_daily(df)

    validate_aggregation(df, daily_df)

    # Step 5: Generate weekly aggregation
    print("\nStep 4: Generating weekly aggregation...")

    weekly_df = aggregate_weekly(df)

    validate_aggregation(df, weekly_df)

    # Step 6: Create the output directory if necessary
    DAILY_OUTPUT_FILE.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    # Step 7: Save both aggregated datasets
    daily_df.to_csv(
        DAILY_OUTPUT_FILE,
        index=False,
        date_format="%Y-%m-%d",
    )

    weekly_df.to_csv(
        WEEKLY_OUTPUT_FILE,
        index=False,
        date_format="%Y-%m-%d",
    )

    # Step 8: Print the final results
    print("\n" + "=" * 60)
    print("AGGREGATION COMPLETED SUCCESSFULLY")
    print("=" * 60)

    print(f"\nOriginal transactions: {len(df):,}")

    print(
        f"Daily aggregated records: {len(daily_df):,}"
    )

    print(
        f"Weekly aggregated records: {len(weekly_df):,}"
    )

    print(
        "\nDaily dataset saved to:\n"
        f"{DAILY_OUTPUT_FILE}"
    )

    print(
        "\nWeekly dataset saved to:\n"
        f"{WEEKLY_OUTPUT_FILE}"
    )

    print("\nValidation results:")

    print(
        "Daily transaction count:",
        int(daily_df["transaction_count"].sum()),
    )

    print(
        "Weekly transaction count:",
        int(weekly_df["transaction_count"].sum()),
    )

    print(
        "Original total revenue:",
        round(df["revenue"].sum(), 2),
    )

    print(
        "Daily total revenue:",
        round(daily_df["total_revenue"].sum(), 2),
    )

    print(
        "Weekly total revenue:",
        round(weekly_df["total_revenue"].sum(), 2),
    )

    print("\nAll aggregation validations passed.")


if __name__ == "__main__":
    main()