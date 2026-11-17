
import pandas as pd
import pytest

from src.data_aggregation.aggregation import (
    aggregate_daily_by_region_product,
)


# ============================================================
# TEST DATA
# ============================================================

@pytest.fixture
def sample_transactions():
    """Create a predictable transaction dataset."""

    return pd.DataFrame(
        {
            "transaction_id": [
                "T001", "T002", "T003", "T004", "T005"
            ],
            "transaction_date": [
                "2026-01-01",
                "2026-01-01",
                "2026-01-01",
                "2026-01-01",
                "2026-01-02",
            ],
            "region_id": [
                "R01", "R01", "R01", "R02", "R01"
            ],
            "region_name": [
                "North Metro",
                "North Metro",
                "North Metro",
                "South Metro",
                "North Metro",
            ],
            "product_id": [
                "P101", "P101", "P102", "P101", "P101"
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
            "selling_price": [100.0, 100.0, 150.0, 100.0, 100.0],
            "revenue": [200.0, 100.0, 450.0, 200.0, 400.0],
            "demand_index": [1.1, 1.2, 1.3, 1.0, 1.4],
            "pricing_treatment_flag": [0, 0, 1, 0, 1],
        }
    )


# ============================================================
# BASIC AGGREGATION TESTS
# ============================================================

def test_aggregation_creates_expected_number_of_groups(
    sample_transactions,
):
    result = aggregate_daily_by_region_product(sample_transactions)

    # Four distinct date-region-product combinations.
    assert len(result) == 4


def test_output_contains_expected_columns(sample_transactions):
    result = aggregate_daily_by_region_product(sample_transactions)

    expected_columns = {
        "transaction_date",
        "region_id",
        "product_id",
        "region_name",
        "product_name",
        "category",
        "transaction_count",
        "total_units",
        "total_revenue",
        "average_revenue",
        "average_selling_price",
        "average_demand_index",
        "treated_transaction_count",
        "control_transaction_count",
        "treated_revenue",
        "control_revenue",
    }

    assert expected_columns.issubset(result.columns)


def test_grouping_keys_are_unique(sample_transactions):
    result = aggregate_daily_by_region_product(sample_transactions)

    keys = ["transaction_date", "region_id", "product_id"]

    assert not result.duplicated(keys).any()


# ============================================================
# TRANSACTION COUNT, UNITS, AND REVENUE
# ============================================================

def test_transaction_count_is_preserved(sample_transactions):
    result = aggregate_daily_by_region_product(sample_transactions)

    assert result["transaction_count"].sum() == len(sample_transactions)


def test_total_units_are_preserved(sample_transactions):
    result = aggregate_daily_by_region_product(sample_transactions)

    assert result["total_units"].sum() == pytest.approx(
        sample_transactions["units"].sum()
    )


def test_total_revenue_is_preserved(sample_transactions):
    result = aggregate_daily_by_region_product(sample_transactions)

    assert result["total_revenue"].sum() == pytest.approx(
        sample_transactions["revenue"].sum()
    )


# ============================================================
# GROUP-LEVEL CALCULATIONS
# ============================================================

def test_same_product_and_region_are_combined(sample_transactions):
    result = aggregate_daily_by_region_product(sample_transactions)

    row = result.loc[
        (result["transaction_date"] == pd.Timestamp("2026-01-01"))
        & (result["region_id"] == "R01")
        & (result["product_id"] == "P101")
    ]

    assert len(row) == 1

    record = row.iloc[0]

    assert record["transaction_count"] == 2
    assert record["total_units"] == 3
    assert record["total_revenue"] == pytest.approx(300.0)


def test_different_products_remain_separate(sample_transactions):
    result = aggregate_daily_by_region_product(sample_transactions)

    first_day = result.loc[
        result["transaction_date"] == pd.Timestamp("2026-01-01")
    ]

    assert first_day["product_id"].nunique() == 2


def test_different_regions_remain_separate(sample_transactions):
    result = aggregate_daily_by_region_product(sample_transactions)

    first_day_product_a = result.loc[
        (result["transaction_date"] == pd.Timestamp("2026-01-01"))
        & (result["product_id"] == "P101")
    ]

    assert len(first_day_product_a) == 2
    assert set(first_day_product_a["region_id"]) == {"R01", "R02"}


# ============================================================
# TREATMENT AND CONTROL RECONCILIATION
# ============================================================

def test_treated_and_control_counts_reconcile(sample_transactions):
    result = aggregate_daily_by_region_product(sample_transactions)

    combined_counts = (
        result["treated_transaction_count"]
        + result["control_transaction_count"]
    )

    pd.testing.assert_series_equal(
        combined_counts.reset_index(drop=True),
        result["transaction_count"].reset_index(drop=True),
        check_names=False,
    )


def test_treated_and_control_revenue_reconcile(sample_transactions):
    result = aggregate_daily_by_region_product(sample_transactions)

    combined_revenue = (
        result["treated_revenue"] + result["control_revenue"]
    )

    assert combined_revenue.sum() == pytest.approx(
        result["total_revenue"].sum()
    )


def test_treatment_revenue_totals_match_input(sample_transactions):
    result = aggregate_daily_by_region_product(sample_transactions)

    treated_input = sample_transactions.loc[
        sample_transactions["pricing_treatment_flag"] == 1,
        "revenue",
    ].sum()

    control_input = sample_transactions.loc[
        sample_transactions["pricing_treatment_flag"] == 0,
        "revenue",
    ].sum()

    assert result["treated_revenue"].sum() == pytest.approx(
        treated_input
    )

    assert result["control_revenue"].sum() == pytest.approx(
        control_input
    )


# ============================================================
# INVALID INPUT TESTS
# ============================================================

def test_missing_required_column_raises_error(sample_transactions):
    invalid_data = sample_transactions.drop(columns=["product_id"])

    with pytest.raises(ValueError):
        aggregate_daily_by_region_product(invalid_data)


def test_duplicate_transaction_id_raises_error(sample_transactions):
    invalid_data = sample_transactions.copy()

    invalid_data.loc[1, "transaction_id"] = (
        invalid_data.loc[0, "transaction_id"]
    )

    with pytest.raises(ValueError):
        aggregate_daily_by_region_product(invalid_data)


def test_invalid_date_raises_error(sample_transactions):
    invalid_data = sample_transactions.copy()
    invalid_data.loc[0, "transaction_date"] = "invalid-date"

    with pytest.raises(ValueError):
        aggregate_daily_by_region_product(invalid_data)


def test_invalid_treatment_flag_raises_error(sample_transactions):
    invalid_data = sample_transactions.copy()
    invalid_data.loc[0, "pricing_treatment_flag"] = 2

    with pytest.raises(ValueError):
        aggregate_daily_by_region_product(invalid_data)


def test_zero_units_raises_error(sample_transactions):
    invalid_data = sample_transactions.copy()
    invalid_data.loc[0, "units"] = 0

    with pytest.raises(ValueError):
        aggregate_daily_by_region_product(invalid_data)


def test_negative_revenue_raises_error(sample_transactions):
    invalid_data = sample_transactions.copy()
    invalid_data.loc[0, "revenue"] = -200.0

    with pytest.raises(ValueError):
        aggregate_daily_by_region_product(invalid_data)


# ============================================================
# PRODUCT METADATA CONSISTENCY
# ============================================================

def test_inconsistent_product_name_raises_error(sample_transactions):
    invalid_data = sample_transactions.copy()

    # The same product ID must not have conflicting descriptions.
    invalid_data.loc[1, "product_name"] = "Different Product Name"

    with pytest.raises(ValueError):
        aggregate_daily_by_region_product(invalid_data)


def test_inconsistent_category_raises_error(sample_transactions):
    invalid_data = sample_transactions.copy()

    # The same product ID must not have conflicting categories.
    invalid_data.loc[1, "category"] = "Different Category"

    with pytest.raises(ValueError):
        aggregate_daily_by_region_product(invalid_data)


# ============================================================
# INPUT DATA INTEGRITY
# ============================================================

def test_original_dataframe_is_not_modified(sample_transactions):
    original = sample_transactions.copy(deep=True)

    aggregate_daily_by_region_product(sample_transactions)

    pd.testing.assert_frame_equal(
        sample_transactions,
        original,
    )

