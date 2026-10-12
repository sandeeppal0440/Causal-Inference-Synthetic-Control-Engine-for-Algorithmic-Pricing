import pandas as pd
import pytest

from src.data_ingestion.ingestion import (
    TransactionIngestionError,
    validate_transactions,
)


def valid_transaction_data():
    return pd.DataFrame(
        {
            "transaction_id": ["TXN001", "TXN002"],
            "date": ["2025-01-01", "2025-01-02"],
            "region": ["Mangalore", "Bangalore"],
            "product": ["P001", "P002"],
            "price": [100.0, 200.0],
            "quantity": [2, 3],
            "revenue": [200.0, 600.0],
            "competitor_price": [105.0, 195.0],
        }
    )


def test_valid_transactions():
    df = valid_transaction_data()

    result = validate_transactions(df)

    assert len(result) == 2
    assert "transaction_id" in result.columns


def test_missing_required_column():
    df = valid_transaction_data()

    df = df.drop(columns=["region"])

    with pytest.raises(TransactionIngestionError):
        validate_transactions(df)


def test_duplicate_transaction_ids():
    df = valid_transaction_data()

    df.loc[1, "transaction_id"] = "TXN001"

    with pytest.raises(TransactionIngestionError):
        validate_transactions(df)


def test_invalid_revenue():
    df = valid_transaction_data()

    df.loc[0, "revenue"] = 999.0

    with pytest.raises(TransactionIngestionError):
        validate_transactions(df)