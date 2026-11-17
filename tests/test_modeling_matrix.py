import pandas as pd
import pytest

from src.analysis.modeling_matrix import (
    ModelingMatrixError,
    build_modeling_matrix,
    get_split_summary,
    split_by_time,
)


@pytest.fixture
def sample_data():
    return pd.DataFrame({
        "transaction_date": [
            "2026-01-01",
            "2026-06-30",
            "2026-07-01",
            "2026-08-31",
        ],
        "region_id": ["R01", "R01", "R01", "R01"],
        "product_id": ["P01", "P01", "P01", "P01"],
        "revenue": [100.0, 120.0, 130.0, 140.0],
        "pricing_treatment_flag": [0, 0, 1, 1],
        "demand_index": [1.0, 1.1, 1.2, 1.3],
        "inventory_level": [50, 45, 40, 35],
        "discount_pct": [0.0, 5.0, 10.0, 10.0],
        "promotion_flag": [0, 0, 1, 1],
        "dynamic_price_multiplier": [1.0, 1.0, 1.1, 1.1],
    })


def test_build_modeling_matrix(sample_data):
    matrix = build_modeling_matrix(sample_data)

    assert len(matrix) == 4
    assert "revenue" in matrix.columns
    assert "pricing_treatment_flag" in matrix.columns
    assert pd.api.types.is_datetime64_any_dtype(
        matrix["transaction_date"]
    )


def test_missing_column_fails(sample_data):
    sample_data = sample_data.drop(columns=["revenue"])

    with pytest.raises(ModelingMatrixError, match="Missing required columns"):
        build_modeling_matrix(sample_data)


def test_invalid_treatment_fails(sample_data):
    sample_data.loc[0, "pricing_treatment_flag"] = 2

    with pytest.raises(ModelingMatrixError, match="only 0 and 1"):
        build_modeling_matrix(sample_data)


def test_time_split_prevents_future_training_rows(sample_data):
    matrix = build_modeling_matrix(sample_data)

    training, evaluation = split_by_time(
        matrix,
        train_end="2026-06-30",
        evaluation_start="2026-07-01",
        evaluation_end="2026-08-31",
    )

    assert training["transaction_date"].max() <= pd.Timestamp("2026-06-30")
    assert evaluation["transaction_date"].min() >= pd.Timestamp("2026-07-01")
    assert set(training["transaction_date"]).isdisjoint(
        set(evaluation["transaction_date"])
    )


def test_invalid_overlapping_split_fails(sample_data):
    matrix = build_modeling_matrix(sample_data)

    with pytest.raises(ModelingMatrixError, match="earlier"):
        split_by_time(
            matrix,
            train_end="2026-07-01",
            evaluation_start="2026-07-01",
            evaluation_end="2026-08-31",
        )


def test_split_summary(sample_data):
    matrix = build_modeling_matrix(sample_data)

    training, evaluation = split_by_time(
        matrix,
        train_end="2026-06-30",
        evaluation_start="2026-07-01",
        evaluation_end="2026-08-31",
    )

    summary = get_split_summary(training, evaluation)

    assert summary["training_rows"] == 2
    assert summary["evaluation_rows"] == 2
    assert summary["future_data_leakage_detected"] is False