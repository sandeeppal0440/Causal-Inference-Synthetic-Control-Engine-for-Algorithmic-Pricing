from pathlib import Path
import sys

import pandas as pd

# Ensure the project root is importable when running this script.
PROJECT_ROOT = Path(__file__).resolve().parents[1]

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.data_aggregation.aggregation import (
    aggregate_daily_by_region_product,
)


def main():
    input_file = (
        PROJECT_ROOT
        / "data"
        / "processed"
        / "regional_transactions_cleaned.csv"
    )

    output_file = (
        PROJECT_ROOT
        / "data"
        / "processed"
        / "regional_product_daily_aggregated.csv"
    )

    # Check that the cleaned dataset exists.
    if not input_file.exists():
        raise FileNotFoundError(
            f"Cleaned transaction dataset not found: {input_file}"
        )

    print("Loading cleaned transaction data...")

    transactions = pd.read_csv(input_file)

    print(f"Input transactions: {len(transactions):,}")

    print("Aggregating by date, region, and product...")

    aggregated = aggregate_daily_by_region_product(
        transactions
    )

    # Save the new output without changing Day 1 or Day 2 files.
    aggregated.to_csv(
        output_file,
        index=False,
        date_format="%Y-%m-%d",
    )

    print("\nAggregation completed successfully.")

    print(f"Output records: {len(aggregated):,}")

    print(f"Output file: {output_file}")

    print(
        "Unique date-region-product combinations: "
        f"{not aggregated.duplicated(
            ['transaction_date', 'region_id', 'product_id']
        ).any()}"
    )

    print(
        "Total input revenue: "
        f"{transactions['revenue'].sum():.2f}"
    )

    print(
        "Total aggregated revenue: "
        f"{aggregated['total_revenue'].sum():.2f}"
    )

    print("\nFirst five aggregated records:")

    print(aggregated.head().to_string(index=False))


if __name__ == "__main__":
    main()