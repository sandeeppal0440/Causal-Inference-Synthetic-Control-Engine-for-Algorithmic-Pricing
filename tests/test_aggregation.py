
import pandas as pd
import pytest

from src.data_aggregation.aggregation import (
    prepare_transactions,
    aggregate_daily,
    aggregate_weekly,
    aggregate_transactions,
    validate_aggregation,
)


# ============================================================
# TEST DATA
# ============================================================

@pytest.fixture
def sample_transactions():
    """Return a predictable transaction dataset for testing."""

    return pd.DataFrame(
        {
            "transaction_id": ["T001", "T002", "T003", "T004"],
            "transaction_date": [
                "2026-01-05",
                "2026-01-05",
                "2026-01-06",
                "2026-01-12",
            ],
            "region_id": ["R01", "R01", "R01", "R02"],
            "region_name": [
                "Mangalore",
                "Mangalore",
                "Mangalore",
                "Bangalore",
            ],
            "units": [2, 3, 1, 4],
            "selling_price": [100.0, 200.0, 150.0, 120.0],
            "revenue": [200.0, 600.0, 150.0, 480.0],
            "demand_index": [1.2, 1.4, 1.3, 1.1],
            "pricing_treatment_flag": [0, 1, 0, 1],
        }
    )


@pytest.fixture
def prepared_transactions(sample_transactions):
    """Return validated and prepared transaction data."""
    return prepare_transactions(sample_transactions)


# ============================================================
# TRANSACTION PREPARATION
# ============================================================

def test_prepare_transactions_returns_all_rows(sample_transactions):
    result = prepare_transactions(sample_transactions)

    assert len(result) == len(sample_transactions)


def test_prepare_transactions_converts_dates(sample_transactions):
    result = prepare_transactions(sample_transactions)

    assert pd.api.types.is_datetime64_any_dtype(
        result["transaction_date"]
    )


def test_prepare_transactions_preserves_unique_ids(sample_transactions):
    result = prepare_transactions(sample_transactions)

    assert result["transaction_id"].is_unique


def test_prepare_transactions_creates_treatment_columns(
    sample_transactions,
):
    result = prepare_transactions(sample_transactions)

    expected_columns = {
        "treated_revenue",
        "control_revenue",
        "treated_transaction",
    }

    assert expected_columns.issubset(result.columns)


def test_prepare_transactions_calculates_treated_revenue(
    sample_transactions,
):
    result = prepare_transactions(sample_transactions)

    assert result["treated_revenue"].sum() == pytest.approx(1080.0)


def test_prepare_transactions_calculates_control_revenue(
    sample_transactions,
):
    result = prepare_transactions(sample_transactions)

    assert result["control_revenue"].sum() == pytest.approx(350.0)


def test_prepare_transactions_does_not_modify_original(
    sample_transactions,
):
    original = sample_transactions.copy(deep=True)

    prepare_transactions(sample_transactions)

    pd.testing.assert_frame_equal(sample_transactions, original)


# ============================================================
# DAILY AGGREGATION
# ============================================================

def test_daily_aggregation_creates_expected_groups(
    sample_transactions,
):
    result = aggregate_daily(sample_transactions)

    assert len(result) == 3


def test_daily_aggregation_calculates_group_totals(
    sample_transactions,
):
    result = aggregate_daily(sample_transactions)

    matching_rows = result.loc[
        (result["transaction_date"] == pd.Timestamp("2026-01-05"))
        & (result["region_id"] == "R01")
    ]

    assert len(matching_rows) == 1

    row = matching_rows.iloc[0]

    assert row["transaction_count"] == 2
    assert row["total_units"] == 5
    assert row["total_revenue"] == pytest.approx(800.0)
    assert row["treated_transaction_count"] == 1
    assert row["treated_revenue"] == pytest.approx(600.0)
    assert row["control_revenue"] == pytest.approx(200.0)


