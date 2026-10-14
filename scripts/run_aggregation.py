
from pathlib import Path
import sys

import pandas as pd


# --------------------------------------------------
# Project configuration
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[1]

# Make the project root available for imports.
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


from src.data_aggregation.aggregation import (
    prepare_transactions,
    aggregate_transactions,
    validate_aggregation,
)


# --------------------------------------------------
# Input and output paths
# --------------------------------------------------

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


# --------------------------------------------------
# Main execution
# --------------------------------------------------

def main():
    """Load, validate, aggregate, and save transaction data."""

    print("=" * 60)
    print("TRANSACTION AGGREGATION")
    print("=" * 60)

    # Step 1: Verify that the input dataset exists.
    print("\nStep 1: Checking input dataset...")

    if not INPUT_FILE.is_file():
        raise FileNotFoundError(
            f"Cleaned dataset not found:\n{INPUT_FILE}\n"
            "Run the transaction ingestion script first."
        )

    print(f"Input file: {INPUT_FILE.name}")

    # Step 2: Load the cleaned transaction dataset.
    print("\nStep 2: Loading transaction data...")

    raw_df = pd.read_csv(INPUT_FILE)

    if raw_df.empty:
        raise ValueError(
            f"The input dataset is empty: {INPUT_FILE}"
        )

    print(f"Transactions loaded: {len(raw_df):,}")

    # Step 3: Prepare and validate the transactions.
    print("\nStep 3: Preparing transaction data...")

    transactions_df = prepare_transactions(raw_df)

    print("Transaction validation completed.")
    print("Date conversion completed.")
    print("Required-column validation completed.")

    # Step 4: Generate daily aggregation.
    print("\nStep 4: Generating daily aggregation...")

    daily_df = aggregate_transactions(
        transactions_df,
        frequency="daily",
    )

    validate_aggregation(
        transactions_df,
        daily_df,
    )

    print("Daily aggregation validated.")

    # Step 5: Generate weekly aggregation.
    print("\nStep 5: Generating weekly aggregation...")

    weekly_df = aggregate_transactions(
        transactions_df,
        frequency="weekly",
    )

    validate_aggregation(
        transactions_df,
        weekly_df,
    )

    print("Weekly aggregation validated.")

    # Step 6: Verify that aggregated totals reconcile.
    print("\nStep 6: Verifying aggregation totals...")

    original_count = len(transactions_df)

    daily_count = int(
        daily_df["transaction_count"].sum()
    )

    weekly_count = int(
        weekly_df["transaction_count"].sum()
    )

    original_units = transactions_df["units"].sum()

    daily_units = daily_df["total_units"].sum()

    weekly_units = weekly_df["total_units"].sum()

    original_revenue = transactions_df["revenue"].sum()

    daily_revenue = daily_df["total_revenue"].sum()

    weekly_revenue = weekly_df["total_revenue"].sum()

    # Verify transaction counts.
    if not (
        original_count == daily_count == weekly_count
    ):
        raise ValueError(
            "Transaction count mismatch between the original "
            "and aggregated datasets."
        )

    # Verify total units.
    if not (
        abs(original_units - daily_units) < 1e-8
        and abs(original_units - weekly_units) < 1e-8
    ):
        raise ValueError(
            "Total units do not match across the datasets."
        )

    # Verify revenue, allowing for rounding in aggregated output.
    if not (
        abs(original_revenue - daily_revenue) < 0.02
        and abs(original_revenue - weekly_revenue) < 0.02
    ):
        raise ValueError(
            "Total revenue does not match across the datasets."
        )

    print("Transaction counts match.")
    print("Total units match.")
    print("Total revenue matches.")

    # Step 7: Create the output directory.
    print("\nStep 7: Preparing output directory...")

    DAILY_OUTPUT_FILE.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    # Step 8: Save the aggregated datasets.
    print("\nStep 8: Saving aggregated datasets...")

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

    # Step 9: Display the results.
    print("\n" + "=" * 60)
    print("AGGREGATION COMPLETED SUCCESSFULLY")
    print("=" * 60)

    print(f"\nOriginal transactions: {original_count:,}")

    print(f"Daily aggregated records: {len(daily_df):,}")

    print(f"Weekly aggregated records: {len(weekly_df):,}")

    print("\nRevenue reconciliation:")
    print(f"Original revenue: {original_revenue:.2f}")
    print(f"Daily revenue:    {daily_revenue:.2f}")
    print(f"Weekly revenue:   {weekly_revenue:.2f}")

    print("\nOutput files:")

    print(f"Daily:  {DAILY_OUTPUT_FILE}")
    print(f"Weekly: {WEEKLY_OUTPUT_FILE}")

    print("\nAll aggregation validations passed.")


if __name__ == "__main__":
    main()

