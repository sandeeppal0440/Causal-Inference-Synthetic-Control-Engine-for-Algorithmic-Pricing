
import pandas as pd
import pytest

from src.data_ingestion.ingestion import (
    TransactionIngestionError,
    validate_transactions,
)


# ============================================================
# TEST DATA
# ============================================================

def valid_transaction_data():
    """Return a valid transaction dataset for testing."""

    return pd.DataFrame(
        {
            "transaction_id": ["T00000001", "T00000002"],
            "transaction_date": ["2026-01-01", "2026-01-02"],
            "order_hour": [10, 14],
            "region_id": ["R01", "R02"],
            "region_name": ["North Metro", "South Metro"],
            "product_id": ["P001", "P002"],
            "product_name": ["Product A", "Product B"],
            "category": ["Electronics", "Home"],
            "customer_segment": ["Returning", "New"],
            "units": [2, 3],
            "list_price": [100.0, 200.0],
            "selling_price": [100.0, 200.0],
            "discount_pct": [0, 0],
            "promotion_flag": [0, 0],
            "inventory_level": [100, 120],
            "demand_index": [1.1, 1.2],
            "dynamic_price_multiplier": [1.0, 1.0],
            "revenue": [200.0, 600.0],
            "pricing_treatment_flag": [0, 1],
            "treatment_phase": ["Pre-treatment", "Treatment"],
            "channel": ["App", "Store"],
        }
    )


# ============================================================
# VALID DATA TESTS
# ============================================================

def test_valid_transactions():
    """Valid transactions should pass validation."""

    df = valid_transaction_data()
    result = validate_transactions(df)

    assert isinstance(result, pd.DataFrame)
    assert len(result) == 2

    expected_columns = {
        "transaction_id",
        "transaction_date",
        "region_name",
        "selling_price",
        "pricing_treatment_flag",
    }

    assert expected_columns.issubset(result.columns)


def test_valid_transactions_have_unique_ids():
    """Valid transaction IDs should remain unique."""

    result = validate_transactions(valid_transaction_data())

    assert result["transaction_id"].is_unique


def test_valid_transactions_have_correct_revenue():
    """Revenue should equal units multiplied by selling price."""

    result = validate_transactions(valid_transaction_data())

    expected_revenue = (
        result["units"] * result["selling_price"]
    )

    pd.testing.assert_series_equal(
        result["revenue"].reset_index(drop=True),
        expected_revenue.reset_index(drop=True),
        check_names=False,
    )


def test_validation_does_not_modify_original_dataframe():
    """Validation should not unexpectedly mutate the input."""

    df = valid_transaction_data()
    original = df.copy(deep=True)

    validate_transactions(df)

    pd.testing.assert_frame_equal(df, original)


# ============================================================
# REQUIRED COLUMN TESTS
# ============================================================

def test_missing_required_column():
    """Missing required columns should be rejected."""

    df = valid_transaction_data().drop(columns=["region_name"])

    with pytest.raises(TransactionIngestionError):
        validate_transactions(df)


# ============================================================
# TRANSACTION ID TESTS
# ============================================================

def test_duplicate_transaction_ids():
    """Duplicate transaction IDs should be rejected."""

    df = valid_transaction_data()
    df.loc[1, "transaction_id"] = df.loc[0, "transaction_id"]

    with pytest.raises(TransactionIngestionError):
        validate_transactions(df)


def test_missing_transaction_id():
    """Missing transaction IDs should be rejected."""

    df = valid_transaction_data()
    df.loc[0, "transaction_id"] = None

    with pytest.raises(TransactionIngestionError):
        validate_transactions(df)


# ============================================================
# DATE TESTS
# ============================================================

def test_invalid_transaction_date():
    """Invalid transaction dates should be rejected."""

    df = valid_transaction_data()
    df.loc[0, "transaction_date"] = "not-a-date"

    with pytest.raises(TransactionIngestionError):
        validate_transactions(df)


def test_missing_transaction_date():
    """Missing transaction dates should be rejected."""

    df = valid_transaction_data()
    df.loc[0, "transaction_date"] = None

    with pytest.raises(TransactionIngestionError):
        validate_transactions(df)


# ============================================================
# REVENUE AND PRICE TESTS
# ============================================================

def test_invalid_revenue():
    """Inconsistent revenue should be rejected."""

    df = valid_transaction_data()
    df.loc[0, "revenue"] = 999.0

    with pytest.raises(TransactionIngestionError):
        validate_transactions(df)


def test_missing_selling_price():
    """Missing selling prices should be rejected."""

    df = valid_transaction_data()
    df.loc[0, "selling_price"] = None

    with pytest.raises(TransactionIngestionError):
        validate_transactions(df)


def test_negative_selling_price():
    """Negative selling prices should be rejected."""

    df = valid_transaction_data()
    df.loc[0, "selling_price"] = -10.0

    with pytest.raises(TransactionIngestionError):
        validate_transactions(df)


def test_negative_list_price():
    """Negative list prices should be rejected."""

    df = valid_transaction_data()
    df.loc[0, "list_price"] = -10.0

    with pytest.raises(TransactionIngestionError):
        validate_transactions(df)


# ============================================================
# UNITS TESTS
# ============================================================

@pytest.mark.parametrize("invalid_units", [0, -1])
def test_invalid_units(invalid_units):
    """Zero or negative units should be rejected."""

    df = valid_transaction_data()
    df.loc[0, "units"] = invalid_units

    with pytest.raises(TransactionIngestionError):
        validate_transactions(df)


def test_missing_units():
    """Missing units should be rejected."""

    df = valid_transaction_data()
    df.loc[0, "units"] = None

    with pytest.raises(TransactionIngestionError):
        validate_transactions(df)


# ============================================================
# PRICING TREATMENT TESTS
# ============================================================

@pytest.mark.parametrize("invalid_flag", [2, -1])
def test_invalid_treatment_flag(invalid_flag):
    """Treatment flags outside the binary range should be rejected."""

    df = valid_transaction_data()
    df.loc[0, "pricing_treatment_flag"] = invalid_flag

    with pytest.raises(TransactionIngestionError):
        validate_transactions(df)


def test_missing_treatment_flag():
    """Missing treatment flags should be rejected."""

    df = valid_transaction_data()
    df.loc[0, "pricing_treatment_flag"] = None

    with pytest.raises(TransactionIngestionError):
        validate_transactions(df)


# ============================================================
# EMPTY AND INVALID INPUT TESTS
# ============================================================

def test_empty_dataframe():
    """An empty DataFrame should be rejected."""

    with pytest.raises(TransactionIngestionError):
        validate_transactions(pd.DataFrame())


def test_non_dataframe_input():
    """Inputs other than DataFrames should be rejected."""

    with pytest.raises((TransactionIngestionError, TypeError)):
        validate_transactions([1, 2, 3])

