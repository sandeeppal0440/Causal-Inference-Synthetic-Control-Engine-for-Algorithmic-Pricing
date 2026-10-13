import pandas as pd
import pytest

from src.data_aggregation.aggregation import (
    aggregate_daily_by_region_product,
)


@pytest.fixture
def sample_transactions():
    return pd.DataFrame(
        {
            "transaction_id": [
                "T001",
                "T002",
                "T003",
                "T004",
                "T005",
            ],
            "transaction_date": [
                "2026-01-01",
                "2026-01-01",
                "2026-01-01",
                "2026-01-01",
                "2026-01-02",
            ],
            "region_id": [
                "R01",
                "R01",
                "R01",
                "R02",
                "R01",
            ],
            "region_name": [
                "North Metro",
                "North Metro",
                "North Metro",
                "South Metro",
                "North Metro",
            ],
            "product_id": [
                "P101",
                "P101",
                "P102",
                "P101",
                "P101",
            ],
            "product_name": [
                "Product A",
                "Product A",
                "Product B",
                "Product A",
                "Product A",
            ],
            "category": [
                "Category A",
                "Category A",
                "Category B",
                "Category A",
                "Category A",
            ],
            "units": [2, 1, 3, 2, 4],
            "selling_price": [100, 100, 150, 100, 100],
            "revenue": [200, 100, 450, 200, 400],
            "demand_index": [1.1, 1.2, 1.3, 1.0, 1.4],
            "pricing_treatment_flag": [0, 0, 1, 0, 1],
        }
    )


def test_aggregation_creates_expected_number_of_groups(
    sample_transactions,
):
    result = aggregate_daily_by_region_product(
        sample_transactions
    )

    # Four distinct date-region-product combinations.
    assert len(result) == 4


def test_grouping_keys_are_unique(sample_transactions):
    result = aggregate_daily_by_region_product(
        sample_transactions
    )

    assert not result.duplicated(
        ["transaction_date", "region_id", "product_id"]
    ).any()


def test_transaction_count_is_preserved(sample_transactions):
    result = aggregate_daily_by_region_product(
        sample_transactions
    )

    assert result["transaction_count"].sum() == len(
        sample_transactions
    )


def test_total_units_are_preserved(sample_transactions):
    result = aggregate_daily_by_region_product(
        sample_transactions
    )

    assert result["total_units"].sum() == (
        sample_transactions["units"].sum()
    )


def test_total_revenue_is_preserved(sample_transactions):
    result = aggregate_daily_by_region_product(
        sample_transactions
    )

    assert round(result["total_revenue"].sum(), 2) == round(
        sample_transactions["revenue"].sum(), 2
    )


def test_same_product_and_region_are_combined(
    sample_transactions,
):
    result = aggregate_daily_by_region_product(
        sample_transactions
    )

    row = result[
        (result["transaction_date"] == pd.Timestamp("2026-01-01"))
        & (result["region_id"] == "R01")
        & (result["product_id"] == "P101")
    ]

    assert len(row) == 1
    assert row.iloc[0]["transaction_count"] == 2
    assert row.iloc[0]["total_units"] == 3
    assert row.iloc[0]["total_revenue"] == 300


def test_treated_and_control_counts_reconcile(
    sample_transactions,
):
    result = aggregate_daily_by_region_product(
        sample_transactions
    )

    assert (
        result["treated_transaction_count"]
        + result["control_transaction_count"]
    ).equals(result["transaction_count"])


def test_treated_and_control_revenue_reconcile(
    sample_transactions,
):
    result = aggregate_daily_by_region_product(
        sample_transactions
    )

    assert (
        result["treated_revenue"]
        + result["control_revenue"]
    ).round(2).equals(result["total_revenue"].round(2))


def test_missing_required_column_raises_error(
    sample_transactions,
):
    sample_transactions = sample_transactions.drop(
        columns=["product_id"]
    )

    with pytest.raises(ValueError, match="Missing required columns"):
        aggregate_daily_by_region_product(
            sample_transactions
        )


def test_duplicate_transaction_id_raises_error(
    sample_transactions,
):
    sample_transactions.loc[1, "transaction_id"] = (
        sample_transactions.loc[0, "transaction_id"]
    )

    with pytest.raises(ValueError, match="Duplicate transaction_id"):
        aggregate_daily_by_region_product(
            sample_transactions
        )


def test_invalid_date_raises_error(sample_transactions):
    sample_transactions.loc[0, "transaction_date"] = "invalid-date"

    with pytest.raises(ValueError, match="Invalid or missing"):
        aggregate_daily_by_region_product(
            sample_transactions
        )


def test_invalid_treatment_flag_raises_error(
    sample_transactions,
):
    sample_transactions.loc[0, "pricing_treatment_flag"] = 2

    with pytest.raises(ValueError, match="must contain only 0 or 1"):
        aggregate_daily_by_region_product(
            sample_transactions
        )


def test_original_dataframe_is_not_modified(
    sample_transactions,
):
    original = sample_transactions.copy(deep=True)

    aggregate_daily_by_region_product(sample_transactions)

    pd.testing.assert_frame_equal(
        sample_transactions,
        original,
    )