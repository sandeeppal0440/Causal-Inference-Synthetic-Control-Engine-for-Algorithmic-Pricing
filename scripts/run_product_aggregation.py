
from pathlib import Path
import sys

import numpy as np
import pandas as pd


# --------------------------------------------------
# Project configuration
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[1]

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


from src.data_aggregation.aggregation import (
    aggregate_daily_by_region_product,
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

OUTPUT_FILE = (
    PROJECT_ROOT
    / "data"
    / "processed"
    / "regional_product_daily_aggregated_new.csv"
)


# --------------------------------------------------
# Main execution
# --------------------------------------------------

def main():
    """Aggregate transactions by date, region, and product."""

    print("=" * 60)
    print("DAILY REGION-PRODUCT AGGREGATION")
    print("=" * 60)

    # Step 1: Verify the input dataset.
    print("\nStep 1: Checking input dataset...")

    if not INPUT_FILE.is_file():
        raise FileNotFoundError(
            f"Cleaned transaction dataset not found:\n{INPUT_FILE}\n"
            "Run scripts/run_ingestion.py first."
        )

    # Step 2: Load the cleaned transactions.
    print("\nStep 2: Loading cleaned transaction data...")

    transactions = pd.read_csv(INPUT_FILE)

    if transactions.empty:
        raise ValueError(
            f"The input dataset is empty: {INPUT_FILE}"
        )

    print(f"Input transactions: {len(transactions):,}")

    # Step 3: Aggregate by date, region, and product.
    print("\nStep 3: Aggregating transactions...")

    aggregated = aggregate_daily_by_region_product(
        transactions
    )

    if aggregated.empty:
        raise ValueError(
            "Product aggregation returned an empty dataset."
        )

    print(f"Aggregated records: {len(aggregated):,}")

    # Step 4: Verify the aggregation grain.
    print("\nStep 4: Validating aggregation keys...")

    aggregation_keys = [
        "transaction_date",
        "region_id",
        "product_id",
    ]

    missing_keys = [
        column
        for column in aggregation_keys
        if column not in aggregated.columns
    ]

    if missing_keys:
        raise ValueError(
            f"Missing aggregation key columns: {missing_keys}"
        )

    if aggregated[aggregation_keys].isna().any().any():
        raise ValueError(
            "Missing values found in aggregation key columns."
        )

    if aggregated.duplicated(aggregation_keys).any():
        raise ValueError(
            "Duplicate date-region-product combinations found."
        )

    print("Aggregation keys are valid and unique.")

    # Step 5: Reconcile transaction counts.
    print("\nStep 5: Reconciling transaction counts...")

    required_output_columns = [
        "transaction_count",
        "total_units",
        "total_revenue",
    ]

    missing_columns = [
        column
        for column in required_output_columns
        if column not in aggregated.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Missing aggregation result columns: {missing_columns}"
        )

    input_count = len(transactions)

    aggregated_count = int(
        aggregated["transaction_count"].sum()
    )

    if input_count != aggregated_count:
        raise ValueError(
            f"Transaction count mismatch: "
            f"input={input_count}, aggregated={aggregated_count}"
        )

    # Step 6: Reconcile units.
    print("\nStep 6: Reconciling total units...")

    if "units" not in transactions.columns:
        raise ValueError(
            "The input dataset does not contain the units column."
        )

    input_units = pd.to_numeric(
        transactions["units"],
        errors="raise",
    ).sum()

    aggregated_units = aggregated["total_units"].sum()

    if not np.isclose(
        input_units,
        aggregated_units,
        atol=1e-8,
    ):
        raise ValueError(
            f"Unit total mismatch: "
            f"input={input_units}, aggregated={aggregated_units}"
        )

    # Step 7: Reconcile revenue.
    print("\nStep 7: Reconciling total revenue...")

    if "revenue" not in transactions.columns:
        raise ValueError(
            "The input dataset does not contain the revenue column."
        )

    input_revenue = pd.to_numeric(
        transactions["revenue"],
        errors="raise",
    ).sum()

    aggregated_revenue = aggregated["total_revenue"].sum()

    # Aggregation output rounds revenue to two decimal places.
    if not np.isclose(
        input_revenue,
        aggregated_revenue,
        atol=0.02,
    ):
        raise ValueError(
            f"Revenue total mismatch: "
            f"input={input_revenue:.2f}, "
            f"aggregated={aggregated_revenue:.2f}"
        )

    print("Transaction counts match.")
    print("Total units match.")
    print("Total revenue matches.")

    # Step 8: Save the validated output.
    print("\nStep 8: Saving aggregated data...")

    OUTPUT_FILE.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    aggregated.to_csv(
        OUTPUT_FILE,
        index=False,
        date_format="%Y-%m-%d",
    )

    # Step 9: Display the final summary.
    print("\n" + "=" * 60)
    print("PRODUCT AGGREGATION COMPLETED SUCCESSFULLY")
    print("=" * 60)

    print(f"\nInput transactions: {input_count:,}")
    print(f"Output records: {len(aggregated):,}")

    print(
        "Unique date-region-product combinations: "
        f"{not aggregated.duplicated(aggregation_keys).any()}"
    )

    print(f"\nInput total units: {input_units:,.0f}")
    print(f"Aggregated total units: {aggregated_units:,.0f}")

    print(f"\nInput total revenue: {input_revenue:.2f}")
    print(f"Aggregated total revenue: {aggregated_revenue:.2f}")

    print(f"\nOutput file:\n{OUTPUT_FILE}")

    print("\nFirst five aggregated records:")
    print(aggregated.head().to_string(index=False))

    print("\nAll product aggregation validations passed.")


if __name__ == "__main__":
    main()

