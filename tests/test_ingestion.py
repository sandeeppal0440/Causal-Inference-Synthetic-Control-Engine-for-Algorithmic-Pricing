import pandas as pd
import pytest

from src.data_ingestion.ingestion import (
    TransactionIngestionError,
    validate_transactions,
)


def valid_transaction_data():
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


def test_valid_transactions():
    df = valid_transaction_data()

    result = validate_transactions(df)

    assert len(result) == 2
    assert "transaction_id" in result.columns
    assert "transaction_date" in result.columns
    assert "region_name" in result.columns
    assert "selling_price" in result.columns
    assert "pricing_treatment_flag" in result.columns


def test_missing_required_column():
    df = valid_transaction_data()
    df = df.drop(columns=["region_name"])

    with pytest.raises(TransactionIngestionError):
        validate_transactions(df)


def test_duplicate_transaction_ids():
    df = valid_transaction_data()
    df.loc[1, "transaction_id"] = "T00000001"

    with pytest.raises(TransactionIngestionError):
        validate_transactions(df)


def test_invalid_revenue():
    df = valid_transaction_data()
    df.loc[0, "revenue"] = 999.0

    with pytest.raises(TransactionIngestionError):
        validate_transactions(df)


def test_missing_selling_price():
    df = valid_transaction_data()
    df.loc[0, "selling_price"] = None

    with pytest.raises(TransactionIngestionError):
        validate_transactions(df)


def test_zero_units():
    df = valid_transaction_data()
    df.loc[0, "units"] = 0

    with pytest.raises(TransactionIngestionError):
        validate_transactions(df)