def test_daily_aggregation_preserves_transaction_count(
    sample_transactions,
):
    result = aggregate_daily(sample_transactions)

    assert result["transaction_count"].sum() == len(
        sample_transactions
    )


def test_daily_aggregation_preserves_units(
    sample_transactions,
):
    result = aggregate_daily(sample_transactions)

    assert result["total_units"].sum() == pytest.approx(
        sample_transactions["units"].sum()
    )


def test_daily_aggregation_preserves_revenue(
    sample_transactions,
):
    result = aggregate_daily(sample_transactions)

    assert result["total_revenue"].sum() == pytest.approx(
        sample_transactions["revenue"].sum()
    )


# ============================================================
# WEEKLY AGGREGATION
# ============================================================

def test_weekly_aggregation_creates_expected_groups(
    sample_transactions,
):
    result = aggregate_weekly(sample_transactions)

    assert len(result) == 2


def test_weekly_aggregation_uses_monday_week_start(
    sample_transactions,
):
    result = aggregate_weekly(sample_transactions)

    matching_rows = result.loc[
        (result["week_start"] == pd.Timestamp("2026-01-05"))
        & (result["region_id"] == "R01")
    ]

    assert len(matching_rows) == 1

    row = matching_rows.iloc[0]

    assert row["transaction_count"] == 3
    assert row["total_units"] == 6
    assert row["total_revenue"] == pytest.approx(950.0)


def test_weekly_aggregation_preserves_transaction_count(
    sample_transactions,
):
    result = aggregate_weekly(sample_transactions)

    assert result["transaction_count"].sum() == len(
        sample_transactions
    )


def test_weekly_aggregation_preserves_units(sample_transactions):
    result = aggregate_weekly(sample_transactions)

    assert result["total_units"].sum() == pytest.approx(
        sample_transactions["units"].sum()
    )


def test_weekly_aggregation_preserves_revenue(sample_transactions):
    result = aggregate_weekly(sample_transactions)

    assert result["total_revenue"].sum() == pytest.approx(
        sample_transactions["revenue"].sum()
    )


# ============================================================
# REUSABLE AGGREGATION FUNCTION
# ============================================================

def test_aggregate_transactions_daily(sample_transactions):
    result = aggregate_transactions(
        sample_transactions,
        frequency="daily",
    )

    expected = aggregate_daily(sample_transactions)

    pd.testing.assert_frame_equal(result, expected)


def test_aggregate_transactions_weekly(sample_transactions):
    result = aggregate_transactions(
        sample_transactions,
        frequency="weekly",
    )

    expected = aggregate_weekly(sample_transactions)

    pd.testing.assert_frame_equal(result, expected)


def test_aggregate_transactions_defaults_to_daily(
    sample_transactions,
):
    result = aggregate_transactions(sample_transactions)
    expected = aggregate_daily(sample_transactions)

    pd.testing.assert_frame_equal(result, expected)


def test_aggregate_transactions_accepts_uppercase_frequency(
    sample_transactions,
):
    result = aggregate_transactions(
        sample_transactions,
        frequency="DAILY",
    )

    expected = aggregate_daily(sample_transactions)

    pd.testing.assert_frame_equal(result, expected)


def test_aggregate_transactions_rejects_unsupported_frequency(
    sample_transactions,
):
    with pytest.raises(ValueError):
        aggregate_transactions(
            sample_transactions,
            frequency="monthly",
        )


def test_aggregate_transactions_rejects_non_string_frequency(
    sample_transactions,
):
    with pytest.raises(TypeError):
        aggregate_transactions(
            sample_transactions,
            frequency=123,
        )


# ============================================================
# AGGREGATION RECONCILIATION
# ============================================================

