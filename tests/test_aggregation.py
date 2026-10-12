import pandas as pd
import pytest

from src.data_aggregation.aggregation import (
    prepare_transactions,
    aggregate_daily,
    aggregate_weekly,
    validate_aggregation,
)


@pytest.fixture
def sample_transactions():
    """
    Create a small, predictable dataset for testing.
    """

    return pd.DataFrame(
        {
            "transaction_id": [
                "T001",
                "T002",
                "T003",
                "T004",
            ],
            "transaction_date": [
                "2026-01-05",
                "2026-01-05",
                "2026-01-06",
                "2026-01-12",
            ],
            "region_id": [
                "R01",
                "R01",
                "R01",
                "R02",
            ],
            "region_name": [
                "Mangalore",
                "Mangalore",
                "Mangalore",
                "Bangalore",
            ],
            "units": [
                2,
                3,
                1,
                4,
            ],
            "selling_price": [
                100.0,
                200.0,
                150.0,
                120.0,
            ],
            "revenue": [
                200.0,
                600.0,
                150.0,
                480.0,
            ],
            "demand_index": [
                1.2,
                1.4,
                1.3,
                1.1,
            ],
            "pricing_treatment_flag": [
                0,
                1,
                0,
                1,
            ],
        }
    )


def test_prepare_transactions(sample_transactions):
    df = prepare_transactions(sample_transactions)

    assert len(df) == 4

    assert pd.api.types.is_datetime64_any_dtype(
        df["transaction_date"]
    )

    assert df["transaction_id"].is_unique


def test_daily_aggregation(sample_transactions):
    df = aggregate_daily(sample_transactions)

    # Two transactions on January 5 in R01,
    # one on January 6 in R01,
    # and one on January 12 in R02.
    assert len(df) == 3

    jan5 = df[
        (df["transaction_date"] == pd.Timestamp("2026-01-05"))
        & (df["region_id"] == "R01")
    ]

    assert len(jan5) == 1

    row = jan5.iloc[0]

    assert row["transaction_count"] == 2
    assert row["total_units"] == 5
    assert row["total_revenue"] == 800.0
    assert row["treated_transaction_count"] == 1
    assert row["treated_revenue"] == 600.0
    assert row["control_revenue"] == 200.0


def test_weekly_aggregation(sample_transactions):
    df = aggregate_weekly(sample_transactions)

    # R01 appears in the week beginning January 5.
    # R02 appears in the week beginning January 12.
    assert len(df) == 2

    first_week = df[
        (df["week_start"] == pd.Timestamp("2026-01-05"))
        & (df["region_id"] == "R01")
    ]

    assert len(first_week) == 1

    row = first_week.iloc[0]

    assert row["transaction_count"] == 3
    assert row["total_units"] == 6
    assert row["total_revenue"] == 950.0


def test_daily_totals_match_original(sample_transactions):
    prepared = prepare_transactions(sample_transactions)

    daily = aggregate_daily(prepared)

    validate_aggregation(prepared, daily)

    assert daily["transaction_count"].sum() == len(prepared)

    assert daily["total_units"].sum() == prepared["units"].sum()

    assert daily["total_revenue"].sum() == pytest.approx(
        prepared["revenue"].sum()
    )


def test_weekly_totals_match_original(sample_transactions):
    prepared = prepare_transactions(sample_transactions)

    weekly = aggregate_weekly(prepared)

    validate_aggregation(prepared, weekly)

    assert weekly["transaction_count"].sum() == len(prepared)

    assert weekly["total_units"].sum() == prepared["units"].sum()

    assert weekly["total_revenue"].sum() == pytest.approx(
        prepared["revenue"].sum()
    )


def test_missing_required_column(sample_transactions):
    df = sample_transactions.drop(columns=["revenue"])

    with pytest.raises(ValueError, match="Missing required columns"):
        prepare_transactions(df)


def test_duplicate_transaction_ids(sample_transactions):
    df = pd.concat(
        [sample_transactions, sample_transactions.iloc[[0]]],
        ignore_index=True,
    )

    with pytest.raises(ValueError, match="Duplicate transaction IDs"):
        prepare_transactions(df)


def test_invalid_transaction_date(sample_transactions):
    df = sample_transactions.copy()

    df.loc[0, "transaction_date"] = "invalid-date"

    with pytest.raises(ValueError, match="transaction dates"):
        prepare_transactions(df)


def test_zero_units(sample_transactions):
    df = sample_transactions.copy()

    df.loc[0, "units"] = 0

    with pytest.raises(ValueError, match="Units must be greater than zero"):
        prepare_transactions(df)