@pytest.mark.parametrize(
    "aggregation_function",
    [aggregate_daily, aggregate_weekly],
    ids=["daily", "weekly"],
)
def test_validate_aggregation_accepts_correct_totals(
    sample_transactions,
    aggregation_function,
):
    prepared = prepare_transactions(sample_transactions)
    aggregated = aggregation_function(sample_transactions)

    # The validator should not raise an exception for correct totals.
    validate_aggregation(prepared, aggregated)


def test_validate_aggregation_rejects_wrong_transaction_count(
    sample_transactions,
):
    prepared = prepare_transactions(sample_transactions)
    aggregated = aggregate_daily(sample_transactions)

    aggregated = aggregated.copy()
    aggregated.loc[0, "transaction_count"] += 1

    with pytest.raises(ValueError):
        validate_aggregation(prepared, aggregated)


def test_validate_aggregation_rejects_wrong_unit_total(
    sample_transactions,
):
    prepared = prepare_transactions(sample_transactions)
    aggregated = aggregate_daily(sample_transactions)

    aggregated = aggregated.copy()
    aggregated.loc[0, "total_units"] += 1

    with pytest.raises(ValueError):
        validate_aggregation(prepared, aggregated)


def test_validate_aggregation_rejects_wrong_revenue_total(
    sample_transactions,
):
    prepared = prepare_transactions(sample_transactions)
    aggregated = aggregate_daily(sample_transactions)

    aggregated = aggregated.copy()
    aggregated.loc[0, "total_revenue"] += 1.0

    with pytest.raises(ValueError):
        validate_aggregation(prepared, aggregated)


def test_validate_aggregation_rejects_empty_result(
    sample_transactions,
):
    prepared = prepare_transactions(sample_transactions)

    empty_result = pd.DataFrame(
        columns=[
            "transaction_count",
            "total_units",
            "total_revenue",
        ]
    )

    with pytest.raises(ValueError):
        validate_aggregation(prepared, empty_result)


# ============================================================
# INPUT VALIDATION
# ============================================================

def test_prepare_transactions_rejects_missing_column(
    sample_transactions,
):
    invalid_data = sample_transactions.drop(columns=["revenue"])

    with pytest.raises(ValueError):
        prepare_transactions(invalid_data)


def test_prepare_transactions_rejects_duplicate_ids(
    sample_transactions,
):
    invalid_data = pd.concat(
        [
            sample_transactions,
            sample_transactions.iloc[[0]],
        ],
        ignore_index=True,
    )

    with pytest.raises(ValueError):
        prepare_transactions(invalid_data)


def test_prepare_transactions_rejects_invalid_dates(
    sample_transactions,
):
    invalid_data = sample_transactions.copy()
    invalid_data.loc[0, "transaction_date"] = "invalid-date"

    with pytest.raises(ValueError):
        prepare_transactions(invalid_data)


@pytest.mark.parametrize("invalid_units", [0, -1])
def test_prepare_transactions_rejects_nonpositive_units(
    sample_transactions,
    invalid_units,
):
    invalid_data = sample_transactions.copy()
    invalid_data.loc[0, "units"] = invalid_units

    with pytest.raises(ValueError):
        prepare_transactions(invalid_data)


def test_prepare_transactions_rejects_negative_selling_price(
    sample_transactions,
):
    invalid_data = sample_transactions.copy()
    invalid_data.loc[0, "selling_price"] = -10.0

    with pytest.raises(ValueError):
        prepare_transactions(invalid_data)


def test_prepare_transactions_rejects_invalid_treatment_flag(
    sample_transactions,
):
    invalid_data = sample_transactions.copy()
    invalid_data.loc[0, "pricing_treatment_flag"] = 2

    with pytest.raises(ValueError):
        prepare_transactions(invalid_data)


def test_prepare_transactions_rejects_empty_dataframe():
    with pytest.raises(ValueError):
        prepare_transactions(pd.DataFrame())


def test_prepare_transactions_rejects_non_dataframe_input():
    with pytest.raises(TypeError):
        prepare_transactions([1, 2, 3])

